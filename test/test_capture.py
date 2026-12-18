#!/usr/bin/env python3
"""
The capture of one subscriber's packets (#706): what a request is refused for,
the records the dataplane's rings hand over, the pcap and the table per port,
and the manager's bounds - one at a time, the load, the deadline, the clean-up.

WHY THESE. A capture is an access to a customer: a request that names a network
instead of a host, a second one while another runs, one started on a box already
at 70% busy, or a pcap that Wireshark cannot read would each make the tool
either unsafe or useless. The dataplane's own half (the filter and the ring) is
tested in test_bpa_capture.c and driven on a box by lab/capture.sh.
"""
import os
import struct
import sys
import tempfile

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
sys.path.insert(0, os.path.join(ROOT, "src", "prismash"))
import capture as C  # noqa: E402

fail = 0


def check(cond, msg):
    global fail
    if not cond:
        fail += 1
        print(f"  FAIL: {msg}")
    else:
        print(f"  [ ok ] {msg}")


def refused(req):
    try:
        C.check_request(req)
    except C.Refused as e:
        return str(e)
    return None


SUB = int.from_bytes(bytes([100, 65, 76, 61]), "big")
SRV = int.from_bytes(bytes([54, 115, 91, 9]), "big")


def ip(src, dst, proto, sp, dp, frag=0, payload=b""):
    h = bytearray(20)
    h[0] = 0x45
    h[6:8] = frag.to_bytes(2, "big")
    h[9] = proto
    h[12:16] = src.to_bytes(4, "big")
    h[16:20] = dst.to_bytes(4, "big")
    return bytes(h) + struct.pack(">HHHH", sp, dp, 8 + len(payload), 0) + payload


def rec(ts, data, d=C.UP):
    return C.REC.pack(ts, len(data), len(data), d) + data


print("=== check_request(): what is refused ===")
check(refused({}) and "inside address" in refused({}),
      "no address is refused: there is no capture of everything")
check(refused({"addresses": ["100.64.0.0/10"]}) is not None,
      "a prefix is refused: a capture is of hosts, never of a network")
check(refused({"addresses": ["2001:db8::1"]}) is not None
      and "IPv4" in refused({"addresses": ["2001:db8::1"]}),
      "IPv6 is refused and says why")
check(refused({"addresses": ["0.0.0.0"]}) is not None
      and refused({"addresses": ["224.0.0.1"]}) is not None,
      "the unspecified and a multicast address are not a subscriber")
check(refused({"addresses": [f"100.64.0.{i}" for i in range(1, 18)]}) is not None,
      "17 addresses are refused: the cap is 16")
check(refused({"addresses": ["100.65.76.61"], "packets": 200001}) is not None,
      "more packets than the cap is refused")
check(refused({"addresses": ["100.65.76.61"], "seconds": 121}) is not None,
      "more seconds than the cap is refused")
check(refused({"addresses": ["100.65.76.61"], "proto": 47}) is not None,
      "a protocol outside icmp, tcp and udp is refused")
check(refused({"addresses": ["100.65.76.61"], "port": 70000}) is not None,
      "a port above 65535 is refused")
n = C.check_request({"addresses": ["100.65.76.61"]})
check(n["packets"] == C.DEFAULT_PACKETS and n["seconds"] == C.DEFAULT_SECONDS
      and n["snaplen"] == C.SNAP_DEFAULT and n["addresses"] == [SUB],
      "the defaults are 20,000 packets, 30 s and 96 bytes")
check(C.check_request({"addresses": ["100.65.76.61"], "snaplen": 9000})["snaplen"]
      == C.SNAP_MAX and C.check_request({"addresses": ["100.65.76.61"],
                                         "snaplen": 5})["snaplen"] == C.SNAP_MIN,
      "a snaplen is clamped to 64..256: no payload beyond it")

print("=== parse_records() and pcap() ===")
a = ip(SUB, SRV, 17, 3074, 30000)
b = ip(SRV, SUB, 17, 30000, 3074)
buf = rec(2_000_000_000, b, C.DOWN) + rec(1_000_000_000, a, C.UP)
got = C.parse_records(buf)
check(len(got) == 2 and got[0][4] == b and got[1][3] == C.UP,
      "two records are read back in the order they were packed")
check(len(C.parse_records(buf[:-5])) == 1,
      "a truncated tail is dropped, not guessed")
p = C.pcap(got)
magic, vmaj, vmin, _z, _s, snap, link = struct.unpack("<IHHiIII", p[:24])
check(magic == 0xA1B2C3D4 and (vmaj, vmin) == (2, 4) and link == 101,
      "the pcap header: magic, version 2.4, LINKTYPE_RAW")
sec, usec, cl, ol = struct.unpack("<IIII", p[24:40])
check((sec, usec) == (1, 0) and cl == len(a) and ol == len(a),
      "the packets are written in time order: the 1 s one first")
sec2, usec2, *_ = struct.unpack("<IIII", p[40 + len(a):56 + len(a)])
check((sec2, usec2) == (2, 0), "and the 2 s one second")
if os.system("which tcpdump >/dev/null 2>&1") == 0:
    with tempfile.NamedTemporaryFile(suffix=".pcap") as fh:
        fh.write(p)
        fh.flush()
        out = os.popen(f"tcpdump -nr {fh.name} 2>&1").read()
    check("100.65.76.61.3074 > 54.115.91.9.30000" in out,
          "tcpdump reads it and shows the subscriber's flow")

print("=== packet(): what the kept bytes say ===")
check(C.packet(a) == (17, SUB, SRV, 3074, 30000), "a UDP packet's five fields")
check(C.packet(ip(SUB, SRV, 17, 1, 2, frag=5))[3:] == (0, 0),
      "a fragment has no ports")
check(C.packet(ip(SUB, SRV, 1, 0, 0))[0] == 1 and C.packet(b"\x60" + bytes(30))
      is None and C.packet(b"\x45") is None,
      "ICMP is read, IPv6 and a stub are not")

print("=== summarize() and reading(): the table done by hand ===")
recs = []
t = 1_000_000_000
for i in range(3):
    recs.append((t + i, 100, 100, C.UP, ip(SUB, SRV, 17, 3074, 30000)))
    recs.append((t + 10 + i, 100, 100, C.DOWN, ip(SRV, SUB, 17, 30000, 3074)))
# a port that only receives, the first packet inbound
recs.append((t, 90, 90, C.DOWN, ip(SRV, SUB, 17, 5000, 4000)))
recs.append((t + 5_000_000_000, 90, 90, C.UP, ip(SUB, SRV, 17, 4000, 5000)))
# a port that only sends
recs.append((t, 80, 80, C.UP, ip(SUB, SRV, 17, 6000, 53)))
# someone else's packet is not counted
recs.append((t, 80, 80, C.UP, ip(SRV, SRV + 1, 17, 1, 2)))
rows = C.summarize(recs, [SUB])
by = {r["port"]: r for r in rows}
check(set(by) == {3074, 4000, 6000}, "one row per port of the subscriber's side")
check(by[3074]["packets_out"] == 3 and by[3074]["packets_in"] == 3
      and by[3074]["remotes"] == 1 and by[3074]["remote_ports"] == [30000],
      "3074: 3 out, 3 in, one remote, remote port 30000")
check(rows[0]["port"] == 3074, "the busiest port is first")
check(C.reading(by[3074]) == "both-ways", "3074 sends first and receives: both-ways")
check(by[4000]["first"] == "in" and C.reading(by[4000]) == "inbound-first"
      and by[4000]["inbound_before_outbound_s"] == 5.0,
      "4000 was reached first, 5 s before it sent: inbound-first, which a "
      "preserved port cannot help")
check(C.reading(by[6000]) == "send-only", "6000 only sends")
check(C.reading({"packets_out": 0, "packets_in": 4, "first": "in"})
      == "receive-only", "a port that only receives")

print("=== Capture.facts() ===")
c = C.Capture(7, C.check_request({"addresses": ["100.65.76.61"]}), "ana", 5.0)
f = c.facts()
check(f["id"] == 7 and f["who"] == "ana" and f["state"] == "running"
      and f["addresses"] == ["100.65.76.61"], "the facts name who and for whom")


class Reply:
    def __init__(self, ok=True, fields=None, reason=""):
        self.ok, self.fields, self.reason = ok, fields or {}, reason


class Box:
    """A dataplane that answers the capture messages."""

    def __init__(self):
        self.active, self.id, self.chunks, self.log = 0, 0, [], []
        self.refuse = ""

    def call(self, message, args):
        self.log.append((message, args))
        if message == "bpa_capture_start":
            if self.refuse:
                return Reply(False, reason=self.refuse)
            self.active, self.id = 1, self.id + 1
            return Reply(True, {"id": self.id})
        if message == "bpa_capture_stop":
            self.active = 0
            return Reply(True)
        if message == "bpa_capture_status":
            return Reply(True, {"active": self.active, "kept": 3, "dropped": 2})
        if message == "bpa_capture_read":
            data = self.chunks.pop(0) if self.chunks else b""
            return Reply(True, {"data": list(data), "n_bytes": len(data),
                                "done": 0 if self.active or self.chunks
                                else 1})
        return Reply(False)


print("=== Manager: one at a time, the load, the end ===")
d = tempfile.mkdtemp()
box, load, clock = Box(), [0.4], [1000.0]
audit = []
m = C.Manager(box.call, lambda: {0: (load[0], 5000)}, d, audit=audit.append,
              wall=lambda: clock[0], mono=lambda: clock[0])
req = {"addresses": ["100.65.76.61"], "packets": 1000, "seconds": 30}
s = m.start(req, "ana")
check(s["id"] == 1 and s["state"] == "running", "a capture starts")
first = [a for msg, a in box.log if msg == "bpa_capture_start"][0]
check(first["n_addr"] == 1 and first["addr"][0] == SUB
      and len(first["addr"]) == 16,
      "the dataplane is asked for one address, padded to the message's 16")
try:
    m.start(req, "bob")
    check(False, "a second capture is refused")
except C.Refused as e:
    check(e.code == "busy" and "ana" in str(e), "a second is refused and names who")
box.chunks.append(rec(1_000_000_000, a, C.UP) + rec(2_000_000_000, b, C.DOWN))
m.tick()
check(m.get(1)["packets"] == 2 and m.get(1)["dropped"] == 2,
      "a tick drains the rings and reads the dropped count")
box.active = 0
m.tick()
check(m.get(1)["state"] == "ended" and m.cur is None,
      "when the dataplane says it ended, the capture ends")
check(os.path.exists(os.path.join(d, "capture-1.pcap")), "the pcap is on the box")
check(len(m.pcap_bytes(1)) > 24 and m.analyze(1)["rows"][0]["port"] == 3074,
      "the pcap and the table are served")
check([x["id"] for x in m.list()] == [1], "list names the captures")

load[0] = 0.85
try:
    m.start(req, "ana")
    check(False, "a start under load is refused")
except C.Refused as e:
    check(e.code == "load" and "85%" in str(e),
          "a start with the busiest worker at 85% is refused with the figure")
load[0] = 0.3
box.refuse = "no worker"
try:
    m.start(req, "ana")
    check(False, "the dataplane's refusal is passed on")
except C.Refused as e:
    check(e.code == "refused" and "no worker" in str(e),
          "the dataplane's refusal is passed on")
box.refuse = ""
box.active = 1
try:
    m.start(req, "ana")
    check(False, "a capture running elsewhere is refused")
except C.Refused as e:
    check(e.code == "busy" and "one at a time" in str(e),
          "a capture the dataplane says is running, started from another "
          "process, is refused: one at a time on the box")
box.active = 0

s = m.start(req, "ana")
check(s["id"] == 2, "after one ends, another starts")
load[0] = 0.9
clock[0] += C.LOAD_CHECK_SECONDS + 1
m.tick()
check(m.get(2)["state"] == "stopped" and "90%" in m.get(2)["why"]
      and ("bpa_capture_stop", {}) in box.log,
      "a capture running when the box crosses 70% is stopped, with the figure")
check(m.cur is None, "and it is finished")
load[0] = 0.3

s = m.start(req, "ana")
try:
    m.delete(s["id"], "ana")
    check(False, "a running capture is not deleted")
except C.Refused as e:
    check(e.code == "busy", "a running capture is not deleted")
try:
    m.pcap_bytes(s["id"])
    check(False, "a running capture's pcap is not served")
except C.Refused as e:
    check(e.code == "busy", "a running capture's pcap is not served")
m.stop("ana")
m.tick()
check(m.get(s["id"])["state"] == "stopped" and m.cur is None,
      "stop ends it")
try:
    m.stop("ana")
    check(False, "stop with nothing running is refused")
except C.Refused as e:
    check(e.code == "missing", "stop with nothing running is refused")

print("=== Manager: kept 15 minutes, then deleted ===")
cid = s["id"]
path = os.path.join(d, f"capture-{cid}.pcap")
check(os.path.exists(path), "the ended capture's file exists")
clock[0] += C.KEEP_SECONDS + 1
m.tick()
check(not os.path.exists(path) and not any(x["id"] == cid for x in m.list()),
      "after 15 minutes the capture and its file are gone")
nid = m.start(req, "ana")["id"]
m.stop("ana")
m.tick()
m.delete(nid, "ana")
check(not any(x["id"] == nid for x in m.list()), "a delete removes one at once")
try:
    m.get(nid)
    check(False, "a deleted capture is gone")
except C.Refused as e:
    check(e.code == "missing", "a deleted capture is gone")
check(any("started by ana" in x for x in audit)
      and any("deleted by ana" in x for x in audit),
      "every start and delete is in the audit trail")

print("=== the screens ===")
facts = C.Capture(3, C.check_request({"addresses": ["100.65.76.61"], "port": 3074,
                                      "proto": 17}), "ana", 1.0).facts()
lines = C.describe(facts)
check(lines[0] == "capture 3: running" and "udp" in lines[1]
      and "port 3074" in lines[1] and "no more" in lines[3],
      "the screen names the subscriber, the filter and what is kept")
screen = C.render({"facts": facts, "rows": rows})
check(any("udp/3074" in x and "both-ways" in x for x in screen)
      and any("inbound-first" in x for x in screen),
      "the table carries the port and its reading")
check(all(len(x) <= C.WIDTH for x in screen + lines),
      "every line fits a 79-column console")
wide = dict(facts, addresses=[f"100.64.0.{i}" for i in range(1, 17)], who="x" * 90)
check(all(len(x) <= C.WIDTH for x in C.describe(wide)),
      "and does at its widest: 16 addresses and a long name")
check("no packet of the subscriber" in " ".join(C.render({"facts": facts, "rows": []})),
      "an empty capture says so")


print("=== the pieces the capture adds to the API server and the manager ===")
import apiserver as A  # noqa: E402

check(A.capture_status_name("invalid") == "INVALID_ARGUMENT"
      and A.capture_status_name("busy") == "FAILED_PRECONDITION"
      and A.capture_status_name("load") == "FAILED_PRECONDITION"
      and A.capture_status_name("missing") == "NOT_FOUND"
      and A.capture_status_name("refused") == "UNAVAILABLE"
      and A.capture_status_name("denied") == "PERMISSION_DENIED"
      and A.capture_status_name("what") == "UNKNOWN",
      "every refusal kind has a gRPC status, and an unknown kind is UNKNOWN")
f = {"id": 3, "state": "ended", "why": "bounds", "who": "ana",
     "addresses": ["100.64.0.5"], "proto": 17, "port": 3074, "packets": 6,
     "dropped": 0, "snaplen": 96, "max_packets": 1000, "seconds": 9,
     "started": 100.7, "ended": 109.2}
fields = A.capture_info_fields(f)
check(fields["id"] == 3 and fields["started"] == 100 and fields["ended"] == 109
      and fields["addresses"] == ["100.64.0.5"],
      "CaptureInfo carries the facts, with the times as whole seconds")
row = {"proto": "udp", "port": 3074, "packets_out": 6, "packets_in": 3,
       "bytes_out": 100, "bytes_in": 50, "remotes": 1, "remote_ports": [30000],
       "first": "out", "inbound_before_outbound_s": 0.0}
check(A.capture_port_fields(row)["reading"] == C.reading(row)
      and A.capture_port_fields(row)["remote_ports"] == [30000],
      "CapturePort carries the row and the reading the screen prints")
check([c[:1] + (len(c[1]),) + c[2:] for c in A.capture_chunks(b"x" * 10, 4)]
      == [(0, 4, False), (4, 4, False), (8, 2, True)],
      "a pcap goes in pieces and only the last says so")
check(list(A.capture_chunks(b"", 4)) == [(0, b"", True)],
      "an empty one is a single empty last piece")


class Ticker:
    def __init__(self):
        self.n = 0

    def tick(self):
        self.n += 1
        if self.n == 2:
            raise RuntimeError("one bad read")


class Stopper:
    def __init__(self):
        self.waits = 0

    def is_set(self):
        return self.waits >= 4

    def wait(self, every):
        self.waits += 1


tk = Ticker()
A.capture_loop(tk, Stopper(), every=0)
check(tk.n == 4, "the drain outlives one bad read: four ticks, one of them failed")

e = C.Refused("no", "busy")
check(e.code == "busy" and str(e) == "no", "a refusal carries its kind and its words")
b2 = Box()
m2 = C.Manager(b2.call, lambda: {}, tempfile.mkdtemp(), audit=lambda x: None)
cap = C.Capture(7, C.check_request({"addresses": ["100.64.0.5"]}), "ana", 0.0)
m2.items[7] = cap
cap.path = os.path.join(m2.outdir, "capture-7.pcap")
os.makedirs(m2.outdir, exist_ok=True)
open(cap.path, "wb").write(b"x")
m2._finish(cap)
check(cap.state == "ended" and os.path.exists(cap.path),
      "a capture is finished into a file of its own")
m2._remove(cap)
check(7 not in m2.items and not os.path.exists(cap.path),
      "and removing it takes the file and the entry")

print()
if fail:
    print(f"{fail} FAILURES")
    sys.exit(1)
print("ALL TESTS PASSED")
