#!/usr/bin/env python3
"""What a vppctl command costs the traffic going through the box (#728).

  bench3vm_barrier.py <run directory>

lab/bench3vm.sh barrier sends constant 64-byte UDP from eight subscribers and,
during each phase, loops one vppctl command on the box. This reads what it
left in the run directory:

  iperf-<phase>-<n>.json   the eight clients' reports; the SERVER's count of
                           datagrams sent and lost is in `end.sum`
  lat-<phase>.txt          the time of each call of the loop, in microseconds

and prints, per phase, the loss and how long a call took, then says whether
the instrument could see anything at all.

THE PHASES, and what each is for:

  base      no command: what the bench loses on its own.
  version   `show version`, mp-safe: the cost of running vppctl at all. The
            latency of everything else is read against it.
  hw        `show hardware-interfaces`, what the SNMP agent runs.
  detail    `show hardware-interfaces detail`, which stopped the workers for
            about 4 s on the first production box (2026-12-24): the POSITIVE
            CONTROL. A bench that does not see that one cannot say the plain
            command is harmless, only that it saw nothing.
  base2     no command again, last: whether the bench drifted over the run.

NOISE is the difference between base and base2, because that is two runs of
the same thing. A phase is said to cost packets only when it loses more than
that, and more than a floor (NOISE_FLOOR) so that two zeros do not make a
bench that finds a cost in 0.001%.
"""
import json
import math
import os
import sys

PHASES = ("base", "version", "hw", "detail", "base2")

#: Candidates for what the SNMP agent asks instead of `show hardware-interfaces`
#: (#728). Run after `detail` and before `base2`; a run made before they
#: existed has no files for them and they are left out, not read as zeros.
CANDIDATES = ("intf", "api")
#: Below this many percentage points of difference, nothing is claimed
#: whatever the two baselines happened to say.
NOISE_FLOOR = 0.02

#: A baseline losing more than this is a bench past its rate, and nothing
#: measured on it says anything about the command.
BASE_CEILING = 2.0


def percentile(values, p):
    """The p-th percentile (0-100) of a list, by nearest rank; 0 for none."""
    if not values:
        return 0
    v = sorted(values)
    k = max(0, min(len(v) - 1, math.ceil(p / 100.0 * len(v)) - 1))
    return v[k]


def read_json(path):
    """A file as JSON, or None for one missing or not JSON (a client that died)."""
    try:
        with open(path) as f:
            return json.load(f)
    except (OSError, ValueError):
        return None


def loss_of(run, phase):
    """
    (datagrams sent, datagrams lost, clients that reported) for one phase,
    summed over the eight clients. A UDP client's report carries the
    server's count in end.sum.
    """
    sent = lost = got = 0
    for n in range(1, 9):
        j = read_json(os.path.join(run, f"iperf-{phase}-{n}.json"))
        s = ((j or {}).get("end") or {}).get("sum") or {}
        if "packets" in s:
            got += 1
            sent += int(s.get("packets") or 0)
            lost += int(s.get("lost_packets") or 0)
    return sent, lost, got


def latencies(run, phase):
    """The call times of a phase in microseconds; [] when it ran no command."""
    out = []
    try:
        with open(os.path.join(run, f"lat-{phase}.txt")) as f:
            for line in f:
                line = line.strip()
                if line.isdigit():
                    out.append(int(line))
    except OSError:
        pass
    return out


#: A reply later than this is a stall the traffic felt. An echo through three
#: guests and a CGNAT is well under it when nothing holds the workers.
SLOW_MS = 5.0


def pings(run, phase):
    """
    (round trips in ms, echoes sent, echoes answered) from the ping log of a
    phase: the `time=` of each reply and the summary line's counts. ([], 0, 0)
    when there is no log.
    """
    rtts, sent, got = [], 0, 0
    try:
        with open(os.path.join(run, f"ping-{phase}.txt")) as f:
            for line in f:
                i = line.find("time=")
                if i >= 0:
                    try:
                        rtts.append(float(line[i + 5:].split()[0]))
                    except (ValueError, IndexError):
                        pass
                if "packets transmitted" in line:
                    w = line.replace(",", " ").split()
                    try:
                        sent, got = int(w[0]), int(w[3])
                    except (ValueError, IndexError):
                        pass
    except OSError:
        pass
    return rtts, sent, got


def tx_failures(run, phase):
    """
    The dataplane's own count of packets it failed to transmit in a phase:
    the `Tx packet drops (dpdk tx failure)` rows of `show errors`, summed over
    the workers. The same counter the production box reports as tx-error, and
    ZERO on a bench that is not being held: the one figure here with a quiet
    baseline, which is why the judgement leans on it and not on bulk loss.
    """
    n = 0
    try:
        with open(os.path.join(run, f"errors-{phase}.txt")) as f:
            for line in f:
                if "Tx packet drops" in line:
                    w = line.split()
                    if w and w[0].isdigit():
                        n += int(w[0])
    except OSError:
        pass
    return n


def summarise(run, phase):
    """One phase as a dict: sent, lost, loss_pct, clients, calls, p50, p99, max."""
    sent, lost, got = loss_of(run, phase)
    lat = latencies(run, phase)
    rtts, psent, pgot = pings(run, phase)
    return {"phase": phase, "sent": sent, "lost": lost, "clients": got,
            "ping_n": len(rtts), "ping_p99": percentile(rtts, 99),
            "ping_max": max(rtts) if rtts else 0.0,
            "ping_slow": sum(1 for r in rtts if r > SLOW_MS),
            "ping_lost": max(0, psent - pgot),
            "tx_fail": tx_failures(run, phase),
            "loss_pct": 100.0 * lost / sent if sent else 0.0,
            "calls": len(lat), "p50": percentile(lat, 50),
            "p99": percentile(lat, 99), "max": max(lat) if lat else 0}


def noise(rows):
    """Percentage points between the two baselines: the bench's own spread."""
    return abs(rows["base"]["loss_pct"] - rows["base2"]["loss_pct"])


def excess(rows, phase):
    """How much more of the traffic a phase lost than the baselines, in points."""
    base = (rows["base"]["loss_pct"] + rows["base2"]["loss_pct"]) / 2
    return rows[phase]["loss_pct"] - base


def costs(rows, phase):
    """True when a phase lost more than the noise and the floor allow."""
    return excess(rows, phase) > max(noise(rows), NOISE_FLOOR)


def txfails(rows, phase):
    """
    True when a phase failed to transmit clearly more than any quiet phase:
    three times the worst of them and at least 200 more. `show version` is
    one of the quiet ones because it is what running vppctl costs.
    """
    quiet = max(rows[p]["tx_fail"] for p in ("base", "base2", "version"))
    return rows[phase]["tx_fail"] >= 3 * quiet + 200


def stalls(rows, phase):
    """
    True when a phase had clearly more slow echoes than any quiet phase: the
    workers stood still long enough for replies to come late. "Clearly" is
    twice the worst quiet phase and at least 10 more.
    """
    quiet = max(rows[p]["ping_slow"] for p in ("base", "base2", "version"))
    return rows[phase]["ping_slow"] >= 2 * quiet + 10


def judge(rows):
    """
    [(ok, sentence)]: what the run shows. The first two are about the bench;
    the rest are the answer.
    """
    out = []
    ready = all(rows[p]["clients"] == 8 for p in PHASES)
    out.append((ready, "every phase had all eight clients report"))
    base = max(rows["base"]["loss_pct"], rows["base2"]["loss_pct"])
    out.append((base <= BASE_CEILING,
                f"the bench alone loses {base:.3f}%, under {BASE_CEILING}%: "
                "it is not past its rate"))
    # The instrument must see the stop it is known to make. Either the loss
    # rises, or one call takes at least a hundred times a call of the
    # control: the barrier held while the command ran.
    slow = rows["detail"]["max"] >= 100 * max(1, rows["version"]["p99"])
    sees = (costs(rows, "detail") or slow or stalls(rows, "detail")
            or txfails(rows, "detail"))
    out.append((sees,
                "the positive control is seen: `detail` lost "
                f"{rows['detail']['loss_pct']:.3f}% against {base:.3f}% and "
                f"its slowest call took {rows['detail']['max'] / 1000:.1f} ms "
                f"against {rows['version']['p99'] / 1000:.1f} ms for the "
                f"control's 99th percentile; {rows['detail']['tx_fail']} "
                "transmit failures"))
    return out


def table(rows):
    """The phases as text, one row each, the candidates after the five."""
    lines = [f"  {'phase':8s} {'sent':>10s} {'lost':>8s} {'loss %':>8s} "
             f"{'calls':>6s} {'p50 ms':>8s} {'p99 ms':>8s} {'max ms':>8s}"
             f" | {'echoes':>6s} {'slow':>5s} {'p99 ms':>7s} {'max ms':>7s}"
             f" | {'tx fail':>8s}"]
    for p in [x for x in PHASES + CANDIDATES if x in rows]:
        r = rows[p]
        lines.append(f"  {p:8s} {r['sent']:10d} {r['lost']:8d} "
                     f"{r['loss_pct']:8.3f} {r['calls']:6d} "
                     f"{r['p50'] / 1000:8.1f} {r['p99'] / 1000:8.1f} "
                     f"{r['max'] / 1000:8.1f}"
                     f" | {r['ping_n']:6d} {r['ping_slow']:5d} "
                     f"{r['ping_p99']:7.1f} {r['ping_max']:7.1f}"
                     f" | {r['tx_fail']:8d}")
    return "\n".join(lines)


def answer(rows):
    """The sentence this run was run for: does plain show hardware-interfaces cost packets."""
    hw = rows["hw"]
    extra = excess(rows, "hw")
    d = excess(rows, "detail")
    base = f"noise {noise(rows):.3f} points, floor {NOISE_FLOOR}"
    over = (hw["p50"] - rows["version"]["p50"]) / 1000
    seen = (f"; echoes later than {SLOW_MS:.0f} ms: base "
            f"{rows['base']['ping_slow']}/{rows['base2']['ping_slow']}, "
            f"show version {rows['version']['ping_slow']}, hw "
            f"{hw['ping_slow']}, detail {rows['detail']['ping_slow']}; "
            f"transmit failures: base {rows['base']['tx_fail']}/"
            f"{rows['base2']['tx_fail']}, show version "
            f"{rows['version']['tx_fail']}, hw {hw['tx_fail']}, detail "
            f"{rows['detail']['tx_fail']}")
    base += seen
    if (stalls(rows, "hw") or txfails(rows, "hw")) and not costs(rows, "hw"):
        return (f"`show hardware-interfaces` HELD THE WORKERS: "
                f"{hw['tx_fail']} packets failed to transmit and "
                f"{hw['ping_slow']} echoes came later than {SLOW_MS:.0f} ms "
                f"(slowest {hw['ping_max']:.1f} ms) and the bulk traffic "
                f"lost {extra:+.3f} points ({base}); a call took {over:+.1f} "
                f"ms over `show version`. `detail`: {d:+.3f} points.")
    if costs(rows, "hw"):
        return (f"`show hardware-interfaces` LOST {extra:.3f} points more "
                f"than the baselines ({base}); a call took {over:+.1f} ms "
                f"against `show version`, the slowest {hw['max'] / 1000:.1f} "
                f"ms. `detail`: {d:+.3f} points.")
    return (f"`show hardware-interfaces` lost {extra:+.3f} points against "
            f"the baselines, inside the bench's own spread ({base}); a call "
            f"took {over:+.1f} ms over `show version`, the slowest "
            f"{hw['max'] / 1000:.1f} ms. `detail`: {d:+.3f} points.")


LABELS = {"intf": "`show interface`", "api": "the binary API's `sw_interface_dump`"}


def candidate_rows(run):
    """{phase: summary} for the candidate phases this run has; none for a run that made none."""
    return {c: summarise(run, c) for c in CANDIDATES if loss_of(run, c)[2] > 0}


def candidates(rows):
    """
    One sentence per candidate phase in `rows`: whether it held the workers by
    the same two readings the plain command is judged by. Said only about a
    phase that ran; the control having been seen is judge()'s to refuse.
    """
    out = []
    for c in CANDIDATES:
        if c not in rows:
            continue
        r = rows[c]
        held = stalls(rows, c) or txfails(rows, c)
        quiet_tx = max(rows[p]["tx_fail"] for p in ("base", "base2", "version"))
        quiet_slow = max(rows[p]["ping_slow"] for p in ("base", "base2", "version"))
        out.append(
            f"{LABELS[c]} {'HELD THE WORKERS' if held else 'did not hold the workers'}: "
            f"{r['tx_fail']} transmit failures (quiet phases at most {quiet_tx}), "
            f"{r['ping_slow']} echoes later than {SLOW_MS:.0f} ms (quiet at most "
            f"{quiet_slow}), a call took {r['p50'] / 1000:.1f} ms at the median.")
    return out


def main(argv):
    """Print the table, what the bench could see, and the answer; 1 on a failed check."""
    if len(argv) != 2:
        print(__doc__)
        return 2
    run = argv[1]
    rows = {p: summarise(run, p) for p in PHASES}
    rows.update(candidate_rows(run))
    print(table(rows))
    print()
    bad = 0
    for ok, sentence in judge(rows):
        print(f"  [{' ok ' if ok else 'FAIL'}] {sentence}")
        bad += 0 if ok else 1
    print()
    print("  " + answer(rows))
    for line in candidates(rows):
        print("  " + line)
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
