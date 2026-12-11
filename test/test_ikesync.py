#!/usr/bin/env python3
"""
prisma-ike-sync (#628), src/ike/ikesync.py: the kernel's XFRM messages read
back, the SAs as the dataplane is given them, which SA protects which
tunnel, and the IKE daemon's reading as the screens get it.

The netlink bytes below were CAPTURED from a Linux 6.1 kernel (the build
host's, in the lab image), not built here: `ip xfrm state add` of three
SAs - AES-256-GCM tunnel mode with UDP encapsulation 4500->31234 and if_id 5,
AES-256-CBC with HMAC-SHA-256-128 and a replay window, and an IPv6
transport-mode one with if_id 2 - then GETSA dumped, then the first deleted
and the DELSA notification read. Their keys are counting bytes, nobody's.
"""
import base64
import os
import socket
import struct
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "src", "ike"))
import ikesync as K  # noqa: E402
import vici as V  # noqa: E402

fail = 0


def check(cond, msg):
    global fail
    if cond:
        print(f"  [ ok ] {msg}")
    else:
        print(f"  FAIL: {msg}")
        fail += 1


DUMP = base64.b64decode("eAEAABAAAgABAAAACgAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAKAAAAAAAAAAAAAAAAAAAAIAENuAAAAAAAAAAAAAAAAgAAAFUyAAAAIAENuAAAAAAAAAAAAAAAAf//////////////////////////////////////////AAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAA3/UOawAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAACgAAAAAAAAAAAAAAcAASAHJmYzQxMDYoZ2NtKGFlcykpAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAgAQAAgAAAAAECAwQFBgcICQoLDA0ODxAREhMUFRYXGBkaGxwdHh8gISIjJBAACgAAAAAAAAAAAAAAAAAIAB8AAgAAAEQCAAAQAAIAAQAAAAoAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAgAAAAAAAAAAAAAAAAAAAMAAAgEAAAAAAAAAAAAAAAAAAEMhMgAAAMAAAgIAAAAAAAAAAAAAAAD//////////////////////////////////////////wAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAN/1DmsAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAABwAAAAIAASAAAAAAAAAAAGgAAQBobWFjKHNoYTI1NikAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAEAACEiIyQlJicoKSorLC0uLzAxMjM0NTY3ODk6Ozw9Pj9AbAAUAGhtYWMoc2hhMjU2KQAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAQAAgAAAACEiIyQlJicoKSorLC0uLzAxMjM0NTY3ODk6Ozw9Pj9AaAACAGNiYyhhZXMpAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAQAAAQIDBAUGBwgJCgsMDQ4PEBESExQVFhcYGRobHB0eHyAQAAoAAAAAAAAAAAAAAAAACAAfAAUAAACUAQAAEAACAAEAAAAKAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAIAAAAAAAAAAAAAAAAAAADAAAICAAAAAAAAAAAAAAAAAAASNDIAAADAAAIBAAAAAAAAAAAAAAAA//////////////////////////////////////////8AAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAADf9Q5rAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAcAAAACAAEAAAAAAAAAAABwABIAcmZjNDEwNihnY20oYWVzKSkAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAACABAACAAAAAAQIDBAUGBwgJCgsMDQ4PEBESExQVFhcYGRobHB0eHyAhIiMkHAAEAAIAEZR6AgAAAAAAAAAAAAAAAAAAAAAAABAACgAAAAAAAAAAAAAAAAAIAB8ABQAAABQAAAADAAIAAQAAAAoAAAAAAAAA")
DELETE = base64.b64decode("sAEAABEAAADg9Q5rAAAAAMAAAgIAAAAAAAAAAAAAAAAAABI0AgAyAOQABgAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAgAAAAAAAAAAAAAAAAAAAMAAAgIAAAAAAAAAAAAAAAAAABI0MgAAAMAAAgEAAAAAAAAAAAAAAAD//////////////////////////////////////////wAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAN/1DmsAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAABwAAAAIAAQAAAAAAAAAAAHAAEgByZmM0MTA2KGdjbShhZXMpKQAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAIAEAAIAAAAABAgMEBQYHCAkKCwwNDg8QERITFBUWFxgZGhscHR4fICEiIyQcAAQAAgARlHoCAAAAAAAAAAAAAAAAAAAAAAAAEAAKAAAAAAAAAAAAAAAAAAgAHwAFAAAA")
KEY_GCM = bytes(range(1, 37))
KEY_CBC = bytes(range(1, 33))
KEY_AUTH = bytes(range(0x21, 0x41))

print("=== nl_messages, nl_attrs: the dump as the kernel sent it ===")
msgs = K.nl_messages(DUMP)
types = [m[0] for m in msgs]
check(types.count(K.XFRM_MSG_NEWSA) == 3 and types[-1] == K.NLMSG_DONE,
      f"three NEWSA rows and DONE ({types})")
check(K.nl_messages(DUMP[:10]) == [], "a truncated header is no message")
attrs = K.nl_attrs(msgs[0][2][K.USERSA_INFO_LEN:])
check(K.XFRMA_IF_ID in attrs, "the attributes after the info carry the if_id")
check(K.nl_attrs(b"\x03\x00") == {}, "a truncated attribute is none")

print("\n=== dump_request: the header and nothing after it (#639) ===")
# The 24-byte xfrm_usersa_id this used to carry is parsed by the kernel's
# dump as attributes, and every dump printed `netlink: 24 bytes leftover
# after parsing attributes in process `python3'` on the console.
req = K.dump_request(K.XFRM_MSG_GETSA)
ln, typ, flags, seq, _pid = struct.unpack("=IHHII", req)
check(len(req) == 16 and ln == 16,
      f"a dump request is the 16-byte header alone, not {len(req)} bytes "
      f"(the kernel warns of every byte after it)")
check(typ == K.XFRM_MSG_GETSA and flags == K.NLM_F_REQUEST | K.NLM_F_DUMP
      and seq == 1, f"the header asks for a dump of GETSA ({typ}, {flags})")

print("\n=== usersa_info, sa_from_message, sa_details ===")
sas = {}
for t, _f, payload in msgs:
    got = K.sa_from_message(t, payload)
    if got:
        sas[got[1]["spi"]] = got
check(set(sas) == {0x1234, 0x4321, 0x55}, "the three SAs by SPI")
verb, gcm = sas[0x1234]
check(verb == "add" and gcm["saddr"] == "192.0.2.1" and
      gcm["daddr"] == "192.0.2.2" and gcm["family"] == socket.AF_INET,
      "the GCM SA: an add, 192.0.2.1 -> 192.0.2.2")
check(gcm["if_id"] == 5 and gcm["mode"] == K.XFRM_MODE_TUNNEL and
      gcm["reqid"] == 7, "its if_id, tunnel mode and reqid")
check(gcm["encap"] == (4500, 31234), "its UDP encapsulation, 4500 -> 31234")
check(gcm["aead"] == ("rfc4106(gcm(aes))", KEY_GCM, 128),
      "its AEAD: the 32-byte key and the 4-byte salt, ICV 128")
info = K.usersa_info(msgs[0][2])
check(info["spi"] in (0x1234, 0x4321, 0x55) and info["add_time"] > 0,
      "usersa_info reads the SPI and the time it was added")
_, cbc = sas[0x4321]
check(cbc["crypt"] == ("cbc(aes)", KEY_CBC) and
      cbc["auth"] == ("hmac(sha256)", KEY_AUTH, 128) and
      cbc["replay_window"] == 32 and cbc["encap"] is None,
      "the CBC SA: cipher, HMAC truncated at 128, replay window, no encap")
_, v6 = sas[0x55]
check(v6["family"] == socket.AF_INET6 and v6["saddr"] == "2001:db8::1" and
      v6["mode"] == K.XFRM_MODE_TRANSPORT and v6["if_id"] == 2,
      "the IPv6 transport SA")
dl = [K.sa_from_message(t, p) for t, _f, p in K.nl_messages(DELETE)]
check(dl and dl[0][0] == "del" and dl[0][1]["spi"] == 0x1234 and
      dl[0][1]["daddr"] == "192.0.2.2", "a DELSA notification is a del of its SA")
expire_soft = msgs[0][2][:K.USERSA_INFO_LEN] + b"\x00" + bytes(7)
expire_hard = msgs[0][2][:K.USERSA_INFO_LEN] + b"\x01" + bytes(7)
check(K.sa_from_message(K.XFRM_MSG_EXPIRE, expire_soft) is None,
      "a soft expire changes nothing (it is charon's cue to rekey)")
check(K.sa_from_message(K.XFRM_MSG_EXPIRE, expire_hard)[0] == "del",
      "a hard expire is a del")
check(K.sa_from_message(K.XFRM_MSG_FLUSHSA, b"")[0] == "flush", "FLUSHSA")
check(K.sa_from_message(0x77, b"x") is None, "anything else is nothing")
check(K.sa_details({"flags": K.XFRM_STATE_ESN}, {})["esn"],
      "the ESN flag is read")
name, key, more = K._algo(b"gcm".ljust(64, b"\0") + struct.pack("=II", 64, 9)
                          + b"12345678", 1)
check((name, key, more) == ("gcm", b"12345678", (9,)), "_algo")
check(K._addr(bytes([10, 0, 0, 1]) + bytes(12), socket.AF_INET) == "10.0.0.1",
      "_addr")

print("\n=== sa_key, tunnel names ===")
check(K.sa_key(gcm) == (0x1234, "192.0.2.2", 50), "(spi, daddr, proto)")
check(K.tunnel_of_if_id(5) == "tun4" and K.tunnel_of_if_id(0) == "",
      "if_id 5 is tun4, 0 is none")
check(K.if_id_of_tunnel("tun4") == 5, "and back")

print("\n=== vpp_algorithms, sa_entry ===")
alg = K.vpp_algorithms(gcm)
check(alg == (9, KEY_GCM[:32], int.from_bytes(KEY_GCM[32:], "big"), 0, b""),
      "GCM-256: the key, the salt as a big-endian u32, no integrity")
check(K.vpp_algorithms(cbc) == (3, KEY_CBC, 0, 4, KEY_AUTH),
      "CBC-256 with SHA-256-128")
check(K.vpp_algorithms({"crypt": ("cbc(des3_ede)", b"x" * 24),
                        "auth": ("hmac(sha1)", b"y" * 20, 96)})[0] is None,
      "3DES with SHA-1 is not given to the dataplane")
check(K.vpp_algorithms({})[0] is None, "nor an SA with no cipher")
check(K.vpp_algorithms({"aead": ("rfc4106(gcm(aes))", KEY_GCM, 64)})[0]
      is None, "nor GCM with a short ICV")
e, why = K.sa_entry(gcm, 0x50000000, False)
check(e["flags"] == K.SAD_TUNNEL | K.SAD_UDP_ENCAP and
      e["udp_src_port"] == 4500 and e["udp_dst_port"] == 31234 and
      e["protocol"] == 50 and e["tunnel"]["dst"] == "192.0.2.2",
      "outbound GCM: tunnel, UDP to the peer's port, ESP is 50")
e, _ = K.sa_entry(cbc, 1, True)
check(e["flags"] == K.SAD_INBOUND | K.SAD_ANTI_REPLAY | K.SAD_TUNNEL,
      "inbound CBC: inbound, anti-replay, tunnel")
e, _ = K.sa_entry(v6, 2, False)
check(e["flags"] == 0 and e["tunnel"]["src"] == "2001:db8::1",
      "a transport SA has no tunnel flag")
e, _ = K.sa_entry(dict(v6, mode=1, esn=True), 2, False)
check(e["flags"] == K.SAD_TUNNEL_V6 | K.SAD_ANTI_REPLAY | K.SAD_USE_ESN,
      "an IPv6 tunnel SA with ESN")
check(K.sa_entry({"crypt": ("x", b"")}, 1, False)[0] is None,
      "an SA it cannot give is (None, why)")
check(K.tunnel_of(gcm, 7)["table_id"] == 7, "tunnel_of takes the table")

print("\n=== moved, plan_protection, next_sa_id ===")
check(not K.moved(gcm, dict(gcm)), "the same SA has not moved")
check(K.moved(gcm, dict(gcm, encap=(4500, 40000))),
      "a new NAT port is a move")
local = {"192.0.2.1"}
plan = K.plan_protection({K.sa_key(gcm): gcm, K.sa_key(cbc): cbc,
                          K.sa_key(v6): v6}, local)
check(plan[5] == (K.sa_key(gcm), [K.sa_key(cbc)]),
      "if_id 5: out is the one to the peer, in the one to this box")
check(plan[2] == (K.sa_key(v6), []), "if_id 2: out only")
older = dict(gcm, spi=1, add_time=gcm["add_time"] - 10)
plan = K.plan_protection({K.sa_key(gcm): gcm, K.sa_key(older): older}, local)
check(plan[5][0] == K.sa_key(gcm), "the newest outbound wins (a rekey)")
many = {(i, "192.0.2.1", 50): dict(cbc, spi=i, add_time=i)
        for i in range(1, 7)}
check([k[0] for k in K.plan_protection(many, local)[5][1]] == [6, 5, 4, 3],
      "at most four inbound, the newest")
check(K.plan_protection({K.sa_key(gcm): dict(gcm, if_id=0)}, local) == {},
      "an SA with no if_id protects nothing")
check(K.next_sa_id({K.SA_ID_BASE, K.SA_ID_BASE + 1}) == K.SA_ID_BASE + 2,
      "next_sa_id")


class R:
    def __init__(self, **k):
        self.__dict__.update(k)


class FakeDp:
    """The messages Sync sends, answered as VPP 26.06 answers them."""

    def __init__(self):
        self.sas, self.protect, self.calls, self.clis = {}, {}, [], []
        self.idx = {"tun4": 9}

    def call(self, message, **a):
        self.calls.append(message)
        if message == "ipsec_sa_v5_dump":
            return [R(entry=R(sad_id=s)) for s in self.sas]
        if message == "ipsec_sad_entry_add_v2":
            self.sas[a["entry"]["sad_id"]] = a["entry"]
            return R(retval=0, stat_index=len(self.sas) - 1)
        if message == "ipsec_sad_entry_del":
            self.sas.pop(a["id"], None)
            return R(retval=0)
        if message == "ipsec_sad_entry_update":
            self.sas[a["sad_id"]]["udp_dst_port"] = a["udp_dst_port"]
            self.sas[a["sad_id"]]["moved_to"] = a["tunnel"]
            return R(retval=0)
        if message == "sw_interface_dump":
            n = a["name_filter"]
            return [R(interface_name=n, sw_if_index=self.idx[n])]                 if n in self.idx else []
        if message == "ipsec_tunnel_protect_dump":
            return [R(tun=R(sw_if_index=i, sa_out=o, sa_in=list(ins)))
                    for i, (o, ins) in self.protect.items()]
        if message == "ipsec_tunnel_protect_update":
            t = a["tunnel"]
            self.protect[t["sw_if_index"]] = (t["sa_out"], t["sa_in"])
            return R(retval=0)
        if message == "cli_inband":
            self.clis.append(a["cmd"])
            return R(retval=0, reply="restacked 2 adjacency(ies)")
        if message == "ipsec_tunnel_protect_del":
            self.protect.pop(a["sw_if_index"], None)
            return R(retval=0)
        raise AssertionError(message)


print("\n=== Sync.reconcile: add, protect, move, remove, restart ===")
dp = FakeDp()
s = K.Sync(dp)
kernel = {K.sa_key(gcm): gcm, K.sa_key(cbc): cbc}
check(s.reconcile(kernel, local), "the dataplane answered")
check(len(dp.sas) == 2 and dp.protect[9][0] in dp.sas and
      len(dp.protect[9][1]) == 1, "both SAs added, tun4 protected")
out_id = s.installed[K.sa_key(gcm)][0]
check(dp.protect[9][0] == out_id and s.stat_index[out_id] >= 0,
      "protected out by the GCM SA, its stat index kept")
n = len(dp.calls)
s.reconcile(kernel, local)
check("ipsec_tunnel_protect_update" not in dp.calls[n:] and
      "ipsec_sad_entry_add_v2" not in dp.calls[n:],
      "nothing changed: nothing sent but the readings")
kernel[K.sa_key(gcm)] = dict(gcm, encap=(4500, 40001))
s.reconcile(kernel, local)
check(dp.sas[out_id]["udp_dst_port"] == 40001,
      "a peer whose NAT port changed: the SA updated in place")
new_out = dict(gcm, spi=0x9999, add_time=gcm["add_time"] + 30)
kernel[K.sa_key(new_out)] = new_out
s.reconcile(kernel, local)
check(dp.protect[9][0] == s.installed[K.sa_key(new_out)][0],
      "a rekey's new outbound SA protects the tunnel")
del kernel[K.sa_key(gcm)]
s.reconcile(kernel, local)
check(out_id not in dp.sas, "the old SA deleted after the kernel deleted it")
# The peer's address changes: the new outbound SA reaches another address,
# so the protection is made again from nothing.
far = dict(new_out, spi=0x7777, daddr="192.0.2.9", add_time=new_out["add_time"]
           + 30)
kernel[K.sa_key(far)] = far
n = len(dp.calls)
s.reconcile(kernel, local)
check(dp.calls[n:].count("cli_inband") == 1 and
      dp.clis[-1] == f"bpa ipsec restack tun4 sa {dp.protect[9][0]}" and
      dp.protect[9][0] == s.installed[K.sa_key(far)][0],
      "a peer at another address: protected by the new SA, and the "
      "adjacency moved to its far end by the plugin")
# The same peer back from another address, its SAs kept (#655): charon
# re-adds the outbound SA under its new destination, the SPI the same. It
# is the SA moved, not a new one: a new one starts its ESP sequence at 1
# and the peer drops all of it as replays.
here = dict(far, daddr="192.0.2.10", encap=(4500, 4500))
k2 = dict(kernel)
del k2[K.sa_key(far)]
k2[K.sa_key(here)] = here
far_id = s.installed[K.sa_key(far)][0]
n = len(dp.calls)
s.reconcile(k2, local)
check("ipsec_sad_entry_add_v2" not in dp.calls[n:]
      and "ipsec_sad_entry_del" not in dp.calls[n:]
      and s.installed[K.sa_key(here)][0] == far_id
      and K.sa_key(far) not in s.installed
      and far_id in dp.sas,
      "the peer at another address with the same SPI: the SA keeps its id, "
      "neither added nor deleted")
check(dp.sas[far_id].get("moved_to") is not None
      and dp.clis[-1] == f"bpa ipsec restack tun4 sa {far_id}"
      and dp.calls[n:].count("cli_inband") == 1,
      "updated in place to the new address, and the adjacency restacked "
      "on it once")
del kernel[K.sa_key(far)]
kernel[K.sa_key(here)] = here
check(K.moved_from({K.sa_key(far): (1, far)}, {}, K.sa_key(here), here)
      == K.sa_key(far), "moved_from: same SPI and tunnel, another address")
check(K.moved_from({K.sa_key(far): (1, far)}, {K.sa_key(far): far},
                   K.sa_key(here), here) is None,
      "moved_from: not while the kernel still holds the old state")
check(K.moved_from({K.sa_key(far): (1, far)}, {}, K.sa_key(here),
                   dict(here, if_id=9)) is None,
      "moved_from: not an SA of another tunnel")
check(K.moved_from({K.sa_key(far): (1, far)}, {},
                   K.sa_key(dict(here, spi=1)), dict(here, spi=1)) is None,
      "moved_from: not another SPI (a rekey is a new SA)")
s.restack("tun4", 4242)
check(dp.clis[-1] == "bpa ipsec restack tun4 sa 4242",
      "restack: the plugin is asked to move tun4 onto SA 4242")
check(not s.peer_moved(None, 1) and not s.peer_moved((12345, []), 1),
      "peer_moved: nothing to compare is no move")
del kernel[K.sa_key(here)]
s.reconcile(kernel, local)
dp.sas.clear()
dp.protect.clear()
s.reconcile(kernel, local)
check(len(dp.sas) == 2 and 9 in dp.protect,
      "a dataplane that lost everything (restarted) is given it again")
dp.sas[K.SA_ID_BASE + 500] = {}
s.reconcile(kernel, local)
check(K.SA_ID_BASE + 500 not in dp.sas, "an SA of the range nobody holds is removed")
s.reconcile({}, local, {"tun4"})
bo, bi = K.block_sa_ids(5)
check(dp.protect[9] == (bo, [bi]) and dp.sas[bo]["crypto_algorithm"] == 0
      and dp.sas[bi]["flags"] == K.SAD_INBOUND and
      not any(K.SA_ID_BASE <= x for x in dp.sas),
      "a configured tunnel with no SA left is BLOCKED, never unprotected")
s.reconcile({}, local)
check(dp.sas == {} and dp.protect == {},
      "a tunnel no longer configured: no SA, no protection, no block")
s.reconcile({K.sa_key(cbc): cbc}, local, {"tun4"})
check(dp.protect[9][0] == bo, "only an inbound SA: still blocked")
s.reconcile({}, local)
check(K.block_sa_ids(1) == (K.BLOCK_BASE + 2, K.BLOCK_BASE + 3) and
      K.ours(K.BLOCK_BASE + 2) and K.ours(K.SA_ID_BASE) and not K.ours(5),
      "block_sa_ids and ours")
check(K.block_entry(7, True)["flags"] == K.SAD_INBOUND and
      K.block_entry(7, False)["spi"] == 7, "block_entry")
s.reconcile({K.sa_key(gcm): dict(gcm, aead=("x", b"", 1))}, local)
check(dp.sas == {} and K.sa_key(gcm) in s.refused,
      "an SA of a cipher it is not given is refused, not added")
check(s.vpp_sa_ids() == set(), "vpp_sa_ids")
check(s.interface_index("tun4") == 9 and s.interface_index("tun8") is None,
      "interface_index")


class DeadDp:
    def call(self, message, **a):
        return None


check(K.Sync(DeadDp()).reconcile({}, local) is False,
      "a dataplane that does not answer: False, nothing assumed")
s2 = K.Sync(FakeDp())
s2.add(K.sa_key(gcm), gcm, False)
s2.update(s2.installed[K.sa_key(gcm)][0], dict(gcm, encap=(4500, 1)))
s2.protect({K.sa_key(gcm): gcm}, local)
check(len(s2.installed) == 1, "add, update and protect called alone")

print("\n=== state_rows: no key on the record ===")
rows = K.state_rows({K.sa_key(gcm): (7, gcm)}, local, {7: (3, 300)})
check(rows[0]["spi"] == "00001234" and rows[0]["direction"] == "out" and
      rows[0]["tunnel"] == "tun4" and rows[0]["udp"] == [4500, 31234] and
      rows[0]["bytes"] == 300, "a row: SPI, direction, tunnel, UDP, counters")
check(KEY_GCM.hex() not in repr(rows) and "aead" not in rows[0],
      "and no key")

print("\n=== ike_reading, suite_text, add_counters ===")
ike = {"state": "ESTABLISHED", "established": "12", "rekey-time": "14000",
       "remote-host": "198.51.100.9", "remote-port": "4500",
       "local-host": "192.0.2.1", "nat-remote": "yes", "initiator": "yes",
       "encr-alg": "AES_GCM_16", "encr-keysize": "256",
       "prf-alg": "PRF_HMAC_SHA2_384", "dh-group": "ECP_384",
       "child-sas": {"tun4-3": {"state": "INSTALLED", "spi-in": "00004321",
                                "spi-out": "00001234", "install-time": "10",
                                "rekey-time": "3500", "encr-alg": "AES_GCM_16",
                                "encr-keysize": "256", "encap": "yes"}}}
rd = K.ike_reading([("tun4", ike), ("other", ike)])
check(list(rd) == ["tun4"], "only connections named for a tunnel")
check(rd["tun4"]["ike"][0]["alg"] == "AES_GCM_16-256/PRF_HMAC_SHA2_384/ECP_384"
      and rd["tun4"]["ike"][0]["nat_remote"] and
      rd["tun4"]["ike"][0]["remote_port"] == 4500,
      "the IKE SA's suite, NAT and peer")
check(rd["tun4"]["sas"][0]["spi_in"] == "00004321" and
      rd["tun4"]["sas"][0]["installed"] == 10, "the CHILD SA")
check(K.suite_text({}) == "" and K._int("x") == -1 and K._int("4") == 4,
      "suite_text and _int on nothing")
rows = [{"spi": "00004321", "direction": "in", "bytes": 5, "packets": 1},
        {"spi": "00001234", "direction": "out", "bytes": 7, "packets": 2}]
c = K.add_counters(rd, rows)["tun4"]["sas"][0]
check((c["bytes_in"], c["bytes_out"], c["packets_out"], c["in_dataplane"])
      == (5, 7, 2, True), "the dataplane's counters on the CHILD SA")

print("\n=== failure_from_line: charon 5.9.8's own lines ===")
for line, tun, said in (
        ("16:01:02 12[IKE] <tun3|4> received NO_PROPOSAL_CHOSEN notify error",
         "tun3", "the peer said NO_PROPOSAL_CHOSEN"),
        ("16:01:02 12[IKE] <tun0|1> received AUTHENTICATION_FAILED notify error",
         "tun0", "the peer said AUTHENTICATION_FAILED"),
        ("16:01:02 05[IKE] <tun2|9> giving up after 3 retransmits",
         "tun2", "the peer did not answer (3 retransmits)"),
        ("16:01:02 05[CFG] <3> no matching peer config found",
         "", "the peer's identity matched no tunnel"),
        ("16:01:02 05[CFG] no IKE config found for 192.0.2.1...203.0.113.9, "
         "sending NO_PROPOSAL_CHOSEN", "",
         "an IKE_SA_INIT from 192.0.2.1...203.0.113.9, matched no tunnel"),
        ("16:01:02 05[IKE] <tun1|2> tried 1 shared key for 'a' - 'b', but MAC "
         "mismatched", "tun1", "the preshared keys differ"),
        ("16:01:02 05[CFG] <tun1|2> constraint check failed: identity 'x' "
         "required", "tun1", "the peer's certificate failed: identity 'x' required")):
    got = K.failure_from_line(line)
    check(got == (tun, said), f"{said!r} for {tun or 'no tunnel'} (got {got})")
check(K.failure_from_line("16:01:02 05[IKE] <tun1|2> IKE_SA established")
      is None, "an established SA is no failure")

print("\n=== read_new_lines, connection_blocks, changed_connections ===")
tmp = os.path.join(os.environ.get("TMPDIR", "/tmp"), f"ikesync-{os.getpid()}")
with open(tmp, "w") as f:
    f.write("one\ntwo\n")
lines, pos = K.read_new_lines(tmp, 0)
check(lines == ["one", "two"] and pos == 8, "from the start")
with open(tmp, "a") as f:
    f.write("three\n")
check(K.read_new_lines(tmp, pos)[0] == ["three"], "only what was added")
with open(tmp, "w") as f:
    f.write("x\n")
check(K.read_new_lines(tmp, pos)[0] == ["x"], "a log replaced is read again")
os.unlink(tmp)
check(K.read_new_lines(tmp, 3) == ([], 3), "a missing log is nothing")
conf = ("connections {\n  tun0 {\n    remote_addrs = 192.0.2.2\n  }\n"
        "  tun1 {\n    remote_addrs = %any\n  }\n}\n")
b = K.connection_blocks(conf)
check(sorted(b) == ["tun0", "tun1"] and "192.0.2.2" in b["tun0"],
      "each connection's text")
check(K.initiators(conf) == ["tun0"], "initiators: the one with an address")

print("\n=== a tunnel is started with its CHILD SA, never IKE-only (#654) ===")
_av = K.initiate_argv("tun3", "unix:///run/x.vici")
check(_av[:2] == ["swanctl", "--initiate"]
      and _av[_av.index("--child") + 1] == "tun3"
      and _av[_av.index("--ike") + 1] == "tun3"
      and _av[_av.index("--uri") + 1] == "unix:///run/x.vici",
      "initiate_argv: --child and --ike name the tunnel, --uri the socket")
check("--child" in _av,
      "initiate_argv: without --child charon opens a childless IKE SA, "
      "which IOS-XE refuses")

print("\n=== orphans: an initiator with no IKE SA at all, and only that (#650) ===")
# close_action = start re-created a duplicate the peer had deleted after a
# collision (EVE-NG, a CSR1000v): the daemon starts a tunnel again only when
# charon holds no IKE SA for it.
_rd = {"tun0": {"ike": [{"state": "ESTABLISHED"}], "sas": []},
       "tun1": {"ike": [], "sas": []},
       "tun3": {"ike": [{"state": "CONNECTING"}], "sas": []}}
check(K.orphans(["tun0", "tun1", "tun2", "tun3"], _rd, {}, 100.0)
      == ["tun1", "tun2"],
      "orphans: the tunnels with no IKE SA; one established or negotiating "
      "is not")
check(K.orphans(["tun1"], _rd, {"tun1": 95.0}, 100.0) == [],
      "orphans: one tried within the backoff is not tried again")
check(K.orphans(["tun1"], _rd, {"tun1": 85.0}, 100.0) == ["tun1"],
      "orphans: and is, after it")
check(K.orphans([], _rd, {}, 100.0) == [],
      "orphans: a responder (no destination) is never started")
check(K.transport_connections({"tun1": "  tun1 {\n mode = transport\n",
                               "tun2": "  tun2 {\n mode = tunnel\n"})
      == {"tun1"}, "transport_connections: the GRE ones, which are blocked")
check(K.changed_connections(b, {"tun0": b["tun0"]}) == ["tun1"] and
      K.changed_connections(b, dict(b, tun0="x")) == ["tun0"],
      "removed and changed connections")
d = os.path.join(os.environ.get("TMPDIR", "/tmp"), f"ikepki-{os.getpid()}")
os.makedirs(os.path.join(d, "x509"))
d1 = K.pki_digest(d)
with open(os.path.join(d, "x509", "a.pem"), "w") as f:
    f.write("x")
check(K.pki_digest(d) != d1 and "x509/a.pem" in K.pki_digest(d),
      "pki_digest moves when a certificate is imported")
st = os.path.join(d, "sas.json")
K.write_state(st, {"sas": []})
import json  # noqa: E402
check(json.load(open(st))["sas"] == [] and "at" in json.load(open(st)),
      "write_state")
import shutil  # noqa: E402
shutil.rmtree(d)
K.log("a line to stderr")
lg = os.path.join(os.environ.get("TMPDIR", "/tmp"), f"charon-{os.getpid()}")
with open(lg, "w") as f:
    f.write("x" * 100)
check(not K.rotate_log(lg, 200) and K.rotate_log(lg, 50) and
      os.path.exists(lg + ".1") and not os.path.exists(lg),
      "rotate_log: past its limit, moved to .1")
check(not K.rotate_log(lg, 50), "rotate_log: a log not there is not moved")
os.unlink(lg + ".1")
check(K.stale({K.sa_key(gcm): gcm, K.sa_key(dict(gcm, spi=9, if_id=0)):
               dict(gcm, spi=9, if_id=0)}) == [K.sa_key(gcm)],
      "stale: the SAs with an if_id, which only charon installs")
dpo = K.Dataplane("/nowhere/api.sock")
check(dpo.conn is None and dpo.socket_path == "/nowhere/api.sock",
      "Dataplane: nothing connected until asked")


class Args:
    vici, conf_dir, charon = "/run/x.vici", "/etc/x", "/bin/true"


ik = K.Ike(Args())
check(ik.uri == "unix:///run/x.vici" and ik.loaded is None and
      ik.blocks == {}, "Ike: charon's URI, nothing loaded yet")

print("\n=== vici: encode, decode, packet, split_packet ===")
msg = {"a": "1", "sect": {"k": "v", "l": ["x", "y"]}, "empty": []}
check(V.decode(V.encode(msg)) == msg, "a message round-trips")
raw = V.packet(V.CMD_REQUEST, "list-sas", {"noblock": "yes"})
check(raw[:4] == struct.pack("!I", len(raw) - 4) and
      V.split_packet(raw[4:]) == (V.CMD_REQUEST, "list-sas",
                                  {"noblock": "yes"}),
      "a named packet and its length")
check(V.split_packet(V.packet(V.CMD_RESPONSE, "", {"x": "y"})[4:]) ==
      (V.CMD_RESPONSE, "", {"x": "y"}), "an unnamed packet")
bad = 0
for junk in (bytes([V.SECTION_END]), bytes([V.LIST_ITEM, 0, 1, 65]),
             bytes([99])):
    try:
        V.decode(junk)
    except ValueError:
        bad += 1
check(bad == 3, "an unbalanced end, a stray item, an unknown type: refused")


class FakeSock:
    """charon's side of a list-sas, as the protocol says it."""

    def __init__(self, replies):
        self.out = b"".join(replies)
        self.sent = []

    def sendall(self, b):
        self.sent.append(b)

    def recv(self, n):
        b, self.out = self.out[:n], self.out[n:]
        return b

    def close(self):
        pass


sess = V.Session.__new__(V.Session)
sess.sock = FakeSock([V.packet(V.EVENT_CONFIRM),
                      V.packet(V.EVENT, "list-sa", {"tun0": {"state": "UP"}}),
                      V.packet(V.EVENT, "list-sa", {"tun0": {"state": "NEW"}}),
                      V.packet(V.CMD_RESPONSE),
                      V.packet(V.EVENT_CONFIRM)])
got, resp = sess.streamed("list-sas", "list-sa")
check([g["tun0"]["state"] for g in got] == ["UP", "NEW"] and resp == {},
      "streamed: two events, then the response")
sess.sock = FakeSock([V.packet(V.CMD_RESPONSE, "", {"x": "1"})])
check(sess.request("stats") == {"x": "1"}, "request")
sess.sock = FakeSock([V.packet(V.CMD_UNKNOWN)])
try:
    sess.request("nope")
    check(False, "an unknown command is refused")
except ValueError:
    check(True, "an unknown command is refused")
sess.sock = FakeSock([b"\x00\x00"])
try:
    sess._recv()
    check(False, "a closed socket mid-packet")
except ConnectionError:
    check(True, "a closed socket mid-packet")
sess.sock = FakeSock([b"ab"])
check(sess._recv_exact(2) == b"ab", "_recv_exact")
sess.close()
srv = os.path.join(os.environ.get("TMPDIR", "/tmp"), f"vici-{os.getpid()}")
ls = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
ls.bind(srv)
ls.listen(1)
import threading  # noqa: E402


def serve():
    c, _ = ls.accept()
    for p in (V.packet(V.EVENT_CONFIRM),
              V.packet(V.EVENT, "list-sa", {"tun2": {"state": "ESTABLISHED"}}),
              V.packet(V.CMD_RESPONSE), V.packet(V.EVENT_CONFIRM)):
        c.recv(65536) if p[4] in (V.EVENT_CONFIRM, V.CMD_RESPONSE) else None
        c.sendall(p)
    c.close()


# Session itself, on a socket that answers one request.
srv1 = os.path.join(os.environ.get("TMPDIR", "/tmp"), f"vici1-{os.getpid()}")
l1 = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
l1.bind(srv1)
l1.listen(1)


def serve1():
    c, _ = l1.accept()
    c.recv(65536)
    c.sendall(V.packet(V.CMD_RESPONSE, "", {"uptime": {"running": "1s"}}))
    c.close()


t1 = threading.Thread(target=serve1)
t1.start()
s1 = V.Session(srv1)
check(s1.request("stats")["uptime"]["running"] == "1s",
      "Session: a request over a real socket")
s1.close()
t1.join()
l1.close()
os.unlink(srv1)
th = threading.Thread(target=serve)
th.start()
check(V.list_sas(srv) == [("tun2", {"state": "ESTABLISHED"})],
      "list_sas over a socket: [(connection, IKE SA)]")
th.join()
ls.close()
os.unlink(srv)

print()
print("ALL TESTS PASSED" if not fail else f"{fail} FAILURES")
sys.exit(1 if fail else 0)
