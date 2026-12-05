"""
IPsec with IKEv2 on a tunnel interface (#628): the statements, the suites
this box agrees to, the strongSwan configuration a commit generates, the
certificate store, and the reading `show tunnel` and `show ipsec` print.

THE SHAPE, MEASURED FIRST (docs/sdwan.md 2.1, lab/sdwan-sswan.sh). strongSwan
negotiates; its own kernel-netlink plugin installs each CHILD SA into Linux's
XFRM table, where nothing uses it; prisma-ike-sync (src/ike/ikesync.py)
mirrors those SAs into the dataplane and protects the tunnel interface whose
XFRM if_id they carry. A `tunnel mode ipsec` tunnel is VPP's IPsec interface
(ipsec_itf_create), whose SAs are tunnel-mode and carry the outer addresses
- so a hub's tunnel to a branch behind NAT or on a dynamic address needs no
destination: the SA has it. A GRE tunnel with `tunnel protection ipsec` is
protected by transport-mode SAs over GRE (docs/sdwan.md 4, "GRE over IPsec").

Everything here is pure - text in, text out - and held by
test/test_ipsec.py; prismash.py does the reading and the writing.
"""

from __future__ import annotations

import hashlib
import ipaddress
import json
import os
import re
import subprocess

from system import is_number

#: The `tunnel ipsec <word>` statements and the key each is kept under in a
#: tunnel's dict. Repeatable: the two proposal lists, in the order given.
IPSEC_WORDS = {"preshared-key": "ike_psk", "certificate": "ike_cert",
               "ca": "ike_ca", "local-id": "ike_local_id",
               "remote-id": "ike_remote_id", "ike-version": "ike_version",
               "ike-proposal": "ike_proposals",
               "esp-proposal": "esp_proposals",
               "ike-lifetime": "ike_life", "sa-lifetime": "sa_life",
               "dpd": "dpd", "local-selector": "local_ts",
               "remote-selector": "remote_ts"}
IPSEC_LISTS = ("ike_proposals", "esp_proposals", "local_ts", "remote_ts")
IPSEC_NUMBERS = {"ike-version": (1, 2), "ike-lifetime": (60, 86400),
                 "sa-lifetime": (20, 86400), "dpd": (0, 3600)}
IPSEC_USAGE = ("tunnel ipsec preshared-key <key> | certificate <name> | "
               "ca <name> | local-id <id> | remote-id <id> | ike-version 2 | "
               "ike-proposal <p> | esp-proposal <p> | ike-lifetime <s> | "
               "sa-lifetime <s> | dpd <s> | local-selector <prefix> | "
               "remote-selector <prefix>")
#: The secret, masked on every screen (system.redact) and never in a typed
#: API read.
IPSEC_SECRET_WORDS = ("preshared-key",)

#: AES-256-GCM first, as #625 measured it the cheapest per packet on every
#: engine (docs/sdwan.md 2.1: 336-349 clocks at 64 B, against 890-931 for
#: AES-CBC with HMAC-SHA-256 on ipsecmb). The IKE list's last entry and the
#: ESP list's second are AES-CBC with SHA-256, for a peer without GCM.
DEFAULT_IKE = ("aes256gcm16-prfsha384-ecp384", "aes256gcm16-prfsha256-ecp256",
               "aes256gcm16-prfsha256-modp2048", "aes256-sha256-modp2048")
DEFAULT_ESP = ("aes256gcm16", "aes256-sha256")
#: An IKE SA is rekeyed every 4 h and a CHILD SA every hour, strongSwan's
#: own defaults; DPD every 10 s, so a dead peer is declared dead about 34 s
#: after it stopped answering (10 s, then three retransmits over 24 s:
#: appliance/strongswan-prisma.conf) - measured in lab/ipsec.sh's dpd rows.
DEFAULT_IKE_LIFE = 14400
DEFAULT_SA_LIFE = 3600
DEFAULT_DPD = 10

#: What a proposal may say, per token. The accepted ones map to what they
#: are; ENCRYPTION and INTEGRITY are the ones docs/sdwan.md section 4
#: allows (AES-GCM, or AES-CBC with SHA-2), DH the groups 14, 19, 20 and
#: above.
ENCRYPTION = {"aes128": "AES-128-CBC", "aes192": "AES-192-CBC",
              "aes256": "AES-256-CBC", "aes128gcm16": "AES-128-GCM",
              "aes192gcm16": "AES-192-GCM", "aes256gcm16": "AES-256-GCM",
              "aes128gcm128": "AES-128-GCM", "aes256gcm128": "AES-256-GCM"}
INTEGRITY = {"sha256": "HMAC-SHA-256", "sha384": "HMAC-SHA-384",
             "sha512": "HMAC-SHA-512"}
PRF = {"prfsha256": "PRF-SHA-256", "prfsha384": "PRF-SHA-384",
       "prfsha512": "PRF-SHA-512"}
DH = {"modp2048": 14, "modp3072": 15, "modp4096": 16, "modp6144": 17,
      "modp8192": 18, "ecp256": 19, "ecp384": 20, "ecp521": 21,
      "ecp256bp": 28, "ecp384bp": 29, "ecp512bp": 30, "curve25519": 31,
      "x25519": 31, "curve448": 32, "x448": 32}
ESN = ("esn", "noesn")
#: Known and REFUSED at `commit check`, each with the reason it is said
#: with (docs/sdwan.md 4; RFC 8221 and RFC 8247, the ESP and IKEv2
#: algorithm requirements).
WEAK = {"des": "DES is a 56-bit key: broken (RFC 8221: MUST NOT)",
        "3des": "3DES is a 64-bit block cipher (RFC 8221: SHOULD NOT; "
                "refused here)",
        "cast128": "CAST is a 64-bit block cipher",
        "blowfish": "Blowfish is a 64-bit block cipher",
        "null": "NULL encryption carries the traffic in clear",
        "md5": "MD5 is broken (RFC 8221: MUST NOT)",
        "sha1": "SHA-1 is refused: docs/sdwan.md 4 allows SHA-2 only",
        "sha": "SHA-1 is refused: docs/sdwan.md 4 allows SHA-2 only",
        "prfsha1": "SHA-1 is refused: docs/sdwan.md 4 allows SHA-2 only",
        "prfmd5": "MD5 is broken (RFC 8247: MUST NOT)",
        "aesxcbc": "AES-XCBC is not SHA-2, which is what is allowed",
        "modp768": "DH group 1 is 768 bits (RFC 8247: MUST NOT)",
        "modp1024": "DH group 2 is 1024 bits (RFC 8247: SHOULD NOT; "
                    "refused here)",
        "modp1536": "DH group 5 is 1536 bits (RFC 8247: SHOULD NOT; "
                    "refused here)",
        "modp1024s160": "DH group 22 is 1024 bits (RFC 8247: SHOULD NOT)",
        "modp2048s224": "DH group 23 has a 224-bit subgroup (RFC 8247: "
                        "SHOULD NOT)",
        "modp2048s256": "DH group 24 has a 256-bit subgroup (RFC 8247: "
                        "SHOULD NOT)",
        "chacha20poly1305": "ChaCha20-Poly1305 is not offered for IPsec "
                            "here: AES-GCM or AES-CBC with SHA-2 only"}

#: Where the IKE daemon reads what a commit generates, and where it says
#: what it holds. The configuration's directory, under its umask: a
#: preshared key is in swanctl.conf as it is in the configuration itself.
IKE_DIR = os.environ.get("PRISMA_IKE_DIR", "/etc/prisma-routing/ike")
IKE_STATE = os.environ.get("PRISMA_IKE_STATE",
                           "/run/prisma-routing/ike/sas.json")
#: A state file older than this is a daemon that stopped writing it.
IKE_STALE = 30


def new_ipsec() -> dict:
    """The IPsec statements of a tunnel nothing has been said about."""
    return {"ike_psk": "", "ike_cert": "", "ike_ca": "", "ike_local_id": "",
            "ike_remote_id": "", "ike_version": 0, "ike_proposals": [],
            "esp_proposals": [], "ike_life": 0, "sa_life": 0, "dpd": -1,
            "local_ts": [], "remote_ts": [], "protection": ""}


def protected(tunnel: dict) -> bool:
    """Is `tunnel` protected by IPsec: mode ipsec, or GRE with
    `tunnel protection ipsec`?"""
    return tunnel.get("mode") == "ipsec" or (
        tunnel.get("mode") == "gre" and tunnel.get("protection") == "ipsec")


def said(tunnel: dict) -> list:
    """The `tunnel ipsec` words `tunnel` carries, in IPSEC_WORDS order."""
    out = []
    for word, key in IPSEC_WORDS.items():
        v = tunnel.get(key)
        if key == "dpd":
            if v is not None and v != -1:
                out.append(word)
        elif v:
            out.append(word)
    return out


_TOKEN = re.compile(r"^[a-z0-9]+(-[a-z0-9]+)*$")
_NAME = re.compile(r"^[A-Za-z0-9][A-Za-z0-9_.-]{0,62}$")


def psk_error(value: str):
    """Why `value` cannot be a preshared key, or None. Printable ASCII with
    no space, quote or backslash - it is written into swanctl.conf between
    quotes - and 16 to 128 characters: a short key is guessed offline from
    one captured exchange. strongSwan reads 0x and 0s as hex and base64."""
    if not 16 <= len(value) <= 128:
        return "a preshared key is 16 to 128 characters"
    if any(c in " \"\\" or not 33 <= ord(c) <= 126 for c in value):
        return ("a preshared key is printable ASCII with no space, quote "
                "or backslash")
    if value[:2] in ("0x", "0s"):
        return ("a preshared key may not start with 0x or 0s, which "
                "strongSwan reads as hex or base64")
    return None


def id_error(value: str):
    """Why `value` cannot be an IKE identity, or None: an address, a name,
    or an email, of characters swanctl.conf takes unquoted."""
    if not 1 <= len(value) <= 128 or not re.match(r"^[A-Za-z0-9@._:=,*/-]+$",
                                                  value):
        return ("an identity is an address, a name or user@name, of "
                "letters, digits and @ . _ : = , * / -")
    return None


def proposal_tokens_error(text: str):
    """Why `text` is not a proposal this box can even read, or None. A
    known weak algorithm reads (and `commit check` refuses it, with the
    reason); a word that is no algorithm does not."""
    if not _TOKEN.match(text):
        return "a proposal is algorithms joined by '-', e.g. aes256gcm16-prfsha384-ecp384"
    for t in text.split("-"):
        if t not in ENCRYPTION and t not in INTEGRITY and t not in PRF \
                and t not in DH and t not in ESN and t not in WEAK:
            return f"'{t}' is not an algorithm this box knows"
    return None


def proposal_error(text: str, kind: str):
    """
    (verdict, reason) when proposal `text` is refused for `kind` ("ike" or
    "esp"), or None. Refused: any weak algorithm (WEAK, each with its
    reason); a proposal with no cipher; AES-CBC without a SHA-2 integrity;
    an IKE proposal with no DH group; esn on IKE.
    """
    # The verdict is one of a few fixed rows and the proposal is in the
    # prose, which wraps: a proposal is as long as an operator typed it,
    # and a verdict that carried it ran to 85 columns (lab/ipsec.sh).
    toks = text.split("-")
    for t in toks:
        if t in WEAK:
            return (f"{t} is refused in an {kind}-proposal",
                    f"{text}: {WEAK[t]}")
    enc = [t for t in toks if t in ENCRYPTION]
    if not enc:
        return (f"an {kind}-proposal has no cipher",
                f"{text}: AES-GCM (aes256gcm16) or AES-CBC (aes256) with "
                "SHA-2")
    cbc = [t for t in enc if "gcm" not in t]
    if cbc and not any(t in INTEGRITY for t in toks):
        return (f"an {kind}-proposal has AES-CBC and no integrity",
                f"{text}: AES-CBC is offered with SHA-2 only: add sha256, "
                "sha384 or sha512")
    if kind == "ike" and not any(t in DH for t in toks):
        return ("an ike-proposal has no DH group",
                f"{text}: IKE agrees its keys by Diffie-Hellman: add ecp384, "
                "ecp256, curve25519 or modp2048 (groups 14, 19, 20 and "
                "above)")
    if kind == "ike" and any(t in ESN for t in toks):
        return ("an ike-proposal says esn",
                f"{text}: extended sequence numbers belong in an "
                "esp-proposal")
    return None


def ipsec_statement(tunnel: dict, w, neg=False) -> str:
    """
    One `tunnel ipsec <word> ...` statement, its words after `ipsec` in
    `w`, into `tunnel`; why it cannot be taken, or "". The same reader for
    a file and the prompt. A weak proposal and `ike-version 1` are TAKEN
    and refused by `commit check`, with the reason, where an operator who
    typed them is told why (#628's acceptance).
    """
    if not w or w[0] not in IPSEC_WORDS:
        return f"expected: {IPSEC_USAGE}"
    word, val, key = w[0], w[1:], IPSEC_WORDS[w[0]]
    if neg:
        if key in IPSEC_LISTS and val:
            tunnel[key] = [p for p in tunnel.get(key, []) if p != val[0]]
        else:
            tunnel[key] = new_ipsec()[key]
        return ""
    if len(val) != 1:
        return f"expected: tunnel ipsec {word} <value>"
    v = val[0]
    if word in IPSEC_NUMBERS:
        lo, hi = IPSEC_NUMBERS[word]
        if not is_number(v) or not lo <= int(v) <= hi:
            return f"expected: tunnel ipsec {word} <{lo}-{hi}>"
        tunnel[key] = int(v)
        return ""
    if word == "preshared-key":
        if v == "generate":
            return ("'tunnel ipsec preshared-key generate' is typed at the "
                    "prompt; a file carries the key")
        why = psk_error(v)
        if why:
            return why
        tunnel[key] = v
        return ""
    if word in ("certificate", "ca"):
        if not _NAME.match(v):
            return (f"expected: tunnel ipsec {word} <name>, a name from "
                    "'show ipsec pki'")
        tunnel[key] = v
        return ""
    if word in ("local-id", "remote-id"):
        why = id_error(v)
        if why:
            return why
        tunnel[key] = v
        return ""
    if word in ("local-selector", "remote-selector"):
        try:
            v = str(ipaddress.ip_network(v, strict=False))
        except ValueError:
            return f"expected: tunnel ipsec {word} <prefix>"
        if v not in tunnel.setdefault(key, []):
            tunnel[key].append(v)
        return ""
    why = proposal_tokens_error(v)
    if why:
        return why
    if v not in tunnel.setdefault(key, []):
        tunnel[key].append(v)
    return ""


def ipsec_lines(tunnel: dict) -> list:
    """The `tunnel ipsec` statements of `tunnel`, in IPSEC_WORDS order -
    the preshared key whole: this is the stored file's text, blanked on
    every screen by system.redact()."""
    out = []
    if tunnel.get("mode") == "gre" and tunnel.get("protection") == "ipsec":
        out.append(" tunnel protection ipsec")
    for word, key in IPSEC_WORDS.items():
        v = tunnel.get(key)
        if key in IPSEC_LISTS:
            out += [f" tunnel ipsec {word} {p}" for p in v or []]
        elif key == "dpd":
            if v is not None and v != -1:
                out.append(f" tunnel ipsec dpd {v}")
        elif v:
            out.append(f" tunnel ipsec {word} {v}")
    return out


def ipsec_error(tunnel: dict):
    """
    Why an IPsec-protected `tunnel` cannot be committed, as (verdict,
    prose), or None: IKEv1, a weak or incomplete proposal, no way to
    authenticate or two, a certificate with no CA to check the peer's by.
    """
    if tunnel.get("ike_version") == 1:
        return ("IKEv1 is refused",
                "IKEv1 is deprecated (RFC 9395); this box speaks IKEv2 only")
    for key, kind in (("ike_proposals", "ike"), ("esp_proposals", "esp")):
        for p in tunnel.get(key) or []:
            why = proposal_error(p, kind)
            if why:
                return why
    psk, cert = tunnel.get("ike_psk"), tunnel.get("ike_cert")
    if not psk and not cert:
        return ("no tunnel ipsec preshared-key or certificate",
                "IKE authenticates this end with a preshared key or a "
                "certificate, and this tunnel names neither")
    if psk and cert:
        return ("both a preshared key and a certificate",
                "one way to authenticate per tunnel: remove one")
    if cert and not tunnel.get("ike_ca"):
        return ("a certificate and no tunnel ipsec ca",
                "the peer's certificate is checked against a CA, named "
                "with 'tunnel ipsec ca <name>'")
    if tunnel.get("mode") == "gre" and not tunnel.get("destination"):
        return ("GRE over IPsec has no destination",
                "a GRE tunnel's header carries both ends")
    if tunnel.get("mode") == "gre" and (tunnel.get("local_ts") or
                                        tunnel.get("remote_ts")):
        return ("selectors on GRE over IPsec",
                "what IPsec protects there is the GRE between the two ends; "
                "the routing decides what crosses the GRE")
    if int(tunnel.get("underlay") or 0):
        return ("tunnel underlay vrf on an IPsec tunnel",
                "IKE runs in Linux's default table, where the IKE daemon's "
                "sockets are; the WAN must be in the default table")
    return None


def ipsec_twins(tunnels: dict) -> list:
    """
    [(name, the earlier tunnel it repeats)] among IPsec-protected tunnels
    the IKE daemon could not tell apart: the same source, the same
    destination (or none - a hub waiting for branches) and the same remote
    id. charon chooses a connection for an IKE_SA_INIT by its addresses and
    then by the identity the peer authenticates with, so two tunnels to one
    peer - an IPsec one and a GRE one over IPsec - differ by their ids.
    """
    seen, out = {}, []
    for name in sorted(tunnels, key=lambda n: int(n[3:]) if is_number(n[3:])
                       else 0):
        t = tunnels[name]
        if not protected(t) or not (t.get("source") or t.get("source_if")):
            continue
        key = (t.get("source_if") or t["source"], t.get("destination") or "",
               t.get("ike_remote_id") or "%any")
        if key in seen:
            out.append((name, seen[key]))
        else:
            seen[key] = name
    return out


def interface_routes(routing, name: str) -> list:
    """
    The prefixes FRR's configuration `routing` (lines) routes into tunnel
    `name` with no next-hop address: `ip route P tun3`, at the top or in a
    VRF. The dataplane drops them: linux_nl installs such a route as a glean
    on the IPsec interface - measured in lab/ipsec-chr.sh, `ip route
    10.20.0.0/24 tun0` became "dpo-drop" and the pings "tun0-output
    blackholed", while `ip route 10.20.0.0/24 10.255.9.2` (the far end of
    the tunnel's /30, which need not exist) carried 3/3 each way.
    """
    out = []
    for line in routing or []:
        w = line.split()
        if len(w) >= 4 and w[0] in ("ip", "ipv6") and w[1] == "route" \
                and w[3] == name:
            out.append(w[2])
    return out


def if_id(name: str) -> int:
    """The XFRM if_id of tunnel `name`: tun<n> is n + 1 (0 means none to
    strongSwan and to XFRM), as src/ike/ikesync.py reads it back."""
    return int(name[3:]) + 1


#: The blocking SAs' ids, as src/ike/ikesync.py numbers them (BLOCK_BASE):
#: no algorithm, so the dataplane drops what they would carry. The commit
#: protects a new IPsec tunnel with them before it is brought up - a GRE
#: tunnel with no protection sends in clear (measured) - and the IKE
#: daemon replaces them with the SAs it agrees. test/test_ipsec.py holds
#: the two numberings equal.
BLOCK_BASE = 0x4F000000


def block_sa_ids(name: str) -> tuple:
    """(outbound, inbound) blocking SA ids of tunnel `name`."""
    n = if_id(name)
    return BLOCK_BASE + 2 * n, BLOCK_BASE + 2 * n + 1


def _quote(text: str) -> str:
    """`text` as a swanctl.conf string value."""
    return '"' + text.replace("\\", "\\\\").replace('"', '\\"') + '"'


def connection_conf(name: str, t: dict) -> list:
    """
    swanctl.conf's `connections` entry for tunnel `name`, as lines.

    Route-based: the CHILD SA's selectors are everything (0.0.0.0/0 and
    ::/0) for an `ipsec` tunnel, which the routing decides what crosses, and
    GRE between the two ends for a GRE one; `policies = no`, so Linux
    installs no XFRM policy and its own traffic is never diverted; if_id
    names the tunnel. With a destination this end initiates and keeps the
    tunnel up (start, and restart on DPD or a close); with none it waits.
    """
    initiator = bool(t.get("destination"))
    gre = t.get("mode") == "gre"
    # Everything by default: route-based, the routing decides what crosses.
    # A peer that is policy-based (RouterOS as it is usually set up) answers
    # TS_UNACCEPTABLE to everything when this end initiates - measured in
    # lab/ipsec-chr.sh, "no policy found/generated" on RouterOS - so the
    # selectors can be narrowed to what its policy says.
    local_ts = "dynamic[gre]" if gre else \
        ",".join(t.get("local_ts") or ["0.0.0.0/0", "::/0"])
    remote_ts = "dynamic[gre]" if gre else \
        ",".join(t.get("remote_ts") or ["0.0.0.0/0", "::/0"])
    ike = ", ".join(t.get("ike_proposals") or DEFAULT_IKE)
    esp = ", ".join(t.get("esp_proposals") or DEFAULT_ESP)
    dpd = DEFAULT_DPD if t.get("dpd", -1) in (None, -1) else int(t["dpd"])
    auth = "pubkey" if t.get("ike_cert") else "psk"
    local_id = t.get("ike_local_id") or local_addrs(t)
    remote_id = t.get("ike_remote_id") or "%any"
    n = if_id(name)
    lines = [f"  {name} {{",
             "    version = 2",
             f"    local_addrs = {local_addrs(t)}",
             f"    remote_addrs = {t.get('destination') or '%any'}",
             f"    proposals = {ike}",
             f"    rekey_time = {int(t.get('ike_life') or DEFAULT_IKE_LIFE)}s",
             "    reauth_time = 0s",
             f"    dpd_delay = {dpd}s",
             # NOT replace (#628, lab/ipsec.sh): two Prisma boxes that both
             # have a destination initiate at once, and with replace each
             # deleted the other's IKE SA as a duplicate - neither stayed.
             # With no, both are kept and the dataplane takes either; a
             # restarted peer's INITIAL_CONTACT still ends its old ones.
             "    unique = no",
             "    mobike = no",
             f"    keyingtries = {0 if initiator else 1}",
             "    local {",
             f"      auth = {auth}",
             f"      id = {local_id}"]
    if t.get("ike_cert"):
        lines.append(f"      certs = {t['ike_cert']}.pem")
    lines += ["    }", "    remote {", f"      auth = {auth}",
              f"      id = {remote_id}"]
    if t.get("ike_cert"):
        lines.append(f"      cacerts = {t['ike_ca']}.pem")
    action = "restart" if initiator else "clear"
    lines += ["    }", "    children {", f"      {name} {{",
              f"        local_ts = {local_ts}",
              f"        remote_ts = {remote_ts}",
              f"        mode = {'transport' if gre else 'tunnel'}",
              f"        esp_proposals = {esp}",
              f"        if_id_in = {n}", f"        if_id_out = {n}",
              "        policies = no",
              f"        rekey_time = {int(t.get('sa_life') or DEFAULT_SA_LIFE)}s",
              f"        dpd_action = {action}",
              # NOT start (#650): after a collision a peer deletes the IKE
              # SA it initiated, and `start` made it again at once - on
              # EVE-NG a CSR1000v's VTI then held one SA pair of two
              # lineages and the box sent 30 s on the other. The IKE daemon
              # starts a tunnel left with no IKE SA at all (ikesync.orphans).
              "        close_action = none",
              f"        start_action = {'start' if initiator else 'none'}",
              "      }", "    }", "  }"]
    return lines


def local_addrs(t: dict) -> str:
    """
    The address IKE listens on and sends from for tunnel `t`: its source,
    or %any while the interface its source follows has no address yet
    (#631) - the commit makes such a tunnel from a placeholder
    (config.unresolved_source), which is no address to send IKE from; %any
    is swanctl's own "whatever the route to the peer says".
    """
    from config import is_unresolved_source
    src = t.get("source") or ""
    return "%any" if is_unresolved_source(src) else src


def swanctl_conf(tunnels: dict) -> str:
    """The whole swanctl.conf for the IPsec-protected tunnels of
    `tunnels`, with each one's preshared key in `secrets`. An empty
    configuration when there are none: the daemon then unloads everything."""
    names = sorted((n for n, t in tunnels.items() if protected(t)),
                   key=lambda n: int(n[3:]))
    out = ["# Generated by prismash at commit (#628). Not to be edited: the",
           "# next commit writes it again.", "connections {"]
    for n in names:
        out += connection_conf(n, tunnels[n])
    out += ["}", "secrets {"]
    for n in names:
        t = tunnels[n]
        if not t.get("ike_psk"):
            continue
        # BOTH ends' identities. A responder looks its key up before it
        # knows its own (the initiator sends no IDr unless it names one),
        # as (%any, the peer's id) - measured: with this end's id alone,
        # "no shared key found for '%any' - '192.0.2.2'" and the peer was
        # sent AUTHENTICATION_FAILED. The peer's is the remote id, else the
        # destination (its address is most vendors' default identity),
        # else %any - one such tunnel per source (ipsec_twins).
        out += [f"  ike-{n} {{",
                f"    id-1 = {t.get('ike_local_id') or local_addrs(t)}",
                f"    id-2 = {t.get('ike_remote_id') or t.get('destination') or '%any'}",
                f"    secret = {_quote(t['ike_psk'])}", "  }"]
    out += ["}", ""]
    return "\n".join(out)


def record(tunnels: dict) -> dict:
    """What a commit keeps of each IPsec-protected tunnel's statements
    (the dataplane holds none of them), for the running configuration to
    read back: {name: {key: value}} of the IPSEC_WORDS keys and
    `protection`."""
    keep = list(IPSEC_WORDS.values()) + ["protection"]
    return {n: {k: t.get(k) for k in keep}
            for n, t in sorted(tunnels.items()) if protected(t)}


def conf_digest(conf_text: str) -> str:
    """A short digest of a connection's text, to tell a changed one."""
    return hashlib.sha256(conf_text.encode()).hexdigest()[:16]


# ------------------------------------------------------------ the PKI store
#
# CERTIFICATES ARE FILES, NOT STATEMENTS. A certificate is a page of base64
# and its key a secret; the configuration is lines. So `ipsec pki import`
# reads PEM pasted at the prompt (or sent by the API) into IKE_DIR's x509/,
# x509ca/ and private/ - the directories swanctl reads - and a tunnel names
# one. The running configuration therefore never carries a private key, a
# backup of it cannot leak one, and `commit check` refuses a tunnel naming a
# certificate this box does not hold (a configuration restored onto another
# box needs its PKI imported again, which is the cost of that).

PEM_BLOCK = re.compile(r"-----BEGIN ([A-Z ]+)-----\s.*?-----END \1-----",
                       re.S)


def pem_blocks(text: str) -> list:
    """[(label, block text)] of the PEM blocks in `text`."""
    return [(m.group(1), m.group(0).strip() + "\n")
            for m in PEM_BLOCK.finditer(text or "")]


def split_import(kind: str, text: str):
    """
    (certificate PEM, key PEM or "", why) out of what was pasted for a
    `kind` of "certificate" (one CERTIFICATE and its PRIVATE KEY) or "ca"
    (one CERTIFICATE, no key).
    """
    blocks = pem_blocks(text)
    certs = [b for label, b in blocks if label == "CERTIFICATE"]
    keys = [b for label, b in blocks if label.endswith("PRIVATE KEY")]
    if len(certs) != 1:
        return "", "", f"expected one CERTIFICATE block, found {len(certs)}"
    if kind == "ca":
        if keys:
            return "", "", "a CA is imported without its private key"
        return certs[0], "", ""
    if len(keys) != 1:
        return "", "", f"expected one PRIVATE KEY block, found {len(keys)}"
    if "ENCRYPTED" in keys[0].split("\n", 1)[0]:
        return "", "", ("the private key is encrypted; the IKE daemon "
                        "cannot ask for a passphrase")
    return certs[0], keys[0], ""


def parse_x509_text(text: str) -> dict:
    """The fields of `openssl x509 -noout -subject -issuer -enddate
    -fingerprint -sha256` this store shows."""
    out = {}
    for line in (text or "").splitlines():
        k, _, v = line.partition("=")
        k = k.strip().lower()
        if k == "subject":
            out["subject"] = v.strip()
        elif k == "issuer":
            out["issuer"] = v.strip()
        elif k == "notafter":
            out["not_after"] = v.strip()
        elif "fingerprint" in k:
            out["sha256"] = v.strip()
    return out


def openssl(args, data: str):
    """(rc, stdout) of openssl with `data` on stdin."""
    try:
        r = subprocess.run(["openssl"] + list(args), input=data,
                           capture_output=True, text=True, timeout=10)
    except (OSError, subprocess.TimeoutExpired) as e:
        return 1, str(e)
    return r.returncode, r.stdout


def cert_facts(pem: str, run=openssl) -> dict:
    """The certificate's subject, issuer, expiry and SHA-256 fingerprint,
    or {} when openssl cannot read it."""
    rc, out = run(["x509", "-noout", "-subject", "-issuer", "-enddate",
                   "-fingerprint", "-sha256", "-nameopt", "RFC2253"], pem)
    return parse_x509_text(out) if rc == 0 else {}


def key_matches(cert_pem: str, key_pem: str, run=openssl) -> bool:
    """Is `key_pem` the private half of `cert_pem`'s public key?"""
    rc1, pub1 = run(["x509", "-noout", "-pubkey"], cert_pem)
    rc2, pub2 = run(["pkey", "-pubout"], key_pem)
    return rc1 == 0 and rc2 == 0 and pub1.strip() == pub2.strip() != ""


def pki_paths(name: str, store: str = None) -> dict:
    """Where certificate `name` lives: its certificate as a peer's or own
    (x509/), as a CA (x509ca/), and its key (private/)."""
    store = store or IKE_DIR
    return {"certificate": os.path.join(store, "x509", f"{name}.pem"),
            "ca": os.path.join(store, "x509ca", f"{name}.pem"),
            "key": os.path.join(store, "private", f"{name}.pem")}


def pki_kind(name: str, store: str = None) -> str:
    """"certificate", "ca" or "" for a name the store does not hold."""
    p = pki_paths(name, store)
    if os.path.exists(p["certificate"]):
        return "certificate"
    if os.path.exists(p["ca"]):
        return "ca"
    return ""


def pki_list(store: str = None, run=openssl) -> list:
    """Every certificate the store holds, with its facts; never a key."""
    store = store or IKE_DIR
    out = []
    for kind, sub in (("certificate", "x509"), ("ca", "x509ca")):
        d = os.path.join(store, sub)
        try:
            names = sorted(f[:-4] for f in os.listdir(d) if f.endswith(".pem"))
        except OSError:
            continue
        for n in names:
            try:
                with open(os.path.join(d, n + ".pem")) as f:
                    pem = f.read()
            except OSError:
                continue
            row = {"name": n, "kind": kind}
            row.update(cert_facts(pem, run))
            row["key"] = kind == "certificate" and os.path.exists(
                pki_paths(n, store)["key"])
            out.append(row)
    return out


def pki_rows(rows: list) -> list:
    """`show ipsec pki`'s lines, at most 79 columns each."""
    if not rows:
        return ["no certificate imported; 'ipsec pki import certificate "
                "<name>' or 'ipsec pki import ca <name>'"]
    out = []
    for r in rows:
        out.append(f"  {r['name']}  {r['kind']}"
                   + (", private key held, not shown" if r.get("key") else ""))
        for label, k in (("subject", "subject"), ("issuer", "issuer"),
                         ("expires", "not_after"), ("sha256", "sha256")):
            v = r.get(k, "-")
            if k == "sha256" and len(v) > 62:
                out.append(f"    {label:<9} {v[:47]}")
                out.append(f"    {'':<9} {v[47:]}")
            else:
                out.append(f"    {label:<9} {v[:65]}")
    return out


# --------------------------------------------------------- what it shows

def read_state(path: str = None, now: float = None):
    """(state dict, why unavailable or "") of prisma-ike-sync's sas.json."""
    import time
    path = path or IKE_STATE
    try:
        with open(path) as f:
            data = json.load(f)
    except (OSError, ValueError):
        return {}, ("no IKE daemon has written its state: the prisma-ike "
                    "container is not running on this box")
    age = (now if now is not None else time.time()) - float(data.get("at", 0))
    if age > IKE_STALE:
        return data, f"the IKE daemon's state is {int(age)} s old"
    return data, ""


def age_text(seconds) -> str:
    """`4 s`, `12 min`, `3 h 5 min`."""
    if seconds is None or int(seconds) < 0:
        return "-"
    s = int(seconds)
    if s < 120:
        return f"{s} s"
    if s < 7200:
        return f"{s // 60} min"
    return f"{s // 3600} h {s % 3600 // 60} min"


def tunnel_state(state: dict, name: str) -> dict:
    """The daemon's reading of tunnel `name`: {"ike": [...], "sas": [...],
    "failure": {...}} - empty parts when it has none."""
    t = (state.get("tunnels") or {}).get(name) or {}
    return {"ike": t.get("ike") or [], "sas": t.get("sas") or [],
            "failure": t.get("failure") or {}}


def ipsec_rows(name: str, tunnel: dict, state: dict, why: str = "") -> list:
    """
    `show tunnel`'s IPsec rows for `name` (#628): how it authenticates (the
    key said to be set, never shown), the identities and suites, the IKE
    SA and its CHILD SAs as the IKE daemon and the dataplane have them -
    state, age, the peer as seen (a NAT's address and port), algorithms,
    counters - and the last negotiation failure.
    """
    s = tunnel_state(state, name)
    if tunnel.get("ike_cert"):
        auth = f"certificate {tunnel['ike_cert']}, CA {tunnel.get('ike_ca') or '-'}"
    else:
        auth = "preshared key " + ("set, not shown" if tunnel.get("ike_psk")
                                   else "NOT SET")
    ike = list(tunnel.get("ike_proposals") or DEFAULT_IKE)
    esp = list(tunnel.get("esp_proposals") or DEFAULT_ESP)
    out = [f"    ike           IKEv2, {auth}",
           f"    local id      {tunnel.get('ike_local_id') or tunnel.get('source') or '-'}",
           f"    remote id     {tunnel.get('ike_remote_id') or 'any'}",
           f"    ike proposals {ike[0]}" + (f" and {len(ike) - 1} more"
                                            if len(ike) > 1 else ""),
           f"    esp proposals {', '.join(esp)}"[:79],
           "    selectors     "
           + (f"{', '.join(tunnel.get('local_ts') or ['any'])} - "
              f"{', '.join(tunnel.get('remote_ts') or ['any'])}"[:61]
              if tunnel.get("local_ts") or tunnel.get("remote_ts")
              else "any - any (the routing decides)"),
           f"    lifetimes     IKE {tunnel.get('ike_life') or DEFAULT_IKE_LIFE} s,"
           f" CHILD {tunnel.get('sa_life') or DEFAULT_SA_LIFE} s, dpd "
           + (f"{tunnel['dpd']} s" if tunnel.get("dpd", -1) not in (None, -1)
              else f"{DEFAULT_DPD} s")]
    if why:
        out.append("    ike sa        not readable: " + why[:50])
        if len(why) > 50:
            out.append("                  " + why[50:111])
        return out
    if not s["ike"]:
        out.append("    ike sa        none" + ("" if tunnel.get("destination")
                                               else ": waiting for the peer"))
    for sa in s["ike"][:2]:
        out.append(f"    ike sa        {sa.get('state', '-')}, "
                   f"{age_text(sa.get('established'))} old, rekey in "
                   f"{age_text(sa.get('rekey_in'))}")
        peer = f"{sa.get('remote_host', '-')}:{sa.get('remote_port', '-')}"
        out.append(f"    peer now      {peer}"
                   + (" (behind NAT)" if sa.get("nat_remote") else "")
                   + (", this end behind NAT" if sa.get("nat_local") else ""))
        if sa.get("alg"):
            out.append(f"    ike suite     {sa['alg']}"[:79])
    for c in s["sas"][:4]:
        out.append(f"    child sa      in {c.get('spi_in', '-')} out "
                   f"{c.get('spi_out', '-')}, {c.get('state', '-')}, "
                   f"{age_text(c.get('installed'))} old"[:79])
        if c.get("alg"):
            out.append(f"                  {c['alg']}, rekey in "
                       f"{age_text(c.get('rekey_in'))}"[:79])
        out.append(f"    bytes         in {c.get('bytes_in', 0)}, out "
                   f"{c.get('bytes_out', 0)} ({c.get('packets_in', 0)} and "
                   f"{c.get('packets_out', 0)} packets)")
    f = s["failure"]
    if f:
        out.append(f"    last failure  {f.get('when', '-')} "
                   f"{f.get('text', '')}"[:79])
    else:
        out.append("    last failure  none recorded")
    return out


def encryption_row(tunnel: dict, state: dict, name: str) -> str:
    """`show tunnel`'s encryption row for an IPsec tunnel: the suite its
    CHILD SA was agreed with, or what it will propose."""
    s = tunnel_state(state, name)
    if s["sas"] and s["sas"][0].get("alg"):
        return f"    encryption    IPsec ESP, {s['sas'][0]['alg']}"[:79]
    esp = list(tunnel.get("esp_proposals") or DEFAULT_ESP)
    return f"    encryption    IPsec ESP, none agreed yet ({esp[0]} first)"


def summary_rows(tunnels: dict, state: dict, why: str = "") -> list:
    """`show ipsec`: one line per IPsec-protected tunnel, the daemon's
    standing, and the failures no tunnel could be named for."""
    names = sorted((n for n, t in tunnels.items() if protected(t)),
                   key=lambda n: int(n[3:]))
    out = []
    if why:
        out += [f"IKE daemon: {why}"[:79]]
    elif state:
        out += [f"IKE daemon: strongSwan {state.get('charon', '-')}, "
                f"{len(state.get('sas') or [])} SAs in the dataplane"]
    if not names:
        return out + ["no tunnel is protected by IPsec"]
    out.append(f"  {'tunnel':<7} {'IKE SA':<11} {'peer':<22} {'age':<9} "
               f"{'SAs':<4} last failure")
    for n in names:
        s = tunnel_state(state, n)
        ike = s["ike"][0] if s["ike"] else {}
        peer = (f"{ike.get('remote_host')}:{ike.get('remote_port')}"
                if ike else (tunnels[n].get("destination") or "any"))
        # The failure's month, day and minute: the year is this one and the
        # seconds are on `show tunnel`, and the row stays in 79 columns.
        fail = s["failure"].get("when", "-")[5:16] if s["failure"] else "-"
        out.append(f"  {n:<7} {ike.get('state', 'none')[:11]:<11} "
                   f"{peer[:22]:<22} "
                   f"{age_text(ike.get('established')) if ike else '-':<9} "
                   f"{len(s['sas']):<4} {fail}"[:79])
    for f in (state.get("failures") or [])[-3:]:
        out.append(f"  unattributed: {f.get('when', '-')} "
                   f"{f.get('text', '')}"[:79])
    return out
