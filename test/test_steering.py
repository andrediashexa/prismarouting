#!/usr/bin/env python3
"""
Steering by prefix and DSCP (#642), src/prismash/steering.py: the
statements and the file's nesting, what commit check refuses, the plan of
tables, sessions and routes, the classifier's masks, the dataplane half
against a dataplane that answers as VPP 26.06 did in lab/sdwan-steer-study.sh
(build, teardown, read-back, the prober's reconcile), BFD, the Steerer and
the screens.
"""
import json
import os
import sys
import tempfile
from types import SimpleNamespace as NS

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "src", "prismash"))
import steering as S  # noqa: E402

fail = 0


def check(cond, msg):
    global fail
    if cond:
        print(f"  [ ok ] {msg}")
    else:
        print(f"  FAIL: {msg}")
        fail += 1


def staged(*lines):
    h = S.empty()
    for line in lines:
        why = S.stage(h, f"{S.HIERARCHY} {line}".split())
        assert why is None, (line, why)
    return h


class Dp:
    """A dataplane answering the messages steering sends, as VPP 26.06
    answered them in lab/sdwan-steer-study.sh: tables by id and family,
    routes as path lists (an identical path added twice is one), classifier
    tables by index with their sessions, and one input table per family on
    an interface."""

    def __init__(self, names=("ens20", "tun0", "tun1"), down=()):
        self.ifs = {n: i + 1 for i, n in enumerate(names)}
        self.down = set(down)
        self.tables = {(0, False), (0, True)}
        self.routes = {}
        self.classify = {}
        self.inacl = {}
        self.sent = []
        self.refuse = set()

    def _r(self, ok=True, **fields):
        return NS(state="ok" if ok else "refused", fields=fields,
                  reason="" if ok else "the dataplane refused it")

    def call(self, msg, a):
        self.sent.append(msg)
        if msg in self.refuse:
            return self._r(False)
        if msg == "ip_table_add_del":
            k = (a["table"]["table_id"], bool(a["table"]["is_ip6"]))
            if a["is_add"]:
                self.tables.add(k)
            else:
                self.tables.discard(k)
                for rk in [rk for rk in self.routes if rk[:2] == k]:
                    del self.routes[rk]
            return self._r()
        if msg == "ip_route_add_del":
            rt = a["route"]
            v6 = ":" in rt["prefix"]
            if (rt["table_id"], v6) not in self.tables:
                return self._r(False)
            k = (rt["table_id"], v6, rt["prefix"])
            have = self.routes.setdefault(k, [])
            key = lambda p: (p["sw_if_index"], p["table_id"])  # noqa: E731
            if not a["is_multipath"]:
                self.routes[k] = [dict(p) for p in rt["paths"]] \
                    if a["is_add"] else []
            elif a["is_add"]:
                for p in rt["paths"]:
                    if key(p) not in [key(x) for x in have]:
                        have.append(dict(p))
            else:
                gone = [key(p) for p in rt["paths"]]
                self.routes[k] = [x for x in have if key(x) not in gone]
            if not self.routes[k]:
                del self.routes[k]
            return self._r()
        if msg == "classify_add_del_table":
            if a["is_add"]:
                i = len(self.classify) + 100
                self.classify[i] = {"mask": a["mask"].hex(),
                                    "next": a["next_table_index"],
                                    "sessions": {}}
                return self._r(new_table_index=i)
            # classify_api.c looks at the mask's length before is_add (#745).
            if a["mask_len"] != a.get("match_n_vectors", 1) * 16:
                return self._r(False)
            return self._r(self.classify.pop(a["table_index"], None)
                           is not None)
        if msg == "classify_add_del_session":
            t = self.classify.get(a["table_index"])
            if t is None:
                return self._r(False)
            if a["is_add"]:
                t["sessions"][a["match"].hex()] = (a["action"],
                                                   a["metadata"])
            else:
                t["sessions"].pop(a["match"].hex(), None)
            return self._r()
        if msg == "input_acl_set_interface":
            cur = self.inacl.setdefault(a["sw_if_index"], {})
            for fam, f in (("4", "ip4_table_index"), ("6", "ip6_table_index")):
                if a[f] != S.NOT_SET:
                    if a["is_add"]:
                        # in_out_acl.c: ok over a table, and nothing changes
                        cur.setdefault(fam, a[f])
                    else:
                        cur.pop(fam, None)
            return self._r()
        if msg == "classify_table_by_interface":
            cur = self.inacl.get(a["sw_if_index"], {})
            return self._r(ip4_table_id=cur.get("4", S.NOT_SET),
                           ip6_table_id=cur.get("6", S.NOT_SET))
        raise AssertionError(msg)

    def dump(self, msg, a):
        self.sent.append(msg)
        if msg in self.refuse:
            return self._r(False)
        if msg == "sw_interface_dump":
            return self._r(rows=[{"interface_name": n, "sw_if_index": i,
                                  "flags": 0 if n in self.down else 3}
                                 for n, i in self.ifs.items()])
        if msg == "ip_table_dump":
            return self._r(rows=[{"table": {"table_id": t, "is_ip6": v6}}
                                 for t, v6 in sorted(self.tables)])
        if msg == "ip_route_dump":
            t = (a["table"]["table_id"], a["table"]["is_ip6"])
            return self._r(rows=[{"route": {"prefix": k[2], "paths": v}}
                                 for k, v in self.routes.items()
                                 if k[:2] == t])
        raise AssertionError(msg)

    def via(self, table, prefix, v6=False):
        """The tunnels a route's paths go over, by preference."""
        names = {i: n for n, i in self.ifs.items()}
        ps = sorted(self.routes.get((table, v6, prefix), []),
                    key=lambda p: p["preference"])
        return [names.get(p["sw_if_index"], f"lookup {p['table_id']}")
                for p in ps]


def cfg(**kw):
    base = dict(tunnels={"tun0": {"mode": "gre"}, "tun1": {"mode": "gre"}},
                addresses={"tun0": ["10.255.0.1/30", "fd00:ff::1/126"],
                           "tun1": ["10.255.1.1/30", "fd00:ff:1::1/126"],
                           "ens20": ["10.1.0.1/24", "fd00:1::1/64",
                                     "fe80::1/64"],
                           "ens19": ["192.0.2.1/24"]},
                vrfs={}, interfaces={}, loopbacks=set(), vlans={},
                vrf_devices={})
    base.update(kw)
    return NS(**base)


R123 = ("interface ens20",
        "rule R1 match destination 203.0.113.0/24", "rule R1 via tun1",
        "rule R2 match dscp ef", "rule R2 via tun1",
        "rule R3 match destination 198.51.100.128/25",
        "rule R3 match dscp ef", "rule R3 via tun0")

print("=== the statements ===")
check(S.is_empty(S.empty()) and S.is_empty(None), "nothing said")
h = staged(*R123)
check(h["interfaces"] == ["ens20"] and sorted(h["rules"]) == ["R1", "R2", "R3"],
      "an interface and three rules")
check(h["rules"]["R2"] == {"destination": "", "dscp": "ef", "via": "tun1"},
      f"a rule holds what was typed: {h['rules']['R2']}")
check(S.dscp_value("EF") == 46 and S.dscp_value("af41") == 34
      and S.dscp_value("cs7") == 56 and S.dscp_value("default") == 0
      and S.dscp_value("63") == 63 and S.dscp_value("64") is None
      and S.dscp_value("007") is None and S.dscp_value("af44") is None,
      "DSCP names and numbers, and what is not one")
check(S.dscp_word("EF") == "ef", "a name is written in lower case")
check(S.is_tunnel("tun0") and S.is_tunnel("tun1023") and not
      S.is_tunnel("tun1024") and not S.is_tunnel("tun01")
      and not S.is_tunnel("ens20"), "a tunnel's name")
check(S.prefix_error("10.0.0.0/8")[1] is None
      and "host bits" in S.prefix_error("10.0.0.1/8")[1]
      and "length" in S.prefix_error("10.0.0.0")[1]
      and "not a prefix" in S.prefix_error("potato")[1]
      and S.prefix_error("2001:DB8::/32")[0].compressed == "2001:db8::/32",
      "a prefix: its length, no host bits")
for bad, why in (("rule", "rule <name>"), ("rule -x", "rule <name>"),
                 ("rule R1 match dscp 64", "match dscp"),
                 ("rule R1 via ens20", "via tun<n>"),
                 ("rule R1 match destination 10.0.0.1/8", "host bits"),
                 ("rule R1 frobnicate", "under a rule"),
                 ("interface", "interface <name>"),
                 ("frobnicate", "under 'traffic-steering'")):
    got = S.stage(S.empty(), f"{S.HIERARCHY} {bad}".split())
    check(got and why in got, f"refused: {bad} ({got})")
check(S.stage(S.empty(), ["interface", "x"]) == S.SAYS
      and S.stage(S.empty(), [S.HIERARCHY]) == S.SAYS,
      "only the block's words")
g = staged(*R123)
check(S.stage(g, f"no {S.HIERARCHY} rule R1 via".split()) is None
      and g["rules"]["R1"]["via"] == "", "no via")
check(S.stage(g, f"no {S.HIERARCHY} rule R1 match destination".split())
      is None and S.stage(g, f"no {S.HIERARCHY} rule R3 match dscp".split())
      is None and g["rules"]["R3"]["dscp"] == "", "no match")
check(S.stage(g, f"no {S.HIERARCHY} rule R9".split()).startswith("no rule")
      and S.stage(g, f"no {S.HIERARCHY} rule R9 via".split())
      .startswith("no rule"), "no rule that is not there")
check(S.stage(g, f"no {S.HIERARCHY} rule R1".split()) is None
      and "R1" not in g["rules"], "no rule")
check(S.stage(g, f"no {S.HIERARCHY} interface ens9".split()).startswith(
      "no interface") and S.stage(g, f"no {S.HIERARCHY} interface ens20"
                                  .split()) is None
      and g["interfaces"] == [], "no interface")
check(S.stage(g, f"no {S.HIERARCHY}".split()) is None and S.is_empty(g),
      "no traffic-steering takes the block")
big = S.empty()
for i in range(S.RULES_MAX):
    S.stage(big, f"{S.HIERARCHY} rule r{i}".split())
check(f"at most {S.RULES_MAX}" in S.stage(big, f"{S.HIERARCHY} rule x"
                                          .split())
      and f"at most {S.RULES_MAX}" in S.stage(
          big, f"{S.HIERARCHY} rule x via tun0".split()), "a ceiling")
check(S.new_rule() == {"destination": "", "dscp": "", "via": ""},
      "a new rule says nothing")
check(S.rule_body(h["rules"]["R3"]) == ["match destination 198.51.100.128/25",
                                         "match dscp ef", "via tun0"],
      "a rule's lines")
block = S.nest(h)
check(block[:2] == [S.HIERARCHY, " interface ens20"] and block[-1] == " exit"
      and "  match dscp ef" in block and S.nest(S.empty()) == [],
      "the block a file carries")
check(S.body(h)[0] == "interface ens20" and " exit" in S.body(h),
      "the lines under the level")
lines, bad = S.denest(list(enumerate(["hostname x"] + block
                                     + ["! routing", "rule x"], 1)))
back = S.empty()
for _n, line in lines:
    if line.split()[:1] == [S.HIERARCHY]:
        S.stage(back, line.split())
check(back == h and not bad and (1, "hostname x") in lines
      and lines[-1][1] == "rule x",
      "the file's block reads back as typed; FRR's half untouched")
lines, bad = S.denest(list(enumerate([S.HIERARCHY, " rule R", "  via tun0",
                                      "  no via", "  exit", " no interface e",
                                      " exit", f"no {S.HIERARCHY}"], 1)))
check([x[1] for x in lines] == [f"{S.HIERARCHY} rule R",
                                f"{S.HIERARCHY} rule R via tun0",
                                f"no {S.HIERARCHY} rule R via",
                                f"no {S.HIERARCHY} interface e",
                                f"no {S.HIERARCHY}"] and not bad,
      f"a `no` at each depth: {lines}")
_l, bad = S.denest([(1, S.HIERARCHY), (2, " rule R")])
check(bad and "does not end" in bad[0][2], "a block that does not end")

print("=== what commit check refuses ===")
c = cfg()
check(S.check(h, c) == [], f"three rules over two tunnels: {S.check(h, c)}")
check(S.check(S.empty(), c) == [], "nothing steered, nothing refused")
verdicts = lambda hh, cc: [v for v, _ in S.check(hh, cc)]  # noqa: E731
check("traffic-steering: a table of its own in use" in verdicts(
    S.empty(), cfg(vrfs={"ens19": S.TABLE_BASE + 1})),
      "a VRF in the policy tables' range, steering or not")
check(S.reserved_vrfs(cfg(vrfs={"a": 5}, tunnels={"tun0": {"underlay":
                                                            S.TABLE_LAST}},
                          vrf_devices={"v": S.TABLE_BASE}))
      == [S.TABLE_BASE, S.TABLE_LAST], "every table a configuration names")
check("traffic-steering: a rule with no match" in verdicts(
    staged("interface ens20", "rule R via tun0"), c), "a rule with no match")
check("traffic-steering: a rule with no tunnel" in verdicts(
    staged("interface ens20", "rule R match dscp ef"), c), "no via")
check("traffic-steering: no such tunnel" in verdicts(
    staged("interface ens20", "rule R match dscp ef", "rule R via tun7"), c),
      "a tunnel missing")
fam = S.check(staged("interface ens20", "rule R match destination 2001:db8::/32",
                     "rule R via tun0"),
              cfg(addresses={"tun0": ["10.255.0.1/30"]}))
check(fam and fam[0][0] == "traffic-steering: the tunnel has no such family"
      and "IPv6" in fam[0][1], f"a family the tunnel lacks: {fam}")
noaddr = S.check(staged("interface ens20", "rule R match dscp ef",
                        "rule R via tun0"), cfg(addresses={}))
check(noaddr and "has no address" in noaddr[0][1], "a tunnel with none")
check("traffic-steering: two rules with one match" in verdicts(
    staged("interface ens20", "rule A match dscp ef", "rule A via tun0",
           "rule B match dscp 46", "rule B via tun1"), c),
      "two rules with one match, a name and a number")
for name, why in (("tun0", "tunnel"), ("loop0", "loopback"),
                  ("ens20.100", "VLAN")):
    got = S.check(staged(f"interface {name}", "rule R match dscp ef",
                         "rule R via tun0"), c)
    check(any(v == "traffic-steering: not a LAN interface" and why in p
              for v, p in got), f"not a LAN interface: {name}")
check(S.interface_kind_error(c, "ens20") is None, "a port is one")
check("traffic-steering: an interface with CGNAT" in verdicts(
    h, cfg(interfaces={"ens20": "inside"})), "an interface with CGNAT")
check("traffic-steering: interfaces in two tables" in verdicts(
    staged(*R123, "interface ens21"), cfg(vrfs={"ens21": 10})),
      "interfaces in two tables")
check("traffic-steering: a tunnel in another table" in verdicts(
    h, cfg(vrfs={"tun1": 10})), "a tunnel in another table")
check("traffic-steering: a rule for the box's own subnet" in verdicts(
    staged("interface ens20", "rule R match destination 10.1.0.128/25",
           "rule R via tun0"), c), "a rule inside a connected subnet")
check("traffic-steering: rules and no interface" in verdicts(
    staged("rule R match dscp ef", "rule R via tun0"), c)
      and "traffic-steering: an interface and no rule" in verdicts(
          staged("interface ens20"), c), "rules and interfaces both")
check(all(len(v) <= 79 for v, _ in S.check(staged(
    "interface tun1", "rule R", "rule A match dscp ef", "rule A via tun0",
    "rule B match dscp 46", "rule B via tun9"), cfg(
        vrfs={"x": S.TABLE_BASE}))), "every verdict fits a console")

print("=== the plan ===")
p = S.plan(h, c)
f4, f6 = p["families"]["4"], p["families"]["6"]
check(p["vrf"] == 0 and p["interfaces"] == ["ens20"]
      and sorted(p["tunnels"]) == ["tun0", "tun1"], "the plan's frame")
check(f4["tables"] == {"46": S.TABLE_BASE + 46, "any": S.TABLE_ANY},
      f"EF's table and the any table: {f4['tables']}")
ent = {(e["table"], e["prefix"]): [x["rule"] for x in e["candidates"]]
       for e in f4["entries"]}
EF, ANY_T = S.TABLE_BASE + 46, S.TABLE_ANY
check(ent[(EF, "0.0.0.0/0")] == ["R2"] and ent[(EF, "203.0.113.0/24")] == ["R1"]
      and ent[(EF, "198.51.100.128/25")] == ["R3"]
      and ent[(ANY_T, "0.0.0.0/0")] == [] and ent[(ANY_T, "203.0.113.0/24")]
      == ["R1"] and (ANY_T, "198.51.100.128/25") not in ent,
      f"R1 in every table, R2 EF's default, R3 EF's only: {ent}")
check(f4["local"] == ["10.1.0.0/24", "10.255.0.0/30", "10.255.1.0/30",
                      "192.0.2.0/24"],
      f"the box's own prefixes of the table, link-local out: {f4['local']}")
check([x["prefix"] for x in f6["entries"]] == ["::/0", "::/0"]
      and f6["entries"][0]["candidates"][0]["nh"] == "fd00:ff:1::2",
      "IPv6: R2 alone, its tunnel's far end the next hop")
both = S.plan(staged("interface ens20", "rule A match destination 10.9.0.0/16",
                     "rule A via tun0", "rule B match destination 10.9.0.0/16",
                     "rule B match dscp ef", "rule B via tun1"), c)
ent = {(e["table"], e["prefix"]): [x["rule"] for x in e["candidates"]]
       for e in both["families"]["4"]["entries"]}
check(ent[(EF, "10.9.0.0/16")] == ["B", "A"],
      "in EF's table the EF rule first, the any-DSCP rule behind it")
check(S.plan(S.empty(), c)["families"] == {}, "nothing, nothing planned")
check(S.own_prefixes(c, 0, {"ens19": ["198.18.0.9/24"]})[4][-1]
      == "198.18.0.0/24", "a lease's address is the box's own too")
check(S.families_of({"destination": "2001:db8::/32"}, []) == [6]
      and S.families_of({"destination": ""}, ["10.0.0.1/30", "x"]) == [4],
      "a rule's families")
check(S.tunnel_far(["10.255.1.1/30"], 4) == "10.255.1.2"
      and S.tunnel_far(["fd00::1/64"], 6) == ""
      and S.tunnel_far(["x"], 4) == "", "the next hop of a steered path")
check(S.table_of(46) == EF and S.table_of(S.ANY) == S.TABLE_ANY,
      "a DSCP's table")
check(S.suppressed_rules(p, {"tun1"}) == {"R1", "R2"},
      "the rules a tunnel's suppression takes off")

print("=== the classifier's masks, as measured ===")
check(S.mask_hex(4, "dscp") == "000000000000000000000000000000fc"
      and S.mask_hex(6, "dscp") == "00000000000000000000000000000fc0"
      and S.mask_hex(4, "version") == "0000000000000000000000000000f000",
      "IPv4 0xfc at 15, IPv6 0x0fc0 over 14-15, the version nibble at 14")
check(S.match_hex(4, 46) == "000000000000000000000000000000b8"
      and S.match_hex(6, 46) == "00000000000000000000000000000b80"
      and S.match_hex(4, None).endswith("4000")
      and S.match_hex(6, None).endswith("6000"),
      "EF is b8 in IPv4 and 0b80 in IPv6, as lab/sdwan-steer-study.sh typed")
lp = S.lookup_path(6, 10, 2)
tp = S.tunnel_path(4, 7, "", 0)
check(lp["sw_if_index"] == S.NOT_SET and lp["table_id"] == 10
      and lp["preference"] == 2 and lp["proto"] == 1
      and tp["nh"]["address"]["ip4"] == "0.0.0.0" and tp["sw_if_index"] == 7,
      "a lookup path and a tunnel path")
e = {"candidates": [{"tunnel": "tun1", "nh": "x"}, {"tunnel": "tun0",
                                                     "nh": ""}]}
check([x["preference"] for x in S.entry_paths(4, e, 0, {"tun1": 3, "tun0": 2})]
      == [0, 1, 2] and len(S.entry_paths(4, e, 0, {"tun1": 3,
                                                   "tun0": 2}, {"tun1"})) == 2,
      "candidates by preference, the lookup last; a suppressed one left out")
check(S._ok(NS(state="ok")) and not S._ok(None), "_ok")
check(S._vrf(cfg(vrfs={"a": 10, "b": "x"}), "a") == 10
      and S._vrf(cfg(vrfs={"b": "x"}), "b") == 0, "_vrf")
_d = Dp()
_d.tables.add((7, False))
check(S._ok(S._route(_d, 7, "10.0.0.0/8", [S.lookup_path(4, 0, 0)]))
      and _d.via(7, "10.0.0.0/8") == ["lookup 0"], "_route")
check(S._default(6) == "::/0" and S._prefix_key("10.0.0.0/8")[0] == 8,
      "defaults and order")

print("=== the dataplane: build, read back, take down ===")
dp = Dp()
idx = S.index_map(dp)
check(idx == {"ens20": 1, "tun0": 2, "tun1": 3}, "names to indexes")
applied, failed = S.build(dp, p, idx)
check(not failed and applied["interfaces"] == ["ens20"], f"built: {failed}")
check(dp.via(EF, "0.0.0.0/0") == ["tun1", "lookup 0"]
      and dp.via(EF, "198.51.100.128/25") == ["tun0", "lookup 0"]
      and dp.via(ANY_T, "0.0.0.0/0") == ["lookup 0"]
      and dp.via(ANY_T, "10.1.0.0/24") == ["lookup 0"]
      and dp.via(EF, "::/0", True) == ["tun1", "lookup 0"],
      "each table's routes: the tunnel, then the lookup behind it")
a4 = applied["classify"]["4"]
check(dp.classify[a4["A"]]["next"] == a4["B"]
      and dp.classify[a4["A"]]["mask"].endswith("fc")
      and dp.classify[a4["A"]]["sessions"] == {
          S.match_hex(4, 46): (1, EF)}
      and dp.classify[a4["B"]]["sessions"] == {
          S.match_hex(4, None): (1, S.TABLE_ANY)}
      and dp.inacl[1] == {"4": a4["A"], "6": applied["classify"]["6"]["A"]},
      "table A chained to B, one session each, A on the interface per family")
conf = S.conf_record(h, p, applied)
check(S.held_by_dataplane(dp, conf, idx), "the dataplane holds it")
check(S.held_by_dataplane(dp, {"plan": {}}, idx), "nothing to hold")
check(not S.held_by_dataplane(Dp(), conf, S.index_map(Dp())),
      "a dataplane that restarted does not")
check(not S.held_by_dataplane(dp, conf, {}), "nor one without the interface")
paths = S.route_paths(dp, EF, False)
check(paths["0.0.0.0/0"] == [3] and paths["10.1.0.0/24"] == [],
      f"a table's tunnel paths read back: {paths}")
dp2 = Dp()
dp2.refuse.add("ip_route_dump")
check(S.route_paths(dp2, EF, False) is None, "unreadable is None")

print("=== the prober's reconcile ===")
done, read = S.reconcile(dp, p, idx, {"tun1"})
check(read and dp.via(EF, "0.0.0.0/0") == ["lookup 0"]
      and dp.via(ANY_T, "203.0.113.0/24") == ["lookup 0"]
      and dp.via(EF, "198.51.100.128/25") == ["tun0", "lookup 0"]
      and dp.via(EF, "::/0", True) == ["lookup 0"]
      and any("removed 0.0.0.0/0 via tun1" in d for d in done),
      f"tun1 suppressed: its paths off, tun0's kept ({len(done)} changes)")
done, read = S.reconcile(dp, p, idx, set())
check(dp.via(EF, "0.0.0.0/0") == ["tun1", "lookup 0"] and len(done) == 4,
      f"and put back ({done})")
done, read = S.reconcile(dp, p, idx, set())
check(read and done == [], "nothing to do is nothing done")
del dp.routes[(ANY_T, False, "0.0.0.0/0")]
S.reconcile(dp, p, idx, set())
check(dp.via(ANY_T, "0.0.0.0/0") == ["lookup 0"], "a default lost comes back")
check(S.reconcile(dp2, p, idx, set()) == ([], False),
      "a table it cannot read: nothing judged")

failed = S.teardown(dp, applied, idx)
check(not failed and not dp.classify and not dp.inacl.get(1)
      and (EF, False) in dp.tables and not dp.routes,
      f"taken down whole, the policy tables kept empty: {failed}")
check(S.policy_tables(dp) == [(EF, False), (EF, True), (ANY_T, False),
                              (ANY_T, True)], "policy_tables")
dp3 = Dp()
dp3.tables.add((S.TABLE_BASE + 1, False))
dp3.routes[(S.TABLE_BASE + 1, False, "10.0.0.0/8")] = [
    S.lookup_path(4, 0, 0)]
dp3.refuse.add("ip_route_add_del")
check(S.teardown(dp3, None, {}) == [f"10.0.0.0/8 in table "
                                    f"{S.TABLE_BASE + 1}: the dataplane "
                                    "refused it"],
      "a route left by nobody's record is swept, a refusal said")
dp3.refuse.add("ip_table_dump")
check(S.policy_tables(dp3) == [], "no tables read, none")
check(S.route_paths(dp, EF, False, every=True) == {},
      "route_paths every: nothing left")
dp4 = Dp()
dp4.refuse.add("classify_add_del_table")
check(S.build(dp4, p, idx)[1][0].startswith("classifier table B"),
      "a classifier refused stops the build")
dp5 = Dp()
dp5.refuse.add("ip_table_add_del")
check(S.build(dp5, p, idx)[1][0].startswith("policy table"),
      "a policy table refused stops it first")
dp6 = Dp(names=("tun0", "tun1"))
_a, f6b = S.build(dp6, p, S.index_map(dp6))
check(any("ens20: the dataplane does not have it" in x for x in f6b),
      "an interface the dataplane has not got is said")
dp7 = Dp()
dp7.inacl[1] = {"4": 7}
_a, f7 = S.build(dp7, p, S.index_map(dp7))
check(dp7.inacl[1]["4"] == 7
      and [x for x in f7 if "flowspec holds its input classifier" in x],
      f"an interface whose classifier flowspec holds is said: {f7}")
check(S.link_states(Dp(down=("tun1",)))["tun1"] == (False, False)
      and S.link_states(dp)["tun0"] == (True, True), "links from flags")
dpx = Dp()
dpx.refuse.add("sw_interface_dump")
check(S.index_map(dpx) == {} and S.link_states(dpx) == {},
      "a dump refused is nothing known")

print("=== the record ===")
with tempfile.TemporaryDirectory() as d:
    path = os.path.join(d, "steering.json")
    check(S.read_conf(path)["held"] == S.empty(), "no record is nothing")
    ok, why = S.write_conf(conf, path)
    back = S.read_conf(path)
    check(ok and back["held"]["rules"] == h["rules"]
          and back["plan"] == json.loads(json.dumps(p)),
          "written and read back")
    with open(path, "w") as fh:
        fh.write("[1]")
    check(S.read_conf(path)["plan"] == {}, "a record that is not one")
    check(not S.write_conf(conf, os.path.join(d, "no", "x"))[0],
          "a record that cannot be written says why")
    st = os.path.join(d, "state.json")
    check("no prober" in S.read_state(st)[1], "no state")
    with open(st, "w") as fh:
        json.dump({"at": 100, "suppressed": {"tun1": "x"}}, fh)
    data, why = S.read_state(st, now=105)
    check(not why and S.suppressed_now(data) == {"tun1"}, "fresh state")
    data, why = S.read_state(st, now=200)
    check("100 s old" in why and S.suppressed_now(data, why) == set(),
          "a stale state suppresses nothing")
    with open(st, "w") as fh:
        fh.write("[]")
    check("not readable" in S.read_state(st)[1], "a state that is not one")

print("=== BFD ===")
nets = {"tun0": ["10.255.0.0/30"], "tun1": ["10.255.1.0/30", "bad"]}
check(S.bfd_down([{"peer": "10.255.1.2", "status": "down"},
                  {"peer": "10.255.0.2", "status": "up"},
                  {"peer": "x"}, "junk",
                  {"peer": "192.0.2.9", "status": "down"}], nets)
      == {"tun1": "10.255.1.2"}, "a session down on a tunnel's subnet")
check(S.bfd_down([], nets) == {}, "no session is not a session down")

print("=== the Steerer ===")
with tempfile.TemporaryDirectory() as d:
    cpath, spath = os.path.join(d, "c.json"), os.path.join(d, "s.json")
    dp = Dp()
    idx = S.index_map(dp)
    applied, _f = S.build(dp, p, idx)
    S.write_conf(S.conf_record(h, p, applied), cpath)
    bfd = {"answer": (0, "[]")}
    evs = []
    sr = S.Steerer(dp, lambda a: bfd["answer"], record=evs.append,
                   conf_path=cpath, state_path=spath)
    check(sr.load() and not sr.load() and sr.active(), "the record loaded once")
    sr.tick(1000.0, {})
    snap = json.load(open(spath))
    check(snap["rules"]["R1"]["status"] == "steering" and not evs,
          "every rule steering, nothing said at the start")
    sr.tick(1001.0, {"tun1": "latency 92.6 ms over 60 ms"})
    snap = json.load(open(spath))
    check(snap["suppressed"] == {"tun1": "tun1 demoted: latency 92.6 ms over "
                                         "60 ms"}
          and dp.via(EF, "0.0.0.0/0") == ["lookup 0"]
          and snap["rules"]["R2"]["status"] == "fallen back"
          and snap["rules"]["R3"]["status"] == "steering",
          "a demotion takes tun1's paths off, R3 over tun0 stays")
    check(len(evs) == 2 and evs[0]["kind"] == "steering"
          and "rule R1 fell back to the routing table: tun1 demoted" in
          evs[0]["text"] and evs[0]["severity"] == "warning",
          f"and says so, a rule at a time: {[e['text'] for e in evs]}")
    sr.tick(1002.0, {})
    check(dp.via(EF, "0.0.0.0/0") == ["tun1", "lookup 0"]
          and "rule R1 steers over tun1 again" in evs[-2]["text"],
          "recovered: back, and said")
    bfd["answer"] = (0, 'x [{"peer": "10.255.0.2", "status": "down"}]')
    sr.tick(1003.0, {})
    check(dp.via(EF, "198.51.100.128/25") == ["lookup 0"]
          and "BFD session to 10.255.0.2 is down" in evs[-1]["text"],
          "BFD down takes tun0's off")
    bfd["answer"] = (0, "[]")
    dp.down.add("tun1")
    sr.tick(1004.0, {})
    snap = json.load(open(spath))
    check(snap["rules"]["R1"]["reason"] == "tun1 is down"
          and dp.via(EF, "0.0.0.0/0") == ["tun1", "lookup 0"],
          "a tunnel down is said and left to the dataplane's preference")
    dp.down.discard("tun1")
    del dp.ifs["tun1"]
    sr.tick(1005.0, {})
    check(json.load(open(spath))["rules"]["R1"]["reason"]
          == "tun1 is not in the dataplane", "a tunnel gone")
    check(sr.bfd_peers() == [], "no BFD peers")
    sr.frr = lambda a: (1, "")
    check(sr.bfd_peers() == [], "FRR that does not answer")
    sr.frr = lambda a: (0, "[nope")
    check(sr.bfd_peers() == [], "an answer that is not JSON")

    def boom(a):
        raise OSError("no vtysh")
    sr.frr = boom
    check(sr.bfd_peers() == [], "no vtysh")
    check(sr.judge({"tun0": "x"}, {"tun0": "1.1.1.1", "tun1": "2"})
          == {"tun0": "tun0 demoted: x", "tun1": "tun1's BFD session to 2 "
              "is down"}, "a demotion says more than BFD")
    S.write_conf(S.conf_record(S.empty(), {}, {}), cpath)
    os.utime(cpath, (2000, 2000))
    sr.tick(1006.0, {})
    check(not sr.active() and sr.rules == {} and
          json.load(open(spath))["rules"] == {}, "nothing steered any more")
    sr.state_path = os.path.join(d, "no", "s")
    sr.write(1.0)
    check(True, "a state that cannot be written is not the prober's end")
    sr.conf = {"held": {"rules": {"Z": {"via": "tun5"}}}, "plan": {}}
    sr.rule_states({}, {}, 1.0)
    check(sr.rules["Z"]["status"] == "not applied", "a rule not planned")

print("=== the screens ===")
check(S.hits_by_match("  TableIdx  Sessions   NextTbl  NextNode\n"
                      "         1         1         0        -1\n"
                      "        k: 000000000000000000000000000000b8\n"
                      "        hits 2000, last_heard 5.55\n")
      == {(1, "000000000000000000000000000000b8"): 2000},
      "a session's hits off `show classify tables verbose`")
check(S.route_packets("[@0]: dpo-load-balance: [proto:ip4 index:42 "
                      "buckets:1 uRPF:72 to:[1000:100000]]") == 1000
      and S.route_packets("") == 0, "a route's packets")
conf = {"held": h, "plan": p}
state = {"rules": {"R1": {"status": "steering", "age": 5},
                   "R2": {"status": "fallen back", "age": 2,
                          "reason": "tun1 demoted: latency 92.6 ms over 60 "
                                    "ms"}}}
rows = S.rule_rows(conf, state, "", {"R1": 10})
check([r["name"] for r in rows] == ["R1", "R2", "R3"] and rows[0]["packets"]
      == 10 and rows[1]["packets"] == -1 and rows[2]["status"] == "",
      "a row per rule")
check(S.rule_rows(conf, state, "stale")[0]["status"] == "",
      "a stale prober says no state")
screen = S.show_rows(conf, rows, "", {"IPv4 dscp 46": 2000})
check(any("ens20" in x for x in screen) and any("FALLEN BACK" in x for x in
                                                screen)
      and any("tun1 demoted: latency" in x for x in screen)
      and any("steering for 5 s; 10 packets matched" in x for x in screen)
      and any("ef, via tun0" in x for x in screen)
      and all(len(x) <= 79 for x in screen), "\n".join(screen))
check(S.show_rows({"held": S.empty()}, [], "")[0].startswith("nothing"),
      "nothing steered")
check(any("prober" in x for x in S.show_rows(conf, rows, "gone")),
      "a prober that is not there is said")
api = S.api_rows(rows)
check(api[1]["state"] == "fallen back" and api[0]["packets"] == 10
      and api[0]["state_seconds"] == 5, "ListSteeringRules' rules")
check(S._age(30) == "30 s", "an age")

print("=== the VTY: the levels, the candidate, the file ===")
import contextlib  # noqa: E402
import io  # noqa: E402
import prismash  # noqa: E402
import system  # noqa: E402
import apiserver  # noqa: E402
from config import Config  # noqa: E402


class VDp(prismash.Vpp):
    TRACE = False

    def __init__(self, answers=None):
        self.answers = dict(answers or {})
        self.ran = []

    def run(self, cmd):
        self.ran.append(cmd)
        for k, v in self.answers.items():
            if cmd.startswith(k):
                return v
        return 0, ""


def vshell(api=None, dp=None):
    sh = prismash.Shell()
    sh.caps = {prismash.CAP_ALL, prismash.CAP_CGNAT, prismash.CAP_OPERATOR}
    sh.dp = dp or VDp()
    sh.api = api or Dp()
    sh.sys = system.System(runner=lambda argv, stdin=None, timeout=30: (0, ""))
    sh.booting = False
    sh.running_config = lambda: Config.parse("")
    return sh


def said(fn):
    out = io.StringIO()
    with contextlib.redirect_stdout(out):
        rv = fn()
    return rv, out.getvalue()


sh = vshell()
sh.mode = "config"
sh.candidate = Config.parse("")
for line in ("traffic-steering", "interface ens20", "rule R2"):
    sh.feed(line)
check(sh.nat_ctx == ["traffic-steering", "rule R2"]
      and sh.grammar_mode() == "rule" and "R2" in sh.candidate.steering["rules"],
      "entering a rule makes it and stands in it, `?` from the rule's tree")
for line in ("match dscp ef", "via tun1"):
    sh.feed(line)
_, out = said(lambda: sh.show_this())
check(out == "match dscp ef\nvia tun1\n", f"show this, in the rule: {out!r}")
sh.feed("no via")
check(sh.candidate.steering["rules"]["R2"]["via"] == "", "no via, in the rule")
sh.feed("via tun1")
_, out = said(lambda: sh.feed("match dscp 99"))
check("traffic-steering: not taken" in out and "match dscp" in out,
      f"a value refused at the prompt: {out!r}")
sh.feed("exit")
_, out = said(lambda: sh.show_this())
check(out.startswith("interface ens20\nrule R2\n match dscp ef"),
      f"show this, in traffic-steering: {out!r}")
_, out = said(lambda: sh.feed("rule bad/name"))
check(sh.nat_ctx == ["traffic-steering"] and "not taken" in out,
      "a rule's name refused: the prompt does not move into it")
sh.feed("exit")
check(sh.nat_ctx == [] and sh.steering_rewrite("interface ens1")
      == "interface ens1", "out again; a line not its own goes on")
_, out = said(lambda: sh.show_this())
sh.nat_ctx = ["traffic-steering"]
check(sh.steering_rewrite("end") == "" and sh.nat_ctx == []
      and sh.steering_rewrite("") == "", "end leaves every level")
sh.nat_ctx = ["traffic-steering"]
check(sh.steering_rewrite("commit") == "commit", "commit goes on")
sh.nat_ctx = ["nat"]
check(sh.steering_rewrite("via tun1") == "via tun1",
      "a line inside another hierarchy is not its own")
sh.nat_ctx = []
text = sh.candidate.text()
check(" rule R2\n  match dscp ef\n  via tun1\n  exit" in text,
      "the running configuration's block")
back = Config.parse(text)
check(back.steering == sh.candidate.steering and not back.unknown,
      "the saved file reads back as the candidate")
bad = Config.parse("traffic-steering\n rule R\n  match dscp 99\n  exit\n"
                   " exit\n")
check(bad.unknown and "match dscp" in bad.unknown[0][2],
      "the file refuses what the prompt refuses")
sh.feed("no traffic-steering")
check(prismash.steering_mod.is_empty(sh.candidate.steering),
      "no traffic-steering")
sh3 = vshell()
sh3.caps = set()
sh3.mode = "config"
sh3.candidate = Config.parse("")
_, out = said(lambda: (sh3.feed("traffic-steering"),
                       sh3.feed("interface ens20")))
check("permission denied" in out and sh3.candidate.steering == S.empty(),
      "an account without the role is refused")
check({"interface", "rule", "no", "exit"} <= set(prismash.TREE[S.HIERARCHY])
      and {"match", "via", "no"} <= set(prismash.TREE[S.RULE_LEVEL])
      and S.HIERARCHY in prismash.TREE["config"]
      and S.HIERARCHY in prismash.SHOW, "the grammar: `?` and TAB")

print("=== the VTY: commit check, apply, read back, the screen ===")
CFG = """interface ens20
 ipv4 address 10.1.0.1/24
 exit
interface tun0
 tunnel mode gre
 tunnel source 192.0.2.1
 tunnel destination 192.0.2.2
 ipv4 address 10.255.0.1/30
 exit
interface tun1
 tunnel mode gre
 tunnel source 192.0.2.1
 tunnel destination 192.0.2.3
 ipv4 address 10.255.1.1/30
 exit
""" + "\n".join(S.nest(staged(*R123))) + "\n"
target = Config.parse(CFG)
check(not target.unknown and target.steering["interfaces"] == ["ens20"],
      f"a whole configuration parsed: {target.unknown}")
sh = vshell()
rv, out = said(lambda: sh.check_steering(target))
check(rv is True and out == "", f"check_steering: nothing to say: {out!r}")
wrong = Config.parse(CFG.replace("via tun0", "via tun7"))
rv, out = said(lambda: sh.check_steering(wrong))
check(rv is False and "traffic-steering: no such tunnel" in out,
      f"check_steering: a tunnel missing: {out!r}")
d = Config.parse("").delta_to(target)
check(d["steering_changed"] and "steering_changed" in prismash.DELTA_ADMIN,
      "a delta that steers is an administrator's")
check(not target.delta_to(Config.parse(CFG))["steering_changed"],
      "the same twice is no change")
moved = Config.parse(CFG.replace("10.1.0.1/24", "10.1.0.1/25"))
check(target.delta_to(moved)["steering_changed"],
      "the box's own prefix moved: the plan moved")
with tempfile.TemporaryDirectory() as tdir:
    S.CONF_PATH = os.path.join(tdir, "steering.json")
    S.STATE_PATH = os.path.join(tdir, "state.json")
    api = Dp()
    sh = vshell(api=api)
    sh.device_addresses = lambda: {"ens19": ["198.18.0.1/24"]}
    rv, out = said(lambda: sh.apply_steering(target))
    check(rv is True and out == "" and api.via(EF, "0.0.0.0/0")
          == ["tun1", "lookup 0"] and api.via(ANY_T, "198.18.0.0/24")
          == ["lookup 0"], f"apply_steering: built, a lease's prefix "
          f"local too: {out!r}")
    check(sh.device_steering() == target.steering,
          "device_steering: read back while the dataplane holds it")
    sh.api = Dp()
    check(sh.device_steering() == S.empty(),
          "and nothing from a dataplane that restarted")
    sh.api = api
    with open(S.STATE_PATH, "w") as fh:
        json.dump({"at": __import__("time").time(),
                   "suppressed": {"tun1": "tun1 demoted: x"},
                   "rules": {"R2": {"status": "fallen back", "age": 3,
                                    "reason": "tun1 demoted: x"}}}, fh)
    rv, out = said(lambda: sh.apply_steering(target))
    check(rv is True and api.via(EF, "0.0.0.0/0") == ["lookup 0"]
          and len(api.classify) == 2,
          "a commit carries a demotion over, and rebuilds whole")
    sh.dp = VDp({"show ip fib table": (0, "to:[7:700]"),
                 "show classify tables verbose": (0, "")})
    _c, _rows, _why, _hits = sh.steering_data()
    check(len(_rows) == 3 and _hits == {}, "steering_data: the reading")
    rv, out = said(lambda: sh.show_steering())
    check("rule R2" in out and "FALLEN BACK 3 s ago: tun1 demoted: x" in out
          and "7 packets matched" in out
          and any(c.startswith("show ip fib table 2147483046")
                  for c in sh.dp.ran),
          f"show_steering: the rules, their state, their packets: {out!r}")
    import typedcfg
    ty = typedcfg.steering_typed(target)
    check(ty["interfaces"] == ["ens20"] and ty["rules"][1] == {
        "name": "R2", "destination": "", "dscp": "ef", "via": "tun1"}
          and typedcfg.config_typed(target, ["steering"])["steering"] == ty,
          f"steering_typed: GetConfig's area steering: {ty}")
    got = apiserver.steering_of(sh)
    check(got["interfaces"] == ["ens20"] and got["rules"][1]["name"] == "R2"
          and got["rules"][1]["state"] == "fallen back"
          and got["unreadable"] == "", f"steering_of: {got}")
    rv, out = said(lambda: sh.apply_steering(Config.parse("")))
    check(rv is True and not api.classify and sh.device_steering()
          == S.empty(), "the block removed takes it all out")
    api.refuse.add("ip_table_add_del")
    rv, out = said(lambda: sh.apply_steering(target))
    check(rv is False and "traffic-steering: not all of it was applied" in out,
          f"a dataplane that refuses is said: {out!r}")
    api.refuse.clear()
    S.CONF_PATH = os.path.join(tdir, "no", "steering.json")
    rv, out = said(lambda: sh.apply_steering(Config.parse("")))
    check(rv is False and "could not write" in out,
          "a record that cannot be written is said")

print(f"\n{'ALL TESTS PASSED' if not fail else str(fail) + ' FAILURES'}")
sys.exit(1 if fail else 0)
