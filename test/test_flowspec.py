#!/usr/bin/env python3
"""
BGP FlowSpec rules the box holds (#730, stage 1): src/prismash/flowspec.py,
`show flowspec`, and the API's reading of it.

test/data/flowspec-detail.json and flowspec-peers.json are what FRR 10.7.1
printed with ExaBGP announcing five IPv4 rules (lab spike, copied, not
imagined). Each behaviour, shown red by a mutation:

  * a rule is NEVER shown as installed: the only state is `received`, and the
    screen ends with the sentence that none is enforced (mutation: state
    "installed");
  * rate 0 is a drop and another rate is bytes per second (mutation: every
    rate a rate);
  * a component the ACL plugin cannot say is named, not widened away
    (mutation: packet length dropped from the gaps);
  * the peer comes from the other table, joined by the components (mutation:
    no join: peer empty);
  * bgpd silent is not "no rule" (mutation: show_flowspec printing the empty
    sentence).
"""
import contextlib
import io
import os
import sys

HERE = os.path.dirname(__file__)
sys.path.insert(0, os.path.join(HERE, "..", "src", "prismash"))
import apiserver  # noqa: E402
import flowspec as f  # noqa: E402
import prismash  # noqa: E402

FAILED = []


def check(name, ok, detail=""):
    print(f"  [{' ok ' if ok else 'FAIL'}] {name}")
    if not ok:
        FAILED.append(name)
        if detail:
            print(f"         {detail}")


def read(name):
    with open(os.path.join(HERE, "data", name)) as fh:
        return fh.read()


DETAIL, PEERS = read("flowspec-detail.json"), read("flowspec-peers.json")


class Frr:
    """FRR as the VTY asks it: answers by command, or is silent (rc 1)."""

    def __init__(self, answers):
        self.answers = answers

    def show(self, cmd):
        if cmd in self.answers:
            return 0, self.answers[cmd]
        return 1, "bgpd is not running"


def shell(answers):
    sh = prismash.Shell()
    sh.caps = {prismash.CAP_ALL}
    sh.frr = Frr(answers)
    return sh


def said(fn):
    out = io.StringIO()
    with contextlib.redirect_stdout(out), contextlib.redirect_stderr(out):
        fn()
    return out.getvalue()


class Reply:
    def __init__(self, ok=True, fields=None, reason=""):
        self.ok, self.fields, self.reason = ok, fields or {}, reason


class FakeApi:
    """The ACL plugin as the messages see it: ACLs by index, lists by interface."""

    def __init__(self, interfaces=None, refuse=None):
        self.acls, self.lists, self.next = {}, {}, 0
        self.ifaces = interfaces or {"host-b-s": 1, "host-b-d": 2}
        self.refuse, self.sent = refuse, []

    def interface_index(self, name):
        return self.ifaces.get(name)

    def dump(self, message, args):
        if message == "acl_dump":
            rows = [{"acl_index": i, "tag": a["tag"], "r": a["r"]}
                    for i, a in self.acls.items()
                    if args["acl_index"] in (0xFFFFFFFF, i)]
        else:
            rows = [{"sw_if_index": sw, "n_input": n, "acls": acls}
                    for sw, (n, acls) in self.lists.items()]
        return Reply(fields={"rows": rows})

    def call(self, message, args):
        self.sent.append(message)
        if self.refuse == message:
            return Reply(False, reason="refused")
        if message == "acl_add_replace":
            i = args["acl_index"] if args["acl_index"] != 0xFFFFFFFF else self.next
            self.next += 1 if args["acl_index"] == 0xFFFFFFFF else 0
            self.acls[i] = {"tag": args["tag"], "r": args["r"]}
            return Reply(fields={"acl_index": i})
        if message == "acl_interface_set_acl_list":
            self.lists[args["sw_if_index"]] = (args["n_input"], args["acls"])
            return Reply()
        if message == "acl_del":
            self.acls.pop(args["acl_index"], None)
            return Reply()
        return Reply(False, reason="unknown")


class FakeApiRefusingDel:
    """The same dataplane, refusing to take the ACL out."""

    def __init__(self, inner):
        self.inner = inner

    def __getattr__(self, name):
        return getattr(self.inner, name)

    def call(self, message, args):
        return Reply(False, reason="refused") if message == "acl_del" \
            else self.inner.call(message, args)


def mkdrop(**comps):
    return {"peer": "10.0.0.2", "family": "ipv4", "components": comps,
            "actions": [("drop", "")], "text": str(sorted(comps.items())),
            "state": "received", "dataplane": "enforceable"}


def main():
    print("the readings")
    check("loads: several arrays in a row, one array, none",
          len(f.loads(DETAIL)) == 5 and f.loads("") is None
          and f.loads("no json") is None and f.loads("[{broken") == [])
    rules = f.rules(f.loads(DETAIL), f.loads(PEERS), "ipv4")
    check("five rules, each with its peer from the other table",
          len(rules) == 5 and {r["peer"] for r in rules} == {"10.0.0.2"},
          str([r["peer"] for r in rules]))
    check("a rule is received, never installed",
          {r["state"] for r in rules} == {"received"})
    acts = {r["text"]: r["actions"] for r in rules}
    drop = [a for t, a in acts.items() if "destination port = 53" in t][0]
    check("rate 0 is a drop", drop == [("drop", "")], str(drop))
    rate = [a for t, a in acts.items() if "packet length" in t][0]
    check("another rate is bytes per second", rate == [("rate", "9600")],
          str(rate))
    check("actions: mark, redirect, terminal, sample, unknown kept",
          f.actions("FS:marking 10") == [("mark", "10")]
          and f.actions("FS:redirect VRF RT:65001:10")
          == [("redirect-vrf", "RT:65001:10")]
          and f.actions("FS:rate 0.000000 FS:action eval stops")
          == [("drop", ""), ("terminal", "")]
          and f.actions("FS:action sample") == [("sample", "")]
          and f.actions("FS:redirect IP 10.0.0.9")
          == [("other", "FS:redirect IP 10.0.0.9")]
          and f.actions("") == [] and f.actions("FS:rate x") == [("rate", "-1")],
          str(f.actions("FS:redirect IP 10.0.0.9")))
    by = {r["text"]: r["dataplane"] for r in rules}
    check("the ACL plugin's rule is enforceable",
          by[[t for t in by if "destination port = 53" in t][0]] == "enforceable")
    gap = by[[t for t in by if "packet length" in t][0]]
    check("what it cannot say is named, not widened",
          "pktlen" in gap and "several operands" in gap, gap)
    check("an action it does not know is refused by name",
          "action FS:redirect IP" in f.dataplane({"to": "10.0.0.0/8"},
                                                 [("other", "FS:redirect IP 1")]))
    check("no action at all is not enforceable",
          f.dataplane({"to": "10.0.0.0/8"}, []).startswith("unsupported"))

    print("the screen")
    out = f.screen(rules)
    check("every line fits a 79-column console", all(len(x) <= 79 for x in out),
          str(max(map(len, out))))
    check("it ends by saying nothing is enforced",
          "none of these is enforced" in "\n".join(out))
    check("nothing is said to be installed", "installed" not in
          "\n".join(out).replace("none of these is enforced", ""))
    check("empty is words, unreadable is another sentence",
          f.screen([]) == ["no FlowSpec rule received"]
          and "does not answer" in f.screen([], True)[0])
    check("_components: only the RFC's keys",
          f._components({"to": "a", "peerId": "b", "valid": True}) == {"to": "a"})
    check("_wrap: a long line breaks at a word and indents",
          f._wrap("a " * 60, "  ", 20)[1].startswith("  a"))
    check("action_text", f.action_text([("rate", "9"), ("drop", "")])
          == "rate 9 B/s, drop" and f.action_text([]) == "-")

    print("the VTY")
    cmds = {"show bgp ipv4 flowspec detail json": DETAIL,
            "show bgp ipv4 flowspec json": PEERS,
            "show bgp ipv6 flowspec detail json": "[]",
            "show bgp ipv6 flowspec json": "{}"}
    sh = shell(cmds)
    got = said(lambda: sh.feed("show flowspec"))
    check("'show flowspec' draws the rules", "10.0.0.2" in got
          and "unsupported" in got, got)
    check("show_flowspec: called directly",
          "received" in said(lambda: sh.show_flowspec()))
    check("flowspec_rules: rows, None when bgpd is silent",
          len(sh.flowspec_rules()) == 5 and shell({}).flowspec_rules() is None)
    got = said(lambda: shell({}).feed("show flowspec"))
    check("bgpd silent is not 'no rule'",
          "does not answer" in got and "no FlowSpec rule" not in got, got)

    print("the API")
    api = apiserver.flowspec_of(sh)
    check("ListFlowspecRules' reading: strings, readable",
          len(api["rules"]) == 5 and not api["unreadable"]
          and all(set(r) == {"peer", "family", "rule", "action", "state",
                             "dataplane", "counted"} and not r["counted"]
                  for r in api["rules"]), str(api)[:200])
    check("silent bgpd is unreadable, not empty",
          apiserver.flowspec_of(shell({})) == {"unreadable": True,
                                               "rules": []})

    print("the translation")
    ok = f.translate({"to": "10.7.7.0/24", "proto": "= 17 ", "dstp": "= 53 "},
                     [("drop", "")], "ipv4")
    check("a destination port is one entry on the destination port",
          len(ok[0]) == 1 and ok[0][0]["dport"] == (53, 53)
          and ok[0][0]["proto"] == 17 and ok[1] == [], str(ok))
    both = f.translate({"to": "10.7.7.0/24", "proto": "= 6 ", "port": "= 80 "},
                       [("drop", "")], "ipv4")[0]
    check("`port` is source OR destination: two entries",
          [(e["sport"], e["dport"]) for e in both]
          == [((80, 80), (0, 65535)), ((0, 65535), (80, 80))], str(both))
    check("a range operator is a range", f.span(">= 1024 ", 65535) == (1024, 65535)
          and f.span("< 100 ", 65535) == (0, 99) and f.span("> 65535", 65535) is None
          and f.span("= 5 , = 6", 65535) is None and f.span("x", 65535) is None)
    check("term: one operand or none", f.term("= 53 ") == ("=", 53)
          and f.term("= 53 , = 80 ") is None and f.term("! 1") is None)
    check("an ICMP type and code are the port fields",
          f.translate({"proto": "= 1 ", "type": "= 8 ", "code": "= 0 "},
                      [("drop", "")], "ipv4")[0][0]["sport"] == (8, 8))
    check("one TCP flag bit is a flags mask",
          f.translate({"proto": "= 6 ", "tcp": "\u220b 2"}, [("drop", "")],
                      "ipv4")[0][0]["tcp_flags"] == (2, 2))
    for name, comps, word in (
            ("a port with no protocol", {"dstp": "= 53 "}, "protocol TCP or UDP"),
            ("a port over ICMP", {"proto": "= 1 ", "dstp": "= 53 "}, "protocol TCP or UDP"),
            ("TCP flags of a bit mask", {"proto": "= 6 ", "tcp": "= 2,&= 16"}, "one bit"),
            ("a negated flag", {"proto": "= 6 ", "tcp": "\u220b ! 1"}, "one bit"),
            ("an ICMP field over UDP", {"proto": "= 17 ", "type": "= 8 "}, "ICMP field"),
            ("a protocol list", {"proto": "= 6 , = 17 "}, "several operands"),
            ("an offset prefix", {"to": "2001:db8::/32/off 4"}, "prefix")):
        got = f.translate(comps, [("drop", "")], "ipv6" if "off" in str(comps) else "ipv4")
        check(f"refused by name: {name}", got[0] == [] and any(word in g for g in got[1]),
              str(got))
    check("an IPv6 rule is an IPv6 entry",
          f.translate({"to": "2001:db8:7::/64/off 0", "proto": "= 17 "},
                      [("drop", "")], "ipv6")[0][0]["is_ipv6"] is True)
    check("_prefix: a family mismatch is none",
          f._prefix("10.0.0.0/8", True) is None
          and f._prefix("2001:db8::/32/off 0", True) == "2001:db8::/32")
    check("actions_needed: what the ACL plugin cannot take",
          f.actions_needed([("drop", ""), ("rate", "9"), ("sample", "")])
          == [("rate", "9"), ("sample", "")])
    check("dataplane: a rule with no action is refused",
          f.dataplane({"to": "10.0.0.0/8"}, []).startswith("unsupported"))

    print("the plan")
    conf = {"interfaces": ["host-b-s"], "peers": ["10.0.0.2"], "novalidate": [], "maximum": 3, "limits": {}}
    r1 = mkdrop(to="10.20.0.0/24", proto="= 17 ", dstp="= 53 ")
    r2 = mkdrop(to="10.20.0.0/24", proto="= 6 ", dstp="= 80 ")
    r3 = dict(mkdrop(to="10.0.0.1/32"), peer="10.0.0.2")
    r4 = dict(mkdrop(to="10.30.0.0/24"), peer="10.9.9.9")
    r5 = dict(mkdrop(to="10.31.0.0/24"), dataplane="unsupported: rate")
    ents, ver, _, _ = f.plan([r1, r2, r3, r4, r5], conf, ["10.0.0.1", "10.20.0.1"])
    check("a peer that is not accepted is ignored", ver[f.key_of(r4)][0] == "ignored")
    check("a rule on the box's own address is refused", ver[f.key_of(r3)][0] == "refused"
          and "own address" in ver[f.key_of(r3)][1])
    check("an unsupported rule keeps its reason", ver[f.key_of(r5)] == ("refused",
          "unsupported: rate"))
    check("the box's address inside an attacked prefix is let through first",
          ents[0].get("permit") and ents[0]["dst"] == "10.20.0.1/32"
          and len(ents) == 3, str(ents))
    ents, ver, _, _ = f.plan([r1, r2, mkdrop(to="10.40.0.0/24"), mkdrop(to="10.41.0.0/24")],
                       conf, [])
    check("beyond the maximum a rule is refused by name",
          ver[f.key_of(mkdrop(to="10.41.0.0/24"))] == ("refused", "more than 3 rules"))
    two = dict(conf, peers=["10.0.0.2", "10.0.0.7"], maximum=10,
               limits={"10.0.0.2": 1})
    q = [r1, r2, dict(mkdrop(to="10.42.0.0/24"), peer="10.0.0.7"),
         dict(mkdrop(to="10.43.0.0/24"), peer="10.0.0.7")]
    ents, ver, _, _ = f.plan(q, two, [])
    check("a peer beyond its own maximum is refused by name, the other is not",
          [ver[f.key_of(x)][0] for x in q]
          == ["enforced", "refused", "enforced", "enforced"]
          and ver[f.key_of(r2)][1] == "more than 1 rules from 10.0.0.2"
          and len(ents) == 3, str(ver))
    check("a rule that was refused does not use up the peer's maximum",
          f.plan([r3, r5, r1], two, ["10.0.0.1"])[1][f.key_of(r1)][0]
          == "enforced")
    check("the same entry from two rules is held once",
          len(f.plan([r1, dict(r1, text="again")], conf, [])[0]) == 1)
    check("key_of names peer, family, match and action",
          f.key_of(r1).startswith("10.0.0.2|ipv4|") and f.key_of(r1).endswith("|drop"))

    print("the dataplane")
    api = FakeApi()
    ents = f.plan([r1], conf, [])[0]
    rules = f.acl_rules(ents)
    check("acl_rules: the denies, then a permit for each family",
          [x["is_permit"] for x in rules] == [0, 1, 1]
          and rules[1]["dst_prefix"]["len"] == 0
          and rules[0]["dst_prefix"]["address"]["un"] == {"ip4": "10.20.0.0"}
          and f._api_prefix("2001:db8::/32")["address"]["af"] == "ADDRESS_IP6")
    check("apply: ACL added and put on the interface",
          f.apply(api, ents, ["host-b-s"]) == (True, "")
          and f.held_index(api) == 0 and f.lists(api) == {1: ([0], [])})
    check("read_back: what the dataplane holds, not what was meant",
          f.read_back(api) == {"index": 0, "entries": 1, "interfaces": [1]})
    api.lists[2] = (1, [7])
    f.apply(api, ents, ["host-b-s"])
    check("another feature's ACL on a listed interface is kept",
          f.apply(api, ents, ["host-b-s", "host-b-d"]) == (True, "")
          and api.lists[2] == (2, [7, 0]), str(api.lists))
    f.apply(api, ents, ["host-b-s"])
    check("an interface no longer listed loses the ACL, the other ACL stays",
          api.lists[2] == (1, [7]) and api.lists[1] == (1, [0]), str(api.lists))
    check("_set_list: inputs then outputs",
          f._set_list(api, 5, [1], [2]).ok and api.lists[5] == (1, [1, 2]))
    check("no entry takes the ACL out, not a permit-everything one",
          f.apply(api, [], ["host-b-s"]) == (True, "") and api.acls == {}
          and api.lists[1] == (0, []) and f.held_index(api) == 0xFFFFFFFF)
    check("an interface the dataplane has not is a refusal",
          f.apply(api, ents, ["nope"])[0] is False)
    check("a refused ACL is reported",
          "refused" in f.apply(FakeApi(refuse="acl_add_replace"), ents, ["host-b-s"])[1])
    check("a refused list is reported",
          f.apply(FakeApi(refuse="acl_interface_set_acl_list"), ents,
                  ["host-b-s"])[0] is False)
    check("a refused removal is reported", f.apply(
        api := FakeApi(), ents, ["host-b-s"]) and
          f.apply(FakeApiRefusingDel(api), [], [])[0] is False)

    print("the tick")
    st = f.tick(FakeApi(), [r1], conf, ["10.0.0.1"], {})
    check("a tick applies and reads back", st["applied"] and st["wanted"] == 1
          and st["readback"]["entries"] == 1 and st["readback"]["interfaces"] == [1], str(st))
    api = FakeApi()
    st = f.tick(api, [r1], conf, ["10.0.0.1"], {})
    n = len(api.sent)
    st2 = f.tick(api, [r1], conf, ["10.0.0.1"], st)
    check("a tick that changes nothing writes nothing", len(api.sent) == n)
    api.acls.clear(); api.lists.clear()
    f.tick(api, [r1], conf, ["10.0.0.1"], st)
    check("a dataplane that lost it is written again", len(api.sent) > n and api.acls)
    check("bgpd silent keeps what is held and says why",
          f.tick(api, None, conf, [], st)["error"] == "bgpd does not answer"
          and "addresses" in f.tick(api, [], conf, None, st)["error"])
    st3 = f.tick(api, [], conf, [], st)
    check("the rule withdrawn takes the ACL out", st3["applied"] and not api.acls
          and st3["readback"]["index"] is None, str(st3))
    st4 = f.tick(FakeApi(refuse="acl_add_replace"), [r1], conf, [], {})
    check("a refused write is `applied` false with its reason",
          st4["applied"] is False and "refused" in st4["error"], str(st4))
    check("signature: entries and interfaces", f.signature([1], ["b", "a"])
          == f.signature([1], ["a", "b"]))

    print("the audit trail")
    def held(verdicts, ok=True):
        return {"applied": ok, "wanted": 1, "verdicts": verdicts,
                "readback": {"entries": 1, "interfaces": [1]}}
    ka, kb = f.key_of(r1), f.key_of(r2)
    on = held({ka: ["enforced", "acl"], kb: ["refused", "no such"]})
    check("confirmations and outcomes: enforced only when it was read back",
          f.confirmations(on) == {"acl": True, "redirect": False, "police": False,
                                    "police6": False}
          and f.outcomes(on) == {ka: ("enforced", ""), kb: ("refused", "no such")}
          and f.outcomes(held({ka: ["enforced", "acl"]}, False)) == {}
          and f.outcomes(held({ka: ["enforced", "police"]})) == {}
          and f.outcomes(held({ka: ["ignored", "x"]})) == {})
    got = f.changes({}, on)
    check("a rule enforced and one refused are an event each, with the peer",
          [(g[0], g[1], g[3]) for g in got]
          == [("notice", "10.0.0.2", ""), ("warning", "10.0.0.2", "no such")]
          and got[0][2].startswith("FlowSpec rule from 10.0.0.2 enforced: ipv4 ")
          and got[0][2].endswith(", drop") and got[1][2].endswith(": no such"),
          str(got))
    check("nothing changed, nothing said", f.changes(on, on) == [])
    got = f.changes(on, held({}))
    check("a rule gone is said, a refused one that went is not",
          len(got) == 1 and "removed from the dataplane" in got[0][2]
          and got[0][0] == "notice", str(got))
    got = f.changes(on, held({ka: ["enforced", "acl"]}, False))
    check("a rule the dataplane stopped confirming is a warning, not a removal",
          len(got) == 1 and got[0][0] == "warning"
          and "not confirmed" in got[0][2], str(got))
    many = [f.key_of(mkdrop(to=f"10.50.{i}.0/24")) for i in range(11)]
    got = f.changes({}, held({k: ["enforced", "acl"] for k in many}))
    check("a peer's many rules are one event",
          [g[2] for g in got] == ["11 FlowSpec rules from 10.0.0.2 enforced"], str(got))
    import events
    check("and the record takes each of them", all(
        events.event_error(events.make_event("routing", s, t, kind="flowspec",
                                             subject=p, reason=y)) is None
        for s, p, t, y in got + f.changes({}, on)))

    print("the state laid over the rules")
    rules5 = [dict(r1), dict(r5), dict(r4)]
    for r in rules5:
        r["text"] = r["text"] + "!"
    st = {"applied": True, "wanted": 1, "readback": {"entries": 1, "interfaces": [1]},
          "verdicts": {f.key_of(rules5[0]): ["enforced", ""],
                       f.key_of(rules5[1]): ["refused", "unsupported: rate"],
                       f.key_of(rules5[2]): ["ignored", "its peer is not accepted here"]}}
    got = f.overlay([dict(x) for x in rules5], st, conf)
    check("enforced only when the dataplane read it back",
          got[0]["state"] == "enforced" and got[1]["state"] == "refused"
          and got[2]["state"] == "received", str([g["state"] for g in got]))
    st["readback"]["entries"] = 0
    check("chosen but not confirmed is pending, never enforced",
          f.overlay([dict(rules5[0])], st, conf)[0]["state"] == "pending")
    check("nothing configured, nothing overlaid",
          f.overlay([dict(rules5[0])], st, f.empty_conf())[0]["state"] == "received"
          and f.conf_empty(f.empty_conf()) and not f.conf_empty(conf))
    out = f.screen(f.overlay([dict(x) for x in rules5], dict(st, readback={"entries": 1, "interfaces": [1]}), conf))
    check("the screen stops saying none is enforced once one is",
          "none of these is enforced" not in "\n".join(out) and all(len(x) <= 79 for x in out))
    check("a rule that could be enforced says why it is not",
          "no 'flowspec peer' accepts it" in "\n".join(f.screen([mkdrop(to="10.0.0.0/8")])))

    print("the configuration")
    held = f.empty_conf()
    check("a statement for each part", f.stage(held, ["flowspec", "interface", "vppwan0"]) is None
          and f.stage(held, ["flowspec", "peer", "10.0.0.2"]) is None
          and f.stage(held, ["flowspec", "maximum-rules", "50"]) is None
          and held == {"interfaces": ["vppwan0"], "peers": ["10.0.0.2"], "novalidate": [], "maximum": 50, "limits": {}}, str(held))
    check("refusals say what they wanted",
          "peer <address>" in f.stage(held, ["flowspec", "peer", "x"])
          and "maximum-rules" in f.stage(held, ["flowspec", "maximum-rules", "0"])
          and "maximum-rules" in f.stage(held, ["flowspec", "maximum-rules", "x"])
          and "interface <name>" in f.stage(held, ["flowspec", "interface", "a b;"])
          and f.stage(held, ["flowspec"]) == f.SAYS
          and f.stage(held, ["flowspec", "nope", "x"]) == f.SAYS
          and f.stage(held, ["mpls"]) == f.SAYS)
    check("no removes, and says when it was never there",
          f.stage(held, ["no", "flowspec", "peer", "10.0.0.2"]) is None
          and "not configured" in f.stage(held, ["no", "flowspec", "peer", "10.0.0.2"])
          and f.stage(held, ["no", "flowspec", "maximum-rules"]) is None
          and held["maximum"] == f.RULES_DEFAULT)
    f.stage(held, ["no", "flowspec"])
    v = f.empty_conf()
    check("peer <a> validation off accepts the peer and says so",
          f.stage(v, "flowspec peer 10.0.0.9 validation off".split()) is None
          and v["peers"] == v["novalidate"] == ["10.0.0.9"]
          and f.lines(v) == ["flowspec peer 10.0.0.9 validation off"], str(v))
    check("its no puts the check back and keeps the peer",
          f.stage(v, "no flowspec peer 10.0.0.9 validation".split()) is None
          and v["peers"] == ["10.0.0.9"] and v["novalidate"] == [])
    check("_stage_validation: refusals",
          "validated already" in f._stage_validation(v, "10.0.0.9", [], True)
          and "address" in f._stage_validation(v, "x", ["off"], False)
          and "validation off" in f._stage_validation(v, "10.0.0.9", ["on"], False))
    check("peer <a> maximum-rules <n> accepts the peer and says so",
          f.stage(v, "flowspec peer 10.0.0.8 maximum-rules 20".split()) is None
          and v["limits"] == {"10.0.0.8": 20} and "10.0.0.8" in v["peers"]
          and f.lines(v) == ["flowspec peer 10.0.0.8", "flowspec peer 10.0.0.9",
                             "flowspec peer 10.0.0.8 maximum-rules 20"], str(v))
    again = f.empty_conf()
    check("and what lines() writes is read back as the same model",
          [f.stage(again, x.split()) for x in f.lines(v)] == [None] * 3
          and again["limits"] == v["limits"] and set(again["peers"]) == set(v["peers"]))
    check("its no takes the limit and keeps the peer",
          f.stage(v, "no flowspec peer 10.0.0.8 maximum-rules".split()) is None
          and v["limits"] == {} and "10.0.0.8" in v["peers"])
    check("_stage_limit: refusals",
          "no limit of its own" in f._stage_limit(v, "10.0.0.8", [], True)
          and "address" in f._stage_limit(v, "x", ["5"], False)
          and all("<1-10000>" in f._stage_limit(v, "10.0.0.8", a, False)
                  for a in ([], ["0"], ["10001"], ["x"], ["5", "6"])))
    f.stage(v, "flowspec peer 10.0.0.8 maximum-rules 20".split())
    f.stage(v, "no flowspec peer 10.0.0.8".split())
    check("no peer takes its limit with it", v["limits"] == {}, str(v))
    f.stage(v, "flowspec peer 10.0.0.9 validation off".split())
    f.stage(v, "no flowspec peer 10.0.0.9".split())
    check("no peer takes its validation with it", f.is_empty(v), str(v))
    check("`no flowspec` clears it all", f.is_empty(held) and held == f.empty_conf())
    check("a peer without an interface, or the opposite, is not committed",
          len(f.check({"interfaces": [], "peers": ["10.0.0.2"], "novalidate": [], "maximum": 1})) == 1
          and len(f.check({"interfaces": ["a"], "peers": [], "novalidate": [], "maximum": 1})) == 1
          and f.check(conf) == [])
    check("lines: flat, in a fixed order",
          f.lines({"interfaces": ["b", "a"], "peers": ["10.0.0.3"], "novalidate": [], "maximum": 7})
          == ["flowspec interface a", "flowspec interface b",
              "flowspec peer 10.0.0.3", "flowspec maximum-rules 7"]
          and f.lines(f.empty_conf()) == [])
    x = dict(f.empty_conf(), interfaces=["a"], peers=["10.0.0.2"])
    y = dict(x, interfaces=["b"])
    check("pair_findings: two boxes alike but for the interface's name",
          f.pair_findings(x, y) == [] == f.pair_findings(f.empty_conf(), f.empty_conf()))
    got = f.pair_findings(x, f.empty_conf())
    check("pair_findings: one that enforces and one that does not",
          len(got) == 2 and "on none" in got[0]
          and "10.0.0.2 is accepted on this box and not on the peer" in got[1], str(got))
    got = f.pair_findings(x, dict(x, novalidate=["10.0.0.2"], maximum=5,
                                  limits={"10.0.0.2": 9}))
    check("pair_findings: validation, a peer's limit and the box's",
          len(got) == 3 and "validated on one" in got[0]
          and "any number of rules on this box and 9" in got[1]
          and "1000 rules on this box and 5" in got[2], str(got))
    import tempfile
    d = tempfile.mkdtemp()
    path = os.path.join(d, "sub", "flowspec.json")
    check("write_conf then read_conf is the same model",
          f.write_conf(conf, path)[0] and f.read_conf(path) == conf)
    off = dict(f.empty_conf(), interfaces=["a"], peers=["10.0.0.9"],
               novalidate=["10.0.0.9"])
    f.write_conf(off, path)
    check("validation off is in the file and read back", f.read_conf(path) == off)
    lim = dict(off, limits={"10.0.0.9": 4})
    f.write_conf(lim, path)
    check("a peer's limit is in the file and read back", f.read_conf(path) == lim)
    check("an empty model removes the file", f.write_conf(f.empty_conf(), path) ==
          (True, "not configured") and not os.path.exists(path))
    check("a file that is not the shape is no configuration",
          f.read_conf(os.path.join(d, "missing")) == f.empty_conf())
    open(os.path.join(d, "bad"), "w").write('{"peers": ["not an address"]}')
    check("a bad address in the file is no configuration",
          f.read_conf(os.path.join(d, "bad")) == f.empty_conf())
    check("an unwritable place is said", not f.write_conf(conf, "/proc/x/y")[0])
    sp = os.path.join(d, "run", "state.json")
    check("state: written whole, read back, {} when absent",
          f.write_state({"a": 1}, sp) and f.read_state(sp) == {"a": 1}
          and f.read_state(os.path.join(d, "none")) == {}
          and not f.write_state({}, "/proc/x/y"))
    check("own_addresses: from `ip -j address`, None when it cannot",
          f.own_addresses(lambda: '[{"addr_info":[{"local":"10.0.0.1"},{"local":"fe80::1%x"}]}]')
          == ["10.0.0.1", "fe80::1"] and f.own_addresses(lambda: "not json") is None)

    print("the VTY's commit and the watcher")
    sh = shell({})
    import config as cfgmod
    tgt = cfgmod.Config()
    tgt.flowspec = {"interfaces": [], "peers": ["10.0.0.2"], "novalidate": [], "maximum": 5}
    got = said(lambda: sh.check_flowspec(tgt))
    check("check_flowspec says why", "no 'interface'" in got, got)
    tgt.flowspec["interfaces"] = ["vppwan0"]
    check("check_flowspec passes a complete one", sh.check_flowspec(tgt) is True)
    old = f.CONF_PATH
    f.CONF_PATH = path
    try:
        check("apply_flowspec writes the file", sh.apply_flowspec(tgt) is True
              and f.read_conf(path)["peers"] == ["10.0.0.2"])
        tgt2 = cfgmod.Config()
        check("and a model with nothing removes it", sh.apply_flowspec(tgt2) is True
              and not os.path.exists(path))
        ws = shell({})
        check("watch_flowspec: nothing configured and held is no work",
              ws.watch_flowspec({}) == {})
        real = prismash.vppapi.client
        import types
        mute = types.SimpleNamespace(binary=lambda: "no socket", close=lambda: None)
        prismash.vppapi.client = lambda: mute
        was = {"wanted": 1, "applied": True, "police": {"names": ["fs1-0"], "applied": True}}
        got = ws.watch_flowspec(was)
        check("watch_flowspec: no socket, no pass, nothing called enforced (#751)",
              not got["applied"] and "no socket" in got["error"]
              and got["police"] == {"names": ["fs1-0"], "applied": False,
                                    "error": got["error"]}
              and "classify" not in got and f.unreached(got, got["error"]) == got
              and was["applied"], str(got))
        mute.binary = lambda: ""
        got = ws.watch_flowspec({"wanted": 1})
        check("watch_flowspec: bgpd silent keeps what is held and says why",
              got["wanted"] == 1 and got["error"] == "bgpd does not answer", str(got))
        prismash.vppapi.client = lambda: 1 / 0
        try:
            said(lambda: ws.watch_flowspec({"wanted": 1}))
            check("watch_flowspec: a failure is taken as no pass",
                  ws.watch_flowspec({"wanted": 1}) == {"wanted": 1})
        finally:
            prismash.vppapi.client = real
    finally:
        f.CONF_PATH = old

    print()
    if FAILED:
        print(f"{len(FAILED)} FAILED")
        return 1
    print("ALL TESTS PASSED")
    return 0


if __name__ == "__main__":
    sys.exit(main())
