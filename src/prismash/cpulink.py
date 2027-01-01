"""
How much crosses the link between two processors (#771): QPI on a Xeon E5,
UPI on a Xeon Scalable. Bytes sent and received by each processor since the
reader started, read as root from the uncore's counters through
perf_event_open, and kept in a state file, because snmpd's account may not
read them (perf_event_paranoid is 3 on the appliance).

WHICH COUNTERS, AND WHY NOT THE LINK'S OWN. A DL360 Gen9 (2x E5-2698 v4)
does not expose uncore_qpi_*, the unit that counts the link's flits. It does
expose uncore_ha_*, the home agents: each counts the 64-byte lines its
processor's memory gave to, or took from, the OTHER processor. With two
processors those are the two directions:

    0 -> 1 = lines 1 read from 0's memory + lines 0 wrote to 1's memory

COMPARED WITH A KNOWN LOAD on that DL360, 2026-12-31: one thread reading or
writing 1 GB of the other processor's memory in a loop, and what it measured
itself. Four cases, twice each:

    0 reads node 1    6.99 GB/s by the thread    7.05 here, 1 -> 0
    0 writes node 1   5.53                       5.53,      0 -> 1
    20 reads node 0   8.22                       8.33,      0 -> 1
    20 writes node 0  5.72                       5.72,      1 -> 0

The other direction read 0.01 or less each time, and so did both with the
thread on its own node's memory at 11 GB/s.

What it does not count is a line taken from the other processor's CACHE
without its memory being read, and the protocol's own messages. So it is the
data that crossed for memory, and less than what the wires carried.

With more than two processors a home agent does not say which of the others
asked, so there is no answer there, and no answer is what is given.
"""
import ctypes
import os
import struct
import time

import tuneadvice
from system import is_number

STATE = os.environ.get("PRISMA_CPULINK_STATE",
                       "/run/prisma-routing/state/cpu-link")
SOURCES = "/sys/bus/event_source/devices"
LINE = 64
#: Family 6 models whose home agent splits its requests by who asked:
#: Haswell-EP and Broadwell-EP. A model not listed gives no figure, because
#: the same event number means something else on another one.
HOME_AGENT = (63, 79)
#: Family 6 models with UPI units: Skylake/Cascade Lake/Cooper Lake-SP and
#: Ice Lake-SP. From Intel's event lists; NO BOX HERE HAS ONE, so nobody has
#: compared these with a known load.
UPI = (85, 106)
#: (config, direction, bytes per count). A home agent's direction is
#: relative to the processor that owns the memory.
HA_EVENTS = ((0x01 | 0x02 << 8, "sent", LINE),        # REQUESTS.READS_REMOTE
             (0x01 | 0x08 << 8, "received", LINE))    # REQUESTS.WRITES_REMOTE
UPI_EVENTS = ((0x02 | 0x0f << 8, "sent", LINE / 9),   # TxL_FLITS.ALL_DATA
              (0x03 | 0x0f << 8, "received", LINE / 9))
SYS_PERF_EVENT_OPEN = 298       # x86_64, the only machine this is built for


def model_of(cpuinfo):
    """The CPU's model number when it is Intel family 6; None otherwise."""
    d = {}
    for line in (cpuinfo or "").splitlines():
        k, _, v = line.partition(":")
        d.setdefault(k.strip(), v.strip())
    if d.get("vendor_id") != "GenuineIntel" or d.get("cpu family") != "6":
        return None
    return int(d["model"]) if is_number(d.get("model", "")) else None


def _read(path):
    try:
        with open(path) as fh:
            return fh.read().strip()
    except OSError:
        return ""


def counters(model, root="/"):
    """
    What to open: [(processor, cpu, pmu type, config, direction, bytes per
    count, kind)], and [] on a box with one processor, more than two, or
    counters this does not know.
    """
    want = (("uncore_ha_", HA_EVENTS, "ha") if model in HOME_AGENT else
            ("uncore_upi_", UPI_EVENTS, "upi") if model in UPI else None)
    if want is None:
        return []
    base = root.rstrip("/") + SOURCES
    try:
        units = sorted(u for u in os.listdir(base) if u.startswith(want[0]))
    except OSError:
        return []
    out = []
    for u in units:
        kind = _read(f"{base}/{u}/type")
        if not is_number(kind):
            continue
        for cpu in tuneadvice.cpu_parse(_read(f"{base}/{u}/cpumask")):
            pkg = _read(f"{root.rstrip('/')}/sys/devices/system/cpu/cpu{cpu}"
                        "/topology/physical_package_id")
            if is_number(pkg):
                out += [(int(pkg), cpu, int(kind), cfg, way, size, want[2])
                        for cfg, way, size in want[1]]
    return out if len({c[0] for c in out}) == 2 else []


def totals(readings):
    """
    {processor: {"sent": bytes, "received": bytes}} from [(processor,
    direction, bytes, kind)]. A home agent sees one half of each direction,
    and the other processor's sees the other half, so each reading of one is
    added to both ends.
    """
    pkgs = sorted({r[0] for r in readings})
    if len(pkgs) != 2:
        return {}
    out = {p: {"sent": 0, "received": 0} for p in pkgs}
    other = {pkgs[0]: pkgs[1], pkgs[1]: pkgs[0]}
    back = {"sent": "received", "received": "sent"}
    for pkg, way, size, kind in readings:
        out[pkg][way] += int(size)
        if kind == "ha":
            out[other[pkg]][back[way]] += int(size)
    return out


def scaled(raw):
    """A count from read_format's (value, enabled, running): scaled up when
    the kernel shared the counter out, and None when it never ran."""
    value, enabled, running = struct.unpack("<QQQ", raw)
    return None if not running else value * enabled / running


# not a unit: the system call itself, which needs root and a processor with
# these counters; counters() and totals(), around it, are in
# test/test_cpulink.py.
def perf_open(kind, config, cpu):
    """A counter of an uncore unit, counting from now; OSError when refused."""
    attr = ctypes.create_string_buffer(
        struct.pack("<IIQQQQQ", kind, 64, config, 0, 0, 3, 0), 64)
    libc = ctypes.CDLL(None, use_errno=True)
    fd = libc.syscall(SYS_PERF_EVENT_OPEN, attr, -1, cpu, -1, 8)
    if fd < 0:
        e = ctypes.get_errno()
        raise OSError(e, os.strerror(e))
    return fd


class Reader:
    """The counters, held open, and their totals since they were opened."""

    def __init__(self, cpuinfo, root="/", opener=perf_open):
        self.fds = []
        for pkg, cpu, kind, cfg, way, size, unit in counters(
                model_of(cpuinfo), root):
            try:
                self.fds.append((opener(kind, cfg, cpu), pkg, way, size,
                                 unit))
            except OSError:
                # All or none: half the counters is a wrong figure, and it
                # would look like a right one.
                self.close()
                break

    def close(self):
        for f in self.fds:
            os.close(f[0])
        self.fds = []

    def read(self):
        """totals() now; {} when there is nothing to read."""
        out = []
        for fd, pkg, way, size, unit in self.fds:
            try:
                n = scaled(os.read(fd, 24))
            except (OSError, struct.error):
                return {}
            if n is None:
                return {}
            out.append((pkg, way, n * size, unit))
        return totals(out)


def said(a, b, seconds):
    """The lines `show system cpu cores` ends with, from two readings
    `seconds` apart; none where there is no figure."""
    if seconds <= 0 or not a or set(a) != set(b):
        return []
    out = ["", "Between the processors, for memory:"]
    for p in sorted(b):
        o = next(x for x in b if x != p)
        n = b[p]["sent"] - a[p]["sent"]
        if n < 0:
            return []
        out.append(f"  {p} to {o}: {n / seconds / 1e9:8.2f} GB/s "
                   f"({n * 8 / seconds / 1e9:.1f} Gbps)")
    return out


def write(got, path=None, now=None):
    """The state file, whole and by rename; removed when there is no figure,
    so a reader sees no row rather than an old one."""
    path = path or STATE
    try:
        if not got:
            if os.path.exists(path):
                os.unlink(path)
            return
        with open(path + ".new", "w") as fh:
            fh.write(f"at={int(now if now is not None else time.time())}\n")
            for p in sorted(got):
                fh.write(f"cpu{p}={got[p]['sent']} {got[p]['received']}\n")
        os.chmod(path + ".new", 0o644)
        os.replace(path + ".new", path)
    except OSError:
        pass
