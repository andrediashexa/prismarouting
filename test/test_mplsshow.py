#!/usr/bin/env python3
"""
The MPLS screens (#741): src/prismash/mplsshow.py, `show mpls ldp ...` and
`show mpls table` in the VTY, and the API's reading of them.

The JSON below is what FRR 10.7.1 printed on lab/mpls-ldp.sh, copied, not
imagined. Each behaviour, shown red by a mutation:

  * a label that is `imp-null` stays that word (mutation: rows() turning it
    into 3, which reads as a label on the wire);
  * `in use` is yes or no (mutation: screen() printing 0/1);
  * a box whose ldpd does not answer says so, and does not say "no
    neighbour" (mutation: show_mpls() printing the empty-screen sentence);
  * the table's labels are in numeric order (mutation: sorted as text).
"""
import contextlib
import io
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src", "prismash"))
import apiserver  # noqa: E402
import mplsshow as m  # noqa: E402
import prismash  # noqa: E402

FAILED = []

NEIGHBOR = ('{"neighbors":[{"addressFamily":"ipv4","neighborId":"10.0.1.1",'
            '"state":"OPERATIONAL","transportAddress":"10.0.1.1",'
            '"upTime":"00:00:01"}]}')
BINDING = ('{"bindings":[{"addressFamily":"ipv4","prefix":"10.0.0.0/24",'
           '"neighborId":"10.0.1.1","localLabel":"imp-null",'
           '"remoteLabel":"imp-null","inUse":0},{"addressFamily":"ipv4",'
           '"prefix":"10.8.8.8/32","neighborId":"10.0.1.1","localLabel":"16",'
           '"remoteLabel":"16","inUse":1}]}')
DISCOVERY = ('{"adjacencies":[{"addressFamily":"ipv4","neighborId":"10.0.1.1",'
             '"type":"link","interface":"vppwan0","helloHoldtime":15}]}')
TABLE = ('{"100":{"inLabel":100,"installed":true,"nexthops":[{"type":"LDP",'
         '"outLabel":3,"outLabelStack":[],"nexthop":"10.0.0.2",'
         '"interface":"vppwan0","installed":true}]},'
         '"16":{"inLabel":16,"installed":true,"nexthops":[{"type":"LDP",'
         '"outLabel":16,"outLabelStack":[16,17],"distance":150,'
         '"installed":true,"nexthop":"10.0.0.2","interface":"vppwan0"}]}}')


def check(name, ok, detail=""):
    print(f"  [{' ok ' if ok else 'FAIL'}] {name}")
    if not ok:
        FAILED.append(name)
        if detail:
            print(f"         {detail}")


class Frr:
    """FRR as the VTY asks it: answers by command, or is silent (rc 1)."""

    def __init__(self, answers):
        self.answers = answers

    def show(self, cmd):
        if cmd in self.answers:
            return 0, self.answers[cmd]
        return 1, "ldpd is not running"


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
    check("loads: JSON after FRR's banner, None for none",
          m.loads("banner\n" + NEIGHBOR) is not None
          and m.loads("") is None and m.loads("no json") is None
          and m.loads("{broken") is None)
    n = m.rows("neighbor", m.loads(NEIGHBOR))
    check("a neighbour", n == [{"family": "ipv4", "id": "10.0.1.1",
                                "state": "OPERATIONAL", "address": "10.0.1.1",
                                "uptime": "00:00:01"}], str(n))
    b = m.rows("binding", m.loads(BINDING))
    check("imp-null stays imp-null, in use is a bool",
          b[0]["local_label"] == "imp-null" and b[0]["in_use"] is False
          and b[1]["in_use"] is True and b[1]["remote_label"] == "16", str(b))
    d = m.rows("discovery", m.loads(DISCOVERY))
    check("a hello adjacency", d[0]["interface"] == "vppwan0"
          and d[0]["holdtime"] == 15, str(d))
    t = m.rows("table", m.loads(TABLE))
    check("labels in numeric order, not text order",
          [r["label"] for r in t] == [16, 100], str(t))
    check("the stack is out_labels, empty for a pop",
          t[0]["out_labels"] == [16, 17] and t[1]["out_labels"] == [], str(t))
    check("a non-object is no rows", m.rows("neighbor", None) == []
          and m.rows("table", []) == [])

    print("the screens")
    out = m.screen("binding", b)
    check("a binding screen: a header and a row each, imp-null kept",
          len(out) == 3 and "imp-null" in out[1] and out[2].endswith("yes")
          and out[1].endswith("no"), "\n".join(out))
    check("the neighbour screen", "OPERATIONAL" in m.screen("neighbor", n)[1])
    check("the hello screen", "vppwan0" in m.screen("discovery", d)[1]
          and m.screen("discovery", d)[1].endswith("15s"))
    out = m.screen("table", t)
    check("the table screen: the stack joined, a pop is '-'",
          "16/17" in out[1] and out[2].rstrip().endswith("-"), "\n".join(out))
    check("an uninstalled entry says so",
          "(not installed)" in m.screen("table", [{**t[0], "installed": False}])[1])
    for kind in m.KINDS:
        check(f"{kind}: nothing is said in words",
              m.screen(kind, []) == [m.NONE_SAYS[kind]])
        wide = m.screen(kind, {"neighbor": n, "binding": b,
                               "discovery": d, "table": t}[kind])
        check(f"{kind}: every row fits a 79-column console",
              all(len(x) <= 79 for x in wide), str(max(map(len, wide))))

    print("the VTY")
    sh = shell({m.COMMANDS["neighbor"]: NEIGHBOR, m.COMMANDS["binding"]: BINDING,
                m.COMMANDS["discovery"]: DISCOVERY, m.COMMANDS["table"]: TABLE})
    for line, needle in (("show mpls ldp neighbor", "OPERATIONAL"),
                         ("show mpls ldp binding", "imp-null"),
                         ("show mpls ldp discovery", "vppwan0"),
                         ("show mpls table", "16/17")):
        got = said(lambda: sh.feed(line))
        check(f"'{line}' draws its screen", needle in got, got)
    check("show_mpls: one screen, called directly",
          "OPERATIONAL" in said(lambda: sh.show_mpls("neighbor")))
    check("mpls_rows: the rows, or None when FRR is silent",
          sh.mpls_rows("neighbor") == n
          and shell({}).mpls_rows("neighbor") is None)
    empty = shell({m.COMMANDS["neighbor"]: '{"neighbors":[]}'})
    check("a running ldpd with no neighbour says that",
          said(lambda: empty.feed("show mpls ldp neighbor")).strip()
          == m.NONE_SAYS["neighbor"])
    got = said(lambda: shell({}).feed("show mpls ldp neighbor"))
    check("ldpd silent is not 'no neighbour'",
          "does not answer" in got and m.NONE_SAYS["neighbor"] not in got, got)
    got = said(lambda: shell({}).feed("show mpls table"))
    check("and the label table says which it is", "label table" in got, got)

    print("the API")
    api = apiserver.mpls_of(sh)
    check("GetMpls' reading: every list, readable",
          api["neighbor"] == n and api["table"] == t
          and api["unreadable_neighbor"] is False
          and api["unreadable_table"] is False, str(api))
    api = apiserver.mpls_of(shell({}))
    check("silent FRR is unreadable, not empty",
          api["unreadable_neighbor"] and api["unreadable_table"]
          and api["neighbor"] == [], str(api))

    print()
    if FAILED:
        print(f"{len(FAILED)} FAILED")
        return 1
    print("ALL TESTS PASSED")
    return 0


if __name__ == "__main__":
    sys.exit(main())
