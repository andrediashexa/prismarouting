#!/usr/bin/env python3
"""
`show interface drops` (#656): an interface's drop counter against the reasons
that account for it, with what no counter explains left as a number.

The figures are the ones measured on the first production box on 2026-12-14,
three days after it went in: ens16 1,231,331 drops, ens16.3002 856,016,
ens16.3001 8,495, and the reasons VPP printed for them, split across worker
threads the way `show errors` prints them. The assertions that matter are the
ones the issue is about: the threads are SUMMED, the parent's own drops are its
counter less its sub-interfaces', and the remainder is 173,692 - the number a
list of reasons alone hides.
"""
import os
import sys

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
sys.path.insert(0, os.path.join(ROOT, "src", "prismash"))
import dropshow as D  # noqa: E402

fail = 0


def check(cond, msg):
    global fail
    if not cond:
        fail += 1
        print(f"  FAIL: {msg}")
    else:
        print(f"  [ ok ] {msg}")


def table(*rows):
    """`show errors` as VPP prints it: one block per thread, header first."""
    out = ["   Count                  Node                              "
           "Reason               Severity "]
    for count, node, reason, sev in rows:
        out.append(f"{count:>10}{node:>30}{reason:>45}{sev:>10}  ")
    return "\n".join(out)


# Two threads each carry half; the sums are the box's figures.
THREAD_A = table(
    (344729, "bpa-out2in", "block not allocated to any subscrib", "error"),
    (80568, "bpa-out2in", "port outside every block", "error"),
    (1955, "bpa-out2in", "no session for destination", "error"),
    (197, "bpa-out2in", "unsupported protocol", "error"),
    (508, "bpa-out2in", "GRE that is not the enhanced GRE of", "error"),
    (33, "bpa-out2in", "truncated packet", "error"),
    (4247, "bpa-in2out", "truncated packet", "error"),
    (87430, "mpls-input", "MPLS not enabled", "error"),
    (87430, "mpls-input", "MPLS input packets decapsulated", "info"),
    (4550, "lldp-input", "lldp packets received on disabled i", "error"),
    (4371, "llc-input", "unknown llc ssap/dsap", "error"),
    (212, "ens16-tx", "Tx packet drops (dpdk tx failure)", "error"),
    (22447461, "bpa-out2in", "packets translated", "error"),
    (170037, "dpdk-input", "no error", "error"))
THREAD_B = table(
    (344729, "bpa-out2in", "block not allocated to any subscrib", "error"),
    (80569, "bpa-out2in", "port outside every block", "error"),
    (1955, "bpa-out2in", "no session for destination", "error"),
    (198, "bpa-out2in", "unsupported protocol", "error"),
    (508, "bpa-out2in", "GRE that is not the enhanced GRE of", "error"),
    (34, "bpa-out2in", "truncated packet", "error"),
    (4248, "bpa-in2out", "truncated packet", "error"),
    (87430, "mpls-input", "MPLS not enabled", "error"),
    (87430, "mpls-input", "MPLS input packets decapsulated", "info"),
    (4551, "lldp-input", "lldp packets received on disabled i", "error"),
    (4372, "llc-input", "unknown llc ssap/dsap", "error"),
    (212, "ens16-tx", "Tx packet drops (dpdk tx failure)", "error"),
    (22447461, "bpa-out2in", "packets translated", "error"),
    (170037, "dpdk-input", "no error", "error"))
ERRORS = THREAD_A + "\n" + THREAD_B

COUNTERS = {
    "ens16": {"rx packets": 58646859, "drops": 1231331},
    "ens16.3001": {"rx packets": 12273815, "drops": 8495},
    "ens16.3002": {"rx packets": 45753584, "drops": 856016},
    "ens19": {},
}
DIRECTION = {"ens16.3001": "in2out", "ens16.3002": "out2in"}

print("=== the threads are summed ===")
s = D.sum_errors(ERRORS)
check(s[("bpa-out2in", "block not allocated to any subscrib")] == 689458,
      "one reason printed once per thread is added, 689458")
check(s[("mpls-input", "MPLS not enabled")] == 174860, "MPLS, 174860")
check(D.sum_errors("") == {} and D.sum_errors(None) == {},
      "no text is no counters")
check(("   Count", "Node") not in s and all(isinstance(v, int)
                                           for v in s.values()),
      "the header is not a counter")
check(D.sum_errors("not a table\n   12  one\n") == {},
      "a line with fewer than three columns is not one")

print("=== which reasons the screen names ===")
check(D.classify("bpa-out2in", "block not allocated to any subscrib")[3]
      == "aimed at a block nobody holds",
      "the truncated column still finds its row")
check(D.classify("bpa-out2in", "packets translated") is None,
      "a counter that is not a drop is not one")
check(D.classify("ens16-tx", "Tx packet drops (dpdk tx failure)")[2] == "tx",
      "a transmit node is read by its suffix")
check(D.classify("bpa-in2out", "port outside every block") is None,
      "the same reason on the other node is not named there")
check(D.classify("mpls-input", "MPLS not enabled")[4] == "look",
      "a labelled frame is something to look at")

print("=== reconciliation against the box's own counters ===")
r = D.reconcile(COUNTERS, DIRECTION, s)
names = [i["name"] for i in r["interfaces"]]
check(names == ["ens16", "ens16.3001", "ens16.3002"],
      "only interfaces that dropped something are listed")
by = {i["name"]: i for i in r["interfaces"]}
check(by["ens16.3001"]["unexplained"] == 0
      and by["ens16.3001"]["explained"] == 8495,
      "ens16.3001: 8495 truncated packets explain 8495 drops exactly")
check(by["ens16.3002"]["explained"] == 855983
      and by["ens16.3002"]["unexplained"] == 33,
      "ens16.3002: six reasons add to 855983, 33 are left")
check(by["ens16"]["own"] == 366820,
      "the parent's own drops are its counter less its sub-interfaces'")
check(by["ens16"]["explained"] == 193128
      and by["ens16"]["unexplained"] == 173692,
      "the parent: MPLS, LLDP, LLC and tx explain 193128, 173692 are not")
check(by["ens16"]["over"] == 0, "nothing is counted twice here")
check(by["ens16.3002"]["reasons"][0]["count"] == 689458,
      "reasons are listed biggest first")
check(r["elsewhere"] == [], "nothing was left without an interface")

print("=== what cannot be given to one interface ===")
two = dict(DIRECTION, ens19="out2in")
r2 = D.reconcile(dict(COUNTERS, ens19={"drops": 5}), two, s)
check(any(e["node"] == "bpa-out2in" and e["count"] == 689458
          for e in r2["elsewhere"]),
      "two interfaces on out2in: its reasons are listed apart, not guessed")
check({i["name"]: i for i in r2["interfaces"]}["ens16.3002"]["explained"] == 0,
      "and neither interface is credited with them")
ttl = D.reconcile({"a": {"drops": 3}}, {},
                  {("ip4-input", "ip4 ttl <= 1"): 3})
check(ttl["elsewhere"][0]["count"] == 3
      and ttl["interfaces"][0]["unexplained"] == 3,
      "a reason tied to no interface is elsewhere, and the port keeps its gap")
over = D.reconcile({"a": {"drops": 10}}, {"a": "in2out"},
                   {("bpa-in2out", "truncated packet"): 25})
check(over["interfaces"][0]["over"] == 15
      and over["interfaces"][0]["unexplained"] == 0,
      "reasons above the counter are said, never a negative remainder")
check(D.reconcile({"a": {"drops": 0}}, {}, {})["interfaces"] == [],
      "a box that dropped nothing lists nothing")

print("=== a TAP is not a second physical port ===")
tap = D.reconcile(dict(COUNTERS, tap4096={"rx packets": 1, "drops": 1}),
                  DIRECTION, s)
check(tap["elsewhere"] == []
      and {i["name"]: i for i in tap["interfaces"]}["ens16"]["explained"]
      == 193128,
      "a TAP that dropped one packet leaves the link-layer reasons on ens16")
queue = D.reconcile({"a": {"drops": 10}}, {"a": "out2in"},
                    {("bpa-out2in-handoff",
                      "packets dropped by congestion"): 182})
check(queue["interfaces"][0]["over"] == 0
      and queue["elsewhere"][0]["count"] == 182,
      "a full handoff queue is not credited to an interface's counter")

print("=== helpers ===")
check(D.is_sub_interface("ens16.3002") and not D.is_sub_interface("ens16"),
      "a dot in the name is a sub-interface")
check(D.is_physical("ens16") and not D.is_physical("tap4096")
      and not D.is_physical("ens16.3002") and not D.is_physical("local0"),
      "a port is not a TAP, the null interface or a sub-interface")
check(D.percent(856016, 45753584) == "1.9%" and D.percent(5, 0) == "-",
      "percent to one decimal, and a dash for nothing received")

print("=== the screen ===")
lines = D.render(r)
text = "\n".join(lines)
check("dropped 1231331 of 58646859 received (2.1%)" in text,
      "the parent's line says what it dropped of what it received")
check("173692  not explained by any counter read" in text,
      "the remainder is a number on the screen")
check(max(len(line) for line in lines) <= 79, "no row is wider than 79")
check(max(len(line) for line in D.render(D.reconcile(
    {"x" * 40: {"rx packets": 10 ** 12, "drops": 10 ** 11}},
    {"x" * 40: "out2in"},
    {("bpa-out2in", "no session for destination"): 10 ** 11}))) <= 79,
    "nor at the widest value a counter can have")
check(D.render({"interfaces": [], "elsewhere": []})
      == ["  no interface has dropped a packet"], "an empty box says so")

print()
if fail:
    print(f"{fail} FAILURES")
    sys.exit(1)
print("ALL TESTS PASSED")
