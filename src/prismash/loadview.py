"""
`show system load` (#659): how hard each dataplane worker is working and how
much more the busiest could carry, read off two `show runtime`s a window apart.

WHY NOT CPU. A VPP worker polls, so its core reads 100% whether it forwards
nothing or everything. What tells them apart is what the worker does per poll:
the packets it takes per call (`vectors/call`, 1 when idle, up to 256 at the
limit), the loops it completes a second (it falls as the work per loop grows)
and the share of its node time spent in the graph rather than polling (the
busy ratio, the one `show system cpu cores` already draws). The limit of the
box is the BUSIEST worker's, not the sum: the CGNAT keeps each subscriber on
the worker that owns its block, so one worker can saturate with the rest idle.

THE ESTIMATE IS A FLOOR. Measured on the first production box on 2026-12-14,
at 29 to 290 packets a second a worker, the graph cost between 1,090 and 5,580
clocks a packet in `bpa-out2in`, against 114 for `bpa-in2out` under load
(#490): the cost per packet falls as the vectors grow. Packets a second over
the busy ratio therefore UNDERSTATES what the worker can carry, never
overstates it, and says nothing at all below MIN_BUSY. What the box can
really forward is measured on the bench (#660), not read off live traffic.

EXACT WHERE VPP IS. Packets, calls and counters are integers and are
differenced. The Clocks column is printed to three digits, so its difference
over a short window is noise: only its RATIO between two readings is used,
which is what `tuneadvice.busy_between` already did.

Pure: the Shell reads, this decides and draws.
"""
import re

import tuneadvice
from system import is_number

WIDTH = 79

#: Below this busy ratio the packets-over-busy estimate is not printed: at one
#: packet a call the cost per packet is an order of magnitude above its cost
#: under load, and the quotient would be a number with no meaning.
MIN_BUSY = 0.05

#: What one worker forwards flat out through the CGNAT's graph, in thousands of
#: packets a second, by frame size - the lower of the two directions, with
#: seven workers so that the handoff is in it (#660, docs/architecture.md, "The
#: forwarding ceiling of a worker"). Measured by lab/ceiling.sh on one CPU, with
#: the packet generator in place of the card: a REFERENCE for the bench's CPU,
#: never a promise for this box, and the card, the hypervisor and a VM's
#: hyperthreads are not in it. The first production VM, measured inside its own
#: dataplane (0.160.2, #674), processed 130 to 190 kpps a worker at 1500 B, 4 to
#: 6 times less (#697). The live figure above is a floor; this is the
#: other side of it.
REFERENCE = ((1500, 808), (512, 1100), (64, 1513))

#: The counters the dataplane prints on a card that lost something before the
#: graph saw it: the card's ring was full, the buffer pool was empty, or a
#: transmit failed.
CARD_COUNTERS = ("rx-miss", "rx-no-buf", "tx-error")


def parse_buffers(text):
    """
    {"total", "used"} out of `show buffers`: the sums of the Total and Used
    columns over its pools. {} when the text has no pool row.
    """
    total = used = 0
    seen = False
    for line in (text or "").splitlines():
        w = line.split()
        # name, index, numa, size, data size, total, avail, cached, used
        if len(w) >= 9 and all(is_number(x) for x in w[1:9]) \
                and not w[0] == "Pool":
            total += int(w[5])
            used += int(w[8])
            seen = True
    return {"total": total, "used": used} if seen else {}


_ROW = re.compile(r"^(.*?)\s+(\d+)\s+(\d+)\s+(\d+)\s+[\d.]+(?:e[-+]?\d+)?"
                  r"\s+[\d.]+\s*$")


def graph_vectors(text):
    """
    {worker: (calls, vectors)}: the cumulative calls and vectors of the
    worker's graph nodes in state `active` - the nodes that run only with
    packets - from `show runtime`. Their vectors over their calls is the
    average size of the batch a graph node is handed, VPP's own "internal
    node vector rate": near 1 on an idle box, towards 256 at the limit. NOT
    the input node's, whose calls are polls and are almost all empty: the
    first version divided by those and printed 0.00 on a box carrying 2,000
    packets a second.
    """
    out, cur = {}, None
    for line in (text or "").splitlines():
        m = re.match(r"^Thread \d+ vpp_wk_(\d+)", line)
        if m:
            cur = out.setdefault(int(m.group(1)), [0, 0])
            continue
        if line.startswith("Thread "):
            cur = None
            continue
        r = _ROW.match(line) if cur is not None else None
        if r and r.group(1).rstrip().endswith("active"):
            cur[0] += int(r.group(2))
            cur[1] += int(r.group(3))
    return {w: tuple(v) for w, v in out.items()}


def workers(rt0, rt1, seconds):
    """
    One row per worker over the window between two `show runtime` texts:
    {"worker", "pps", "vectors_per_call", "loops_per_second", "busy"}. The
    packets a second are the growth of its polling input nodes' vectors, an
    integer; the busy ratio is the one busy_between() computes. [] when
    either text holds no worker.
    """
    a, b = tuneadvice.parse_runtime(rt0), tuneadvice.parse_runtime(rt1)
    rates = tuneadvice.thread_rates(a, b, seconds)
    g0, g1 = graph_vectors(rt0), graph_vectors(rt1)
    busy = tuneadvice.busy_between(tuneadvice.runtime_clocks(rt0),
                                   tuneadvice.runtime_clocks(rt1))
    out = []
    for w in sorted(k for k in b if k != "main"):
        before = a.get(w)
        grown = (b[w]["vectors"] - before["vectors"]) if before else 0
        c0, v0 = g0.get(w, (0, 0))
        c1, v1 = g1.get(w, (0, 0))
        out.append({"worker": w,
                    "pps": int(round(max(0, grown) / seconds))
                    if seconds > 0 else 0,
                    "vectors_per_call": round((v1 - v0) / (c1 - c0), 2)
                    if c1 > c0 and v1 >= v0 else 0.0,
                    "loops_per_second": int(rates[w]["loops_per_second"]),
                    "busy": busy.get(w, 0.0)})
    return out


def cards(c0, c1):
    """
    A row per interface that has ever lost a packet to one of CARD_COUNTERS
    (not a sub-interface, a TAP or the loopback):
    {"name", "window": {counter: n}, "total": {counter: n}} - what grew in
    the window beside what the box has counted since the dataplane started.
    `c0`, `c1` are routes.parse_interface_counters() readings.
    """
    out = []
    for name in sorted(c1):
        # The dataplane's own loopback and the TAPs are not cards: `local0`
        # read 1,286 transmit errors on the first production box.
        if "." in name or name.startswith(("local", "tap", "loop")):
            continue
        total = {k: int(c1[name].get(k, 0)) for k in CARD_COUNTERS}
        if not any(total.values()):
            continue
        before = c0.get(name, {})
        out.append({"name": name, "total": total,
                    "window": {k: max(0, total[k] - int(before.get(k, 0)))
                               for k in CARD_COUNTERS}})
    return out


def headroom(rows):
    """
    The busiest worker and the floor of what it could carry:
    {"worker", "busy", "pps", "floor"}; "floor" is None below MIN_BUSY. None
    when there is no worker.
    """
    if not rows:
        return None
    top = max(rows, key=lambda r: (r["busy"], r["pps"]))
    floor = int(top["pps"] / top["busy"]) if top["busy"] >= MIN_BUSY else None
    return {"worker": top["worker"], "busy": top["busy"], "pps": top["pps"],
            "floor": floor}


def reference_lines():
    """
    The two rows that say, beside the live figure, what the bench measured a
    worker forwards at each frame size and where the number comes from.
    """
    sizes = ", ".join(f"{k} at {b} B" for b, k in REFERENCE)
    return ["  bench reference: one worker flat out, graph only (lab/ceiling.sh), does",
            f"    {sizes}, in kpps. The same run in the",
            "    first production VM (hyperthreads, a busy host) gave 130 to 190 at",
            "    1500 B: plan with that figure, not the bench's"]


def facts(rt0, rt1, c0, c1, buffers_text, seconds):
    """The whole reading as data: what render() draws and tests assert."""
    rows = workers(rt0, rt1, seconds)
    return {"seconds": seconds, "workers": rows, "cards": cards(c0, c1),
            "buffers": parse_buffers(buffers_text),
            "headroom": headroom(rows)}


def render(f):
    """The screen, every row inside WIDTH columns."""
    out = [f"forwarding load, measured over {f['seconds']:.1f} s "
           "(no counter cleared)"]
    if not f["workers"]:
        out.append("  the dataplane has no worker threads to measure")
        return out
    out.append(f"  {'worker':<8}{'pps in':>10}{'vectors/call':>14}"
               f"{'loops/s':>12}{'busy':>8}")
    for r in f["workers"]:
        out.append(f"  {r['worker']:<8}{r['pps']:>10}"
                   f"{r['vectors_per_call']:>14.2f}"
                   f"{r['loops_per_second']:>12}{r['busy']:>8.1%}")
    h = f["headroom"]
    out.append(f"  busiest: worker {h['worker']}, {h['busy']:.1%} busy, "
               f"{h['pps']} pps in")
    if h["floor"] is None:
        out.append("  headroom: not estimated, the busiest worker is under "
                   f"{MIN_BUSY:.0%} busy")
        out.append("    at this load a packet costs far more than it does "
                   "under load, so")
        out.append("    pps over busy would mean nothing; the ceiling is "
                   "measured on the bench")
    else:
        out.append(f"  headroom: it carries at least {h['floor']} pps "
                   "(a floor: the cost")
        out.append("    of a packet falls as the vectors grow, so it "
                   "carries more than this)")
    out.extend(reference_lines())
    if f["cards"]:
        out.append("cards that lost packets before the graph saw them")
        for c in f["cards"]:
            out.append(f"  {c['name']}")
            out.append(f"    {'':<12}{'in the window':>22}{'since start':>22}")
            for k in CARD_COUNTERS:
                out.append(f"    {k:<12}{c['window'][k]:>22}{c['total'][k]:>22}")
    b = f["buffers"]
    if b:
        out.append(f"buffers  {b['used']} of {b['total']} in use "
                   f"({b['used'] / b['total']:.1%})" if b["total"] else
                   "buffers  none")
    return out
