#!/usr/bin/env python3
"""
IPsec on a tunnel (#628), src/prismash/ipsec.py: the statements, the suites
refused with their reason, the strongSwan configuration a commit writes, the
certificate store, and the rows the screens print.
"""
import os
import shutil
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "src", "prismash"))
import ipsec as I  # noqa: E402

fail = 0


def check(cond, msg):
    global fail
    if cond:
        print(f"  [ ok ] {msg}")
    else:
        print(f"  FAIL: {msg}")
        fail += 1


PSK = "lab-preshared-key-0123456789"


def tun(**k):
    t = {"mode": "ipsec", "source": "192.0.2.1", "destination": "",
         "underlay": 0}
    t.update(I.new_ipsec())
    t.update(k)
    return t


print("=== new_ipsec, protected, said ===")
check(I.new_ipsec()["dpd"] == -1 and I.new_ipsec()["ike_proposals"] == [],
      "nothing said: dpd unset, no proposal")
check(I.protected(tun()) and I.protected({"mode": "gre",
                                          "protection": "ipsec"}),
      "mode ipsec, and GRE with protection ipsec, are protected")
check(not I.protected({"mode": "gre"}) and not I.protected({"mode": "ipip"}),
      "plain GRE and IPIP are not")
check(I.said(tun(ike_psk=PSK, dpd=0)) == ["preshared-key", "dpd"],
      "said: dpd 0 is said, -1 is not")

print("\n=== psk_error, id_error, proposal_tokens_error ===")
check(I.psk_error(PSK) is None, "a 28-character key")
check("16 to 128" in I.psk_error("short"), "a short key is refused")
check("no space" in I.psk_error("a key with spaces 123456"),
      "a space is refused")
check("0x" in I.psk_error("0x0102030405060708090a"),
      "0x (hex to strongSwan) is refused")
check(I.id_error("branch1.example") is None and
      I.id_error("noc@example.com") is None and I.id_error("192.0.2.9") is None,
      "a name, an email and an address are identities")
check(I.id_error("has space") is not None and I.id_error("") is not None,
      "a space or nothing is not")
check(I.proposal_tokens_error("aes256gcm16-prfsha384-ecp384") is None,
      "a proposal reads")
check(I.proposal_tokens_error("3des-sha1-modp1024") is None,
      "a weak one READS (commit check refuses it, with the reason)")
check("not an algorithm" in I.proposal_tokens_error("aes256-whirlpool"),
      "an unknown word does not")
check("joined by" in I.proposal_tokens_error("AES256 GCM"),
      "nor a malformed proposal")

print("\n=== proposal_error: refused with the reason ===")
for p, kind, word in (("3des-sha256-modp2048", "ike", "3DES"),
                      ("des-sha256-modp2048", "ike", "DES"),
                      ("aes256-md5-modp2048", "ike", "MD5"),
                      ("aes256-sha1-modp2048", "ike", "SHA-1"),
                      ("aes256gcm16-prfsha256-modp1024", "ike", "1024"),
                      ("aes256gcm16-prfsha256-modp1536", "ike", "1536"),
                      ("aes256-sha1", "esp", "SHA-1"),
                      ("null-sha256", "esp", "clear")):
    got = I.proposal_error(p, kind)
    check(got and word in (got[0] + got[1]), f"{p}: {got}")
check(I.proposal_error("aes256-modp2048", "ike")[0].endswith(
    "AES-CBC and no integrity"), "AES-CBC without SHA-2")
check("no DH group" in I.proposal_error("aes256gcm16-prfsha256", "ike")[0],
      "an IKE proposal with no DH group")
check("no cipher" in I.proposal_error("sha256-ecp256", "ike")[0],
      "no cipher")
check("esp-proposal" in I.proposal_error("aes256gcm16-prfsha256-ecp256-esn",
                                         "ike")[1], "esn on IKE")
check(all(len("error: interface tun1023: " + I.proposal_error(p, k)[0]) <= 79
          for p, k in (("3des-sha1-modp1024", "ike"),
                       ("modp2048s224-aes256-sha256", "esp"),
                       ("x" * 0 + "sha256-ecp256", "ike"),
                       ("aes256-modp2048", "esp"),
                       ("aes256gcm16-prfsha256", "ike"),
                       ("aes256gcm16-prfsha256-ecp256-esn", "ike"))),
      "every verdict fits 79 columns on tun1023, whatever the proposal")
check(I.swanctl_conf({"tun9": tun(ike_psk=PSK)}).count("id-2 = %any") == 1
      and "id-2 = 198.51.100.1" in I.swanctl_conf(
          {"tun9": tun(ike_psk=PSK, destination="198.51.100.1")}),
      "a secret names the peer: its remote id, else its address, else any")
for p, kind in (("aes256gcm16-prfsha384-ecp384", "ike"),
                ("aes256-sha256-modp2048", "ike"),
                ("aes128gcm16-prfsha256-curve25519", "ike"),
                ("aes256gcm16", "esp"), ("aes256gcm16-ecp384", "esp"),
                ("aes256-sha512-modp4096-esn", "esp")):
    check(I.proposal_error(p, kind) is None, f"{p} ({kind}) is taken")
for p in I.DEFAULT_IKE:
    check(I.proposal_error(p, "ike") is None, f"default IKE {p} passes")
for p in I.DEFAULT_ESP:
    check(I.proposal_error(p, "esp") is None, f"default ESP {p} passes")

print("\n=== ipsec_statement, ipsec_lines ===")
t = tun()
for w in (["preshared-key", PSK], ["local-id", "hub.example"],
          ["remote-id", "branch1.example"], ["ike-proposal",
                                             "aes256gcm16-prfsha384-ecp384"],
          ["ike-proposal", "aes256-sha256-modp2048"],
          ["esp-proposal", "aes256gcm16"], ["ike-lifetime", "28800"],
          ["sa-lifetime", "1800"], ["dpd", "5"], ["ike-version", "2"]):
    check(I.ipsec_statement(t, w) == "", f"takes {w[0]}")
check(t["ike_proposals"] == ["aes256gcm16-prfsha384-ecp384",
                             "aes256-sha256-modp2048"],
      "proposals in the order given")
check(I.ipsec_statement(t, ["ike-proposal", "aes256-sha256-modp2048"]) == ""
      and len(t["ike_proposals"]) == 2, "a proposal given twice is one")
check(I.ipsec_statement(t, ["ike-proposal", "aes256-sha256-modp2048"],
                        neg=True) == "" and len(t["ike_proposals"]) == 1,
      "no ... <proposal> removes that one")
check(I.ipsec_statement(t, ["dpd"], neg=True) == "" and t["dpd"] == -1,
      "no dpd: the default again")
lines = I.ipsec_lines(t)
check(" tunnel ipsec preshared-key " + PSK in lines and
      " tunnel ipsec remote-id branch1.example" in lines and
      " tunnel ipsec ike-version 2" in lines, "lines carry what was said")
t2 = tun()
for line in lines:
    check(I.ipsec_statement(t2, line.split()[2:]) == "",
          f"read back: {line.strip()[:50]}")
check(I.ipsec_lines(t2) == lines, "the lines read back are the same lines")
check(I.ipsec_lines({"mode": "gre", "protection": "ipsec"}) ==
      [" tunnel protection ipsec"], "GRE's protection line")
check("expected" in I.ipsec_statement(tun(), ["wrong", "x"]), "an unknown word")
check("<20-86400>" in I.ipsec_statement(tun(), ["sa-lifetime", "5"]),
      "a lifetime out of range")
check("prompt" in I.ipsec_statement(tun(), ["preshared-key", "generate"]),
      "generate is the prompt's")
check("16 to 128" in I.ipsec_statement(tun(), ["preshared-key", "abc"]),
      "a short key")
check("show ipsec pki" in I.ipsec_statement(tun(), ["certificate", "../x"]),
      "a certificate name with a path in it")
check(I.ipsec_statement(tun(), ["remote-id", "a b"]) != "", "a bad identity")
check("not an algorithm" in I.ipsec_statement(tun(), ["esp-proposal",
                                                      "aes256-zz"]),
      "an unknown algorithm")
check("<value>" in I.ipsec_statement(tun(), ["dpd"]), "a word with no value")
ts = tun()
check(I.ipsec_statement(ts, ["local-selector", "10.1.0.5/24"]) == "" and
      I.ipsec_statement(ts, ["remote-selector", "10.20.0.0/24"]) == "" and
      ts["local_ts"] == ["10.1.0.0/24"] and ts["remote_ts"] == ["10.20.0.0/24"],
      "selectors: prefixes, canonical")
check("<prefix>" in I.ipsec_statement(tun(), ["local-selector", "nowhere"]),
      "a selector that is not a prefix")
c9 = "\n".join(I.connection_conf("tun9", dict(ts, ike_psk=PSK)))
check("local_ts = 10.1.0.0/24" in c9 and "remote_ts = 10.20.0.0/24" in c9,
      "the selectors in the connection, for a policy-based peer")
check("selectors     10.1.0.0/24 - 10.20.0.0/24" in "\n".join(
    I.ipsec_rows("tun9", ts, {})), "and on show tunnel")
check("selectors on GRE" in I.ipsec_error({"mode": "gre", "protection": "ipsec",
                                           "source": "192.0.2.1",
                                           "destination": "192.0.2.2",
                                           "ike_psk": PSK,
                                           "local_ts": ["10.0.0.0/8"]})[0],
      "selectors on GRE over IPsec are refused")

print("\n=== ipsec_error: what commit check refuses ===")
check(I.ipsec_error(tun(ike_psk=PSK)) is None, "a PSK tunnel is complete")
check("IKEv1" in I.ipsec_error(tun(ike_psk=PSK, ike_version=1))[0] and
      "RFC 9395" in I.ipsec_error(tun(ike_psk=PSK, ike_version=1))[1],
      "IKEv1, with the RFC")
got = I.ipsec_error(tun(ike_psk=PSK, ike_proposals=["3des-sha1-modp1024"]))
check(got and "3des" in got[0] and "64-bit" in got[1],
      f"3DES, with the reason ({got})")
check("neither" in I.ipsec_error(tun())[1], "no way to authenticate")
check("one way" in I.ipsec_error(tun(ike_psk=PSK, ike_cert="a",
                                     ike_ca="ca"))[1], "two ways")
check("CA" in I.ipsec_error(tun(ike_cert="a"))[1], "a certificate with no CA")
check(I.ipsec_error(tun(ike_cert="a", ike_ca="ca")) is None, "certificates")
check("both ends" in I.ipsec_error({"mode": "gre", "protection": "ipsec",
                                    "source": "192.0.2.1", "ike_psk": PSK})[1],
      "GRE over IPsec with no destination")
check("default table" in I.ipsec_error(tun(ike_psk=PSK, underlay=10))[1],
      "an underlay vrf")

print("\n=== ipsec_twins, if_id ===")
tw = {"tun0": tun(ike_psk=PSK, destination="198.51.100.1"),
      "tun1": tun(ike_psk=PSK, destination="198.51.100.1"),
      "tun6": {"mode": "gre", "protection": "ipsec", "source": "192.0.2.1",
               "destination": "198.51.100.1", "ike_remote_id": "gre-b"},
      "tun2": tun(ike_psk=PSK, ike_remote_id="b1"),
      "tun3": tun(ike_psk=PSK, ike_remote_id="b2"),
      "tun4": tun(ike_psk=PSK, ike_remote_id="b1"),
      "tun5": {"mode": "gre", "source": "192.0.2.1",
               "destination": "198.51.100.1"}}
check(I.ipsec_twins(tw) == [("tun1", "tun0"), ("tun4", "tun2")],
      "same ends and remote id; a GRE one to the same peer with another id "
      "is not a twin")
check(I.if_id("tun0") == 1 and I.if_id("tun1023") == 1024, "tun<n> is n + 1")
check(I.interface_routes(["ip route 10.20.0.0/24 tun0",
                          "ip route 10.21.0.0/24 10.255.9.2",
                          "vrf red", " ipv6 route 2001:db8::/32 tun0",
                          " ip route 10.22.0.0/24 tun1"], "tun0")
      == ["10.20.0.0/24", "2001:db8::/32"],
      "interface_routes: the routes into a tunnel by its name alone")
sys.path.insert(0, os.path.join(HERE, "..", "src", "ike"))
import ikesync as _K  # noqa: E402
check(I.BLOCK_BASE == _K.BLOCK_BASE and
      I.block_sa_ids("tun4") == _K.block_sa_ids(5),
      "block_sa_ids: the VTY's and the IKE daemon's numbering agree")

print("\n=== swanctl_conf, connection_conf, record ===")
hub = tun(ike_psk=PSK, ike_remote_id="branch1.example")
br = tun(ike_cert="branch", ike_ca="lab-ca", destination="198.51.100.1",
         dpd=5, ike_proposals=["aes256gcm16-prfsha384-ecp384"])
gre = {"mode": "gre", "protection": "ipsec", "source": "192.0.2.1",
       "destination": "198.51.100.2", "ike_psk": PSK, "dpd": -1}
conf = I.swanctl_conf({"tun0": hub, "tun7": br, "tun3": gre,
                       "tun9": {"mode": "ipip"}})
check(conf.index("  tun0 {") < conf.index("  tun3 {") <
      conf.index("  tun7 {") and "tun9" not in conf,
      "every protected tunnel, in order; an IPIP one not")
c0 = "\n".join(I.connection_conf("tun0", hub))
check("remote_addrs = %any" in c0 and "start_action = none" in c0 and
      "dpd_action = clear" in c0 and "keyingtries = 1" in c0,
      "no destination: it waits, and clears a dead peer")
check("if_id_in = 1" in c0 and "if_id_out = 1" in c0 and
      "policies = no" in c0 and "0.0.0.0/0,::/0" in c0,
      "route-based: if_id 1, no policy, every address")
check(f"proposals = {', '.join(I.DEFAULT_IKE)}" in c0 and
      "esp_proposals = aes256gcm16, aes256-sha256" in c0,
      "the defaults, AES-256-GCM first")
check("id = branch1.example" in c0 and "id = 192.0.2.1" in c0,
      "the remote id said, the local one the source")
c7 = "\n".join(I.connection_conf("tun7", br))
check("remote_addrs = 198.51.100.1" in c7 and "start_action = start" in c7
      and "dpd_action = restart" in c7 and "close_action = start" in c7 and
      "keyingtries = 0" in c7 and "dpd_delay = 5s" in c7,
      "a destination: it initiates and keeps the tunnel up")
check("certs = branch.pem" in c7 and "cacerts = lab-ca.pem" in c7 and
      "auth = pubkey" in c7, "certificates by name")
c3 = "\n".join(I.connection_conf("tun3", gre))
check("mode = transport" in c3 and "dynamic[gre]" in c3,
      "GRE over IPsec: transport, the GRE between the ends")
check(f'secret = "{PSK}"' in conf and conf.count("secret =") == 2,
      "a secret per PSK tunnel")
check("id-2 = branch1.example" in conf, "the hub's secret names the branch")
check("ike-tun7" not in conf, "no secret for a certificate tunnel")
check(I.swanctl_conf({}).count("connections {") == 1, "none: empty sections")
check(I._quote('a"b\\c') == '"a\\"b\\\\c"', "_quote")
rec = I.record({"tun0": hub, "tun9": {"mode": "ipip"}})
check(list(rec) == ["tun0"] and rec["tun0"]["ike_psk"] == PSK,
      "record: the protected tunnels' statements")
check(len(I.conf_digest("x")) == 16 and I.conf_digest("x") !=
      I.conf_digest("y"), "conf_digest")

print("\n=== the PKI store ===")
CERT = ("-----BEGIN CERTIFICATE-----\nMIIBfake\n-----END CERTIFICATE-----\n")
KEY = ("-----BEGIN PRIVATE KEY-----\nMIIEfake\n-----END PRIVATE KEY-----\n")
ENC = ("-----BEGIN ENCRYPTED PRIVATE KEY-----\nx\n"
       "-----END ENCRYPTED PRIVATE KEY-----\n")
check([b[0] for b in I.pem_blocks("junk\n" + CERT + KEY)] ==
      ["CERTIFICATE", "PRIVATE KEY"], "pem_blocks")
check(I.split_import("certificate", CERT + KEY) == (CERT, KEY, ""),
      "a certificate and its key")
check(I.split_import("ca", CERT) == (CERT, "", ""), "a CA")
check("without its private key" in I.split_import("ca", CERT + KEY)[2],
      "a CA with a key is refused")
check("one PRIVATE KEY" in I.split_import("certificate", CERT)[2],
      "a certificate with no key")
check("one CERTIFICATE" in I.split_import("ca", "")[2], "nothing pasted")
check("passphrase" in I.split_import("certificate", CERT + ENC)[2],
      "an encrypted key")
facts = I.parse_x509_text(
    "subject=CN=branch1.example\nissuer=CN=Lab CA\n"
    "notAfter=Dec 31 00:00:00 2027 GMT\n"
    "sha256 Fingerprint=AB:CD\n")
check(facts == {"subject": "CN=branch1.example", "issuer": "CN=Lab CA",
                "not_after": "Dec 31 00:00:00 2027 GMT", "sha256": "AB:CD"},
      "parse_x509_text")


def fake_openssl(args, data):
    if args[0] == "x509" and "-pubkey" in args:
        return 0, "PUB-" + data[-12:]
    if args[0] == "pkey":
        return 0, "PUB-" + CERT[-12:] if data == KEY else "OTHER"
    if args[0] == "x509":
        return 0, "subject=CN=x\nissuer=CN=y\nnotAfter=never\n" \
            "sha256 Fingerprint=" + ":".join(["AB"] * 32) + "\n"
    return 1, ""


check(I.cert_facts(CERT, fake_openssl)["subject"] == "CN=x", "cert_facts")
check(I.cert_facts(CERT, lambda a, d: (1, "")) == {},
      "an unreadable certificate has no facts")
check(I.key_matches(CERT, KEY, fake_openssl), "key_matches")
check(not I.key_matches(CERT, "other", fake_openssl), "a key of another")
rc, out = I.openssl(["version"], "")
check(rc in (0, 1), "openssl runs or says why not")
store = os.path.join(os.environ.get("TMPDIR", "/tmp"), f"pki-{os.getpid()}")
for sub in ("x509", "x509ca", "private"):
    os.makedirs(os.path.join(store, sub))
p = I.pki_paths("branch", store)
check(p["certificate"].endswith("x509/branch.pem") and
      p["key"].endswith("private/branch.pem") and
      p["ca"].endswith("x509ca/branch.pem"), "pki_paths")
for path, text in ((p["certificate"], CERT), (p["key"], KEY),
                   (I.pki_paths("lab-ca", store)["ca"], CERT)):
    with open(path, "w") as f:
        f.write(text)
check(I.pki_kind("branch", store) == "certificate" and
      I.pki_kind("lab-ca", store) == "ca" and I.pki_kind("x", store) == "",
      "pki_kind")
rows = I.pki_list(store, fake_openssl)
check([(r["name"], r["kind"], r["key"]) for r in rows] ==
      [("branch", "certificate", True), ("lab-ca", "ca", False)],
      "pki_list: both, and whether the key is held")
shown = I.pki_rows(rows)
check(all(len(line) <= 79 for line in shown) and
      "private key held, not shown" in shown[0] and
      not any("MIIE" in line for line in shown),
      "pki_rows: 79 columns, the key never")
check("import" in I.pki_rows([])[0], "an empty store says how to fill it")
shutil.rmtree(store)

print("\n=== read_state, age_text, the rows ===")
st_path = os.path.join(os.environ.get("TMPDIR", "/tmp"), f"st-{os.getpid()}")
import json  # noqa: E402
state = {"at": 1000, "charon": "up", "sas": [{"spi": "1"}, {"spi": "2"}],
         "tunnels": {"tun0": {
             "ike": [{"state": "ESTABLISHED", "established": 300,
                      "rekey_in": 13000, "remote_host": "203.0.113.9",
                      "remote_port": 31234, "nat_remote": True,
                      "alg": "AES_GCM_16-256/PRF_HMAC_SHA2_384/ECP_384"}],
             "sas": [{"state": "INSTALLED", "spi_in": "c1", "spi_out": "c2",
                      "installed": 60, "rekey_in": 3400,
                      "alg": "AES_GCM_16-256", "bytes_in": 10,
                      "bytes_out": 20, "packets_in": 1, "packets_out": 2}],
             "failure": {"when": "2026-12-01 10:00:00",
                         "text": "the peer said NO_PROPOSAL_CHOSEN"}}},
         "failures": [{"when": "2026-12-01 09:00:00",
                       "text": "the peer's identity matched no tunnel"}]}
with open(st_path, "w") as f:
    json.dump(state, f)
got, why = I.read_state(st_path, now=1010)
check(got["charon"] == "up" and why == "", "a fresh state")
check("old" in I.read_state(st_path, now=2000)[1], "a stale one says so")
check("not running" in I.read_state(st_path + ".none")[1], "none at all")
os.unlink(st_path)
check(I.age_text(5) == "5 s" and I.age_text(600) == "10 min" and
      I.age_text(7300) == "2 h 1 min" and I.age_text(-1) == "-", "age_text")
check(I.tunnel_state(state, "tun9") == {"ike": [], "sas": [], "failure": {}},
      "tunnel_state of a tunnel the daemon has nothing for")
rows = I.ipsec_rows("tun0", hub, state)
text = "\n".join(rows)
check(all(len(r) <= 79 for r in rows), "ipsec_rows fit 79 columns")
check("preshared key set, not shown" in text and PSK not in text,
      "the key said to be set, never shown")
check("ESTABLISHED, 5 min old" in text and "203.0.113.9:31234 (behind NAT)"
      in text, "the IKE SA, its age and the peer behind NAT")
check("in c1 out c2" in text and "in 10, out 20" in text,
      "the CHILD SA and its counters")
check("NO_PROPOSAL_CHOSEN" in text, "the last failure")
check("not readable" in "\n".join(I.ipsec_rows("tun0", hub, {}, "gone")),
      "a daemon that is not there is said")
check("waiting for the peer" in "\n".join(I.ipsec_rows("tun1", hub, state)),
      "no IKE SA on a tunnel with no destination: waiting")
check("certificate branch, CA lab-ca" in "\n".join(I.ipsec_rows("tun7", br,
                                                                state)),
      "a certificate tunnel")
check(I.encryption_row(hub, state, "tun0").endswith("AES_GCM_16-256"),
      "encryption: what was agreed")
check("none agreed yet (aes256gcm16 first)" in I.encryption_row(hub, {},
                                                                 "tun0"),
      "or what will be proposed")
srows = I.summary_rows({"tun0": hub, "tun7": br, "tun9": {"mode": "gre"}},
                       state)
s = "\n".join(srows)
check(all(len(r) <= 79 for r in srows), "summary_rows fit 79 columns")
check("2 SAs in the dataplane" in s and "tun0" in s and "tun7" in s and
      "tun9" not in s, "the daemon, and each protected tunnel")
check("unattributed" in s, "a failure no tunnel could be named for")
check("no tunnel is protected" in "\n".join(I.summary_rows({}, state)),
      "none")
check("IKE daemon: gone" in "\n".join(I.summary_rows({}, {}, "gone")),
      "a daemon that is not there")

print()
print("ALL TESTS PASSED" if not fail else f"{fail} FAILURES")
sys.exit(1 if fail else 0)
