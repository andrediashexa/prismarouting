#!/usr/bin/env python3
"""
prisma-ike-sync: strongSwan's IPsec SAs, mirrored into the dataplane (#628).

WHAT IT IS. strongSwan (charon) negotiates IKEv2 on this box; its
kernel-netlink plugin installs each CHILD SA it agrees into Linux's XFRM
state table, in the namespace linux_cp pairs the dataplane's interfaces
into. Nothing in Linux uses those states - no policy points at them and no
ESP packet reaches Linux while the dataplane holds the SA - they are the
record. This daemon reads that record over NETLINK_XFRM and keeps the
dataplane's SAD equal to it: an SA charon installs is added to VPP, one it
deletes or the kernel expires is removed, one whose peer moved (NAT, a
dynamic address) is updated in place, and every tunnel interface is
protected (`ipsec_tunnel_protect_update`) by the SAs of its `if_id`.

WHY NOT VPP'S OWN ADAPTER. docs/sdwan.md 2.1 has the table. In short,
extras/strongswan/vpp_sswan at VPP 26.06 did not load against 26.06
(clib_mem_init_thread_safe is gone from libvppinfra), installs an SPD on
the WAN rather than protecting an interface, sends every UDP-encapsulated
SA to port 4500 whatever port a peer behind NAT uses, and answers
update_sa with NOT_SUPPORTED, which is what a peer whose NAT mapping or
address changes needs. The kernel's record has none of those gaps: the
kernel is strongSwan's reference backend.

THE TUNNEL OF AN SA is its XFRM if_id: tun<n> is if_id n + 1 (0 means
none, in XFRM as in strongSwan), written by the VTY into the connection it
generates (`if_id_in`/`if_id_out`). No other mapping is kept anywhere.

Every function here is pure except the ones that open a socket, so the
parsing and the reconciliation are unit-tested (test/test_ikesync.py) with
bytes captured from a kernel in lab/ipsec.sh.
"""

from __future__ import annotations

import ipaddress
import json
import os
import re
import select
import socket
import struct
import sys
import time

NETLINK_XFRM = 6
NETLINK_ROUTE = 0
NLMSG_ERROR, NLMSG_DONE = 2, 3
NLM_F_REQUEST, NLM_F_DUMP = 1, 0x300
XFRM_MSG_NEWSA, XFRM_MSG_DELSA, XFRM_MSG_GETSA = 0x10, 0x11, 0x12
XFRM_MSG_EXPIRE, XFRM_MSG_UPDSA, XFRM_MSG_FLUSHSA = 0x18, 0x1A, 0x1C
#: Multicast groups: EXPIRE is 2, SA is 3; the bind mask is 1 << (group-1).
XFRMNLGRP_EXPIRE, XFRMNLGRP_SA = 2, 3
XFRMA_ALG_AUTH, XFRMA_ALG_CRYPT, XFRMA_ENCAP = 1, 2, 4
XFRMA_SA, XFRMA_ALG_AEAD, XFRMA_ALG_AUTH_TRUNC = 6, 18, 20
XFRMA_REPLAY_ESN_VAL, XFRMA_IF_ID = 23, 31
XFRM_MODE_TRANSPORT, XFRM_MODE_TUNNEL = 0, 1
XFRM_STATE_ESN = 128
IPPROTO_ESP = 50
#: sizeof(struct xfrm_usersa_info) on x86_64, and the offsets inside it
#: (linux/xfrm.h): the selector (56), the id (daddr 16, spi 4, proto 1, 3
#: of padding), saddr (16), the lifetime config (8 x u64), the current
#: lifetime (bytes, packets, add_time, use_time), the stats (12), then
#: seq, reqid, family, mode, replay_window, flags.
USERSA_INFO_LEN = 224
USERSA_ID_LEN = 24

#: The SA ids this daemon owns in the dataplane's SAD. Nothing else on the
#: box adds SAs; the range is so that a hand-made one is never touched.
SA_ID_BASE = 0x50000000
SA_ID_SPAN = 0x01000000
#: The SAs that BLOCK a tunnel that has no negotiated pair: no algorithm,
#: which the dataplane drops at encryption ("no Encrypting SA (packet
#: dropped)", measured on VPP 26.06). Without a protection a GRE tunnel
#: sends in clear - measured, plain GRE reached the far end - so a GRE
#: tunnel that IPsec protects is protected by these until IKE has agreed
#: SAs and again whenever it has none, and never by nothing. The VTY puts
#: the same ones on at commit (ipsec.block_sa_ids), before the tunnel is up.
BLOCK_BASE = 0x4F000000
#: How many inbound SAs a tunnel accepts at once: VPP's ITP_MAX_N_SA_IN.
#: During a rekey the old and the new one both arrive for a moment.
MAX_SA_IN = 4

STATE_PATH = os.environ.get("PRISMA_IKE_STATE",
                            "/run/prisma-routing/ike/sas.json")


def tunnel_of_if_id(if_id: int) -> str:
    """tun<n> for XFRM if_id n + 1; "" for 0, which is none."""
    return f"tun{if_id - 1}" if if_id > 0 else ""


def if_id_of_tunnel(name: str) -> int:
    """The XFRM if_id the VTY writes for tun<n>: n + 1."""
    return int(name[3:]) + 1


# ------------------------------------------------------------- netlink

def nl_messages(data: bytes):
    """[(type, flags, payload)] for every netlink message in `data`."""
    out, off = [], 0
    while off + 16 <= len(data):
        length, mtype, flags, _seq, _pid = struct.unpack_from("=IHHII",
                                                              data, off)
        if length < 16 or off + length > len(data):
            break
        out.append((mtype, flags, data[off + 16:off + length]))
        off += (length + 3) & ~3
    return out


def nl_attrs(buf: bytes) -> dict:
    """{type: payload} of the rtattrs in `buf`; the nested bit is masked."""
    out, off = {}, 0
    while off + 4 <= len(buf):
        length, atype = struct.unpack_from("=HH", buf, off)
        if length < 4 or off + length > len(buf):
            break
        out[atype & 0x3FFF] = buf[off + 4:off + length]
        off += (length + 3) & ~3
    return out


def _addr(raw: bytes, family: int) -> str:
    """An xfrm_address_t (16 bytes) as text, for `family`."""
    if family == socket.AF_INET6:
        return str(ipaddress.IPv6Address(raw[:16]))
    return str(ipaddress.IPv4Address(raw[:4]))


def usersa_info(buf: bytes) -> dict:
    """The fields of a struct xfrm_usersa_info this daemon uses."""
    family = struct.unpack_from("=H", buf, 212)[0]
    spi = struct.unpack_from("!I", buf, 72)[0]
    _bytes, _pkts, add_time, _use = struct.unpack_from("=QQQQ", buf, 160)
    reqid = struct.unpack_from("=I", buf, 208)[0]
    mode, replay_window, flags = struct.unpack_from("=BBB", buf, 214)
    return {"daddr": _addr(buf[56:72], family), "spi": spi,
            "proto": buf[76], "saddr": _addr(buf[80:96], family),
            "family": family, "add_time": add_time, "reqid": reqid,
            "mode": mode, "replay_window": replay_window, "flags": flags}


def _algo(raw: bytes, extra: int):
    """(name, key) of an xfrm_algo* attribute: a 64-byte name, the key
    length in bits, `extra` u32s (icv_len or trunc_len), then the key."""
    name = raw[:64].split(b"\0", 1)[0].decode(errors="replace")
    bits = struct.unpack_from("=I", raw, 64)[0]
    more = struct.unpack_from("=" + "I" * extra, raw, 68) if extra else ()
    start = 68 + 4 * extra
    return name, raw[start:start + (bits + 7) // 8], more


def sa_from_message(mtype: int, payload: bytes):
    """
    (verb, sa) for one XFRM message: verb "add" for NEWSA/UPDSA and a dump
    row, "del" for DELSA and a hard EXPIRE, "flush" for FLUSHSA, None for
    anything else (a soft expire is charon's cue to rekey and changes
    nothing here). `sa` is new_sa()'s shape, with the keys for an add.
    """
    if mtype in (XFRM_MSG_NEWSA, XFRM_MSG_UPDSA) and \
            len(payload) >= USERSA_INFO_LEN:
        info = usersa_info(payload)
        return "add", sa_details(info, nl_attrs(payload[USERSA_INFO_LEN:]))
    if mtype == XFRM_MSG_DELSA and len(payload) >= USERSA_ID_LEN:
        attrs = nl_attrs(payload[USERSA_ID_LEN:])
        if XFRMA_SA in attrs and len(attrs[XFRMA_SA]) >= USERSA_INFO_LEN:
            return "del", sa_details(usersa_info(attrs[XFRMA_SA]), {})
        family = struct.unpack_from("=H", payload, 20)[0]
        return "del", {"daddr": _addr(payload[:16], family),
                       "spi": struct.unpack_from("!I", payload, 16)[0],
                       "proto": payload[22], "family": family}
    if mtype == XFRM_MSG_EXPIRE and len(payload) >= USERSA_INFO_LEN + 1:
        if payload[USERSA_INFO_LEN]:
            return "del", sa_details(usersa_info(payload), {})
        return None
    if mtype == XFRM_MSG_FLUSHSA:
        return "flush", {}
    return None


def sa_details(info: dict, attrs: dict) -> dict:
    """An SA as this daemon keeps it: the info, its if_id, its encap and
    its algorithms and keys (absent from a delete)."""
    sa = dict(info)
    sa["if_id"] = struct.unpack("=I", attrs[XFRMA_IF_ID][:4])[0] \
        if XFRMA_IF_ID in attrs else 0
    enc = attrs.get(XFRMA_ENCAP)
    if enc and len(enc) >= 6:
        etype, sport, dport = struct.unpack_from("=H", enc, 0)[0], \
            *struct.unpack_from("!HH", enc, 2)
        sa["encap"] = (sport, dport) if etype else None
    else:
        sa["encap"] = None
    if XFRMA_ALG_AEAD in attrs:
        name, key, (icv,) = _algo(attrs[XFRMA_ALG_AEAD], 1)
        sa["aead"] = (name, key, icv)
    if XFRMA_ALG_CRYPT in attrs:
        name, key, _ = _algo(attrs[XFRMA_ALG_CRYPT], 0)
        sa["crypt"] = (name, key)
    if XFRMA_ALG_AUTH_TRUNC in attrs:
        name, key, (trunc,) = _algo(attrs[XFRMA_ALG_AUTH_TRUNC], 1)
        sa["auth"] = (name, key, trunc)
    elif XFRMA_ALG_AUTH in attrs:
        name, key, _ = _algo(attrs[XFRMA_ALG_AUTH], 0)
        sa["auth"] = (name, key, 96)
    sa["esn"] = bool(sa.get("flags", 0) & XFRM_STATE_ESN)
    if XFRMA_REPLAY_ESN_VAL in attrs:
        sa["replay_window"] = max(sa.get("replay_window", 0), 1)
    return sa


def sa_key(sa: dict) -> tuple:
    """What identifies an SA, here as in the kernel: (spi, daddr, proto)."""
    return (sa["spi"], sa["daddr"], sa.get("proto", IPPROTO_ESP))


#: The kernel's algorithm names and what the dataplane calls them. Only
#: what this product proposes (docs/sdwan.md 4: AES-GCM, or AES-CBC with
#: SHA-2): an SA in anything else is refused here, logged, and not added.
#: The values are ipsec_types.api's enums (ipsec_crypto_alg,
#: ipsec_integ_alg) as numbers, which vpp_papi packs as they are.
AEAD = {("rfc4106(gcm(aes))", 128): 7, ("rfc4106(gcm(aes))", 192): 8,
        ("rfc4106(gcm(aes))", 256): 9}
CRYPT = {("cbc(aes)", 128): 1, ("cbc(aes)", 192): 2, ("cbc(aes)", 256): 3}
INTEG = {("hmac(sha256)", 128): 4, ("hmac(sha384)", 192): 5,
         ("hmac(sha512)", 256): 6}
INTEG_NONE = 0
#: ipsec_sad_flags, and ipsec_proto's ESP (50, the IP protocol number).
SAD_USE_ESN, SAD_ANTI_REPLAY, SAD_TUNNEL, SAD_TUNNEL_V6 = 1, 2, 4, 8
SAD_UDP_ENCAP, SAD_INBOUND = 16, 64
PROTO_ESP = 50


def vpp_algorithms(sa: dict):
    """
    (crypto alg, crypto key, salt, integ alg, integ key) for the dataplane,
    or (None, why) when the SA's algorithms are not ones it is given.

    AES-GCM's key in the kernel ends in the 4-byte salt (RFC 4106: the
    key length strongSwan installs is 288 bits for AES-256); the dataplane
    takes them apart. The salt goes as the u32 whose network-order bytes
    are those four - vpp_papi packs a u32 big-endian - which is what
    measured interoperable against strongSwan in lab/ipsec.sh.
    """
    if "aead" in sa:
        name, key, icv = sa["aead"]
        alg = AEAD.get((name, (len(key) - 4) * 8))
        if alg is None or icv != 128:
            return None, f"aead {name} {len(key) * 8 - 32} icv {icv}"
        return (alg, key[:-4], int.from_bytes(key[-4:], "big"),
                INTEG_NONE, b"")
    if "crypt" in sa and "auth" in sa:
        cname, ckey = sa["crypt"]
        aname, akey, trunc = sa["auth"]
        calg = CRYPT.get((cname, len(ckey) * 8))
        ialg = INTEG.get((aname, trunc))
        if calg is None or ialg is None:
            return None, f"{cname} {len(ckey) * 8} with {aname}/{trunc}"
        return calg, ckey, 0, ialg, akey
    return None, "no cipher the dataplane is given"


def sa_entry(sa: dict, sa_id: int, inbound: bool, table: int = 0):
    """
    The ipsec_sad_entry_v4 for `sa` as `sa_id`, or (None, why). A tunnel-
    mode SA carries its outer addresses (an `ipsec` tunnel interface takes
    them from it); a transport-mode one protects a GRE tunnel, whose own
    header carries them.
    """
    algs = vpp_algorithms(sa)
    if algs[0] is None:
        return None, algs[1]
    calg, ckey, salt, ialg, ikey = algs
    flags = SAD_INBOUND if inbound else 0
    if sa.get("replay_window") or sa.get("esn"):
        flags |= SAD_ANTI_REPLAY
    if sa.get("esn"):
        flags |= SAD_USE_ESN
    if sa.get("mode") == XFRM_MODE_TUNNEL:
        flags |= SAD_TUNNEL_V6 if sa.get("family") == socket.AF_INET6 \
            else SAD_TUNNEL
    sport, dport = sa.get("encap") or (4500, 4500)
    if sa.get("encap"):
        flags |= SAD_UDP_ENCAP
    return {"sad_id": sa_id, "spi": sa["spi"],
            "protocol": PROTO_ESP,
            "crypto_algorithm": calg,
            "crypto_key": {"length": len(ckey), "data": ckey},
            "integrity_algorithm": ialg,
            "integrity_key": {"length": len(ikey), "data": ikey},
            "flags": flags, "salt": salt,
            "tunnel": tunnel_of(sa, table),
            "udp_src_port": sport, "udp_dst_port": dport,
            "anti_replay_window_size": 64}, ""


def tunnel_of(sa: dict, table: int = 0) -> dict:
    """The vl_api_tunnel_t of an SA's outer addresses."""
    return {"src": sa["saddr"], "dst": sa["daddr"], "table_id": table,
            "instance": 0xFFFFFFFF, "sw_if_index": 0xFFFFFFFF,
            "encap_decap_flags": 0, "mode": 0, "flags": 0, "dscp": 0,
            "hop_limit": 255}


def moved(old: dict, new: dict) -> bool:
    """Did an SA's outer addresses or UDP ports change (a NAT mapping or a
    peer's address), with its keys the same? update_sa in charon's terms."""
    return (old.get("saddr"), old.get("daddr"), old.get("encap")) != \
        (new.get("saddr"), new.get("daddr"), new.get("encap"))


def moved_from(installed: dict, kernel: dict, key, sa: dict):
    """The key an SA was installed under before its peer changed address,
    or None: an installed SA of the same SPI, protocol and tunnel to another
    destination, which the kernel no longer holds (#655).

    An SA is keyed by its destination, here as in XFRM, so when a peer
    behind a NAT comes back from another address charon re-adds the
    outbound SA under a new key, its replay state copied over. Added to the
    dataplane as a new SA its ESP sequence started again at 1: measured on
    EVE-NG against RouterOS 7.24.5, in-state-sequence-errors 887 - every
    packet of it dropped as a replay until the next CHILD rekey. Moved in
    place, as a new NAT port already was, the sequence goes on."""
    spi, daddr, proto = key
    for old_key, (_, old) in installed.items():
        if (old_key[0] == spi and old_key[2] == proto
                and old_key[1] != daddr and old_key not in kernel
                and old.get("if_id") == sa.get("if_id")):
            return old_key
    return None


def plan_protection(sas: dict, local: set) -> dict:
    """
    {if_id: (outbound key or None, [inbound keys])} for the SAs in `sas`
    ({key: sa}) that have an if_id. Inbound is an SA whose destination is
    one of this box's addresses (`local`). The outbound one is the newest
    (the kernel's own choice among states of one reqid: the latest added),
    the inbound ones the newest MAX_SA_IN: during a rekey the peer may
    still send on the old SA for a moment, and both must be accepted.
    """
    out = {}
    for key, sa in sas.items():
        if not sa.get("if_id"):
            continue
        slot = out.setdefault(sa["if_id"], {"out": [], "in": []})
        slot["in" if sa["daddr"] in local else "out"].append(
            (sa.get("add_time", 0), key))
    plan = {}
    for if_id, slot in out.items():
        outs = sorted(slot["out"], reverse=True)
        ins = sorted(slot["in"], reverse=True)[:MAX_SA_IN]
        plan[if_id] = (outs[0][1] if outs else None, [k for _, k in ins])
    return plan


def block_sa_ids(if_id: int) -> tuple:
    """(outbound, inbound) ids of tunnel if_id's blocking SAs; their SPIs
    are the ids, and no peer ever sends one."""
    return BLOCK_BASE + 2 * if_id, BLOCK_BASE + 2 * if_id + 1


def block_entry(sa_id: int, inbound: bool) -> dict:
    """The ipsec_sad_entry_v4 of a blocking SA: ESP, no algorithm."""
    return {"sad_id": sa_id, "spi": sa_id, "protocol": PROTO_ESP,
            "crypto_algorithm": 0, "crypto_key": {"length": 0, "data": b""},
            "integrity_algorithm": 0,
            "integrity_key": {"length": 0, "data": b""},
            "flags": SAD_INBOUND if inbound else 0, "salt": 0,
            "tunnel": {"src": "0.0.0.0", "dst": "0.0.0.0", "table_id": 0,
                       "instance": 0xFFFFFFFF, "sw_if_index": 0xFFFFFFFF,
                       "encap_decap_flags": 0, "mode": 0, "flags": 0,
                       "dscp": 0, "hop_limit": 255},
            "udp_src_port": 4500, "udp_dst_port": 4500,
            "anti_replay_window_size": 64}


def ours(sa_id: int) -> bool:
    """Is `sa_id` one this daemon or the VTY put in: negotiated or blocking?"""
    return SA_ID_BASE <= sa_id < SA_ID_BASE + SA_ID_SPAN or \
        BLOCK_BASE <= sa_id < SA_ID_BASE


def next_sa_id(used: set) -> int:
    """The lowest SA id of this daemon's range not in `used`."""
    for n in range(SA_ID_BASE, SA_ID_BASE + SA_ID_SPAN):
        if n not in used:
            return n
    raise RuntimeError("no SA id left")


# ------------------------------------------------------------- the kernel

def dump_request(mtype: int, seq: int = 1) -> bytes:
    """
    A netlink dump request of `mtype`: the header and NOTHING after it.

    Not a struct xfrm_usersa_id, which is what GETSA takes when it is not a
    dump. A dump's request is read by xfrm_dump_sa() as attributes from the
    first byte after the header (nlmsg_parse with a header length of 0), so
    24 zero bytes there are an attribute of length 0, the parse stops, and
    the kernel prints `netlink: 24 bytes leftover after parsing attributes
    in process `python3'` - rate-limited, so once every 5 to 9 s on the
    console of every box running prisma-ike (#639: the 0.157.0 gate's
    console, read as a process spinning on netlink). Measured on 6.1: the
    24-byte request, one warning per dump; the header alone, none, and the
    same NLMSG_DONE. iproute2's `ip xfrm state` sends the header alone too.
    """
    return struct.pack("=IHHII", 16, mtype, NLM_F_REQUEST | NLM_F_DUMP,
                       seq, 0)


# not a unit: the running kernel's XFRM table over netlink; test/test_ikesync.py parses a dump it made, lab/ipsec.sh runs it
def xfrm_dump(timeout: float = 5.0) -> dict:
    """{key: sa} of every SA in the kernel now (XFRM_MSG_GETSA, dump)."""
    s = socket.socket(socket.AF_NETLINK, socket.SOCK_RAW, NETLINK_XFRM)
    try:
        s.settimeout(timeout)
        s.send(dump_request(XFRM_MSG_GETSA))
        out = {}
        while True:
            data = s.recv(1 << 20)
            done = False
            for mtype, _flags, payload in nl_messages(data):
                if mtype in (NLMSG_DONE, NLMSG_ERROR):
                    done = True
                    break
                got = sa_from_message(mtype, payload)
                if got and got[0] == "add":
                    out[sa_key(got[1])] = got[1]
            if done:
                return out
    finally:
        s.close()


def stale(kernel: dict) -> list:
    """The SAs of `kernel` a charon starting now would not know: every one
    with an if_id, which on this box only charon installs (#628). Left, a
    charon killed without its SIGTERM would leave them protecting tunnels
    until their hard lifetime."""
    return sorted(k for k, sa in kernel.items() if sa.get("if_id"))


# not a unit: a netlink write; lab/ipsec.sh
def xfrm_delete(sa: dict):
    """XFRM_MSG_DELSA of one SA, by its SPI, destination and protocol."""
    import ipaddress as ip
    family = sa.get("family", socket.AF_INET)
    daddr = ip.ip_address(sa["daddr"]).packed.ljust(16, b"\0")
    body = daddr + struct.pack("!I", sa["spi"]) + \
        struct.pack("=HBx", family, sa.get("proto", IPPROTO_ESP))
    s = socket.socket(socket.AF_NETLINK, socket.SOCK_RAW, NETLINK_XFRM)
    try:
        s.send(struct.pack("=IHHII", 16 + len(body), XFRM_MSG_DELSA,
                           NLM_F_REQUEST, 1, 0) + body)
    finally:
        s.close()


def rotate_log(path: str, limit: int = 8 << 20) -> bool:
    """charon's log moved to <path>.1 when it passed `limit` bytes; True
    when it was (charon is then told to open it again, SIGHUP)."""
    try:
        if os.path.getsize(path) <= limit:
            return False
        os.replace(path, path + ".1")
        return True
    except OSError:
        return False


# not a unit: the running namespace's addresses over rtnetlink; lab/ipsec.sh
def local_addresses() -> set:
    """This namespace's addresses, every family (RTM_GETADDR, dump)."""
    RTM_GETADDR, RTM_NEWADDR, IFA_ADDRESS, IFA_LOCAL = 22, 20, 1, 2
    s = socket.socket(socket.AF_NETLINK, socket.SOCK_RAW, NETLINK_ROUTE)
    out = set()
    try:
        s.settimeout(5)
        # nlmsghdr, then a struct ifaddrmsg (8 bytes) asking for every family
        s.send(struct.pack("=IHHIIBBBBI", 24, RTM_GETADDR,
                           NLM_F_REQUEST | NLM_F_DUMP, 1, 0, 0, 0, 0, 0, 0))
        while True:
            data = s.recv(1 << 20)
            for mtype, _f, payload in nl_messages(data):
                if mtype in (NLMSG_DONE, NLMSG_ERROR):
                    return out
                if mtype != RTM_NEWADDR or len(payload) < 8:
                    continue
                family = payload[0]
                attrs = nl_attrs(payload[8:])
                for a in (IFA_LOCAL, IFA_ADDRESS):
                    if a in attrs:
                        out.add(_addr(attrs[a] + bytes(16), family))
    finally:
        s.close()


# not a unit: a netlink multicast socket; lab/ipsec.sh
def xfrm_listener():
    """A socket on the SA and EXPIRE groups: one event per change."""
    s = socket.socket(socket.AF_NETLINK, socket.SOCK_RAW, NETLINK_XFRM)
    s.bind((0, (1 << (XFRMNLGRP_SA - 1)) | (1 << (XFRMNLGRP_EXPIRE - 1))))
    return s


# ------------------------------------------------------------- the dataplane

class Dataplane:
    """The few messages this daemon sends, over vpp_papi's socket."""

    def __init__(self, socket_path: str, apidir: str = "/usr/share/vpp/api"):
        self.socket_path, self.apidir, self.conn = socket_path, apidir, None
        # Said once, not at every try: measured, a container started before
        # its dataplane logged the same line every second.
        self.said = ""

    def connect(self):
        """The connection, opened if need be; None while VPP is not up."""
        if self.conn is not None:
            return self.conn
        import glob
        import vpp_papi
        files = [f for f in glob.glob(os.path.join(self.apidir, "core",
                                                   "*.api.json"))]
        try:
            c = vpp_papi.VPPApiClient(apifiles=files, use_socket=True,
                                      server_address=self.socket_path,
                                      read_timeout=10)
            c.connect("prisma-ike-sync")
        except Exception as e:  # noqa: BLE001 - VPP not (yet) there
            why = f"dataplane not reachable: {str(e)[:80]}"
            if why != self.said:
                log(why)
            self.said = why
            return None
        if self.said:
            log("dataplane reached")
        self.said = ""
        self.conn = c
        return c

    def call(self, message, **args):
        """A reply, or None when the connection failed (it is dropped)."""
        c = self.connect()
        if c is None:
            return None
        try:
            return getattr(c.api, message)(**args)
        except (OSError, EOFError, Exception) as e:  # noqa: BLE001
            log(f"{message}: {str(e)[:100]}")
            try:
                c.disconnect()
            except Exception:  # noqa: BLE001
                pass
            self.conn = None
            return None


def log(text: str):
    """One line to stderr, which the container's log and `show log` read."""
    print(f"prisma-ike-sync: {text}", file=sys.stderr, flush=True)


class Sync:
    """
    The dataplane's SAD and tunnel protections, kept equal to the kernel's
    SAs. `installed` is {key: (sa_id, sa)} of what this daemon added, which
    a dataplane restart empties (reconcile() reads VPP's own list and adds
    back what it lost).
    """

    def __init__(self, dp, table_of=None):
        self.dp = dp
        self.installed = {}
        self.refused = {}
        #: {sa_id: the dataplane's stat_index}, for the counters.
        self.stat_index = {}
        self.table_of = table_of or (lambda if_id: 0)

    def vpp_sa_ids(self):
        """The SA ids of this daemon's range the dataplane has; None when it
        cannot be asked."""
        rows = self.dp.call("ipsec_sa_v5_dump", sa_id=0xFFFFFFFF)
        if rows is None:
            return None
        return {r.entry.sad_id for r in rows
                if SA_ID_BASE <= r.entry.sad_id < SA_ID_BASE + SA_ID_SPAN}

    def reconcile(self, kernel: dict, local: set, configured=None):
        """Make the dataplane hold `kernel`'s SAs and protect each tunnel
        with its own - and each tunnel of `configured` (names) that has no
        pair with its blocking SAs; True when the dataplane answered."""
        have = self.vpp_sa_ids()
        if have is None:
            return False
        restack = []
        # Lost by the dataplane (restarted): forget, add again below.
        for key in [k for k, (sid, _) in self.installed.items()
                    if sid not in have]:
            del self.installed[key]
        for key, sa in kernel.items():
            if not sa.get("if_id") or sa.get("proto") != IPPROTO_ESP:
                continue
            inbound = sa["daddr"] in local
            if key in self.installed:
                sid, old = self.installed[key]
                if moved(old, sa):
                    self.update(sid, sa)
                self.installed[key] = (sid, sa)
                continue
            was = None if inbound else moved_from(self.installed, kernel,
                                                  key, sa)
            if was is not None:
                sid, _ = self.installed.pop(was)
                self.update(sid, sa)
                self.installed[key] = (sid, sa)
                restack.append((tunnel_of_if_id(sa["if_id"]), sid))
                continue
            self.add(key, sa, inbound)
        self.protect(kernel, local, configured or ())
        # The SA kept its id, so the protection did not change and protect()
        # had no new SA to restack the tunnel on: its adjacency still
        # reaches the old address until the plugin moves it.
        for name, sid in restack:
            self.restack(name, sid)
        for key in [k for k in self.installed if k not in kernel]:
            sid, _ = self.installed.pop(key)
            r = self.dp.call("ipsec_sad_entry_del", id=sid)
            log(f"SA {key[0]:08x} removed from the dataplane"
                + ("" if r is not None and r.retval == 0 else
                   f" (retval {getattr(r, 'retval', '-')})"))
        # Left over by a daemon that died between add and record (the
        # blocking SAs are below SA_ID_BASE and are not in `have`).
        used = {sid for sid, _ in self.installed.values()}
        for sid in sorted(have - used):
            self.dp.call("ipsec_sad_entry_del", id=sid)
        return True

    def add(self, key, sa, inbound):
        """One SA into the dataplane."""
        used = {sid for sid, _ in self.installed.values()}
        sid = next_sa_id(used)
        entry, why = sa_entry(sa, sid, inbound,
                              self.table_of(sa.get("if_id", 0)))
        if entry is None:
            if key not in self.refused:
                log(f"SA {sa['spi']:08x} not added: {why}")
            self.refused[key] = why
            return
        r = self.dp.call("ipsec_sad_entry_add_v2", entry=entry)
        if r is None or r.retval != 0:
            log(f"SA {sa['spi']:08x} refused by the dataplane: "
                f"retval {getattr(r, 'retval', '-')}")
            return
        self.installed[key] = (sid, sa)
        self.stat_index[sid] = getattr(r, "stat_index", -1)
        log(f"SA {sa['spi']:08x} {'in' if inbound else 'out'} "
            f"{tunnel_of_if_id(sa['if_id'])} {sa['saddr']} -> {sa['daddr']}"
            + (f" udp {sa['encap'][0]}->{sa['encap'][1]}"
               if sa.get("encap") else "") + f" as {sid:#x}")

    def update(self, sid, sa):
        """An SA whose peer moved: its outer addresses and ports, in place."""
        sport, dport = sa.get("encap") or (4500, 4500)
        r = self.dp.call("ipsec_sad_entry_update", sad_id=sid,
                         is_tun=sa.get("mode") == XFRM_MODE_TUNNEL,
                         tunnel=tunnel_of(sa, self.table_of(sa["if_id"])),
                         udp_src_port=sport, udp_dst_port=dport)
        log(f"SA {sa['spi']:08x} moved to {sa['saddr']} -> {sa['daddr']}"
            + (f" udp {sport}->{dport}" if sa.get("encap") else "")
            + ("" if r is not None and r.retval == 0 else " (refused)"))

    def restack(self, name, sa_out):
        """VPP keeps an IPsec interface's adjacency on the far end of the
        SA that first protected it, whatever SA protects it after and
        wherever that SA is moved to (the plugin's bpa_ipsec.c says why and
        how it was measured): the plugin moves it to `sa_out`'s."""
        got = self.dp.call("cli_inband",
                           cmd=f"bpa ipsec restack {name} sa {sa_out}")
        log(f"{name}: the peer moved; "
            + (" ".join((got.reply or "").split())
               if got is not None else "the dataplane did not "
               "answer the restack"))

    def peer_moved(self, current, sa_out):
        """Is the protection `current` ((out, ins) as dumped) one whose
        outbound SA reaches another address than `sa_out` does?"""
        if not current:
            return False
        by_id = {sid: sa for sid, sa in self.installed.values()}
        old, new = by_id.get(current[0]), by_id.get(sa_out)
        return bool(old and new and old.get("daddr") != new.get("daddr"))

    def interface_index(self, name):
        """sw_if_index of `name`, or None."""
        rows = self.dp.call("sw_interface_dump", name_filter_valid=True,
                            name_filter=name)
        for r in rows or []:
            if r.interface_name == name:
                return r.sw_if_index
        return None

    def protect(self, kernel, local, configured=()):
        """
        Each tunnel's protection, set to the plan. A configured tunnel with
        no negotiated pair is protected by its blocking SAs, never by
        nothing; a protection is removed only from a tunnel that is no
        longer configured.
        """
        plan = plan_protection({k: v for k, v in kernel.items()
                                if k in self.installed}, local)
        current = {}
        for r in self.dp.call("ipsec_tunnel_protect_dump",
                              sw_if_index=0xFFFFFFFF) or []:
            current[r.tun.sw_if_index] = (r.tun.sa_out,
                                          sorted(r.tun.sa_in))
        names = {tunnel_of_if_id(i): i for i in plan}
        for n in configured:
            names.setdefault(n, if_id_of_tunnel(n))
        wanted = set()
        for name, if_id in sorted(names.items()):
            idx = self.interface_index(name)
            if idx is None:
                continue
            wanted.add(idx)
            out, ins = plan.get(if_id, (None, []))
            if out is not None and ins:
                sa_out = self.installed[out][0]
                sa_in = sorted(self.installed[k][0] for k in ins)
                said = (f"out {sa_out:#x}, in "
                        f"{', '.join(f'{s:#x}' for s in sa_in)}")
            else:
                sa_out, sa_in1 = block_sa_ids(if_id)
                sa_in = [sa_in1]
                said = "blocked: no SA agreed"
                if current.get(idx) != (sa_out, sa_in):
                    for sid, inbound in ((sa_out, False), (sa_in1, True)):
                        self.dp.call("ipsec_sad_entry_add_v2",
                                     entry=block_entry(sid, inbound))
            if current.get(idx) == (sa_out, sa_in):
                continue
            moved = self.peer_moved(current.get(idx), sa_out)
            r = self.dp.call("ipsec_tunnel_protect_update", tunnel={
                "sw_if_index": idx, "nh": "0.0.0.0", "sa_out": sa_out,
                "n_sa_in": len(sa_in), "sa_in": sa_in})
            log(f"{name} protected: {said}"
                + ("" if r is not None and r.retval == 0 else " (refused)"))
            if moved:
                self.restack(name, sa_out)
        for idx, (sa_out, _) in current.items():
            if idx not in wanted and ours(sa_out):
                self.dp.call("ipsec_tunnel_protect_del", sw_if_index=idx,
                             nh="0.0.0.0")
                if sa_out < SA_ID_BASE:   # a tunnel's blocking pair
                    for sid in (sa_out, sa_out + 1):
                        self.dp.call("ipsec_sad_entry_del", id=sid)


def state_rows(installed: dict, local: set, stats: dict = None) -> list:
    """The SAs as sas.json lists them, with the dataplane's counters when
    `stats` ({sa_id: (packets, bytes)}) has them: no key material, ever."""
    rows = []
    for key, (sid, sa) in sorted(installed.items(), key=lambda kv: kv[1][0]):
        pk, by = (stats or {}).get(sid, (0, 0))
        rows.append({"sa_id": sid, "spi": f"{sa['spi']:08x}",
                     "tunnel": tunnel_of_if_id(sa.get("if_id", 0)),
                     "direction": "in" if sa["daddr"] in local else "out",
                     "src": sa["saddr"], "dst": sa["daddr"],
                     "udp": list(sa["encap"]) if sa.get("encap") else None,
                     "added": sa.get("add_time", 0),
                     "packets": pk, "bytes": by})
    return rows


# ------------------------------------------------------------- the IKE side

def _int(v, default=-1):
    """`v` as an int, `default` when it is not one."""
    try:
        return int(v)
    except (TypeError, ValueError):
        return default


def suite_text(sect: dict) -> str:
    """An IKE or CHILD SA's algorithms as charon names them:
    AES_GCM_16-256/PRF_HMAC_SHA2_384/ECP_384."""
    parts = []
    if sect.get("encr-alg"):
        parts.append(sect["encr-alg"] + (f"-{sect['encr-keysize']}"
                                         if sect.get("encr-keysize") else ""))
    for k in ("integ-alg", "prf-alg", "dh-group"):
        if sect.get(k):
            parts.append(sect[k])
    return "/".join(parts)


def ike_reading(sas: list) -> dict:
    """
    vici.list_sas()'s [(connection, IKE SA)] as {tunnel: {"ike": [...],
    "sas": [...]}}: every IKE SA of the connection named for the tunnel
    (the VTY names each connection tun<n>) with its state, age, time to
    rekey, the peer as seen and whether a NAT is in between; and its CHILD
    SAs with their SPIs, state, age and algorithms.
    """
    out = {}
    for name, ike in sas:
        if not name.startswith("tun"):
            continue
        t = out.setdefault(name, {"ike": [], "sas": []})
        t["ike"].append({
            "state": ike.get("state", ""),
            "established": _int(ike.get("established")),
            "rekey_in": _int(ike.get("rekey-time")),
            "remote_host": ike.get("remote-host", ""),
            "remote_port": _int(ike.get("remote-port"), 0),
            "local_host": ike.get("local-host", ""),
            "remote_id": ike.get("remote-id", ""),
            "nat_remote": ike.get("nat-remote") == "yes",
            "nat_local": ike.get("nat-local") == "yes",
            "initiator": ike.get("initiator") == "yes",
            "alg": suite_text(ike)})
        for child in (ike.get("child-sas") or {}).values():
            t["sas"].append({
                "state": child.get("state", ""),
                "spi_in": child.get("spi-in", ""),
                "spi_out": child.get("spi-out", ""),
                "installed": _int(child.get("install-time")),
                "rekey_in": _int(child.get("rekey-time")),
                "life_in": _int(child.get("life-time")),
                "encap": child.get("encap") == "yes",
                "alg": suite_text(child)})
    return out


def add_counters(reading: dict, rows: list) -> dict:
    """`reading` with each CHILD SA's bytes and packets as the dataplane
    counted them: the inbound SA's are `in`, the outbound's `out`, matched
    by SPI. charon's own counters are Linux's, which never sees a packet."""
    by_spi = {(r["spi"], r["direction"]): r for r in rows}
    for t in reading.values():
        for c in t["sas"]:
            i = by_spi.get((c.get("spi_in", ""), "in"), {})
            o = by_spi.get((c.get("spi_out", ""), "out"), {})
            c.update(bytes_in=i.get("bytes", 0), packets_in=i.get("packets", 0),
                     bytes_out=o.get("bytes", 0),
                     packets_out=o.get("packets", 0),
                     in_dataplane=bool(i) and bool(o))
    return reading


#: charon's log lines that are a negotiation failing, and how each is said.
#: Read off the lab's logs (lab/ipsec.sh), strongSwan 5.9.8.
FAILURES = (
    (re.compile(r"received (NO_PROPOSAL_CHOSEN|AUTHENTICATION_FAILED|"
                r"TS_UNACCEPTABLE|INVALID_KE_PAYLOAD|INVALID_SYNTAX|"
                r"FAILED_CP_REQUIRED|INTERNAL_ADDRESS_FAILURE) notify"),
     "the peer said {0}"),
    (re.compile(r"(no acceptable proposal found|received proposals: .*"
                r"no matching)"), "no proposal in common with the peer"),
    (re.compile(r"no IKE config found for (\S+)"),
     "an IKE_SA_INIT from {0} matched no tunnel"),
    (re.compile(r"no matching peer config found"),
     "the peer's identity matched no tunnel"),
    (re.compile(r"(tried \d+ shared keys? for .* but MAC mismatched|"
                r"MAC mismatched)"), "the preshared keys differ"),
    (re.compile(r"constraint check failed: (.*)"),
     "the peer's certificate failed: {0}"),
    (re.compile(r"no trusted (RSA|ECDSA|ED25519)? ?public key found for "
                r"'([^']*)'"), "no trusted key for '{1}'"),
    (re.compile(r"certificate .* (has expired|not valid)"),
     "a certificate is expired or not yet valid"),
    (re.compile(r"giving up after (\d+) retransmits"),
     "the peer did not answer ({0} retransmits)"),
    (re.compile(r"peer not responding"), "the peer stopped answering"),
    (re.compile(r"(IKEv1) .* not supported|received IKEv1"),
     "the peer speaks IKEv1, which is refused"),
)
_CONN = re.compile(r"<(tun\d+)\|\d+>")
_PEER = re.compile(r"from (\d[\d.]+|[0-9a-f:]+:[0-9a-f:]+)\[")


def failure_from_line(line: str):
    """(tunnel or "", what failed) for a charon log line that is a failed
    negotiation, or None. The tunnel is the connection charon names in
    `<tun3|5>`; a failure before a connection was chosen (an identity
    nobody has) has none, and is said with the address it came from."""
    for rx, say in FAILURES:
        m = rx.search(line)
        if not m:
            continue
        text = say.format(*m.groups()) if m.groups() else say
        c = _CONN.search(line)
        if not c:
            p = _PEER.search(line)
            if p and "{0}" not in say:
                text += f" (from {p.group(1)})"
        return (c.group(1) if c else "", text[:120])
    return None


def read_new_lines(path: str, pos: int):
    """([new lines], new position) of a log file read from `pos`; from 0
    when it shrank (charon started again and replaced it)."""
    try:
        size = os.path.getsize(path)
        if size < pos:
            pos = 0
        with open(path, errors="replace") as f:
            f.seek(pos)
            data = f.read(1 << 20)
            return data.splitlines(), pos + len(data.encode())
    except OSError:
        return [], pos


def connection_blocks(conf: str) -> dict:
    """{connection: its text} out of a swanctl.conf the VTY generated
    (ipsec.swanctl_conf: each connection opens at two spaces, `  tunN {`,
    and closes at `  }`)."""
    out, cur, buf = {}, None, []
    for line in conf.splitlines():
        m = re.match(r"^  (tun\d+) \{$", line)
        if m and cur is None:
            cur, buf = m.group(1), [line]
            continue
        if cur is not None:
            buf.append(line)
            if line == "  }":
                out[cur] = "\n".join(buf)
                cur = None
    return out


def changed_connections(before: dict, after: dict) -> list:
    """The connections of `before` that `after` removed or changed: their
    IKE SAs are ended before the new configuration is loaded, since charon
    keeps an established SA on the configuration it was made with."""
    return sorted(n for n in before if after.get(n) != before[n])


def transport_connections(blocks: dict) -> set:
    """The connections of connection_blocks() that protect a GRE tunnel
    (`mode = transport`): the ones blocked while they have no SA pair. An
    `ipsec` tunnel is not - VPP's IPsec interface has no encapsulation of
    its own and drops what it has no SA for, and it takes only a
    tunnel-mode SA as its first protection (ipsec_tun.c: -58, "Invalid dst
    address", for a blocking one; measured)."""
    return {n for n, text in blocks.items() if "mode = transport" in text}


def initiate_argv(name: str, uri: str) -> list:
    """The swanctl command that starts tunnel `name`: its CHILD SA, inside
    the IKE connection of the same name (ipsec.py names both after the
    tunnel).

    Not `--ike` alone (#654): strongSwan then opens the IKE SA without a
    CHILD SA (RFC 6023), an IKE_AUTH with no SA, TSi or TSr. Measured on
    EVE-NG against IOS-XE 17.3.8a: the CSR answered INVALID_SYNTAX ("Mandatory
    Payloads missing") every time, so the restart of #650 never brought a
    tunnel back and the peer's own initiation did, 28 s later; with
    `--child` the same tunnel was up at once. strongSwan accepts a childless
    IKE SA, which is why no lab against it saw this."""
    return ["swanctl", "--initiate", "--child", name, "--ike", name,
            "--timeout", "1", "--uri", uri]


def initiators(conf: str) -> list:
    """The connections of a generated swanctl.conf that initiate (a
    destination: remote_addrs is not %any)."""
    out = []
    for name, text in connection_blocks(conf).items():
        if re.search(r"remote_addrs = (?!%any)\S", text):
            out.append(name)
    return out


def orphans(starters, reading: dict, tried: dict, now: float,
            backoff: float = 10.0) -> list:
    """
    The initiating tunnels (`starters`) with no IKE SA at all in
    ike_reading()'s `reading`, not tried in the last `backoff` seconds
    (`tried`: {tunnel: when}) - the ones to start again (#650).

    charon's `close_action = start` did this for every closed SA, including
    a duplicate the peer had just deleted: two ends that initiate at once
    leave two IKE SAs, IOS-XE deletes the one it initiated, and `start`
    made a second at once. A peer that keeps one SA pair per tunnel
    interface (a CSR1000v's VTI, measured on EVE-NG) then dropped one
    lineage at a rekey, and the box sent on it for 30 s, until DPD. An SA
    still negotiating counts: charon is already at it.
    """
    out = []
    for name in sorted(starters):
        if (reading.get(name) or {}).get("ike"):
            continue
        if now - tried.get(name, -1e9) < backoff:
            continue
        out.append(name)
    return out


def pki_digest(conf_dir: str) -> str:
    """What changes when a certificate or key is imported or removed: the
    names, sizes and times of the files under x509, x509ca and private."""
    parts = []
    for sub in ("x509", "x509ca", "private"):
        d = os.path.join(conf_dir, sub)
        try:
            for f in sorted(os.listdir(d)):
                st = os.stat(os.path.join(d, f))
                parts.append(f"{sub}/{f}:{st.st_size}:{int(st.st_mtime)}")
        except OSError:
            continue
    return "|".join(parts)


def write_state(path: str, state: dict):
    """sas.json, replaced whole; readable by the VTY's accounts and the
    SNMP agent (it holds no key)."""
    try:
        os.makedirs(os.path.dirname(path), exist_ok=True)
        tmp = path + ".new"
        with open(tmp, "w") as f:
            json.dump(dict(state, at=int(time.time())), f)
        os.chmod(tmp, 0o644)
        os.replace(tmp, path)
    except OSError as e:
        log(f"{path}: {e}")


# not a unit: processes and sockets; lab/ipsec.sh drives it
class Ike:
    """charon, kept running, and its configuration kept loaded."""

    def __init__(self, a):
        self.a = a
        self.proc = None
        self.started = 0.0
        self.loaded = None
        self.blocks = {}
        self.starters = []
        self.tried = {}
        self.uri = f"unix://{a.vici}"

    # not a unit: stops a process; lab/ipsec.sh restarts the container
    def stop(self):
        """charon stopped: SIGTERM, which deletes its SAs and tells each
        peer; SIGKILL after 10 s."""
        if self.proc is not None and self.proc.poll() is None:
            self.proc.terminate()
            try:
                self.proc.wait(10)
            except Exception:  # noqa: BLE001 - TimeoutExpired
                self.proc.kill()

    # not a unit: starts a process; lab/ipsec.sh
    def ensure(self):
        """charon running; started again (and the configuration loaded
        again) when it exited."""
        import subprocess
        if self.proc is not None and self.proc.poll() is None:
            return
        if self.proc is not None:
            log(f"charon exited ({self.proc.returncode}); starting it again")
            if time.monotonic() - self.started < 5:
                time.sleep(5)
        self.proc = subprocess.Popen([self.a.charon], stdin=subprocess.DEVNULL)
        self.started = time.monotonic()
        self.loaded = None
        for _ in range(50):
            if os.path.exists(self.a.vici):
                break
            time.sleep(0.2)

    # not a unit: runs swanctl against a running charon; lab/ipsec.sh
    def swanctl(self, *args):
        """swanctl on charon's socket, the generated configuration's
        directory as its own; (rc, output)."""
        import subprocess
        env = dict(os.environ, SWANCTL_DIR=self.a.conf_dir)
        try:
            r = subprocess.run(["swanctl", *args, "--uri", self.uri],
                               capture_output=True, text=True, timeout=30,
                               env=env)
            return r.returncode, r.stdout + r.stderr
        except (OSError, subprocess.TimeoutExpired) as e:
            return 1, str(e)

    def reload(self):
        """Load the configuration again when it, or the PKI, changed: the
        connections it changed or removed are ended first, the initiators
        started after."""
        conf_path = os.path.join(self.a.conf_dir, "swanctl.conf")
        try:
            with open(conf_path) as f:
                conf = f.read()
        except OSError:
            conf = ""
        digest = (conf, pki_digest(self.a.conf_dir))
        if digest == self.loaded:
            return
        blocks = connection_blocks(conf)
        for name in changed_connections(self.blocks, blocks):
            self.swanctl("--terminate", "--ike", name, "--timeout", "5")
            log(f"{name}: its configuration changed; its IKE SA ended")
        if conf:
            rc, out = self.swanctl("--load-all", "--clear", "--file",
                                   conf_path)
        else:
            rc, out = 0, ""
            for name in self.blocks:
                self.swanctl("--unload-conn", "--name", name)
        tail = " ".join(out.split())[-160:]
        log(f"configuration loaded ({len(blocks)} tunnels)"
            + ("" if rc == 0 else f": swanctl failed: {tail}"))
        for name in initiators(conf):
            if name in changed_connections(self.blocks, blocks) or \
                    self.loaded is None or name not in self.blocks:
                self.initiate(name)
        self.starters = initiators(conf)
        self.blocks = blocks
        self.loaded = digest

    # not a unit: starts swanctl against a running charon; lab/ipsec.sh
    def initiate(self, name):
        """swanctl --initiate for tunnel `name`, not waited for."""
        import subprocess
        self.tried[name] = time.monotonic()
        subprocess.Popen(
            initiate_argv(name, self.uri), stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            env=dict(os.environ, SWANCTL_DIR=self.a.conf_dir))

    # not a unit: asks charon over vici; lab/ipsec.sh
    def restart_orphans(self):
        """Start again every initiating tunnel charon holds no IKE SA for
        (orphans()): what `close_action = start` did, less the duplicate."""
        import vici
        try:
            reading = ike_reading(vici.list_sas(self.a.vici))
        except (OSError, ValueError, ConnectionError):
            return
        for name in orphans(self.starters, reading, self.tried,
                            time.monotonic()):
            log(f"{name}: no IKE SA left; starting it again")
            self.initiate(name)


# not a unit: the stats segment
def vpp_counters(path: str) -> dict:
    """{stat_index: (packets, bytes)} of /net/ipsec/sa, summed over the
    dataplane's threads; {} when the segment cannot be read."""
    try:
        from vpp_papi.vpp_stats import VPPStats
        st = VPPStats(socketname=path)
        st.connect()
        try:
            per_thread = st["/net/ipsec/sa"]
        finally:
            st.disconnect()
    except KeyError:
        # The counter is made with the first SA, so a dataplane holding
        # none has no such entry: nothing to count, not a failure.
        return {}
    except Exception as e:  # noqa: BLE001
        log(f"stats: {str(e)[:80]}")
        return {}
    out = {}
    for thread in per_thread or []:
        for i, c in enumerate(thread):
            pk, by = (c["packets"], c["bytes"]) if isinstance(c, dict) \
                else (c[0], c[1])
            p0, b0 = out.get(i, (0, 0))
            out[i] = (p0 + pk, b0 + by)
    return out


# not a unit: the daemon's start; lab/ipsec.sh
def main(argv=None):
    """Reconcile at start, on every XFRM event, and every few seconds;
    keep charon running and its configuration loaded; say what is held."""
    import argparse
    import signal
    p = argparse.ArgumentParser()
    p.add_argument("--api-socket", default="/run/vpp/api.sock")
    p.add_argument("--stats-socket", default="/run/vpp/stats.sock")
    p.add_argument("--state", default=STATE_PATH)
    p.add_argument("--period", type=float, default=5.0)
    p.add_argument("--charon", default="")
    p.add_argument("--vici", default="/run/prisma-routing/ike/charon.vici")
    p.add_argument("--conf-dir", default="/etc/prisma-routing/ike")
    p.add_argument("--charon-log", default="")
    a = p.parse_args(argv)
    sync = Sync(Dataplane(a.api_socket))
    ike = Ike(a) if a.charon else None
    if ike is not None:
        # What a charon before this one left in the kernel is nobody's now.
        try:
            kernel = xfrm_dump()
            for key in stale(kernel):
                xfrm_delete(kernel[key])
            if kernel:
                log(f"{len(stale(kernel))} SAs of a previous charon removed")
        except OSError as e:
            log(f"netlink: {e}")

    # not a unit: a signal handler
    def bye(_sig, _frame):
        raise SystemExit(0)
    signal.signal(signal.SIGTERM, bye)
    try:
        run(a, sync, ike)
    finally:
        if ike is not None:
            ike.stop()


# not a unit: the daemon's loop; lab/ipsec.sh
def run(a, sync, ike):
    """The loop main() runs until SIGTERM."""
    import signal
    import vici
    listener = xfrm_listener()
    last = 0.0
    # From the log's end: what an earlier charon logged is not this run's.
    try:
        pos = os.path.getsize(a.charon_log) if a.charon_log else 0
    except OSError:
        pos = 0
    failures, unattributed = {}, []
    looked = 0.0
    while True:
        # A second at most between looks at the configuration: a commit is
        # loaded within one, so a peer that initiates right after it is not
        # answered NO_PROPOSAL_CHOSEN - measured, strongSwan as the peer did
        # not try again after that answer.
        r, _, _ = select.select([listener], [], [], min(a.period, 1.0))
        if r:
            listener.recv(1 << 20)
            # A burst (a rekey is four or five messages) is read whole.
            while select.select([listener], [], [], 0.05)[0]:
                listener.recv(1 << 20)
        if ike is not None:
            ike.ensure()
            ike.reload()
            if time.monotonic() - looked >= 2.0:
                ike.restart_orphans()
                looked = time.monotonic()
            if a.charon_log and rotate_log(a.charon_log):
                ike.proc.send_signal(signal.SIGHUP)
                pos = 0
        if not r and time.monotonic() - last < a.period:
            continue
        try:
            local = local_addresses()
            kernel = xfrm_dump()
        except OSError as e:
            log(f"netlink: {e}")
            continue
        if not sync.reconcile(kernel, local,
                              transport_connections(ike.blocks)
                              if ike else set()):
            continue
        last = time.monotonic()
        stats = vpp_counters(a.stats_socket)
        by_sa = {sid: stats.get(sync.stat_index.get(sid, -1), (0, 0))
                 for sid, _ in sync.installed.values()}
        rows = state_rows(sync.installed, local, by_sa)
        if a.charon_log:
            lines, pos = read_new_lines(a.charon_log, pos)
            for line in lines:
                got = failure_from_line(line)
                if not got:
                    continue
                when = time.strftime("%Y-%m-%d %H:%M:%S")
                if got[0]:
                    failures[got[0]] = {"when": when, "text": got[1],
                                        "t": int(time.time())}
                else:
                    unattributed = (unattributed + [{"when": when,
                                                     "text": got[1]}])[-10:]
        try:
            reading = ike_reading(vici.list_sas(a.vici))
            charon = "up"
        except (OSError, ValueError, ConnectionError) as e:
            reading, charon = {}, f"not answering: {str(e)[:60]}"
        reading = add_counters(reading, rows)
        for name, f in failures.items():
            reading.setdefault(name, {"ike": [], "sas": []})["failure"] = f
        write_state(a.state, {"charon": charon, "sas": rows,
                              "tunnels": reading,
                              "configured": sorted(ike.blocks) if ike else [],
                              "failures": unattributed})


if __name__ == "__main__":  # not a unit: the entry point
    main()
