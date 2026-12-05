#!/usr/bin/env python3
"""
A branch's WAN links (#631): the pure half - the lease as VPP's client
prints it, the routes and resolvers that follow from it, what `show log`
says, which tunnel must follow its source - and the configuration's
statements for both, each driven with input built by hand.

Every box was watched red against a mutation of the rule it reads, named
beside it, before the mutation was taken back out.
"""
import json
import os
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "src", "prismash"))
import wan as W  # noqa: E402
import config as C  # noqa: E402
import ipsec as I  # noqa: E402

fail = 0


def check(cond, msg):
    global fail
    if cond:
        print(f"  [ ok ] {msg}")
    else:
        print(f"  FAIL: {msg}")
        fail += 1


# What VPP 26.06 printed in the measurement (docs/sdwan.md 2.3), two
# clients, one bound and one asking, a second resolver added by hand.
SHOW = """\
[0] host-w1 state DHCP_BOUND installed 1 addr 192.0.2.200/24 gw 192.0.2.1 server 192.0.2.1 dns 192.0.2.1 dns 192.0.2.2
 lease: lifetime:120 renewal-interval:60 expires:189.91 (now:70.23)
 retry-count:0, next-xmt:129.91
 broadcast adjacency:4
[1] host-w2 state DHCP_DISCOVER installed 0 no address
 lease: lifetime:120 renewal-interval:0 expires:185.92 (now:186.75)
 retry-count:1, next-xmt:186.92
"""

print("=== parse_clients ===")
# Mutations shown red: expires_in taken from `expires` alone (189), the
# second resolver dropped (one `dns` kept), DHCP_ prefix left on the state.
L = W.parse_clients(SHOW)
check(set(L) == {"host-w1", "host-w2"}, "a client per interface")
w1 = L["host-w1"]
check(w1["state"] == "bound" and w1["address"] == "192.0.2.200/24"
      and w1["router"] == "192.0.2.1" and w1["server"] == "192.0.2.1",
      "the bound lease: address, router, server")
check(w1["dns"] == ["192.0.2.1", "192.0.2.2"], "every resolver, in order")
check(w1["lifetime"] == 120 and w1["renewal"] == 60
      and w1["expires_in"] == 119, "the times, by the dataplane's clock")
w2 = L["host-w2"]
check(w2["state"] == "discover" and w2["address"] == ""
      and w2["expires_in"] == 0, "the one asking holds nothing")
check(W.parse_clients("") == {} and W.parse_clients(None) == {},
      "nothing printed, no client")
check(W.parse_clients("[0] a state DHCP_BOUND installed 1 addr 1.2.3.4/8 "
                      "gw 0.0.0.0 server 1.2.3.1")["a"]["router"] == "",
      "a lease with no router has none")
check(W.parse_clients("[0] a state DHCP_REQUEST installed 0 addr "
                      "1.2.3.4/8")["a"]["address"] == "",
      "an address not installed is not held")
check(W.bound(L) == {"host-w1": w1}, "bound: only what holds an address")

print("\n=== route_lines, lease_routes_in, strip_lease_routes, carry ===")
# Mutations shown red: the interface left out of the route, the default
# distance used for a stated one, a lease in a table with no VRF routed in
# the default table.
leases = {"w1": {"address": "192.0.2.100/24", "router": "192.0.2.1"},
          "w2": {"address": "198.51.100.5/24", "router": "198.51.100.1"},
          "w3": {"address": "203.0.113.9/24", "router": "203.0.113.1"},
          "w4": {"address": "", "router": ""},
          "w5": {"address": "10.9.0.2/24", "router": "10.9.0.1"}}
dhcp = {"w1": 10, "w2": 0, "w3": 0, "w4": 5, "w5": 0}
r = W.route_lines(leases, dhcp, {"w1": "wan1", "w2": "wan2", "w3": "w3",
                                 "w5": "w5"},
                  {"w3": 7, "w5": 9}, {7: "red"}, 254)
tag = W.DHCP_ROUTE_TAG
check(r[""] == [f"ip route 0.0.0.0/0 192.0.2.1 wan1 tag {tag} 10",
                f"ip route 0.0.0.0/0 198.51.100.1 wan2 tag {tag} 254"],
      "the default table's: through each Linux end, at each distance")
check(r["red"] == [f"ip route 0.0.0.0/0 203.0.113.1 w3 tag {tag} 254"],
      "a lease in a VRF is routed in that VRF")
check(set(r) == {"", "red"}, "no route without a lease, nor in a table "
      "FRR has no VRF for")
check(W.route_lines(leases, {}, {"w1": "wan1"}, {}, {}, 254) == {},
      "an interface no longer configured for DHCP gets none")
check(W.route_lines(leases, dhcp, {}, {}, {}, 254) == {},
      "nor one with no Linux end FRR could name")
frr = ["frr defaults traditional",
       f"ip route 0.0.0.0/0 192.0.2.1 wan1 tag {tag} 10",
       "ip route 10.0.0.0/8 192.0.2.9",
       "ip route 10.1.0.0/16 192.0.2.9 tag 7 20",
       "!", "vrf red", f" ip route 0.0.0.0/0 203.0.113.1 w3 tag {tag} 254",
       "exit-vrf", "!", "vrf blue", " ip route 1.0.0.0/8 Null0",
       f" ip route 0.0.0.0/0 9.9.9.1 w9 tag {tag} 254", "exit-vrf", "!"]
have = W.lease_routes_in(frr)
check(have == {"": [f"ip route 0.0.0.0/0 192.0.2.1 wan1 tag {tag} 10"],
               "red": [f"ip route 0.0.0.0/0 203.0.113.1 w3 tag {tag} 254"],
               "blue": [f"ip route 0.0.0.0/0 9.9.9.1 w9 tag {tag} 254"]},
      "lease_routes_in: by the tag, each under its VRF")
kept = W.strip_lease_routes(frr)
check(f"tag {tag}" not in " ".join(kept)
      and "ip route 10.1.0.0/16 192.0.2.9 tag 7 20" in kept
      and "ip route 10.0.0.0/8 192.0.2.9" in kept,
      "strip_lease_routes: the leases' out, the operator's kept, tag and all")
check("vrf red" not in kept and "vrf blue" in kept
      and " ip route 1.0.0.0/8 Null0" in kept,
      "and a VRF block the leases alone made is gone, another kept")
out = W.carry(["ip route 10.0.0.0/8 192.0.2.9", "vrf blue",
               " ip route 1.0.0.0/8 Null0", "exit-vrf"],
              {"": ["ip route A"], "blue": ["ip route B"],
               "red": ["ip route C"]})
check(out == ["ip route 10.0.0.0/8 192.0.2.9", "vrf blue",
              " ip route 1.0.0.0/8 Null0", " ip route B", "exit-vrf",
              "vrf red", " ip route C", "exit-vrf", "ip route A"],
      "carry: into a VRF's own block when there is one, else a new block")

check(W._is_lease_route(f"ip route 0.0.0.0/0 1.1.1.1 w tag {tag} 9")
      and not W._is_lease_route("ip route 0.0.0.0/0 1.1.1.1 tag 9")
      and not W._is_lease_route(f"ipv6 route ::/0 x tag {tag}")
      and not W._is_lease_route("ip route 1.0.0.0/8 1.1.1.1 tag"),
      "_is_lease_route: an ip route with the tag, and only that")

print("\n=== route_changes ===")
# Mutation shown red: additions before removals.
ch = W.route_changes({"": ["ip route X 1"], "red": ["ip route Y 2"]},
                     {"": ["ip route X 2"], "red": ["ip route Y 2"]})
check(ch == [["no ip route X 1"], ["ip route X 2"]],
      "a route that changed: the old one first taken away")
check(W.route_changes({}, {"red": ["ip route Z"]})
      == [["vrf red", "ip route Z", "exit-vrf"]], "in its VRF")
check(W.route_changes({"": ["a"]}, {"": ["a"]}) == [], "nothing to do")

print("\n=== dns_servers, resolv_text ===")
# Mutation shown red: the highest distance preferred.
ls = {"w1": {"address": "1.1.1.2/24", "dns": ["192.0.2.53"]},
      "w2": {"address": "2.2.2.2/24", "dns": ["198.51.100.53", "0.0.0.0",
                                              "8.8.8.8", "9.9.9.9", "1.1.1.1"]},
      "w3": {"address": "", "dns": ["3.3.3.3"]}}
check(W.dns_servers(ls, {"w1": 10, "w2": 20, "w3": 1}, 254)
      == ("w1", ["192.0.2.53"]), "the preferred lease's resolvers")
check(W.dns_servers(ls, {"w2": 0}, 254)
      == ("w2", ["198.51.100.53", "8.8.8.8", "9.9.9.9"]),
      "an unspecified one dropped, at most three")
check(W.dns_servers(ls, {"w1": 0, "w2": 0}, 254)[0] == "w1",
      "two at one distance: the name decides")
check(W.dns_servers(ls, {}, 254) == ("", []), "none configured, none")
check(W._addr("192.0.2.1") and not W._addr("224.0.0.1")
      and not W._addr("x"), "_addr: a unicast address")
t = W.resolv_text("w1", ["192.0.2.53"])
check(t.startswith("# Written by Prisma Routing from the DHCP lease on w1.")
      and t.endswith("nameserver 192.0.2.53\n"), "resolv_text")
check(W.resolv_text("w1", ["1.1.1.1"], True).startswith(
    "# Written by Prisma Routing from the PPPoE session on w1."),
    "resolv_text: a session's (#643)")
# A lease's candidates and a session's, one choice (#643). Mutation shown
# red: the leases' candidates only.
lc = W.lease_resolvers(ls, {"w1": 10, "w2": 20}, 254)
check(lc == [(10, "w1", ["192.0.2.53"]),
             (20, "w2", ["198.51.100.53", "0.0.0.0", "8.8.8.8", "9.9.9.9",
                         "1.1.1.1"])], "lease_resolvers")
check(W.preferred_resolvers(lc + [(5, "ens19", ["100.64.0.53"])])
      == ("ens19", ["100.64.0.53"]), "a session at 5 beats a lease at 10")
check(W.preferred_resolvers([(5, "x", ["x"])]) == ("", []),
      "no address among them: none")

print("\n=== lease_events, settle_events, event_text ===")
# Mutations shown red: a lost lease said as a change; a loss said at once;
# a lease taken after the hold said as a change.
b = {"w1": {"address": "", "router": "", "server": ""},
     "w2": {"address": "1.1.1.2/24", "router": "1.1.1.1", "server": "1.1.1.1"},
     "w3": {"address": "2.2.2.2/24"}, "w4": {"address": "4.4.4.4/24"}}
a = {"w1": {"address": "5.5.5.5/24", "router": "5.5.5.1",
            "server": "5.5.5.1"},
     "w2": {"address": "1.1.1.9/24"}, "w3": {"address": ""},
     "w5": {"address": "6.6.6.6/24"}}
ev = W.lease_events(b, a)
check([(e["what"], e["iface"]) for e in ev]
      == [("taken", "w1"), ("changed", "w2"), ("lost", "w3")],
      "taken, changed, lost; a client added or removed says nothing")
said, held = W.settle_events({}, ev, 100)
check([e["what"] for e in said] == ["taken", "changed"]
      and held == {"w3": ["2.2.2.2/24", 100]}, "a loss is held, not said")
said, held = W.settle_events(held, [{"what": "taken", "iface": "w3",
                                     "old": "", "new": "2.2.2.9/24",
                                     "server": "s", "router": "r"}], 102)
check(said == [{"what": "changed", "iface": "w3", "old": "2.2.2.2/24",
                "new": "2.2.2.9/24", "server": "s", "router": "r"}]
      and held == {}, "and a lease taken within the hold is one change")
said, held = W.settle_events({"w3": ["2.2.2.2/24", 100]}, [], 109)
check(said == [] and held, "still held before LOSS_HOLD")
said, held = W.settle_events(held, [], 110)
check([(e["what"], e["old"]) for e in said] == [("lost", "2.2.2.2/24")]
      and held == {}, "said as a loss once LOSS_HOLD has passed")
said, _ = W.settle_events({"w3": ["2.2.2.2/24", 100]},
                          [{"what": "taken", "iface": "w3", "old": "",
                            "new": "2.2.2.9/24", "server": "", "router": ""}],
                          200)
check(said[0]["what"] == "changed", "a taken lease ends the hold whenever "
      "it comes, the loss never said")
check(W.event_text(ev[0]) == ("info", "DHCP: w1 leased 5.5.5.5/24 from "
                              "5.5.5.1, router 5.5.5.1")
      and W.event_text(ev[1])[1].endswith("from 1.1.1.2/24 to 1.1.1.9/24")
      and W.event_text(ev[2]) == ("warning", "DHCP: w3 lost its lease on "
                                  "2.2.2.2/24; its default route is gone"),
      "event_text: a sentence each, its severity")

print("\n=== follow_needed, follow_trigger ===")
# Mutations shown red: a tunnel followed to nothing when its interface has
# no address, and a trigger on every tick.
tuns = {"tun0": {"mode": "gre", "source": "0.0.0.0",
                 "destination": "203.0.113.2"},
        "tun1": {"mode": "gre", "source": "192.0.2.100",
                 "destination": "203.0.113.2"},
        "tun2": {"mode": "gre", "source": "192.0.2.100",
                 "destination": "203.0.113.2"}}
addrs = {"w1": ["192.0.2.120/24", "fe80::1/64"], "w2": []}
need = W.follow_needed({"tun0": "w1", "tun1": "w1", "tun2": "w2",
                        "tun9": "w1"}, tuns, addrs)
check(need == {"tun0": ("w1", "192.0.2.120"), "tun1": ("w1", "192.0.2.120")},
      "follow_needed: what moved, not what has nothing to move to")
go, st = W.follow_trigger({}, addrs, {"tun0": "w1"}, 100)
check(go and st["addrs"] == {"w1": ["192.0.2.120/24", "fe80::1/64"]},
      "follow_trigger: the first reading runs it")
go2, st2 = W.follow_trigger(st, addrs, {"tun0": "w1"}, 101)
check(not go2, "the same reading does not")
go3, _ = W.follow_trigger(st2, {"w1": ["192.0.2.121/24"]}, {"tun0": "w1"},
                          102)
check(go3, "an address that changed does")
st2.update(failed=True, at=100)
check(not W.follow_trigger(st2, addrs, {"tun0": "w1"}, 105)[0]
      and W.follow_trigger(st2, addrs, {"tun0": "w1"}, 111)[0],
      "a failed run again after FOLLOW_RETRY, not before")
check(not W.follow_trigger({}, addrs, {}, 1)[0], "nothing to follow")

print("\n=== read_wan, wan_text ===")
# Mutation shown red: table 0 written into the file.
d = tempfile.mkdtemp(prefix="test-wan-")
p = os.path.join(d, "wan.json")
with open(p, "w") as f:
    f.write(W.wan_text({"w1": 10, "w2": 0}, {"tun0": "w1"},
                       {"w1": 0, "w2": 7, "x": 9}, {7: "red"}))
got = W.read_wan(p)
check(got == {"dhcp": {"w1": 10, "w2": 0}, "sources": {"tun0": "w1"},
              "tables": {"w2": 7}, "vrf_names": {7: "red"}, "pppoe": {},
              "destinations": {}},
      "what is written is what is read; table 0 and a stranger left out")
check(W.read_wan(os.path.join(d, "none")) == {"dhcp": {}, "sources": {},
                                               "tables": {}, "vrf_names": {},
                                               "pppoe": {}, "destinations": {}},
      "no file, nothing")
with open(p, "w") as f:
    f.write(W.wan_text({}, {}, pppoe={"ens19": 10, "ens20": 0}))
check(W.read_wan(p)["pppoe"] == {"ens19": 10, "ens20": 0},
      "the WANs that dial by PPPoE (#643), with their distances")
with open(p, "w") as f:
    f.write("[1, 2]")
check(W.read_wan(p)["dhcp"] == {}, "a file that is not ours, nothing")
json.loads(W.wan_text({}, {}))

with open(p, "w") as f:
    f.write(W.wan_text({}, {"tun1": "w2"}, destinations={"tun1": "198.18.2.2"}))
check(W.read_wan(p)["destinations"] == {"tun1": "198.18.2.2"},
      "each tunnel's far end (#646)")

print("\n=== pin_lines (#646) ===")
# Mutations shown red: the far end left to the default (no line); the same
# far end pinned to two WANs (ECMP across them); `onlink` before the tag,
# which is not FRR's order and would be taken away and given again on
# every pass.
T = W.DHCP_ROUTE_TAG
LEASES = {"ens4": {"state": "BOUND", "address": "198.18.4.50/24",
                   "router": "198.18.4.1"}}
r = W.pin_lines({"tun0": "ens3", "tun1": "ens4"},
                {"tun0": "198.18.1.2", "tun1": "198.18.2.2"},
                LEASES, {"ens4": 20},
                {"ens3": (10, "198.18.3.1", "pppoe-client0")},
                {"ens3": "ens3", "ens4": "ens4"}, 254)
check(r == [f"ip route 198.18.1.2/32 198.18.3.1 pppoe-client0 tag {T} 10 "
             "onlink",
            f"ip route 198.18.2.2/32 198.18.4.1 ens4 tag {T} 20"],
      f"each far end out of its own WAN, in FRR's order: {r}")
check(W.pin_lines({"tun1": "ens4"}, {"tun1": "198.18.2.2"}, {}, {"ens4": 20},
                  {}, {"ens4": "ens4"}, 254) == [],
      "no lease yet: no route, the default carries it until there is one")
check(W.pin_lines({"tun0": "ens3", "tun1": "ens4"},
                  {"tun0": "198.18.2.2", "tun1": "198.18.2.2"},
                  LEASES, {"ens4": 0},
                  {"ens3": (10, "198.18.3.1", "pppoe-client0")},
                  {"ens3": "ens3", "ens4": "ens4"}, 254)
      == [f"ip route 198.18.2.2/32 198.18.3.1 pppoe-client0 tag {T} 10 "
          "onlink"],
      "a far end two tunnels share: the first tunnel's WAN, once")
check(W.pin_lines({"tun2": "ens3"}, {"tun2": "198.18.1.2"}, {}, {},
                  {}, {"ens3": "ens3"}, 254) == [],
      "a WAN with a typed address: the operator's routing, not pinned here")

print("\n=== route_tag_refusal ===")
check(W.route_tag_refusal([f"ip route 1.0.0.0/8 2.2.2.2 tag {tag}"])[0]
      == f"a route with tag {tag}", "an operator's route with the tag")
check(W.route_tag_refusal(["ip route 1.0.0.0/8 2.2.2.2 tag 5"]) is None,
      "any other tag is the operator's")

print("\n=== config: the DHCP statements ===")
# Mutations shown red: the distance taken on an interface with no lease,
# the default distance written out, `no ipv4 address dhcp` leaving the
# distance behind.
check(C.is_dhcp_statement(["ipv4", "address", "dhcp"])
      and C.is_dhcp_statement(["no", "dhcp", "default-route"])
      and not C.is_dhcp_statement(["ipv4", "address", "10.0.0.1/24"]),
      "is_dhcp_statement")
dd = {}
check(C.dhcp_statement(dd, "w1", ["dhcp", "default-route", "distance", "5"])
      .startswith("dhcp default-route distance: this interface takes no"),
      "a distance before the lease is refused")
check(C.dhcp_statement(dd, "w1", ["ipv4", "address", "dhcp"]) == ""
      and dd == {"w1": 0}, "ipv4 address dhcp")
check(C.dhcp_statement(dd, "w1", ["dhcp", "default-route", "distance",
                                  "5"]) == "" and dd["w1"] == 5,
      "then its distance")
check(C.dhcp_statement(dd, "w1", ["dhcp", "default-route", "distance",
                                  "254"]) == "" and dd["w1"] == 0,
      "the default is no statement")
for bad in (["dhcp", "default-route", "distance", "0"],
            ["dhcp", "default-route", "distance", "256"],
            ["dhcp", "default-route"], ["dhcp", "sideways"],
            ["ipv4", "address", "dhcp", "now"]):
    check(C.dhcp_statement(dict(dd), "w1", bad).startswith("expected: "),
          f"refused: {' '.join(bad)}")
dd["w1"] = 5
check(C.dhcp_statement(dd, "w1", ["no", "dhcp", "default-route",
                                  "distance"]) == "" and dd["w1"] == 0,
      "no dhcp default-route distance")
check(C.dhcp_lines({"w1": 7}, "w1") == [" ipv4 address dhcp",
                                        " dhcp default-route distance 7"]
      and C.dhcp_lines({"w1": 0}, "w1") == [" ipv4 address dhcp"]
      and C.dhcp_lines({}, "w1") == [], "dhcp_lines")
check(C.dhcp_statement(dd, "w1", ["no", "ipv4", "address", "dhcp"]) == ""
      and dd == {}, "no ipv4 address dhcp takes both")
check(C.dhcp_distance({"a": 7, "b": 0}, "a") == 7
      and C.dhcp_distance({"a": 7, "b": 0}, "b") == 254, "dhcp_distance")
cfg = C.Config.parse("""interface w1
 ipv4 address dhcp
 dhcp default-route distance 10
 exit
interface w2
 ipv4 address dhcp
 ipv4 address 10.0.0.1/24
 exit
interface loop0
 ipv4 address dhcp
 exit
interface tun0
 tunnel mode gre
 tunnel source w1
 tunnel destination 203.0.113.2
 exit
interface tun1
 tunnel mode gre
 tunnel source w9
 tunnel destination 203.0.113.2
 exit
interface tun2
 tunnel mode ipip
 tunnel source w3
 tunnel destination 203.0.113.2
 exit
interface w3
 description no address
 exit
""")
check(not cfg.unknown and cfg.dhcp == {"w1": 10, "w2": 0, "loop0": 0},
      "a file reads the statements")
check("w1" in cfg.interface_names(), "a DHCP-only interface is one")
errs = C.dhcp_errors(cfg)
check([e[0] for e in errs] == [
    "interface loop0: ipv4 address dhcp on a loopback",
    "an IPv4 address both leased and typed"]
    and errs[1][1].startswith("w2: ipv4 address dhcp and ipv4 address "
                              "10.0.0.1/24;"),
    "dhcp_errors: no link to ask on; leased and typed")
serr = C.tunnel_source_errors(cfg)
check([e[0] for e in serr] == [
    "interface tun1: its source is not configured",
    "interface tun2: its source has no address"]
    and serr[0][1].startswith("w9: ") and serr[1][1].startswith("w3 has none"),
    "tunnel_source_errors: an interface not here, one with no address")
text = cfg.text()
check(" ipv4 address dhcp\n dhcp default-route distance 10" in text
      and " tunnel source w1" in text, "and writes them back")

print("\n=== config: a tunnel's source that follows an interface ===")
# Mutations shown red: a prefix taken as an interface's name, a tunnel as
# a source, source_if kept in tunnel_dataplane.
t = C.new_tunnel()
check(C.tunnel_statement(t, ["tunnel", "source", "Gi0/12/0.100"]) == ""
      and t["source_if"] == "Gi0/12/0.100" and t["source"] == "",
      "tunnel source <interface>")
check(C.tunnel_statement(t, ["tunnel", "source", "192.0.2.1"]) == ""
      and t["source_if"] == "" and t["source"] == "192.0.2.1",
      "an address takes the interface's place")
check(C.tunnel_statement(t, ["tunnel", "source", "tun3"])
      .startswith("tunnel source tun3: a tunnel's source is a port"),
      "never another tunnel")
check(C.tunnel_statement(t, ["tunnel", "source", "10.0.0.0/8"])
      .startswith("expected: tunnel source <address|interface>: a prefix"),
      "nor a prefix")
check(C.tunnel_statement(t, ["tunnel", "source", "224.0.0.5"])
      .startswith("expected: tunnel source <address|interface>, one unicast"),
      "nor an address that is no source")
C.tunnel_statement(t, ["tunnel", "source", "w1"])
check(C.tunnel_statement(t, ["no", "tunnel", "source"]) == ""
      and t["source_if"] == "" and t["source"] == "", "no tunnel source")
check(C.tunnel_source_if_error("ens19") is None
      and C.tunnel_source_if_error("<x>") is not None
      and C.tunnel_source_if_error("x" * 65) is not None,
      "tunnel_source_if_error")
tt = dict(C.new_tunnel(), mode="gre", source_if="w1",
          destination="2001:db8::2")
check(C.tunnel_has_source(tt) and not C.tunnel_has_source(C.new_tunnel()),
      "tunnel_has_source")
check(C.tunnel_error(tt) is None, "tunnel_error: a source to follow is one")
check(C.tunnel_lines(tt)[1] == " tunnel source w1", "tunnel_lines")
check(C.tunnel_overhead(tt) == 44, "tunnel_overhead: the destination's "
      "family until it resolves")
check("source_if" not in C.tunnel_dataplane(tt), "tunnel_dataplane: not "
      "the dataplane's")
check(C.tunnel_source_held(None, tt), "tunnel_source_held: followed")
check(C.tunnel_sources({"tun0": tt, "tun1": C.new_tunnel()})
      == {"tun0": "w1"}, "tunnel_sources")
# #646: an IPv4 far end of a tunnel that follows a WAN; an IPv6 one (tt),
# a typed source, and no destination are not pinned.
t4 = dict(tt, destination="198.18.2.2")
check(C.tunnel_destinations({"tun0": tt, "tun1": t4,
                             "tun2": dict(t4, source_if="", source="x"),
                             "tun3": dict(t4, destination="")})
      == {"tun1": "198.18.2.2"}, "tunnel_destinations")
check(C.tunnel_source_address(tt, ["192.0.2.1/24", "fe80::1/64",
                                   "2001:db8::1/64"]) == "2001:db8::1",
      "tunnel_source_address: the destination's family")
check(C.tunnel_source_address(dict(tt, destination=""),
                              ["fe80::1/64", "2001:db8::1/64",
                               "192.0.2.1/24"]) == "192.0.2.1",
      "IPv4 first with no destination, never link-local")
check(C.tunnel_source_address(tt, ["192.0.2.1/24"]) == "", "or nothing")
twins = C.tunnel_twins({"tun0": dict(tt), "tun1": dict(tt)})
check(twins == [("tun1", "tun0")], "tunnel_twins: by the interface while "
      "it has not resolved")
d1 = C.Config.parse("interface tun0\n tunnel mode gre\n tunnel source w1\n"
                    " tunnel destination 203.0.113.2\n exit\n"
                    "interface w1\n ipv4 address dhcp\n exit\n")
d2 = C.Config.parse("interface tun0\n tunnel mode gre\n tunnel source w1\n"
                    " tunnel destination 203.0.113.2\n exit\n"
                    "interface w1\n ipv4 address dhcp\n"
                    " dhcp default-route distance 9\n exit\n")
delta = C.Config().delta_to(d1)
check(delta["dhcp_add"] == {"w1": 0} and delta["dhcp_del"] == []
      and delta["dhcp_changed"] and delta["tunnel_sources_changed"],
      "delta_to: a client added, the sources changed")
delta = d1.delta_to(d2)
check(delta["dhcp_add"] == {} and delta["dhcp_changed"]
      and not delta["tunnel_sources_changed"], "a distance is no client")
d3 = C.Config.parse("interface w1\n vrf 7\n ipv4 address dhcp\n exit\n")
delta = d2.delta_to(d3)
check(delta["dhcp_del"] == ["w1"] and delta["dhcp_add"] == {"w1": 0},
      "a client whose interface moves table: off before, on after")

print("\n=== config: a source not resolved yet ===")
# Mutation shown red: one placeholder for every tunnel (the dataplane's -79).
check(C.unresolved_source("tun0") == "0.0.0.1"
      and C.unresolved_source("tun1") == "0.0.0.2"
      and C.unresolved_source("tun1023") == "0.0.4.0"
      and C.unresolved_source("tun2", True) == "100::3",
      "unresolved_source: one per tunnel, in 0.0.0.0/8 or 100::/64")
check(all(C.is_unresolved_source(a) for a in ("", "0.0.0.0", "0.0.4.0",
                                              "100::3", "x")),
      "is_unresolved_source: what unresolved_source makes, and no address")
check(not C.is_unresolved_source("192.0.2.1")
      and not C.is_unresolved_source("2001:db8::1")
      and not C.is_unresolved_source("100:0:0:1::1"),
      "and never a real source")

print("\n=== ipsec: local_addrs ===")
check(I.local_addrs({"source": "192.0.2.1"}) == "192.0.2.1"
      and I.local_addrs({"source": "0.0.0.0"}) == "%any"
      and I.local_addrs({"source": "0.0.0.4"}) == "%any"
      and I.local_addrs({"source": "100::1"}) == "%any"
      and I.local_addrs({}) == "%any", "an unresolved source is %any")

print()
print("ALL TESTS PASSED" if not fail else f"{fail} FAILURES")
sys.exit(1 if fail else 0)
