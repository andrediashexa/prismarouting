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
          "packet length" in gap and "DSCP" in gap and "rate" in gap, gap)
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
                             "dataplane"} for r in api["rules"]), str(api)[:200])
    check("silent bgpd is unreadable, not empty",
          apiserver.flowspec_of(shell({})) == {"unreadable": True,
                                               "rules": []})

    print()
    if FAILED:
        print(f"{len(FAILED)} FAILED")
        return 1
    print("ALL TESTS PASSED")
    return 0


if __name__ == "__main__":
    sys.exit(main())
