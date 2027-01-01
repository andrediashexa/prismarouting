#!/usr/bin/env python3
"""
What crosses between two processors (#771), src/prismash/cpulink.py, against
the DL360 Gen9's /sys cut down: uncore_ha_0 and _1, types 13 and 14, cpumask
0,20, and no uncore_qpi_*. The system call is stood in for by files holding
what the kernel's read gives.
"""
import os
import struct
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "src", "prismash"))
import cpulink as L  # noqa: E402

fail = 0


def check(cond, msg):
    global fail
    print(f"  [ ok ] {msg}" if cond else f"  FAIL: {msg}")
    fail += not cond


def put(root, path, text):
    p = os.path.join(root, path)
    os.makedirs(os.path.dirname(p), exist_ok=True)
    with open(p, "w") as fh:
        fh.write(text + "\n")


def box(units, pkgs):
    """A root with `units` {name: (type, cpumask)} and `pkgs` {cpu: socket}."""
    root = tempfile.mkdtemp(prefix="cpulink-")
    for u, (kind, mask) in units.items():
        put(root, f"sys/bus/event_source/devices/{u}/type", kind)
        put(root, f"sys/bus/event_source/devices/{u}/cpumask", mask)
    for cpu, pkg in pkgs.items():
        put(root, f"sys/devices/system/cpu/cpu{cpu}/topology/"
                  "physical_package_id", str(pkg))
    return root


def info(model, vendor="GenuineIntel"):
    return f"vendor_id\t: {vendor}\ncpu family\t: 6\nmodel\t\t: {model}\n"


HA = {"uncore_ha_0": ("13", "0,20"), "uncore_ha_1": ("14", "0,20"),
      "uncore_r3qpi_0": ("10", "0,20")}
two = box(HA, {0: 0, 20: 1})

print("=== the processor ===")
check(L.model_of(info(79)) == 79, "a Xeon E5 v4 is model 79")
check(L.model_of(info(79, "AuthenticAMD")) is None, "an AMD is not")
check(L.model_of("") is None, "nor is a kernel that says nothing")

print("=== what is opened ===")
c = L.counters(79, two)
check(len(c) == 8 and {x[2] for x in c} == {13, 14},
      "two events on each home agent of each processor, and only on those")
check({x[3] for x in c} == {0x0201, 0x0801},
      "REQUESTS.READS_REMOTE and REQUESTS.WRITES_REMOTE")
check(L.counters(85, two) == [], "a Scalable with no UPI unit: nothing")
check(L.counters(45, two) == [], "a model not listed: nothing, not a guess")
check(L.counters(79, box(HA, {0: 0, 20: 0})) == [], "one processor: nothing")
check(L.counters(79, box({"uncore_ha_0": ("13", "0,20,40")},
                         {0: 0, 20: 1, 40: 2})) == [],
      "three processors: nothing, for nobody says which one asked")
check(L.counters(79, tempfile.mkdtemp()) == [], "no uncore driver: nothing")
upi = L.counters(85, box({"uncore_upi_0": ("20", "0,20")}, {0: 0, 20: 1}))
check({x[3] for x in upi} == {0x0f02, 0x0f03}, "UPI: its data flits, each way")

print("=== the directions ===")
t = L.totals([(0, "sent", 100, "ha"), (0, "received", 30, "ha"),
              (1, "sent", 7, "ha"), (1, "received", 5, "ha")])
check(t == {0: {"sent": 105, "received": 37},
            1: {"sent": 37, "received": 105}},
      "what one sends is what the other receives")
check(L.totals([(0, "sent", 9, "upi"), (1, "received", 8, "upi")])
      == {0: {"sent": 9, "received": 0}, 1: {"sent": 0, "received": 8}},
      "a link's own counter is not added to the other end")
check(L.totals([]) == {}, "nothing read, nothing said")

print("=== a count ===")
check(L.scaled(struct.pack("<QQQ", 10, 100, 50)) == 20,
      "a counter that ran half the time is doubled")
check(L.scaled(struct.pack("<QQQ", 0, 100, 0)) is None,
      "one that never ran is not a zero")

print("=== the reader and its file ===")
made = []


def opener(kind, cfg, cpu):
    fd, path = tempfile.mkstemp()
    os.write(fd, struct.pack("<QQQ", 1000 if cpu == 0 else 1, 1, 1))
    os.lseek(fd, 0, 0)
    made.append(fd)
    os.unlink(path)
    return fd


r = L.Reader(info(79), two, opener)
got = r.read()
check(got == {0: {"sent": 64 * 2002, "received": 64 * 2002},
              1: {"sent": 64 * 2002, "received": 64 * 2002}},
      "64 bytes a line, both home agents added")
check(r.read() == {}, "a short read gives no figure")
r.close()
check(r.fds == [], "closed")


def refused(kind, cfg, cpu):
    if cpu == 20:
        raise OSError(13, "Permission denied")
    return opener(kind, cfg, cpu)


check(L.Reader(info(79), two, refused).fds == [],
      "one counter refused: none is kept, for half is a wrong figure")

print("=== the screen ===")
a = {0: {"sent": 0, "received": 0}, 1: {"sent": 0, "received": 0}}
b = {0: {"sent": 2 * 10**9, "received": 0}, 1: {"sent": 0, "received": 0}}
check(L.said(a, b, 2) == ["", "Between the processors, for memory:",
                          "  0 to 1:     1.00 GB/s (8.0 Gbps)",
                          "  1 to 0:     0.00 GB/s (0.0 Gbps)"],
      "a line each way, over the window")
check(L.said({}, {}, 1) == [] and L.said(b, a, 1) == [],
      "nothing where there is no figure, or it went backwards")

path = os.path.join(tempfile.mkdtemp(), "cpu-link")
L.write(got, path, 1000)
check(open(path).read() == "at=1000\ncpu0=128128 128128\n"
      "cpu1=128128 128128\n", "the file")
check(os.stat(path).st_mode & 0o777 == 0o644, "snmpd's account may read it")
L.write({}, path)
check(not os.path.exists(path), "no figure: the file goes, and no old one stays")
L.write(got, "/proc/no-such-dir/cpu-link")
check(True, "a place that cannot be written does not stop the watcher")

print(f"\n{'ALL TESTS PASSED' if not fail else str(fail) + ' FAILURES'}")
sys.exit(1 if fail else 0)
