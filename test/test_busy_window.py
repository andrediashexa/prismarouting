#!/usr/bin/env python3
"""
A worker's busy ratio from two `show runtime` readings (#664).

`show system load` printed 100.0% for a worker that was not busy, twice, on the
first production box, and 0.0% for one carrying 14,000 packets a second. The
cause is in the fixture: the Packet-Clocks column is printed to three digits and
the old code subtracted two cumulative totals rebuilt from it. Six and a half
hours in, a worker's polling node holds 1.9e13 clocks, three digits of that is
2e10, and the window holds 1e10: the difference came out between -2.2e10 and
+1.9e10. A negative total read as 0% and a total near zero read as 100%.
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "src", "prismash"))
sys.path.insert(0, HERE)
import tuneadvice as T  # noqa: E402
import runtime_664_fixture as F  # noqa: E402

fail = 0


def check(cond, msg):
    global fail
    if not cond:
        fail += 1
        print(f"  FAIL: {msg}")
    else:
        print(f"  [ ok ] {msg}")


a, b = T.runtime_clocks(F.BEFORE), T.runtime_clocks(F.AFTER)

print("=== the defect, as the box showed it ===")
old = {w: b[w]["all"] - a[w]["all"] for w in b}
check(sum(1 for v in old.values() if v < 0) >= 3,
      f"the difference of two totals is negative for several workers: "
      f"{sorted(round(v / 1e9, 1) for v in old.values())} billion clocks")
check(max(old.values()) > 1e10,
      "and above ten billion for others, in a window that holds about ten")

print("=== the estimate ===")
busy = T.busy_between(a, b)
check(sorted(busy) == [0, 1, 2, 3, 4, 5, 6], "a ratio for each of the 7 workers")
check(all(0.01 < v < 0.25 for v in busy.values()),
      f"none is 0% or 100% on a box at 66,000 packets a second: {busy}")
check(all(isinstance(v, float) and v <= 1.0 for v in busy.values()),
      "and none is above 1")
check(T.busy_between(a, a) == {w: 0.0 for w in a},
      "a window in which nothing ran is 0, not a number invented from rounding")

print("=== _window_clocks: what one worker spent in the window ===")
act, tot = T._window_clocks(a[2], b[2])
check(0 < act < tot < 2e10,
      f"worker 2's graph took {act:.3g} of {tot:.3g} clocks, in a window that "
      "holds about ten billion")
check(T._window_clocks({"nodes": {}}, {"nodes": {}}) == (0.0, 0.0),
      "no rows, no clocks")

print("=== counters that went back (a `clear runtime` between the readings) ===")
back = T.busy_between(b, a)
check(all(0.0 <= v <= 1.0 for v in back.values()) and
      all(v > 0 for v in back.values()),
      f"the second reading alone is the window, and it is a ratio: {back}")

print("=== a node that had no vectors and then has them ===")
idle = ('Thread 1 vpp_wk_0 (lcore 1)\n'
        '             Name                 State         Calls          '
        'Vectors        Suspends      Packet-Clocks   Vectors/Call\n'
        'dpdk-input                       polling      %s\n'
        'ip4-input                        active       %s\n')
r0 = T.runtime_clocks(idle % ("1000000000 0 0 4.00e2 0.00",
                              "0 0 0 0.00e0 0.00"))
r1 = T.runtime_clocks(idle % ("1001000000 50 0 4.00e2 0.00",
                              "10 50 0 3.00e2 5.00"))
check(0.0 <= T.busy_between(r0, r1)[0] <= 1.0,
      "the unit that flips from per call to per vector is not a discontinuity")
huge = ('Thread 1 vpp_wk_0 (lcore 1)\n  Name State Calls Vectors Suspends '
        'Packet-Clocks Vectors/Call\n'
        'ip4-input                        active       %s\n'
        'dpdk-input                       polling      %s\n')
r2 = T.runtime_clocks(huge % ("1000 1000000 0 9.99e9 1.00", "1 0 0 1.00e0 0.00"))
r3 = T.runtime_clocks(huge % ("2000 2000000 0 9.99e9 1.00", "2 0 0 1.00e0 0.00"))
check(T.busy_between(r2, r3)[0] == 1.0,
      "a window that is all graph work is exactly 1, and not above it")

print("=== a reading without per-node rows is still the plain ratio ===")
check(T.busy_between({}, {2: {"active": 1.0, "all": 4.0}}) == {2: 0.25},
      "the bare pair")

print()
if fail:
    print(f"{fail} FAILURES")
    sys.exit(1)
print("ALL TESTS PASSED")
