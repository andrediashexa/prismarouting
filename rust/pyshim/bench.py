#!/usr/bin/env python3
"""
The cost of one call, Python against Rust, over the inputs the suites use
(#678). The decision rule of #675 asks that the port cost no more per request.

    python3 rust/pyshim/bench.py [module ...]

For each ported module, runs its own suite under the Python with every public
function wrapped to record its arguments; then calls the Python and the port
with each recorded argument tuple, REPEAT times each, and prints the median
per-call time of each side by function. Inputs a call mutates are copied
before each call so both sides see the same thing.
"""
import copy
import contextlib
import io
import os
import runpy
import statistics
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(HERE, "..", ".."))
sys.path.insert(0, os.path.join(REPO, "src", "prismash"))
sys.path.insert(0, os.path.join(HERE, "..", "target", "pyshim"))
import prisma_native  # noqa: E402

REPEAT = 200


def record(mod):
    """Every call the module's suite makes to a function the port exposes."""
    py = __import__(mod)
    rs = getattr(prisma_native, mod)
    calls = []
    originals = {}
    names = [n for n in dir(rs) if callable(getattr(rs, n)) and not isinstance(getattr(rs, n), type)
             and callable(getattr(py, n, None))]
    for n in names:
        orig = originals[n] = getattr(py, n)

        def wrap(*a, _n=n, _o=orig, **k):
            calls.append((_n, copy.deepcopy(a), copy.deepcopy(k)))
            return _o(*a, **k)
        setattr(py, n, wrap)
    with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
        try:
            runpy.run_path(os.path.join(REPO, "test", f"test_{mod}.py"), run_name="__main__")
        except SystemExit:
            pass
    for n in names:
        setattr(py, n, originals[n])
    return py, rs, calls


def per_call(fn, a, k):
    times = []
    for _ in range(REPEAT):
        aa, kk = copy.deepcopy(a), copy.deepcopy(k)
        t = time.perf_counter_ns()
        try:
            fn(*aa, **kk)
        except Exception:  # noqa: BLE001 - a refusal costs what it costs
            pass
        times.append(time.perf_counter_ns() - t)
    return statistics.median(times)


def main(mods):
    print(f"{'module.function':38} {'calls':>5} {'python ns':>10} {'rust ns':>10} {'ratio':>6}")
    for mod in mods:
        py, rs, calls = record(mod)
        by = {}
        for n, a, k in calls:
            if n.startswith("generate_"):
                continue  # randomness: nothing to compare call for call
            p = per_call(getattr(py, n), a, k)
            r = per_call(getattr(rs, n), a, k)
            by.setdefault(n, []).append((p, r))
        for n, v in sorted(by.items()):
            p = statistics.median(x for x, _ in v)
            r = statistics.median(y for _, y in v)
            print(f"{mod + '.' + n:38} {len(v):5d} {p:10.0f} {r:10.0f} {p / r if r else 0:6.1f}")


if __name__ == "__main__":
    main(sys.argv[1:] or list(prisma_native.PORTED))
