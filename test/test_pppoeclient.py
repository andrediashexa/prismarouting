#!/usr/bin/env python3
"""
A WAN that dials by PPPoE (#643): the pure half (src/prismash/pppoeclient.py)
- pppd's options and secrets, the plugin's screen, the container's states
read into a link, what the dataplane must be told, the routes, the
resolvers, what `show log` says and what `show pppoe client` prints - each
driven with input built by hand, and the statements of the configuration
(config.py) that make one.

Every box was watched red against a mutation of the rule it reads, named
beside it, before the mutation was taken back out.
"""
import json
import os
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "src", "prismash"))
import pppoeclient as P  # noqa: E402
import config as C  # noqa: E402

fail = 0


def check(cond, msg):
    global fail
    if cond:
        print(f"  [ ok ] {msg}")
    else:
        print(f"  FAIL: {msg}")
        fail += 1


print("=== the statements ===")
# Mutations shown red: `pppoe username` taken before `ipv4 address pppoe`;
# `no ipv4 address pppoe` leaving the credentials; a quote in a password.
cl = {}
check(C.is_pppoe_client_statement(["ipv4", "address", "pppoe"])
      and C.is_pppoe_client_statement(["no", "pppoe", "password"])
      and C.is_pppoe_client_statement(["pppoe", "username", "x"])
      and not C.is_pppoe_client_statement(["ipv4", "address", "dhcp"]),
      "is_pppoe_client_statement")
check("comes first" in C.pppoe_client_statement(
    cl, "w1", ["pppoe", "username", "bob"]),
    "pppoe username before ipv4 address pppoe is refused, saying so")
check(C.pppoe_client_statement(cl, "w1", ["ipv4", "address", "pppoe"]) == ""
      and cl == {"w1": C.new_pppoe_client()}, "ipv4 address pppoe: dials")
for w in (["pppoe", "username", "bob@isp"], ["pppoe", "password", "s3cr3t!"],
          ["pppoe", "service-name", "isp-1"],
          ["pppoe", "default-route", "distance", "10"]):
    check(C.pppoe_client_statement(cl, "w1", w) == "", " ".join(w))
check(cl["w1"] == {"user": "bob@isp", "password": "s3cr3t!",
                   "service": "isp-1", "distance": 10}, "all four kept")
check(C.pppoe_client_statement(cl, "w1", ["pppoe", "default-route",
                                          "distance", "254"]) == ""
      and cl["w1"]["distance"] == 0, "the default distance is no distance")
check(C.pppoe_client_statement(cl, "w1", ["pppoe", "password", 'a"b'])
      .startswith("a password is"), "a quote in a password is refused")
check(C.pppoe_client_statement(cl, "w1", ["pppoe", "password", "x" * 129])
      .startswith("a password is 1 to 128"), "and 129 characters")
check(C.pppoe_client_statement(cl, "w1", ["pppoe", "service-name", "a", "b"])
      .startswith("expected"), "two words are not a service name")
check(C.pppoe_client_statement(cl, "w1", ["pppoe", "service-name", "-x"])
      .startswith("a service name"), "nor a leading '-'")
check(C.pppoe_client_statement(cl, "w1", ["pppoe", "default-route",
                                          "distance", "0"])
      .startswith("expected"), "distance 0 is refused")
check(C.pppoe_client_statement(cl, "w1", ["pppoe", "mtu", "1"])
      .startswith("expected"), "a word it does not take")
check(C.pppoe_value_error("username", "bob") is None
      and C.pppoe_value_error("service-name", "isp") is None
      and C.pppoe_value_error("username", "") is not None,
      "pppoe_value_error")
check(C.pppoe_client_statement(cl, "w1", ["no", "pppoe", "service-name"])
      == "" and cl["w1"]["service"] == "", "no pppoe service-name")
check(C.pppoe_client_statement(cl, "w1", ["no", "pppoe", "default-route"])
      == "" and cl["w1"]["distance"] == 0, "no pppoe default-route")
lines = C.pppoe_client_lines({"w1": dict(cl["w1"], distance=10)}, "w1")
check(lines == [" ipv4 address pppoe", " pppoe username bob@isp",
                " pppoe password s3cr3t!",
                " pppoe default-route distance 10"]
      and C.pppoe_client_lines(cl, "w2") == [], "pppoe_client_lines")
check(C.pppoe_distance({"w1": {"distance": 10}}, "w1") == 10
      and C.pppoe_distance({"w1": {"distance": 0}}, "w1") == 254
      and C.pppoe_distance({}, "w9") == 254, "pppoe_distance")
C.pppoe_client_statement(cl, "w1", ["no", "ipv4", "address", "pppoe"])
check(cl == {}, "no ipv4 address pppoe takes every statement with it")

print("\n=== the file reads what the prompt takes, and back ===")
text = ("interface w1\n ipv4 address pppoe\n pppoe username bob\n"
        " pppoe password pw\n pppoe default-route distance 10\n exit\n"
        "pppoe\n interface w2\n exit\n")
c = C.Config.parse(text)
check(not c.unknown and c.pppoe_client["w1"]["user"] == "bob"
      and c.pppoe["interfaces"] == ["w2"],
      "a WAN's `pppoe ...` is the client's; the `pppoe` block the BNG's")
check(C.Config.parse(c.text()).pppoe_client == c.pppoe_client,
      "what is written reads back")
bad = C.Config.parse("interface w1\n pppoe username bob\n exit\n")
check(bad.unknown and "comes first" in bad.unknown[0][2],
      "a file refuses what the prompt refuses")

print("\n=== commit check ===")
# Mutation shown red: the BNG's access interface not compared.
c = C.Config.parse("interface w1\n ipv4 address pppoe\n"
                   " pppoe username bob\n exit\n"
                   "interface w2\n ipv4 address pppoe\n"
                   " pppoe username a\n pppoe password b\n"
                   " ipv4 address 192.0.2.1/24\n vrf 7\n exit\n"
                   "interface w3\n ipv4 address pppoe\n"
                   " pppoe password x\n exit\n"
                   "interface loop0\n ipv4 address pppoe\n exit\n"
                   "pppoe\n interface w2\n exit\n")
c.linux_names = {"w1": "w1"}
errs = C.pppoe_client_errors(c)
heads = [v for v, _ in errs]
check("ipv4 address pppoe on a loopback" in heads, "a loopback is refused")
check(heads.count("no pppoe password") == 1
      and heads.count("no pppoe username") == 1,
      "no password on w1, no username on w3 - said once each, and nothing "
      "more of a loopback")
check("two ways to the same IPv4 address" in heads, "typed and dialled")
check("a WAN that is also a PPPoE access interface" in heads,
      "the BNG's access interface")
check("a WAN with no Linux pair" in heads, "no Linux pair")
check("a PPPoE WAN in a VRF" in heads, "in a VRF")
ok = C.Config.parse("interface w1\n ipv4 address pppoe\n"
                    " pppoe username bob\n pppoe password pw\n exit\n")
ok.linux_names = {"w1": "w1"}
check(C.pppoe_client_errors(ok) == [], "a WAN as it should be: nothing")
check(all(len(v) <= 79 for v, _ in errs), "every verdict fits 79 columns")
t = C.Config.parse("interface w1\n ipv4 address pppoe\n exit\n"
                   "interface tun0\n tunnel mode wireguard\n"
                   " tunnel source w1\n exit\n")
check(C.tunnel_source_errors(t) == [], "a tunnel's source may follow it")

print("\n=== delta ===")
d0, d1 = C.Config(), C.Config.parse(
    "interface w1\n ipv4 address pppoe\n pppoe username a\n exit\n")
dl = d0.delta_to(d1)
check(dl["pppoe_client_add"] == ["w1"] and dl["pppoe_client_changed"]
      and not dl["pppoe_client_del"], "a WAN that dials: added")
d2 = C.Config.parse("interface w1\n ipv4 address pppoe\n"
                    " pppoe username b\n exit\n")
dl = d1.delta_to(d2)
check(dl["pppoe_client_add"] == [] and dl["pppoe_client_changed"],
      "a username changed: the interface stays")
dl = d2.delta_to(d0)
check(dl["pppoe_client_del"] == ["w1"], "and removed")
check(not d1.delta_to(d1)["pppoe_client_changed"], "nothing: nothing")

print("\n=== options_text, secrets_text, record ===")
# Mutation shown red: the password written into the options.
o = P.options_text("w1", "ens19", {"user": "bob", "password": "pw",
                                   "service": "isp"})
check("nic-ens19" in o and 'user "bob"' in o and "pw" not in o
      and "rp_pppoe_service isp" in o and "persist" in o
      and "nodefaultroute" in o and "usepeerdns" in o and "mtu 1492" in o,
      "options: the pair, the user, no password, never a default route")
check("rp_pppoe_service" not in P.options_text("w1", "ens19", {"user": "b"}),
      "no service: none asked for")
s = P.secrets_text({"w1": {"user": "bob", "password": "pw"},
                    "w2": {"user": "bob", "password": "other"},
                    "w3": {"user": "", "password": "x"}})
check(s.splitlines()[1:] == ['"bob" * "pw" *'],
      "secrets: one line a username, quoted; no line with no user")
d = tempfile.mkdtemp(prefix="test-pppoe-")
rp = os.path.join(d, "r.json")
with open(rp, "w") as f:
    f.write(P.record_text({"w1": {"user": "b", "password": "p",
                                  "service": "", "distance": 10}}))
check(P.read_record(rp) == {"w1": {"user": "b", "password": "p",
                                   "service": "", "distance": 10}},
      "record: written and read back")
check(P.read_record(os.path.join(d, "none")) == {}, "no record, nothing")
with open(rp, "w") as f:
    f.write("[1]")
check(P.read_record(rp) == {}, "a record that is not ours, nothing")
check(P.is_session_ifname("pppoe-client0")
      and not P.is_session_ifname("pppoe-clientx")
      and not P.is_session_ifname("ens19"), "is_session_ifname")

print("\n=== parse_show ===")
SHOW = ("pppoe-client0 wan host-w pair tap1 up\n"
        "  session 7 peer 02:fe:4c:1a:2b:3c\n"
        "pppoe-client1 wan ens20.100 pair tap4 down\n")
got = P.parse_show(SHOW)
check(got == {"host-w": {"ifname": "pppoe-client0", "pair": "tap1",
                         "up": True, "session": 7,
                         "peer": "02:fe:4c:1a:2b:3c"},
              "ens20.100": {"ifname": "pppoe-client1", "pair": "tap4",
                            "up": False, "session": 0, "peer": ""}},
      "the plugin's screen, both rows")
check(P.parse_show("pppoe-client: none") == {}, "none")

print("\n=== merge_state ===")
# Mutations shown red: an ipcp of the PREVIOUS pppd believed; a stale
# state believed.
st = {"pid": 40, "phase": "dialling", "session": 7,
      "concentrator": "02:fe:4c:1a:2b:3c", "written": 1000}
ip = {"up": True, "pid": 40, "local": "100.64.0.10", "remote": "100.64.0.1",
      "dns": ["192.0.2.53", "x"], "ifname": "ppp0", "at": 990}
m = P.merge_state(st, ip, 1001)
check(m["phase"] == "up" and m["session"] == 7 and m["local"] ==
      "100.64.0.10" and m["dns"] == ["192.0.2.53"] and m["since"] == 990,
      "up: the session, the address, the resolvers")
check(P.merge_state(st, dict(ip, pid=39), 1001)["phase"] == "dialling",
      "another pppd's ip-up is not this one's")
check(P.merge_state(dict(st, session=0), ip, 1001)["phase"] == "dialling",
      "nor up before the session's id is known")
check(P.merge_state(st, dict(ip, up=False), 1001)["phase"] == "dialling",
      "ip-down: dialling")
check(P.merge_state(dict(st, phase="failed", reason="PAP authentication "
                         "failed", reason_at=999), {}, 1001)["phase"]
      == "failed", "failed")
check(P.merge_state(st, ip, 1000 + P.STALE + 1)["phase"] == "unknown",
      "a state nobody rewrote: unknown")
check(P.merge_state(dict(st, pid=0), {}, 1001)["phase"] == "stopped",
      "no pppd: stopped")
check(P.merge_state({}, {}, 1)["phase"] == "unknown", "nothing: unknown")
check(P.merge_state(dict(st, written="x"), ip, 1)["phase"] == "unknown",
      "a time that is not one")

print("\n=== sync_actions ===")
# Mutations shown red: the address added before the old one is taken off;
# a session given again at every pass.
link = P.merge_state(st, ip, 1001)
dp = {"w1": {"ifname": "pppoe-client0", "pair": "tap1", "up": False,
             "session": 0, "peer": ""}}
acts = P.sync_actions(["w1"], {"w1": link}, dp,
                      {"pppoe-client0": ["100.64.0.9/32", "fe80::1/64"]})
check(acts == [("admin", "w1", "pppoe-client0", True),
               ("up", "w1", "pppoe-client0", 7, "02:fe:4c:1a:2b:3c"),
               ("addr_del", "w1", "pppoe-client0", "100.64.0.9/32"),
               ("addr_add", "w1", "pppoe-client0", "100.64.0.10/32")],
      f"up: the session, the old address off, the new on: {acts}")
dp["w1"].update(up=True, session=7, peer="02:fe:4c:1a:2b:3c")
check(P.sync_actions(["w1"], {"w1": link}, dp,
                     {"pppoe-client0": ["100.64.0.10/32"]}) == [],
      "held already: nothing")
check(P.sync_actions(["w1"], {"w1": dict(link, session=8)}, dp,
                     {"pppoe-client0": ["100.64.0.10/32"]})[1][0] == "up",
      "a redial the reading did not see: the session given again")
check(P.sync_actions(["w1"], {"w1": dict(link, phase="dialling")}, dp,
                     {"pppoe-client0": ["100.64.0.10/32"]})
      == [("down", "w1", "pppoe-client0"),
          ("admin", "w1", "pppoe-client0", False),
          ("addr_del", "w1", "pppoe-client0", "100.64.0.10/32")],
      "down: the session (its routes flushed), the interface, the address")
check(P.sync_actions(["w2"], {"w2": link}, dp, {}) == [],
      "a WAN with no interface yet is the commit's")

print("\n=== config_names, files_disagree (#645) ===")
import tempfile as _tf
_cd = _tf.mkdtemp()
for _n in ("ens3.options", ".hidden.options", "pap-secrets"):
    open(os.path.join(_cd, _n), "w").close()
check(P.config_names(_cd) == [".hidden.options", "ens3.options",
                              "pap-secrets"], "the directory, listed")
check(P.config_names(_cd + "/absent") == [], "no directory: nothing")
# Mutation shown red: comparing names with the .options suffix on.
check(P.files_disagree(P.config_names(_cd), {"ens3": {}}) is False,
      "the files are the configuration's: nothing to do at boot")
check(P.files_disagree(P.config_names(_cd), {}) is True,
      "a commit never saved left files behind: reconciled at boot")
check(P.files_disagree([], {"ens3": {}}) is True,
      "a configuration that dials with no files: written at boot")
check(P.files_disagree([], {}) is False, "neither: nothing")

print("\n=== route_lines, resolvers ===")
PEER = {"w1": "100.64.0.1"}
r = P.route_lines(dp, {"pppoe-client0": ["100.64.0.10/32"]}, {"w1": 10},
                  {"pppoe-client0": "pppoe-client0"}, 3631631631, 254, PEER)
# #645: through the peer, onlink. Mutation shown red: the interface route
# 0.157.5 gave, which VPP made an ATTACHED default with a drop beside it.
check(r == {"": ["ip route 0.0.0.0/0 100.64.0.1 pppoe-client0 "
                 "tag 3631631631 10 onlink"]},
      f"a route through the concentrator, onlink, at the distance: {r}")
check(P.route_lines(dp, {}, {"w1": 0}, {"pppoe-client0": "pppoe-client0"},
                    1, 254, PEER) == {}, "no address: no route")
check(P.route_lines(dict(w1=dict(dp["w1"], up=False)),
                    {"pppoe-client0": ["100.64.0.10/32"]}, {"w1": 0},
                    {"pppoe-client0": "pppoe-client0"}, 1, 254, PEER) == {},
      "no session: no route")
check(P.route_lines(dp, {"pppoe-client0": ["100.64.0.10/32"]}, {"w1": 0},
                    {"pppoe-client0": "x0"}, 1, 254, PEER)
      == {"": ["ip route 0.0.0.0/0 100.64.0.1 x0 tag 1 254 onlink"]},
      "the default distance")
check(P.route_lines(dp, {"pppoe-client0": ["100.64.0.10/32"]}, {"w1": 0},
                    {"pppoe-client0": "x0"}, 1, 254, {}) == {},
      "no concentrator address from IPCP: no route, rather than a guess")
check(P._host("100.64.0.1") and not P._host("0.0.0.0")
      and not P._host("2001:db8::1") and not P._host(None), "_host")
check(P.resolvers({"w1": link}, {"w1": 0}, 254)
      == [(254, "w1", ["192.0.2.53"])]
      and P.resolvers({"w1": dict(link, phase="dialling")}, {"w1": 0}, 254)
      == [], "resolvers: a session's that is up")

print("\n=== link_events, event_text ===")
# Mutation shown red: a refusal said again at every reading.
down = dict(link, phase="dialling")
ev = P.link_events({"w1": down}, {"w1": link})
check([e["what"] for e in ev] == ["up"], "a session up")
check(P.event_text(ev[0])[1].startswith("PPPoE: w1 dialled session 7 with "
                                        "02:fe:4c:1a:2b:3c, address "
                                        "100.64.0.10"), "said whole")
ev = P.link_events({"w1": link}, {"w1": down})
check([e["what"] for e in ev] == ["down"]
      and P.event_text(ev[0])[0] == "warning", "and down, a warning")
f1 = dict(down, phase="failed", reason="PAP authentication failed",
          reason_at=5)
ev = P.link_events({"w1": down}, {"w1": f1})
check([e["what"] for e in ev] == ["failed"]
      and P.event_text(ev[0])[1] == "PPPoE: w1 could not dial: PAP "
      "authentication failed", "a refusal, with pppd's reason")
check(P.link_events({"w1": f1}, {"w1": f1}) == [], "said once")
check([e["what"] for e in P.link_events({"w1": link}, {"w1": dict(
    f1, reason="Modem hangup")})] == ["down"],
      "a session that ended is a down, not a dial refused")
check([e["what"] for e in P.link_events({"w1": link}, {"w1": f1})]
      == ["down", "failed"],
      "but ended and refused in one reading is both: a wrong password")
check(P.link_events({"w1": f1}, {"w1": dict(f1, reason_at=10)}) != [],
      "and again when it happens again")
ev = P.link_events({"w1": link}, {"w1": dict(link, local="100.64.0.11",
                                            session=9)})
check([e["what"] for e in ev] == ["changed"]
      and "address 100.64.0.10 to 100.64.0.11" in P.event_text(ev[0])[1],
      "a redial the reading did not see go down")

print("\n=== client_rows ===")
row = {"interface": "ens19", "state": "up", "session_id": 7,
       "concentrator": "02:fe:4c:1a:2b:3c", "address": "100.64.0.10",
       "peer": "100.64.0.1", "dns": ["192.0.2.53"], "uptime_seconds": 75,
       "session_interface": "pppoe-client0", "distance": 10,
       "preferred": True, "username": "bob", "service": "",
       "last_failure": "PAP authentication failed",
       "last_failure_seconds": 4000, "followed_by": ["tun0"]}
rows = P.client_rows(row)
check(rows[0] == "  ens19  up"
      and "    session       7, concentrator 02:fe:4c:1a:2b:3c" in rows
      and "    address       100.64.0.10, peer 100.64.0.1" in rows
      and "    interface     pppoe-client0, default route at distance 10, "
      "preferred" in rows
      and "    up for        1 min 15 s" in rows
      and "    last failure  PAP authentication failed, 1 h 6 min ago" in rows
      and "    followed by   tun0" in rows, f"up: {rows}")
rows = P.client_rows(dict(row, state="failed", preferred=False,
                          followed_by=[], last_failure_seconds=-1))
check(rows[0] == "  ens19  dialling: refused"
      and not any("session " in r for r in rows)
      and "    last failure  PAP authentication failed" in rows,
      f"refused: {rows}")
check(all(len(r) <= 79 for r in rows), "every row fits")
check(P.uptime_text(5) == "5 s" and P.uptime_text(90061) == "1 d 1 h",
      "uptime_text")

print()
print("ALL TESTS PASSED" if not fail else f"{fail} FAILURES")
sys.exit(1 if fail else 0)
