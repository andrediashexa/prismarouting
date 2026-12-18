#!/usr/bin/env python3
"""
Runs one of the original suites with the Rust modules in place of the Python
ones (#678).

    python3 rust/pyshim/run.py test/test_dropshow.py [args...]

An import hook goes first in sys.meta_path, so `import dropshow` - however the
suite or the module under it reaches for it - is answered by
prisma_native.dropshow, the port, and never by src/prismash/dropshow.py. The
suite file itself is not touched: it is run as __main__, as `python3 <suite>`
would run it, with its own __file__ and argv.

Which modules are swapped is prisma_native.PORTED; prisma_native.PARTIAL
names the modules whose Python runs with the ported functions laid over it.
Both are narrowed by PRISMA_RUST_ONLY (a comma-separated
list) when it is set. The first line on stderr says which
ones answered, so a green run cannot be mistaken for the Python's.
"""
import importlib.abc
import importlib.machinery
import os
import runpy
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
NATIVE = os.environ.get("PRISMA_NATIVE_DIR",
                        os.path.join(HERE, "..", "target", "pyshim"))
sys.path.insert(0, os.path.abspath(NATIVE))
import prisma_native  # noqa: E402

ONLY = [m for m in os.environ.get("PRISMA_RUST_ONLY", "").split(",") if m]
_unknown = [m for m in ONLY
            if m not in prisma_native.PORTED and m not in prisma_native.PARTIAL]
if _unknown:
    sys.exit(f"rust: PRISMA_RUST_ONLY names {_unknown}, which are not ported")
SWAPPED = [m for m in prisma_native.PORTED if not ONLY or m in ONLY]
OVERLAID = [m for m in prisma_native.PARTIAL if not ONLY or m in ONLY]


def overlay(module, rust):
    """
    Replace each function the Rust submodule holds on the Python module just
    executed. A Rust name the Python module does not define is a port of
    nothing - a typo, or a function renamed since - and stops the run rather
    than adding a name the original never had.
    """
    names = [n for n in vars(rust) if not n.startswith("__")]
    missing = [n for n in names if not hasattr(module, n)]
    if missing:
        raise ImportError(f"{module.__name__}: the port defines {missing}, "
                          "which the Python module does not")
    swap = {}
    for n in names:
        swap[id(getattr(module, n))] = getattr(rust, n)
        setattr(module, n, getattr(rust, n))
    # A table the module built while it ran holds the Python functions it
    # was built with: config's SYSTEM_SETTINGS maps each level to its
    # validator, and the shell calls them through it (#679). Those references
    # are swapped too, in the module's own dicts, lists and tuples, or the
    # shell's real path would go on running the Python.
    for g, v in list(vars(module).items()):
        if g not in names:
            new = _rebind(v, swap, set())
            if new is not v:
                setattr(module, g, new)
    return len(names)


def _rebind(v, swap, seen):
    """v with every function in `swap` replaced, inside the builtin
    containers it is made of; the same object where nothing changed, and a
    dict or list changed in place, so a reference to it held elsewhere sees
    the change."""
    if id(v) in swap:
        return swap[id(v)]
    if id(v) in seen:
        return v
    if isinstance(v, dict):
        seen.add(id(v))
        for k, x in list(v.items()):
            y = _rebind(x, swap, seen)
            if y is not x:
                v[k] = y
        return v
    if isinstance(v, list):
        seen.add(id(v))
        for i, x in enumerate(v):
            y = _rebind(x, swap, seen)
            if y is not x:
                v[i] = y
        return v
    if type(v) is tuple:
        seen.add(id(v))
        items = [_rebind(x, swap, seen) for x in v]
        if any(y is not x for x, y in zip(items, v)):
            return tuple(items)
    return v


class OverlayLoader(importlib.abc.Loader):
    """Runs the Python module's own loader, then overlays the port on it."""

    def __init__(self, inner):
        self.inner = inner

    def create_module(self, spec):
        return self.inner.create_module(spec)

    def exec_module(self, module):
        self.inner.exec_module(module)
        n = overlay(module, getattr(prisma_native, module.__name__))
        COUNTS[module.__name__] = n


COUNTS = {}
if not SWAPPED and not OVERLAID:
    sys.exit("rust: nothing to swap; this run would be the Python's")


class RustModules(importlib.abc.MetaPathFinder, importlib.abc.Loader):
    """
    Answers `import <name>` with the port for every module ported whole, and
    with the Python module overlaid by the port for every module ported in
    part.
    """

    def find_spec(self, name, path=None, target=None):
        if name in SWAPPED:
            return importlib.machinery.ModuleSpec(name, self, origin="rust")
        if name in OVERLAID:
            spec = importlib.machinery.PathFinder.find_spec(name, path)
            if spec is None:
                return None
            spec.loader = OverlayLoader(spec.loader)
            return spec
        return None

    def create_module(self, spec):
        return getattr(prisma_native, spec.name)

    def exec_module(self, module):
        return None


sys.meta_path.insert(0, RustModules())
print(f"rust: {', '.join(SWAPPED)} answered by prisma_native", file=sys.stderr)
if OVERLAID:
    print(f"rust: {', '.join(OVERLAID)} overlaid in part by prisma_native",
          file=sys.stderr)


def said_counts():
    """At exit, how many functions the port answered in each partial module."""
    if COUNTS:
        print("rust: overlaid " + ", ".join(f"{m} {n}" for m, n in sorted(COUNTS.items())),
              file=sys.stderr)


import atexit  # noqa: E402
atexit.register(said_counts)

suite = os.path.abspath(sys.argv[1])
sys.argv = sys.argv[1:]
# `python3 <suite>` puts the suite's own directory first on sys.path, where
# this runner's is: a suite that imports a module beside it (the policy
# suite's golden fixtures, #679) finds it here as it does there.
sys.path = [os.path.dirname(suite) if os.path.realpath(p) == os.path.realpath(HERE)
            else p for p in sys.path]
runpy.run_path(suite, run_name="__main__")
