"""
The capture of one subscriber's packets (#706): what the operator asks, what
the box refuses, the records the dataplane's rings hand over, the pcap and the
table per port that come out of them.

Pure where it can be: the manager is given the way to talk to the dataplane
(`call`), the busy ratios (`busy`), a clock and a place to write, so its bounds
are tested without a box. The dataplane keeps its own bounds as well (a packet
cap, a deadline, a ring that drops), so a manager that dies leaves nothing
running past the deadline.

NOT HERE: payload. The dataplane keeps the first SNAPLEN bytes (96 by default,
256 at most) of each packet: headers and the first bytes of the payload, enough
to tell what a protocol is and not enough to read what a customer sent.
"""
import ipaddress
import os
import struct
import threading
import time

MAX_ADDRESSES = 16
MAX_PACKETS = 200000
MAX_SECONDS = 120
DEFAULT_PACKETS = 20000
DEFAULT_SECONDS = 30
SNAP_MIN, SNAP_DEFAULT, SNAP_MAX = 64, 96, 256
#: Above this busiest-worker ratio a capture is refused, and one running is
#: stopped: the load watcher's own figure.
BUSY_LIMIT = 0.70
#: How long an ended capture is kept before it is deleted.
KEEP_SECONDS = 15 * 60
#: How often a running capture re-reads the load.
LOAD_CHECK_SECONDS = 5.0
READ_BYTES = 60000

#: A record as the dataplane packs it (bpa_cap_rec_t): ts_ns, orig_len,
#: cap_len, dir, 3 bytes of padding - the machine's byte order, little-endian
#: on every box this runs on.
REC = struct.Struct("<QHHB3x")
UP, DOWN = 1, 2

PCAP_MAGIC = 0xA1B2C3D4
LINKTYPE_RAW = 101


class Refused(Exception):
    """A request the box will not take; `code` is the gRPC-facing kind."""

    def __init__(self, why, code="invalid"):
        super().__init__(why)
        self.code = code


def check_request(req):
    """
    A request normalised, or Refused. `addresses` are inside IPv4 hosts - a
    /32 each, never a prefix: there is no way to ask for a network, by design.
    {"addresses": [int host order], "text": [...], "proto": 0|6|17|1,
     "port": 0..65535, "packets", "seconds", "snaplen"}.
    """
    raw = req.get("addresses") or []
    if not raw:
        raise Refused("a capture names the subscriber's inside address")
    if len(raw) > MAX_ADDRESSES:
        raise Refused(f"a capture names at most {MAX_ADDRESSES} addresses")
    addrs, text = [], []
    for a in raw:
        try:
            ip = ipaddress.ip_address(str(a).strip())
        except ValueError:
            raise Refused(f"{a!r} is not an address") from None
        if ip.version != 4:
            raise Refused(f"{ip}: only IPv4 is captured here (IPv6 is "
                          "forwarded, not translated)")
        if ip.is_unspecified or ip.is_multicast or ip == ipaddress.ip_address(
                "255.255.255.255"):
            raise Refused(f"{ip} is not a subscriber's address")
        addrs.append(int(ip))
        text.append(str(ip))
    proto = int(req.get("proto") or 0)
    if proto not in (0, 1, 6, 17):
        raise Refused("protocol: any, icmp (1), tcp (6) or udp (17)")
    port = int(req.get("port") or 0)
    if not 0 <= port <= 65535:
        raise Refused("port: 0 to 65535")
    packets = int(req.get("packets") or DEFAULT_PACKETS)
    if not 1 <= packets <= MAX_PACKETS:
        raise Refused(f"packets: 1 to {MAX_PACKETS}")
    seconds = int(req.get("seconds") or DEFAULT_SECONDS)
    if not 1 <= seconds <= MAX_SECONDS:
        raise Refused(f"seconds: 1 to {MAX_SECONDS}")
    snap = int(req.get("snaplen") or SNAP_DEFAULT)
    snap = max(SNAP_MIN, min(SNAP_MAX, snap))
    return {"addresses": addrs, "text": text, "proto": proto, "port": port,
            "packets": packets, "seconds": seconds, "snaplen": snap}


def parse_records(buf):
    """[(ts_ns, orig_len, cap_len, dir, bytes)] out of what bpa_capture_read
    returned; a truncated tail is dropped, never guessed."""
    out, o = [], 0
    while o + REC.size <= len(buf):
        ts, orig, cap, d = REC.unpack_from(buf, o)
        o += REC.size
        if o + cap > len(buf):
            break
        out.append((ts, orig, cap, d, bytes(buf[o:o + cap])))
        o += cap
    return out


def pcap(records, snaplen=SNAP_MAX):
    """The records as a pcap file (microseconds, LINKTYPE_RAW: IP packets with
    no link header), in time order."""
    out = [struct.pack("<IHHiIII", PCAP_MAGIC, 2, 4, 0, 0, snaplen,
                       LINKTYPE_RAW)]
    for ts, orig, cap, _d, data in sorted(records, key=lambda r: r[0]):
        out.append(struct.pack("<IIII", ts // 10**9, (ts % 10**9) // 1000,
                               cap, orig))
        out.append(data)
    return b"".join(out)


def packet(data):
    """(proto, src, dst, sport, dport) of an IPv4 packet's kept bytes, or None.
    The ports are 0 for a protocol without them or a fragment."""
    if len(data) < 20 or data[0] >> 4 != 4:
        return None
    ihl = (data[0] & 15) * 4
    proto = data[9]
    src = int.from_bytes(data[12:16], "big")
    dst = int.from_bytes(data[16:20], "big")
    sp = dp = 0
    frag = int.from_bytes(data[6:8], "big") & 0x1FFF
    if proto in (6, 17) and not frag and len(data) >= ihl + 4:
        sp, dp = struct.unpack_from(">HH", data, ihl)
    return proto, src, dst, sp, dp


def summarize(records, addresses):
    """
    The table the troubleshooting was done by hand for: per protocol and port
    of the subscriber's side, how many packets went out and came in, how many
    remotes, which remote ports, and whether the first packet of the port was
    inbound - the one fact that says whether preserving a port could help.
    Rows are the busiest first.
    """
    mine = set(addresses)
    ports = {}
    for ts, orig, _cap, _d, data in sorted(records, key=lambda r: r[0]):
        p = packet(data)
        if not p:
            continue
        proto, src, dst, sp, dp = p
        if src in mine:
            key, out_, remote, rport = (proto, sp), True, dst, dp
        elif dst in mine:
            key, out_, remote, rport = (proto, dp), False, src, sp
        else:
            continue
        r = ports.setdefault(key, {"out": 0, "in": 0, "bytes_out": 0,
                                   "bytes_in": 0, "remotes": set(),
                                   "remote_ports": {}, "first": "out" if out_
                                   else "in", "t_first_in": None,
                                   "t_first_out": None})
        r["out" if out_ else "in"] += 1
        r["bytes_out" if out_ else "bytes_in"] += orig
        r["remotes"].add(remote)
        r["remote_ports"][rport] = r["remote_ports"].get(rport, 0) + 1
        k = "t_first_out" if out_ else "t_first_in"
        if r[k] is None:
            r[k] = ts
    rows = []
    for (proto, port), r in ports.items():
        top = sorted(r["remote_ports"].items(), key=lambda kv: -kv[1])[:3]
        gap = None
        if r["t_first_in"] is not None and r["t_first_out"] is not None:
            gap = (r["t_first_out"] - r["t_first_in"]) / 1e9
        rows.append({
            "proto": proto, "port": port, "packets_out": r["out"],
            "packets_in": r["in"], "bytes_out": r["bytes_out"],
            "bytes_in": r["bytes_in"], "remotes": len(r["remotes"]),
            "remote_ports": [p for p, _ in top], "first": r["first"],
            "inbound_before_outbound_s": gap if gap and gap > 0 else 0.0,
        })
    rows.sort(key=lambda x: -(x["packets_out"] + x["packets_in"]))
    return rows


def reading(row):
    """What a row says about preserving a port, in a word: `both-ways`
    (sends from it, and receives on it), `receive-only`, `send-only`."""
    if row["packets_out"] and row["packets_in"]:
        if row["first"] == "in":
            return "inbound-first"
        return "both-ways"
    return "receive-only" if row["packets_in"] else "send-only"


class Capture:
    """One capture, running or ended."""

    def __init__(self, cid, req, who, now):
        self.id, self.req, self.who = cid, req, who
        self.started = now
        self.ended = None
        self.state = "running"      # running, ended, stopped, refused-load
        self.why = ""
        self.records = []
        self.kept = 0
        self.dropped = 0
        self.path = None

    def facts(self):
        return {"id": self.id, "state": self.state, "why": self.why,
                "who": self.who, "addresses": list(self.req["text"]),
                "proto": self.req["proto"], "port": self.req["port"],
                "packets": len(self.records), "dropped": self.dropped,
                "snaplen": self.req["snaplen"],
                "max_packets": self.req["packets"],
                "seconds": self.req["seconds"], "started": self.started,
                "ended": self.ended or 0.0}


class Manager:
    """
    The captures of this box, one at a time. `call(message, args)` is the
    dataplane (a vppapi Reply with .ok and .fields), `busy()` the busiest
    worker's ratio.
    """

    def __init__(self, call, busy, outdir, audit=print, wall=time.time,
                 mono=time.monotonic, busy_limit=BUSY_LIMIT):
        self.call, self.busy, self.outdir = call, busy, outdir
        self.audit, self.wall, self.mono = audit, wall, mono
        self.busy_limit = busy_limit
        self.items = {}
        self.cur = None
        self.last_check = 0.0
        self.lock = threading.RLock()

    # -- the operator's verbs ------------------------------------------------

    def start(self, req, who):
        """The new capture's facts, or Refused."""
        r = check_request(req)
        with self.lock:
            if self.cur is not None:
                raise Refused(f"capture {self.cur.id} is running "
                              f"(by {self.cur.who}); one at a time",
                              "busy")
            # One at a time on the BOX, not only in this process: the console
            # and the API each hold a manager, and the dataplane is the one
            # that knows whether a capture is running (lab/capture.sh).
            st = self.call("bpa_capture_status", {})
            sf = getattr(st, "fields", None) or {}
            if getattr(st, "ok", False) and int(sf.get("active", 0)):
                raise Refused(f"capture {int(sf.get('id', 0))} is running, "
                              "started from elsewhere; one at a time", "busy")
            load = self._load()
            if load is not None and load > self.busy_limit:
                raise Refused(
                    f"the busiest worker is {load:.0%} busy, above the "
                    f"{self.busy_limit:.0%} a capture is allowed at", "load")
            ans = self.call("bpa_capture_start", {
                "n_addr": len(r["addresses"]),
                "addr": r["addresses"] + [0] * (16 - len(r["addresses"])),
                "proto": r["proto"], "port": r["port"],
                "snaplen": r["snaplen"], "max_packets": r["packets"],
                "seconds": r["seconds"]})
            if not getattr(ans, "ok", False):
                raise Refused("the dataplane refused it: "
                              + str(getattr(ans, "reason", "")), "refused")
            cid = int((ans.fields or {}).get("id", 0))
            c = Capture(cid, r, who, self.wall())
            self.items[cid] = c
            self.cur = c
            self.last_check = self.mono()
            self.audit(f"capture {cid} started by {who}: "
                       f"{','.join(r['text'])} proto {r['proto']} port "
                       f"{r['port']} up to {r['packets']} packets / "
                       f"{r['seconds']} s")
            return c.facts()

    def stop(self, who, cid=0):
        with self.lock:
            c = self.cur
            if c is None or (cid and c.id != cid):
                raise Refused("no such capture is running", "missing")
            self.call("bpa_capture_stop", {})
            c.state, c.why = "stopped", f"stopped by {who}"
            self.audit(f"capture {c.id} stopped by {who}")
            self._drain(c)
            return c.facts()

    def get(self, cid):
        with self.lock:
            c = self.items.get(cid)
            if c is None:
                raise Refused(f"no capture {cid}", "missing")
            return c.facts()

    def list(self):
        with self.lock:
            return [self.items[k].facts() for k in sorted(self.items)]

    def delete(self, cid, who):
        with self.lock:
            c = self.items.get(cid)
            if c is None:
                raise Refused(f"no capture {cid}", "missing")
            if c is self.cur:
                raise Refused("stop the running capture first", "busy")
            self._remove(c)
            self.audit(f"capture {cid} deleted by {who}")

    def pcap_bytes(self, cid):
        with self.lock:
            c = self.items.get(cid)
            if c is None:
                raise Refused(f"no capture {cid}", "missing")
            if c is self.cur:
                raise Refused("the capture is still running", "busy")
            return pcap(c.records, c.req["snaplen"])

    def analyze(self, cid):
        with self.lock:
            c = self.items.get(cid)
            if c is None:
                raise Refused(f"no capture {cid}", "missing")
            rows = summarize(c.records, c.req["addresses"])
            return {"facts": c.facts(), "rows": rows}

    # -- the clock's ----------------------------------------------------------

    def tick(self):
        """Drain what the dataplane holds, end the capture it has ended,
        stop one the load has turned against, delete the old ones."""
        with self.lock:
            c = self.cur
            if c is not None:
                self._drain(c)
                if c.state == "running":
                    st = self.call("bpa_capture_status", {})
                    f = getattr(st, "fields", None) or {}
                    c.kept = int(f.get("kept", 0))
                    c.dropped = int(f.get("dropped", 0))
                    if getattr(st, "ok", False) and not int(f.get("active", 1)):
                        c.state, c.why = "ended", "its bounds were reached"
                    elif self.mono() - self.last_check >= LOAD_CHECK_SECONDS:
                        self.last_check = self.mono()
                        load = self._load()
                        if load is not None and load > self.busy_limit:
                            self.call("bpa_capture_stop", {})
                            c.state = "stopped"
                            c.why = (f"stopped: the busiest worker reached "
                                     f"{load:.0%}")
                            self.audit(f"capture {c.id} {c.why}")
                if c.state != "running":
                    self._drain(c)
                    self._finish(c)
            for c in list(self.items.values()):
                if c is not self.cur and c.ended and \
                        self.wall() - c.ended > KEEP_SECONDS:
                    self._remove(c)
                    self.audit(f"capture {c.id} deleted after "
                               f"{KEEP_SECONDS // 60} minutes")

    # -- inside -----------------------------------------------------------------

    def _load(self):
        try:
            b = self.busy() or {}
        except Exception:  # noqa: BLE001 - no reading is not a reason to refuse
            return None
        vals = [v[0] if isinstance(v, (tuple, list)) else v for v in b.values()]
        return max(vals) if vals else None

    def _drain(self, c):
        """Read until the rings are empty, bounded in a tick."""
        for _ in range(64):
            ans = self.call("bpa_capture_read", {"max_bytes": READ_BYTES})
            if not getattr(ans, "ok", False):
                return
            f = ans.fields or {}
            data = f.get("data") or b""
            if not isinstance(data, (bytes, bytearray)):
                data = bytes(data)
            data = data[:int(f.get("n_bytes", len(data)))]
            c.records.extend(parse_records(data))
            if int(f.get("done", 0)) or not data:
                return

    def _finish(self, c):
        c.ended = self.wall()
        if c.state == "running":
            c.state = "ended"
        c.kept = len(c.records)
        os.makedirs(self.outdir, exist_ok=True)
        c.path = os.path.join(self.outdir, f"capture-{c.id}.pcap")
        try:
            with open(c.path, "wb") as fh:
                fh.write(pcap(c.records, c.req["snaplen"]))
            os.chmod(c.path, 0o600)
        except OSError:
            c.path = None
        self.cur = None
        self.audit(f"capture {c.id} {c.state}: {len(c.records)} packets, "
                   f"{c.dropped} dropped")

    def _remove(self, c):
        if c.path:
            try:
                os.unlink(c.path)
            except OSError:
                pass
        self.items.pop(c.id, None)


# -- the screens ------------------------------------------------------------

PROTO = {1: "icmp", 6: "tcp", 17: "udp"}
WIDTH = 79


def describe(facts):
    """One capture as lines, every one inside WIDTH columns."""
    f = facts
    scope = ", ".join(f["addresses"])
    if len(scope) > 40:
        scope = scope[:37] + "..."
    out = [f"capture {f['id']}: {f['state']}"
           + (f" ({f['why']})" if f["why"] else ""),
           f"  subscriber  {scope}"
           + (f"  {PROTO.get(f['proto'], 'any')}" if f["proto"] else "")
           + (f"  port {f['port']}" if f["port"] else ""),
           f"  packets     {f['packets']} kept of at most {f['max_packets']},"
           f" {f['dropped']} dropped by a full ring",
           f"  keeps       the first {f['snaplen']} bytes of each packet, "
           "no more",
           f"  asked by    {f['who']}"]
    return [x[:WIDTH] for x in out]


def render(analysis):
    """The table per port, what `capture` prints at its end."""
    out = describe(analysis["facts"])
    rows = analysis["rows"]
    if not rows:
        out.append("  no packet of the subscriber went through while it ran")
        return out
    out.append("")
    out.append(f"  {'port':<9}{'out':>7}{'in':>7}{'remotes':>9}  "
               f"{'remote ports':<17}reading")
    for r in rows[:20]:
        label = f"{PROTO.get(r['proto'], r['proto'])}/{r['port']}"
        rp = ",".join(str(p) for p in r["remote_ports"])
        out.append(f"  {label:<9}{r['packets_out']:>7}{r['packets_in']:>7}"
                   f"{r['remotes']:>9}  {rp:<17}{reading(r)}")
    if len(rows) > 20:
        out.append(f"  ... and {len(rows) - 20} more ports in the pcap")
    out.append("")
    out.append("  both-ways: it sends from the port and receives on it; "
               "inbound-first:")
    out.append("  the remote reached it before it sent; receive-only / "
               "send-only: one way.")
    return [x[:WIDTH] for x in out]
