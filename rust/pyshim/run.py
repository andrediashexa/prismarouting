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

Which modules are swapped is prisma_native.PORTED, narrowed by PRISMA_RUST_ONLY
(a comma-separated list) when it is set. The first line on stderr says which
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
_unknown = [m for m in ONLY if m not in prisma_native.PORTED]
if _unknown:
    sys.exit(f"rust: PRISMA_RUST_ONLY names {_unknown}, which are not ported")
SWAPPED = [m for m in prisma_native.PORTED if not ONLY or m in ONLY]
if not SWAPPED:
    sys.exit("rust: nothing to swap; this run would be the Python's")


class RustModules(importlib.abc.MetaPathFinder, importlib.abc.Loader):
    """Answers `import <name>` for every swapped module with the port."""

    def find_spec(self, name, path=None, target=None):
        if name in SWAPPED:
            return importlib.machinery.ModuleSpec(name, self, origin="rust")
        return None

    def create_module(self, spec):
        return getattr(prisma_native, spec.name)

    def exec_module(self, module):
        return None


sys.meta_path.insert(0, RustModules())
print(f"rust: {', '.join(SWAPPED)} answered by prisma_native", file=sys.stderr)

suite = os.path.abspath(sys.argv[1])
sys.argv = sys.argv[1:]
runpy.run_path(suite, run_name="__main__")
