#!/usr/bin/env python3
"""
Who may say what about whom (#730): src/prismash/flowvalid.py, RFC 8955 section
6 as RFC 9117 revises it, and the join of a rule with the peer that said it.

Each expectation is the RFC's, not the code's; the JSON is bgpd 10.7.1's shape,
read from a running one. Shown red by a mutation:

  * the action of one peer given to another (mutation: the last peer of a rule
    two peers announce, which is what shipped until 0.162.8);
  * condition c skipped for a rule made inside the network (RFC 9117 keeps it);
  * a route more specific than the rule taken as its best match.
"""
import json
import os
import sys

HERE = os.path.dirname(__file__)
sys.path.insert(0, os.path.join(HERE, "..", "src", "prismash"))
import flowspec as f  # noqa: E402
import flowvalid as v  # noqa: E402

FAILED = []


def check(name, ok, detail=""):
    print(f"  [{' ok ' if ok else 'FAIL'}] {name}")
    if not ok:
        FAILED.append(name)
        if detail:
            print("        " + detail)


class Bgpd:
    """bgpd's unicast table: {prefix: (peer, AS_PATH)}, asked as it is asked."""

    def __init__(self, routes, silent=False):
        import ipaddress
        self.ip = ipaddress
        self.routes = {ipaddress.ip_network(k): x for k, x in routes.items()}
        self.silent, self.asked = silent, []

    def show(self, cmd):
        self.asked.append(cmd)
        if self.silent:
            return 1, "bgpd is not running"
        w = cmd.split()
        if "longer-prefixes" in w:
            net = self.ip.ip_network(w[4])
            return 0, json.dumps({"routes": {
                str(n): [{"valid": True, "bestpath": True, "peerId": p, "path": a}]
                for n, (p, a) in self.routes.items()
                if n.version == net.version and n.subnet_of(net)}})
        if "/" in w[4]:
            hit = [n for n in self.routes if n == self.ip.ip_network(w[4])]
        else:
            a = self.ip.ip_address(w[4])
            hit = sorted((n for n in self.routes if a in n),
                         key=lambda n: -n.prefixlen)[:1]
        if not hit:
            return 0, "{\n}\n"
        p, a = self.routes[hit[0]]
        return 0, json.dumps({"prefix": str(hit[0]), "paths": [
            {"aspath": {"string": "65999"}, "valid": True,
             "peer": {"peerId": "192.0.2.99"}},
            {"aspath": {"string": a}, "valid": True, "bestpath": {"overall": True},
             "peer": {"peerId": p}}]})


def rule(peer="10.0.0.2", path="65002", to="10.22.5.0/24"):
    comps = {"proto": "= 17 "}
    if to:
        comps = {"to": to, **comps}
    return {"peer": peer, "path": path, "family": "ipv4", "components": comps,
            "actions": [("drop", "")], "text": str(comps), "dataplane": "enforceable",
            "best": True, "state": "received"}


def verdict(routes, **kw):
    """The word on one rule against a unicast table."""
    r = rule(**kw)
    conf = dict(f.empty_conf(), interfaces=["e"], peers=[r["peer"]])
    v.Validator(Bgpd(routes).show, lambda: 0).mark([r], conf)
    return r["invalid"]


def main():
    print("the readings")
    check("first_as: the AS last added; 0 for a path made here",
          [v.first_as(x) for x in ("65002 65010", "65002", "", "Local", "(65010 65011)")]
          == [65002, 65002, 0, 0, 0])
    check("first_as: an AS_SET first has no left-most AS", v.first_as("{65001,65002}") is None)
    check("_load: not JSON, not an object", v._load("x") is None and v._load("[]") is None)
    check("best_of: the best path, not the first",
          v.best_of(json.loads(Bgpd({"10.0.0.0/8": ("10.0.0.2", "65002")})
                               .show("show bgp ipv4 unicast 10.1.1.1 json")[1]))
          == ("10.0.0.0/8", "10.0.0.2", 65002) and v.best_of({}) is None)
    table = {"10.22.0.0/16": ("10.0.0.2", "65002"), "10.22.5.0/25": ("10.0.0.3", "65003")}
    check("best_match: a route longer than the rule is not its cover",
          v.best_match(Bgpd(table).show, "ipv4", "10.22.5.0/24")
          == ("10.22.0.0/16", "10.0.0.2", 65002))
    check("best_match: none covers; and no answer is not none",
          v.best_match(Bgpd({}).show, "ipv4", "10.22.5.0/24") is None
          and v.best_match(Bgpd({}, True).show, "ipv4", "10.22.5.0/24") is False)
    check("best_match: the default route is a cover, IPv6 too",
          v.best_match(Bgpd({"::/0": ("fd00::2", "65002")}).show, "ipv6", "2001:db8::/64")
          == ("::/0", "fd00::2", 65002))
    check("longer: only what is more specific, by AS",
          v.longer(Bgpd(table).show, "ipv4", "10.22.0.0/16") == {65003: "10.22.5.0/25"}
          and v.longer(Bgpd({}, True).show, "ipv4", "10.0.0.0/8") is False)

    print("the procedure")
    own = {"10.22.0.0/16": ("10.0.0.2", "65002 65020")}
    check("b1: the peer that routes the destination may filter it", verdict(own) == "",
          verdict(own))
    check("b1: another peer may not", "is from 10.0.0.2" in verdict(own, peer="10.0.0.3",
                                                                  path="65003"))
    check("b1: nor may a peer about a prefix this box originates",
          "is from this box" in verdict({"10.22.0.0/16": ("0.0.0.0", "Local")}))
    check("b1: nor about one nobody routes", "no unicast route" in verdict({}))
    check("9117 4.2: the left-most AS has to be the route's",
          "first AS" in verdict(own, path="65009 65002"))
    check("b2: made inside this network, no route needed",
          verdict({}, peer="10.0.0.3", path="") == ""
          and verdict(own, peer="10.0.0.3", path="") == "")
    split = dict(own, **{"10.22.5.128/25": ("10.0.0.3", "65003")})
    check("c: a more specific route of another AS refuses it, by name",
          "10.22.5.128/25" in verdict(split) and "AS 65003" in verdict(split), verdict(split))
    check("c: holds for a rule made inside the network too",
          "AS 65003" in verdict(split, peer="10.0.0.9", path=""))
    check("c: a more specific route of the same AS does not",
          verdict(dict(own, **{"10.22.5.128/25": ("10.0.0.2", "65002")})) == "")
    check("a: no destination prefix", "no destination" in verdict(own, to=None))
    check("judge says the same asked directly", v.judge(rule(), None, {}) != "")

    print("a pass")
    now = [0]
    b = Bgpd(own)
    val = v.Validator(b.show, lambda: now[0])
    conf = dict(f.empty_conf(), interfaces=["e"], peers=["10.0.0.2"])
    val.mark([rule()], conf)
    n = len(b.asked)
    val.mark([rule()], conf)
    check("an answer is kept: the next pass asks nothing", len(b.asked) == n)
    b.routes.clear()
    now[0] = v.TTL + 1
    r = rule()
    val.mark([r], conf)
    check("and asked again after TTL: a withdrawn route takes the rule's right",
          "no unicast route" in r["invalid"])
    check("about: no answer is None and is not kept",
          v.Validator(Bgpd({}, True).show, lambda: 0).about("ipv4", "10.0.0.0/8") is None)
    r = rule()
    v.Validator(Bgpd({}, True).show, lambda: 0).mark([r], conf)
    check("bgpd silent: not validated, so not enforced", "does not answer" in r["invalid"])
    r = rule()
    v.Validator(b.show, lambda: 0).mark([r], dict(conf, novalidate=["10.0.0.2"]))
    check("validation off: not asked", "invalid" not in r)
    bad = dict(rule(), invalid="not valid: x")
    got = f.plan([bad], dict(conf, maximum=9), [])
    check("plan: what is not valid is refused and drops nothing",
          got[1][f.key_of(bad)] == ("refused", "not valid: x") and not got[0])

    print("who said it (two peers, one rule)")
    detail = [[{"to": "10.22.5.0/24", "proto": "= 17 "}, {"ecomlist": "FS:rate 0.000000"},
               {"time": "1"},
               {"to": "10.22.5.0/24", "proto": "= 17 "}, {"ecomlist": "FS:rate 9600.000000"},
               {"time": "1"}]]
    one = {"to": "10.22.5.0/24", "proto": "= 17 "}
    table = {"routes": {"k": [dict(one, peerId="10.0.0.3", path="65003", bestpath=True),
                              dict(one, peerId="10.0.0.2", path="65002")]}}
    check("_paths: one per path, each with its own action",
          [e for _c, e in f._paths(detail[0])] == ["FS:rate 0.000000", "FS:rate 9600.000000"])
    got = f.rules(detail, table, "ipv4")
    said = {r["peer"]: r["actions"][0][0] for r in got}
    check("each peer has the action IT announced",
          said == {"10.0.0.3": "drop", "10.0.0.2": "rate"}, str(said))
    plan = f.plan(got, dict(conf, maximum=9), [])
    check("the peer nobody accepted drops nothing; the accepted one is limited",
          not plan[0] and not plan[2] and [p["kind"] for p in plan[3]] == ["rate"], str(plan))
    both = f.plan(got, dict(conf, peers=["10.0.0.2", "10.0.0.3"], maximum=9), [])
    check("both accepted: bgpd's best path decides and the other says so",
          len(both[0]) == 1 and not both[3]
          and "10.0.0.3 announces the same" in both[1][f.key_of(
              [r for r in got if r["peer"] == "10.0.0.2"][0])][1], str(both[1]))
    short = f.rules(detail, {"routes": {"k": table["routes"]["k"][:1]}}, "ipv4")
    check("a count that does not match gives the rule no peer",
          {r["peer"] for r in short} == {""})

    print()
    if FAILED:
        print(f"{len(FAILED)} FAILED")
        return 1
    print("ALL TESTS PASSED")
    return 0


if __name__ == "__main__":
    sys.exit(main())
