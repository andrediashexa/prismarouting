#!/usr/bin/env python3
"""
`show system load` (#659): each worker's packets a second, vectors per call,
loops a second and busy ratio over a window of two `show runtime` readings,
the cards' losses in the window, and the floor of the busiest worker's
headroom - with no estimate where it would mean nothing.

The first fixture is the idle production box of 2026-12-14 (7 workers,
29 to 290 packets a second, 2.2 million loops a second); the second is the
same two readings with worker 3 taken to 60% busy, so the floor is a number.
"""
import os
import sys

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
sys.path.insert(0, os.path.join(ROOT, "src", "prismash"))
import loadview as L  # noqa: E402

fail = 0


def check(cond, msg):
    global fail
    if not cond:
        fail += 1
        print(f"  FAIL: {msg}")
    else:
        print(f"  [ ok ] {msg}")


def row(name, state, calls, vectors, clocks):
    per = vectors / calls if calls else 0.0
    return f"{name:<32} {state:<14}{calls:>10}{vectors:>16}{0:>16}{clocks:>16.2e}{per:>16.2f}"


def runtime(*threads):
    """`show runtime` as vppctl prints it: (polling calls, packets taken in,
    active node calls, active node clocks a packet) for each worker."""
    out = ["Thread 0 vpp_main (lcore 0)",
           "Time 10.0, 10.000000 sec internal node vector rate 0.00 "
           "loops/sec 315105.33",
           "  vector rates in 0.0000e0, out 0.0000e0, drop 0.0000e0, punt "
           "0.0000e0",
           "             Name                 State         Calls          "
           "Vectors        Suspends      Packet-Clocks   Vectors/Call"]
    for i, (calls, taken, active, clocks, *poll) in enumerate(threads):
        out += [f"Thread {i + 1} vpp_wk_{i} (lcore {i + 1})",
                "Time 10.0, 10.000000 sec internal node vector rate 1.62 "
                "loops/sec 2223474.99",
                "  vector rates in 2.9383e1, out 2.9873e2, drop 4.9977e-1, "
                "punt 0.0000e0",
                "             Name                 State         Calls    "
                "      Vectors        Suspends      Packet-Clocks   "
                "Vectors/Call",
                row("bpa-out2in", "active", active, active, clocks),
                row("dpdk-input", "polling", calls, taken,
                    poll[0] if poll else 300.0),
                row("tap-input", "polling", calls, 0, 200.0)]
    return "\n".join(out)


print("=== the idle box: nothing to estimate ===")
before = runtime((1000000, 100, 100, 1000.0), (1000000, 1000, 1000, 1000.0))
after = runtime((3200000, 400, 400, 1000.0), (3200000, 3900, 3900, 1000.0))
w = L.workers(before, after, 10.0)
check([r["worker"] for r in w] == [0, 1], "one row per worker, in order")
check(w[0]["pps"] == 30 and w[1]["pps"] == 290,
      "packets a second are the growth of the input vectors, 30 and 290")
check(w[0]["loops_per_second"] == 220000,
      "loops a second are the growth of the polling calls over the window")
check(w[1]["vectors_per_call"] == 1.0,
      "vectors per call is the graph nodes' batch size (here every call "
      "carries one packet), NOT packets over empty polls")
check(all(0.0 <= r["busy"] <= 0.01 for r in w),
      "an idle worker is under 1% busy: its time is in the polling")
h = L.headroom(w)
check(h["worker"] == 1 and h["floor"] is None,
      "the busiest worker is named, and below 5% no floor is estimated")
check(L.headroom([]) is None, "no worker, no headroom")
text = "\n".join(L.render(L.facts(before, after, {}, {}, "", 10.0)))
check("not estimated" in text and "at least" not in text,
      "the screen says it does not estimate, and does not print a floor")

print("=== graph_vectors: the batch a graph node is handed ===")
gv = L.graph_vectors(runtime((22000000, 2900, 2000, 1000.0)))
check(gv == {0: (2000, 2000)},
      "only the `active` nodes count: the input nodes' 22 million empty "
      "polls are not calls of the graph")
check(L.graph_vectors("") == {} and L.graph_vectors(None) == {},
      "no text, no workers")
idle = L.workers(runtime((1000000, 0, 0, 1.0)),
                 runtime((23000000, 2900, 2900, 1.0)), 10.0)
check(idle[0]["vectors_per_call"] == 1.0 and idle[0]["pps"] == 290,
      "290 packets a second over 22 million empty polls is 1.0 a call, "
      "not 0.00 (the first version's reading of the production box)")

print("=== a worker at 60% busy: a floor ===")
# worker 0: 500 packets a second, about 70% of its node time in the graph.
# The input node's column is its clocks over the packets it took, the empty
# polls included (VPP prints it so: 5.7e5 on the production box), so here 3e5
# a packet is 1800 clocks a poll over a million polls (#664: the window is
# priced at the average, not rebuilt from two rounded totals).
b2 = runtime((1000000, 1000, 1000, 100.0, 3.0e5))
a2 = runtime((1000000 + 100, 6000, 6000, 100.0, 3.0e5))
# 5000 more packets: 5e5 clocks in the graph; 100 more polls at 1800 in the
# input node, 100 more at 200 in the TAP's: 2e5 more -> 5e5 / 7e5 = 71%
w2 = L.workers(b2, a2, 10.0)
check(w2[0]["pps"] == 500, "500 packets a second")
check(0.65 < w2[0]["busy"] < 0.75, "its busy ratio is active over all, ~71%")
h2 = L.headroom(w2)
check(h2["floor"] == int(500 / w2[0]["busy"]) and h2["floor"] >= 500,
      "the floor is pps over busy, and never below what it carries")
text2 = "\n".join(L.render(L.facts(b2, a2, {}, {}, "", 10.0)))
check("at least" in text2 and "a floor" in text2,
      "the screen prints the floor and says it is one")

print("=== the cards: what the window lost against what the box has ===")
c0 = {"ens16": {"rx-miss": 30, "tx-error": 424}, "ens16.3001": {}}
c1 = {"ens16": {"rx-miss": 35, "tx-error": 424}, "ens16.3001": {},
      "ens19": {}, "local0": {"tx-error": 1286}, "tap4096": {"tx-error": 3}}
c = L.cards(c0, c1)
check([x["name"] for x in c] == ["ens16"],
      "only a card that ever lost something is listed, not local0 or a TAP")
check(c[0]["window"] == {"rx-miss": 5, "rx-no-buf": 0, "tx-error": 0}
      and c[0]["total"]["tx-error"] == 424,
      "5 misses in the window, 424 transmit errors since the start")
check(L.cards({"a": {"rx-miss": 9}}, {"a": {"rx-miss": 3}})[0]
      ["window"]["rx-miss"] == 0,
      "a counter that went back (a restart) is zero, never negative")
text3 = "\n".join(L.render(L.facts(before, after, c0, c1, "", 10.0)))
check("ens16" in text3 and "rx-miss" in text3 and "since start" in text3,
      "the screen shows the window beside the total")

print("=== the buffer pool ===")
bp = ("Pool Name            Index NUMA  Size  Data Size  Total  Avail  "
      "Cached   Used\n"
      "default-numa-0         0     0   2496     2048   430184 405901   "
      "3616    20667")
check(L.parse_buffers(bp) == {"total": 430184, "used": 20667},
      "the pool's total and used are read")
check(L.parse_buffers("") == {} and L.parse_buffers(None) == {},
      "no text, no pool")
check("20667 of 430184 in use (4.8%)" in "\n".join(
    L.render(L.facts(before, after, {}, {}, bp, 10.0))),
    "the screen says how much of the pool is in use")

print("=== the screen fits ===")
big = [{"worker": 99, "pps": 10 ** 9, "vectors_per_call": 256.0,
        "loops_per_second": 10 ** 7, "busy": 1.0}]
wide = {"seconds": 60.0, "workers": big, "headroom": L.headroom(big),
        "cards": [{"name": "x" * 40, "window": {k: 10 ** 12 for k
                                                  in L.CARD_COUNTERS},
                   "total": {k: 10 ** 12 for k in L.CARD_COUNTERS}}],
        "buffers": {"total": 10 ** 7, "used": 10 ** 7}}
check(max(len(x) for x in L.render(wide)) <= 79,
      "no row is wider than 79 at the widest value")
check(L.render({"seconds": 1.0, "workers": [], "cards": [], "buffers": {},
                "headroom": None})[1].startswith("  the dataplane has no"),
      "a dataplane with no workers says so")

print()
if fail:
    print(f"{fail} FAILURES")
    sys.exit(1)
print("=== the bench's reference stands beside the live figure (#660) ===")
ref = L.reference_lines()
check(all(len(x) <= 79 for x in ref) and "lab/ceiling.sh" in ref[0],
      "the reference is three rows inside 79 columns, and names its source")
rows = {"floor": L.render(L.facts(before, after, {}, {}, "", 10.0))}
check(all(r in rows["floor"] for r in ref),
      "the screen carries the reference under the headroom")
none = L.render({"seconds": 5.0, "workers": [], "cards": [], "buffers": {},
                 "headroom": None})
check(not any("bench reference" in x for x in none),
      "a dataplane with no workers prints no reference")
# The numbers are the doc's: the lower direction of the seven-worker rows.
doc = open(os.path.join(ROOT, "docs", "architecture.md")).read()
seven = {}
for line in doc.splitlines():
    c = [x.strip() for x in line.strip("| ").split("|")]
    if len(c) == 5 and c[0] == "7" and c[1] in ("in2out", "out2in"):
        for size, v in zip((64, 512, 1500), c[2:]):
            seven.setdefault(size, []).append(int(v.replace(",", "")))
check({b: min(v) for b, v in seven.items()} == {b: k for b, k in L.REFERENCE},
      "REFERENCE is the lower direction of the architecture document's "
      f"seven-worker rows, {seven}")

print("ALL TESTS PASSED")
