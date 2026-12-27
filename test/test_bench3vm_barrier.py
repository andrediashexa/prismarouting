#!/usr/bin/env python3
"""
What lab/bench3vm_barrier.py reads and says (#728): the loss of a phase from
the eight clients' reports, the call times, the noise between the two
baselines, and the one thing a run must show before it may say a command is
harmless - that the positive control was seen.

Built from files on disk in the shape the lab leaves, so the reader is driven
without a box. What it does NOT prove is that the box's barrier shows up in
those files: only a run of lab/bench3vm.sh barrier does, and its first line
of judgement is that check.
"""
import json
import os
import sys
import tempfile

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
sys.path.insert(0, os.path.join(ROOT, "lab"))
import bench3vm_barrier as B  # noqa: E402

fail = 0


def check(cond, msg):
    global fail
    if not cond:
        fail += 1
        print(f"  FAIL: {msg}")
    else:
        print(f"  [ ok ] {msg}")


def write_phase(run, phase, sent, lost, calls=(), clients=8):
    """The files a phase leaves: `clients` reports splitting sent and lost, a call-time file."""
    for n in range(1, clients + 1):
        with open(os.path.join(run, f"iperf-{phase}-{n}.json"), "w") as f:
            json.dump({"end": {"sum": {"packets": sent // 8,
                                       "lost_packets": lost // 8}}}, f)
    if calls:
        with open(os.path.join(run, f"lat-{phase}.txt"), "w") as f:
            f.write("".join(f"{c}\n" for c in calls))


print("=== percentile and the readers ===")
check(B.percentile([], 50) == 0, "no figures is 0")
check(B.percentile([5], 99) == 5 and B.percentile([1, 2, 3, 4], 50) == 2,
      "nearest rank: one figure, and the median of four")
check(B.percentile(list(range(1, 101)), 99) == 99
      and B.percentile(list(range(1, 101)), 100) == 100,
      "the 99th of a hundred is the 99th")
with tempfile.TemporaryDirectory() as d:
    check(B.read_json(os.path.join(d, "none")) is None, "a missing file is None")
    with open(os.path.join(d, "bad"), "w") as f:
        f.write("{not json")
    check(B.read_json(os.path.join(d, "bad")) is None,
          "a client that died, and left no JSON, is None")
    write_phase(d, "base", 8000, 80, [1000, 2000, 3000])
    check(B.loss_of(d, "base") == (8000, 80, 8), "loss_of sums the eight clients")
    check(B.loss_of(d, "hw") == (0, 0, 0), "a phase nobody ran reports no client")
    check(B.latencies(d, "base") == [1000, 2000, 3000]
          and B.latencies(d, "hw") == [], "latencies, and none for a phase with no loop")
    with open(os.path.join(d, "lat-x.txt"), "w") as f:
        f.write("10\nnot a number\n\n20\n")
    check(B.latencies(d, "x") == [10, 20], "a line that is no number is skipped")
    s = B.summarise(d, "base")
    check(s["sent"] == 8000 and s["lost"] == 80 and abs(s["loss_pct"] - 1.0) < 1e-9
          and s["calls"] == 3 and s["max"] == 3000 and s["clients"] == 8,
          f"summarise: {s}")
    check(B.summarise(d, "none")["loss_pct"] == 0.0,
          "no datagrams is no loss, not a division by zero")


def rows_of(run):
    return {p: B.summarise(run, p) for p in B.PHASES}


def run_with(base, base2, version, hw, detail, hw_calls=(2000,) * 50,
             detail_calls=(4_000_000,) * 5, clients=8):
    """A run's directory: loss in hundredths of a percent of 80,000 datagrams."""
    d = tempfile.mkdtemp()
    n = 80000
    write_phase(d, "base", n, base * 8, clients=clients)
    write_phase(d, "base2", n, base2 * 8, clients=clients)
    write_phase(d, "version", n, version * 8, [1500] * 50, clients)
    write_phase(d, "hw", n, hw * 8, hw_calls, clients)
    write_phase(d, "detail", n, detail * 8, detail_calls, clients)
    return d


print("\n=== the echoes: pings(), stalls() ===")
with tempfile.TemporaryDirectory() as d:
    with open(os.path.join(d, "ping-hw.txt"), "w") as f:
        f.write("PING 198.51.100.1 (198.51.100.1) 56(84) bytes of data.\n")
        for ms in (0.4, 0.5, 9.1, 0.6, 12.0):
            f.write(f"64 bytes from 198.51.100.1: icmp_seq=1 ttl=62 time={ms} ms\n")
        f.write("--- 198.51.100.1 ping statistics ---\n")
        f.write("5 packets transmitted, 4 received, 20% packet loss, time 20ms\n")
    rt, sent, got = B.pings(d, "hw")
    check(rt == [0.4, 0.5, 9.1, 0.6, 12.0] and sent == 5 and got == 4,
          f"pings: the times, and the summary's counts: {rt} {sent} {got}")
    check(B.pings(d, "none") == ([], 0, 0), "no log is no echoes")
    s = B.summarise(d, "hw")
    check(s["ping_n"] == 5 and s["ping_slow"] == 2 and s["ping_lost"] == 1
          and s["ping_max"] == 12.0, f"summarise carries the echoes: {s}")


def with_pings(run, phase, slow, n=1000):
    """A ping log with `slow` replies at 20 ms and the rest at 0.5 ms."""
    with open(os.path.join(run, f"ping-{phase}.txt"), "w") as f:
        for i in range(n):
            ms = 20.0 if i < slow else 0.5
            f.write(f"64 bytes from x: icmp_seq={i} ttl=62 time={ms} ms\n")
        f.write(f"{n} packets transmitted, {n} received, 0% packet loss\n")


q = run_with(base=10, base2=10, version=10, hw=10, detail=10,
             detail_calls=(2000,) * 5)
for ph, slow in (("base", 2), ("base2", 3), ("version", 4), ("hw", 4),
                 ("detail", 90)):
    with_pings(q, ph, slow)
check(B.stalls(rows_of(q), "detail") and not B.stalls(rows_of(q), "hw"),
      "echoes: the control stalls, the plain command does not")
check(B.judge(rows_of(q))[2][0] is True,
      "the control is seen by its echoes alone, with loss and calls blind")
check("HELD THE WORKERS" not in B.answer(rows_of(q)),
      "a plain command with no extra slow echoes is not said to hold anything")
with_pings(q, "hw", 80)
check(B.stalls(rows_of(q), "hw")
      and "HELD THE WORKERS" in B.answer(rows_of(q)),
      "a plain command with many slow echoes is said to hold the workers")
with_pings(q, "hw", 12)
check(not B.stalls(rows_of(q), "hw"),
      "a few more slow echoes than a quiet phase is not a stall: 12 < 2*4+10")

print("\n=== transmit failures: tx_failures(), txfails() ===")
with tempfile.TemporaryDirectory() as d:
    with open(os.path.join(d, "errors-hw.txt"), "w") as f:
        f.write("   Count      Node     Reason   Severity \n")
        f.write("  2263   ens17-tx   Tx packet drops (dpdk tx failure)   error\n")
        f.write("  4930   ens17-tx   Tx packet drops (dpdk tx failure)   error\n")
        f.write("   385   bpa-in2out   packets translated   error\n")
    check(B.tx_failures(d, "hw") == 7193, "the failures are summed over the workers")
    check(B.tx_failures(d, "none") == 0, "no errors file is none")

q = run_with(base=10, base2=10, version=10, hw=10, detail=10,
             detail_calls=(2000,) * 5)


def with_tx(run, phase, *counts):
    with open(os.path.join(run, f"errors-{phase}.txt"), "w") as f:
        for c in counts:
            f.write(f"  {c}   ens17-tx   Tx packet drops (dpdk tx failure)   error\n")


for ph, c in (("base", 0), ("base2", 396), ("version", 33), ("hw", 4000),
              ("detail", 120)):
    with_tx(q, ph, c)
check(B.txfails(rows_of(q), "hw") and not B.txfails(rows_of(q), "detail"),
      "4000 failures against a quiet 396 is a stall; 120 is not")
with_tx(q, "detail", 3000)
check(B.judge(rows_of(q))[2][0] is True,
      "the control is seen by its transmit failures alone")
check("HELD THE WORKERS" in B.answer(rows_of(q))
      and "4000 packets failed to transmit" in B.answer(rows_of(q)),
      "and the answer says how many packets failed to transmit")

print("\n=== the candidates: candidate_rows(), candidates() ===")
q = run_with(base=10, base2=10, version=10, hw=10, detail=10,
             detail_calls=(2000,) * 5)
check(B.candidate_rows(q) == {}, "a run with no candidate phases has no candidate rows")
for ph, slow, tx in (("base", 2, 0), ("base2", 3, 396), ("version", 4, 33),
                     ("hw", 80, 4000), ("detail", 90, 3000)):
    with_pings(q, ph, slow)
    with_tx(q, ph, tx)
for ph, slow, tx in (("intf", 90, 5000), ("api", 3, 20)):
    for n in range(1, 9):
        with open(os.path.join(q, f"iperf-{ph}-{n}.json"), "w") as f:
            json.dump({"end": {"sum": {"packets": 10000, "lost_packets": 10}}}, f)
    with_pings(q, ph, slow)
    with_tx(q, ph, tx)
rows = {p: B.summarise(q, p) for p in B.PHASES}
rows.update(B.candidate_rows(q))
check(sorted(B.candidate_rows(q)) == ["api", "intf"], "both candidate phases are read when they ran")
sent = B.candidates(rows)
check(len(sent) == 2 and "HELD THE WORKERS" in sent[0] and "intf" not in sent[0]
      and sent[0].startswith("`show interface` HELD"),
      f"a candidate with many slow echoes and failures is said to hold the workers: {sent[0][:80]}")
check(sent[1].startswith("the binary API's `sw_interface_dump` did not hold the workers"),
      f"a candidate as quiet as the baselines is said not to: {sent[1][:90]}")
check("show interface" in B.table(rows) or "intf" in B.table(rows),
      "the table carries the candidates")
check(B.candidates({p: rows[p] for p in B.PHASES}) == [],
      "no candidates in the rows, no sentences")

print("\n=== noise, excess and costs() ===")
d = run_with(base=10, base2=14, version=12, hw=13, detail=900)
r = rows_of(d)
check(abs(B.noise(r) - 0.04) < 1e-9, f"noise is the gap between the baselines: {B.noise(r)}")
check(abs(B.excess(r, "hw") - 0.01) < 1e-9, f"excess against their mean: {B.excess(r, 'hw')}")
check(not B.costs(r, "hw") and B.costs(r, "detail"),
      "inside the noise costs nothing; the control costs")
d0 = run_with(base=0, base2=0, version=0, hw=1, detail=900)
check(not B.costs(rows_of(d0), "hw"),
      "two zero baselines do not make 0.001% a finding: the floor holds")

print("\n=== judge(): the bench first, then the answer ===")
j = dict((s.split(":")[0].split(" ")[0] + str(i), ok)
         for i, (ok, s) in enumerate(B.judge(r)))
verdicts = [ok for ok, _ in B.judge(r)]
check(verdicts == [True, True, True], f"a clean run passes all three: {verdicts}")
blind = run_with(base=10, base2=10, version=10, hw=10, detail=10,
                 detail_calls=(2000,) * 5)
check(B.judge(rows_of(blind))[2][0] is False,
      "a bench that does not see the control is blind and says so, "
      "whatever it reads for the plain command")
slow_only = run_with(base=10, base2=10, version=10, hw=10, detail=10,
                     detail_calls=(900_000,) * 5)
check(B.judge(rows_of(slow_only))[2][0] is True,
      "a stall seen only as a slow call still counts: the barrier was held")
over = run_with(base=900, base2=900, version=900, hw=900, detail=900)
check(B.judge(rows_of(over))[1][0] is False,
      "a bench past its own rate is refused before it is believed")
short = run_with(base=10, base2=10, version=10, hw=10, detail=900, clients=6)
check(B.judge(rows_of(short))[0][0] is False,
      "a phase with clients missing is not a measurement")

print("\n=== table(), answer() and main() ===")
t = B.table(r)
check(all(p in t for p in B.PHASES) and "loss %" in t, "every phase has a row")
check("LOST" not in B.answer(r) and "inside the bench's own spread" in B.answer(r),
      "inside the noise the answer says so")
d2 = run_with(base=10, base2=10, version=10, hw=200, detail=900)
check("LOST" in B.answer(rows_of(d2)), "a plain command that costs packets says LOST")
check(B.main(["x"]) == 2, "no directory is a usage error")
import io  # noqa: E402
import contextlib  # noqa: E402
buf = io.StringIO()
with contextlib.redirect_stdout(buf):
    rc_ok = B.main(["x", d])
    rc_blind = B.main(["x", blind])
check(rc_ok == 0 and rc_blind == 1,
      "main exits 0 on a seen control and 1 on a blind bench")

print()
print("ALL TESTS PASSED" if not fail else f"{fail} FAILURES")
sys.exit(1 if fail else 0)
