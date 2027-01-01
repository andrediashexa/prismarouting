#!/usr/bin/env python3
"""appliance/keep-interrupts-off-workers, over a stand-in /proc/irq (#766).

What it moves, where to, and what it leaves alone. That a flood then drops
packets and not the dataplane is measured on a DL360, on #766.

Mutations shown red, one at a time: the test for a worker's core removed; the
isolated siblings left out; the main thread's core not avoided; the card's
processor not preferred; a refusal by the kernel let through.
"""
import importlib.machinery
import importlib.util
import os
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(HERE)
PROG = os.path.join(REPO, "appliance", "keep-interrupts-off-workers")
sys.dont_write_bytecode = True


def load():
    ldr = importlib.machinery.SourceFileLoader("keep_irq", PROG)
    spec = importlib.util.spec_from_loader("keep_irq", ldr)
    mod = importlib.util.module_from_spec(spec)
    ldr.exec_module(mod)
    return mod


keep = load()
fail = 0


def check(ok, what):
    global fail
    print(("  [ ok ] " if ok else "  FAIL: ") + what)
    fail += not ok


def w(root, path, text):
    p = os.path.join(root, path)
    os.makedirs(os.path.dirname(p), exist_ok=True)
    with open(p, "w") as f:
        f.write(text + "\n")
    return p


CONF = ("cpu {\n  # main-core 7\n  main-core 0\n"
        "  corelist-workers 1-2\n}\n")


def box(root, conf=CONF, online="0-15"):
    """Two processors, 0-3,8-11 and 4-7,12-15; workers on 1-2 and their
    siblings 9-10 isolated with them."""
    w(root, "etc/vpp/startup.conf", conf)
    w(root, "sys/devices/system/cpu/isolated", "1-2,9-10")
    w(root, "sys/devices/system/cpu/online", online)
    w(root, "sys/devices/system/node/node0/cpulist", "0-3,8-11")
    w(root, "sys/devices/system/node/node1/cpulist", "4-7,12-15")


def irq(root, n, where, node="0", name="eth"):
    os.makedirs(os.path.join(root, f"proc/irq/{n}/{name}"), exist_ok=True)
    w(root, f"proc/irq/{n}/node", node)
    w(root, f"proc/irq/{n}/effective_affinity_list", where)
    return w(root, f"proc/irq/{n}/smp_affinity_list", where)


def run(root):
    r = subprocess.run([sys.executable, "-B", PROG], text=True,
                       capture_output=True, env={"PRISMA_ROOT": root})
    return r.returncode, r.stdout, r.stderr


def at(path):
    return keep.read(path)


print("=== the parts ===")
check(keep.cpuset("1-3,8") == {1, 2, 3, 8} and keep.cpuset("") == set()
      and keep.cpuset("auto") == set(), "cpuset(): a list, nothing, a word")
check(keep.workers_and_main(CONF) == ({1, 2}, {0}),
      "workers_and_main(): a comment's main-core is not the main thread's")
check(keep.where_to({0, 3, 8}, {0}, {0, 3}) == [3],
      "where_to(): the card's processor, and not the main thread's core")
check(keep.where_to({0, 7}, {0}, {0, 3}) == [7],
      "where_to(): another processor before the main thread's core")
check(keep.where_to({0}, {0}, {0}) == [0],
      "where_to(): the main thread's core when there is no other")
check(keep.where_to(set(), {0}, {0}) == [], "where_to(): nowhere")

print("=== a box ===")
with tempfile.TemporaryDirectory() as root:
    box(root)
    on_worker = irq(root, 50, "1", name="xdp-ens2-0")
    on_sibling = irq(root, 51, "10")
    spread = irq(root, 52, "0-15")
    fine = irq(root, 53, "3")
    far = irq(root, 54, "2", node="1")
    rc, out, err = run(root)
    check(rc == 0 and not err, f"it ends well ({rc}, {err!r})")
    check(at(on_worker) in ("3", "8", "11"),
          f"a worker's core is freed, on the card's processor: {at(on_worker)}")
    check(at(on_sibling) in ("3", "8", "11"), "and its sibling")
    check(at(spread) in ("3", "8", "11"), "and one that may land on any core")
    check(at(fine) == "3", "one on a free core is left where it is")
    check(at(far) in ("4", "5", "6", "7", "12", "13", "14", "15"),
          f"a card of the other processor goes there: {at(far)}")
    check(at(on_worker) != at(on_sibling), "two do not share a core")
    check("4 moved" in out and "xdp-ens2-0 (50) 1 -> " in out,
          f"and it says so: {out.strip()}")

print("=== what it leaves alone ===")
with tempfile.TemporaryDirectory() as root:
    box(root, conf="unix {\n}\n")
    p = irq(root, 50, "1")
    rc, out, err = run(root)
    check((rc, out, at(p)) == (0, "", "1"), "a box with no workers of its own")
with tempfile.TemporaryDirectory() as root:
    box(root, online="1-2,9-10")
    p = irq(root, 50, "1")
    rc, out, err = run(root)
    check((rc, out, at(p)) == (0, "", "1"), "a box with no free core")
with tempfile.TemporaryDirectory() as root:
    box(root)
    p = irq(root, 50, "1")
    q = irq(root, 51, "2")
    # The kernel's refusal, as a file that cannot be written whoever runs this
    os.unlink(p)
    os.mkdir(p)
    rc, out, err = run(root)
    check(rc == 0 and not err and at(q) not in ("1", "2"),
          f"one the kernel places itself does not stop the rest ({err[-80:]!r})")
    check("1 moved" in out, "and is not counted as moved")
with tempfile.TemporaryDirectory() as root:
    box(root)
    os.environ["PRISMA_ROOT"] = root
    check(run(root)[0] == 0, "main(): a box with no /proc/irq")

print("=== who runs it ===")
# A patch may not change install.sh, so 0.165.1 installs it from
# appliance/upgrade. A box installed from the next medium never runs that file.
with open(os.path.join(REPO, "VERSION")) as h:
    version = tuple(int(x) for x in h.read().strip().split("."))
medium = version[2] == 0 and version > (0, 165, 1)
for f in ("appliance/prisma-hot-card", "appliance/watch-the-dataplane",
          "appliance/upgrade") + (("appliance/install.sh",) if medium else ()):
    with open(os.path.join(REPO, f)) as h:
        check("keep-interrupts-off-workers" in h.read(), f)
print("\nALL TESTS PASSED" if not fail else f"\n{fail} FAILED")
sys.exit(1 if fail else 0)
