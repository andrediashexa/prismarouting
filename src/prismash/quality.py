"""
Path selection by measured link quality (#630, docs/sdwan.md section 6).

A path is a tunnel interface. Every tunnel that says `quality probe` is
measured continuously - loss, latency and jitter over the last WINDOW
seconds of probes sent every INTERVAL - and a path whose figures stay past
its thresholds for the hold time is DEMOTED: the routes BGP learns over it
lose local preference, and what this box announces over it is prepended and
carries the graceful-shutdown community, asking the far end to do the same.
It comes back when its figures stay under the threshold less the hysteresis
for the hold time again. Nothing is withdrawn: a demoted path still carries
traffic when nothing better is there, and when every path is bad the best of
them - the first in the demoted order - keeps the highest of the lowered
preferences, so the traffic stays on it.

THE PROBE IS STAMP (RFC 8762) BETWEEN PRISMA BOXES, ICMP TOWARD ANYBODY
ELSE. Every box answers STAMP on every one of its tunnels - a session
reflector bound to each tunnel's Linux side, never to a WAN - so a Prisma at
the far end is measured whether or not it measures back, and a third party
that speaks STAMP or TWAMP Light (the unauthenticated test packet is the
same 44 bytes) is answered too. STAMP gives the round trip less the time the
reflector held the packet, and each direction's loss and jitter (the
reflector's own sequence number counts what reached it; a difference of two
one-way delays cancels the clocks' offset). ICMP echo gives the round trip
only: the screen says which one produced a figure.

WHERE THE PROBE RUNS, MEASURED (lab/sdwan-quality.sh): in a process on the
host, sending through the tunnel's linux_cp pair - not in the dataplane.
The pair adds the punt from VPP to Linux and back at both ends, which the
lab measures against VPP's own ping over the same tunnel; it is a fraction
of a millisecond, against thresholds of tens of milliseconds. Receive times
are the kernel's (SO_TIMESTAMPNS), not when Python woke up. A node in the
dataplane would be closer to the wire and would be C, a graph node and a
clock source to maintain for that fraction.

HOW A DEMOTION REACHES FRR, MEASURED ON FRR 10.7.1 (the experiment is in
the issue): FRR's `match peer` matches the neighbour a route CAME FROM on an
import, and on an export it did not match the neighbour it is sent to (a
prepend under `match peer <hub>` on a branch's export reached no hub). So:
  * inbound, every import map the policy compiler emits begins with a clause
    that calls PQ-IN and goes on (policy.compile_policy, `quality` on); this
    daemon puts one entry per neighbour over a demoted path into PQ-IN:
    `match peer <address>`, `set local-preference <n>`. It works for a
    neighbour a listen range accepted, which has no configuration of its own.
  * outbound, a named neighbour over a demoted path is given an export map
    of its own, PQ-OUT-<address>: a call of the export map it had, then the
    prepend and the community. In that order, measured: the first version
    prepended first, and a branch's export that accepts only `as-path ^$`
    (docs/sdwan.md 5.1, what keeps a branch from being transit) then
    rejected the branch's own LAN - the hub lost the route over the demoted
    path, and with both paths demoted, the branch altogether. A neighbour a listen range accepted cannot be
    given one - FRR has no per-neighbour statement for it - so a hub demotes
    toward its branches inbound only, and says so.
Both reach FRR in under 4 s (its route-map delay timer). The VTY's read-back
takes every PQ- object out (strip_running) and its reload carries them
(carry), so a commit neither saves a demotion nor drops one.

THIS FILE has the pure half - the statements, the STAMP packets, the
figures, the state of a path, the FRR plan and the screens - and, at the
end, the Prober that runs them (`prismash --watch-quality`, which the host's
watcher of events starts while the box has a tunnel).
"""
import ipaddress
import json
import os
import struct
import time

from system import is_number

#: What the commit writes for the prober, and where the prober says what it
#: measures - the screens, the API and the SNMP agent read the second.
CONF_PATH = os.environ.get("PRISMA_QUALITY_CONF",
                           "/etc/prisma-routing/quality.json")
STATE_PATH = os.environ.get("PRISMA_QUALITY_STATE",
                            "/run/prisma-routing/quality.json")
#: A state older than this is a prober that stopped: nothing is served.
STALE = 10
#: STAMP's well-known port (RFC 8762 section 4: the session reflector
#: listens on 862, TWAMP's test port).
STAMP_PORT = 862
#: The unauthenticated test packet, both ways (RFC 8762 4.2.1 and 4.3.1).
STAMP_SIZE = 44
#: TWAMP Light's sender packet may be as short as its first three fields.
STAMP_MIN = 14
#: Seconds between two probes on a path, the figures' window, and how long a
#: probe is waited for before it is lost. 100 ms gives 50 probes a window,
#: so one lost probe is 2 % - the resolution of the loss figure.
INTERVAL = 0.1
WINDOW = 5.0
TIMEOUT = 1.0
PROBES = ("stamp", "icmp")
#: The statements' bounds, and the defaults of the two that have one.
LOSS_MAX = 100
MS_MAX = 60000
HOLD_MAX = 3600
HOLD_DEFAULT = 10
HYSTERESIS_MAX = 90
HYSTERESIS_DEFAULT = 20
FIGURES = ("loss", "latency", "jitter")
UNITS = {"loss": "%", "latency": " ms", "jitter": " ms"}
#: What a demotion does, in the order of the demoted paths (best first):
#: the first takes local-preference 99, the next 98, ... - all under FRR's
#: default 100, so a path that is not demoted wins, and among demoted ones
#: the best does. What is announced over the first is prepended once, the
#: next twice, up to PREPEND_MAX.
LP_TOP = 99
LP_MIN = 1
PREPEND_MAX = 10
#: RFC 8326's GRACEFUL_SHUTDOWN, 65535:0: the one community whose meaning
#: is "lower the preference of this route". FRR applies it by itself to a
#: route from an eBGP neighbour - local-preference 0, measured - and other
#: implementations do with one line of policy.
COMMUNITY = "65535:0"
#: The FRR objects this daemon owns: PQ-IN, called from every import map,
#: and an export map PQ-OUT-<neighbour> per demoted named neighbour.
PREFIX = "PQ-"
MAP_IN = "PQ-IN"
MAP_OUT = "PQ-OUT-"
#: The catch-all clause that lets a route PQ-IN does not demote through:
#: a called map that matches nothing denies the route (FRR).
SEQ_LAST = 65535
#: How the hook in an import map calls PQ-IN (policy.compile_policy).
HOOK_SEQ = 1
QUALITY_USAGE = ("quality probe <stamp|icmp> [destination <address>] | "
                 "quality threshold [loss <%>] [latency <ms>] [jitter <ms>]"
                 " | quality hold <s> | quality hysteresis <%>")


# ------------------------------------------------------------ the statements

def new_quality() -> dict:
    """A tunnel's quality statements, nothing said: not measured."""
    return {"probe": "", "destination": "", "loss": None, "latency": None,
            "jitter": None, "hold": None, "hysteresis": None}


def _int_in(text, low, high):
    """`text` as an int in [low, high], or None."""
    if not is_number(str(text)):
        return None
    n = int(text)
    return n if low <= n <= high else None


def quality_statement(q: dict, w, neg=False) -> str:
    """
    One `quality ...` statement of an `interface tun<n>` block into `q`
    (new_quality()'s shape); why it cannot be taken, or "". The same reader
    for a file and the prompt. `w` starts at `quality`.
    """
    if w[:1] != ["quality"]:
        return f"expected: {QUALITY_USAGE}"
    what, val = (w[1], w[2:]) if len(w) > 1 else ("", [])
    if neg and not what:
        q.update(new_quality())
        return ""
    if what == "probe":
        if neg:
            q["probe"], q["destination"] = "", ""
            return ""
        if not val or val[0] not in PROBES or len(val) not in (1, 3) \
                or (len(val) == 3 and val[1] != "destination"):
            return ("expected: quality probe <stamp|icmp> [destination "
                    "<address>]")
        dest = ""
        if len(val) == 3:
            try:
                ip = ipaddress.ip_address(val[2])
            except ValueError:
                return f"{val[2]}: expected a unicast address"
            if ip.is_multicast or ip.is_unspecified:
                return f"{val[2]}: expected a unicast address"
            dest = str(ip)
        q["probe"], q["destination"] = val[0], dest
        return ""
    if what == "threshold":
        if neg:
            for k in (val or FIGURES):
                if k not in FIGURES:
                    return "expected: no quality threshold [loss|latency|jitter]"
                q[k] = None
            return ""
        if not val or len(val) % 2:
            return ("expected: quality threshold [loss <1-100>] [latency "
                    f"<1-{MS_MAX}>] [jitter <1-{MS_MAX}>]")
        got = {}
        for k, v in zip(val[::2], val[1::2]):
            if k not in FIGURES or k in got:
                return ("expected: quality threshold [loss <1-100>] "
                        f"[latency <1-{MS_MAX}>] [jitter <1-{MS_MAX}>]")
            n = _int_in(v, 1, LOSS_MAX if k == "loss" else MS_MAX)
            if n is None:
                return (f"quality threshold {k} {v}: expected 1-"
                        f"{LOSS_MAX if k == 'loss' else MS_MAX}"
                        f"{' (percent)' if k == 'loss' else ' (ms)'}")
            got[k] = n
        q.update(got)
        return ""
    if what in ("hold", "hysteresis"):
        if neg:
            q[what] = None
            return ""
        top = HOLD_MAX if what == "hold" else HYSTERESIS_MAX
        n = _int_in(val[0], 0, top) if len(val) == 1 else None
        if n is None:
            return (f"expected: quality {what} <0-{top}>"
                    + (" (seconds)" if what == "hold" else " (percent)"))
        q[what] = n
        return ""
    return f"expected: {QUALITY_USAGE}"


def said(q: dict) -> bool:
    """Does `q` say anything?"""
    return bool(q) and q != new_quality()


def quality_lines(q: dict) -> list:
    """The statements of `q`, as an interface block carries them."""
    if not said(q):
        return []
    out = []
    if q.get("probe"):
        out.append(f" quality probe {q['probe']}"
                   + (f" destination {q['destination']}"
                      if q.get("destination") else ""))
    th = [f"{k} {q[k]}" for k in FIGURES if q.get(k) is not None]
    if th:
        out.append(" quality threshold " + " ".join(th))
    for k in ("hold", "hysteresis"):
        if q.get(k) is not None:
            out.append(f" quality {k} {q[k]}")
    return out


def far_end(address: str):
    """
    The other address of the /30 or /31 (IPv6 /126 or /127) `address` - an
    interface's, with its length - is on, or None: where a probe goes when
    `quality probe` names no destination.
    """
    try:
        iface = ipaddress.ip_interface(address)
    except ValueError:
        return None
    net, me = iface.network, iface.ip
    if net.prefixlen == net.max_prefixlen - 1:
        others = [a for a in (net.network_address, net.broadcast_address)
                  if a != me]
    elif net.prefixlen == net.max_prefixlen - 2:
        if net.version == 4:
            others = [a for a in net.hosts() if a != me]
        else:
            others = [net.network_address + i for i in (1, 2)
                      if net.network_address + i != me]
    else:
        return None
    return str(others[0]) if len(others) == 1 else None


def path_ends(q: dict, addresses) -> tuple:
    """
    (source, destination) of the probes of a tunnel holding `addresses`:
    the destination said, or the far end of its /30 or /31; the source the
    tunnel's address of that family. ("", "") when there is no such pair.
    """
    dest = q.get("destination") or ""
    if not dest:
        for a in addresses or []:
            dest = far_end(a) or ""
            if dest:
                break
    if not dest:
        return "", ""
    fam = ipaddress.ip_address(dest).version
    for a in addresses or []:
        try:
            ip = ipaddress.ip_interface(a)
        except ValueError:
            continue
        if ip.version == fam and str(ip.ip) != dest:
            return str(ip.ip), dest
    return "", dest


def quality_error(name: str, q: dict, addresses):
    """
    Why tunnel `name`'s quality statements cannot be measured, as (verdict,
    prose), or None. Asked by `commit check`.
    """
    if not said(q):
        return None
    if not q.get("probe"):
        return (f"interface {name}: quality without a probe",
                "'quality probe stamp' (a Prisma at the far end) or 'quality "
                "probe icmp' (anybody else) says how the path is measured")
    src, dest = path_ends(q, addresses)
    if not dest:
        return (f"interface {name}: no address to probe",
                "the far end of a /30 or /31 is probed by itself; on a wider "
                "subnet say 'quality probe <kind> destination <address>'")
    if not src:
        return (f"interface {name}: nothing to probe from",
                f"{dest} is IPv{ipaddress.ip_address(dest).version}, and "
                "this tunnel holds no address of that family")
    return None


def conf_record(tunnels: dict, quality: dict, addresses: dict) -> dict:
    """
    What the commit writes for the prober (CONF_PATH): each measured tunnel
    with its ends, its networks and its thresholds - the defaults filled in.
    The tunnels STAMP is answered on are not in it: the prober answers on
    every tunnel's Linux side it finds (tunnel_devices), so a box upgraded
    with tunnels answers before anything is committed on it.
    """
    out = {"paths": {}}
    for name, q in sorted(quality.items()):
        if name not in tunnels or not said(q) or not q.get("probe"):
            continue
        src, dest = path_ends(q, addresses.get(name, []))
        if not src or not dest:
            continue
        nets = []
        for a in addresses.get(name, []):
            try:
                nets.append(str(ipaddress.ip_interface(a).network))
            except ValueError:
                pass
        out["paths"][name] = {
            "probe": q["probe"], "source": src, "destination": dest,
            "destination_said": q.get("destination") or "",
            "networks": nets,
            **{k: q.get(k) for k in FIGURES},
            "hold": HOLD_DEFAULT if q.get("hold") is None else q["hold"],
            "hysteresis": (HYSTERESIS_DEFAULT if q.get("hysteresis") is None
                           else q["hysteresis"])}
    return out


def read_conf(path: str = None) -> dict:
    """CONF_PATH as conf_record() wrote it; an empty record when absent."""
    try:
        with open(path or CONF_PATH) as f:
            data = json.load(f)
    except (OSError, ValueError):
        return {"paths": {}}
    if not isinstance(data, dict):
        return {"paths": {}}
    return {"paths": dict(data.get("paths") or {})}


def tunnel_devices(names) -> list:
    """The tunnels' Linux sides among the device `names`: tun0 to tun1023,
    the names the VTY pairs a tunnel under (not linux_cp's own tun4096
    and up, which are the dataplane's end)."""
    out = [n for n in names if n.startswith("tun") and is_number(n[3:])
           and int(n[3:]) < 1024 and str(int(n[3:])) == n[3:]]
    return sorted(out, key=lambda n: int(n[3:]))


def statements_of(conf: dict) -> dict:
    """
    {tunnel: new_quality()'s shape} back out of a conf_record(): what the
    running configuration reads. A default is written as no statement, so a
    file that said `quality hold 10` reads back without it, as `tunnel
    underlay vrf 0` does.
    """
    out = {}
    for name, p in (conf.get("paths") or {}).items():
        q = new_quality()
        q["probe"] = p.get("probe", "")
        q["destination"] = p.get("destination_said", "")
        for k in FIGURES:
            q[k] = p.get(k)
        if p.get("hold") not in (None, HOLD_DEFAULT):
            q["hold"] = p["hold"]
        if p.get("hysteresis") not in (None, HYSTERESIS_DEFAULT):
            q["hysteresis"] = p["hysteresis"]
        out[name] = q
    return out


# ------------------------------------------------------------ STAMP packets

#: Seconds between the NTP era (1900) and the Unix epoch.
NTP_EPOCH = 2208988800
#: The error estimate this box sends: not synchronised (S 0), NTP format
#: (Z 0), scale 0, multiplier 1 (RFC 4656 4.1.2: the multiplier MUST NOT be
#: zero).
ERROR_ESTIMATE = 0x0001


def to_ntp(t: float) -> int:
    """Unix time `t` as a 64-bit NTP timestamp."""
    sec = int(t) + NTP_EPOCH
    frac = int((t - int(t)) * (1 << 32)) & 0xFFFFFFFF
    return ((sec & 0xFFFFFFFF) << 32) | frac


def from_ntp(ts: int) -> float:
    """A 64-bit NTP timestamp as Unix time."""
    return (ts >> 32) - NTP_EPOCH + (ts & 0xFFFFFFFF) / (1 << 32)


def pack_test(seq: int, t1: float) -> bytes:
    """The session sender's unauthenticated test packet (RFC 8762 4.2.1)."""
    return struct.pack("!IQH30x", seq & 0xFFFFFFFF, to_ntp(t1),
                       ERROR_ESTIMATE)


def unpack_test(data: bytes):
    """(sequence, NTP timestamp, error estimate) of a sender's packet, or
    None when it is shorter than a STAMP or TWAMP Light packet can be."""
    if len(data) < STAMP_MIN:
        return None
    return struct.unpack("!IQH", data[:STAMP_MIN])


def pack_reflect(rseq: int, t3: float, t2: float, sender, ttl: int,
                 size: int = STAMP_SIZE) -> bytes:
    """
    The reflector's unauthenticated packet (RFC 8762 4.3.1): its own
    sequence number, its transmit time T3, the receive time T2, and the
    sender's sequence, timestamp, error estimate and TTL, padded to the
    sender's size - the sizes are symmetric.
    """
    seq, ts, err = sender
    out = struct.pack("!IQH2xQIQH2xB3x", rseq & 0xFFFFFFFF, to_ntp(t3),
                      ERROR_ESTIMATE, to_ntp(t2), seq & 0xFFFFFFFF, ts, err,
                      ttl & 0xFF)
    return out + bytes(max(0, size - len(out)))


def unpack_reflect(data: bytes):
    """A reflector's packet as a dict, or None when it is too short."""
    if len(data) < STAMP_SIZE:
        return None
    rseq, t3, _e, t2, sseq, sts, _se, ttl = struct.unpack(
        "!IQH2xQIQH2xB3x", data[:STAMP_SIZE])
    return {"rseq": rseq, "t3": from_ntp(t3), "t2": from_ntp(t2),
            "seq": sseq, "t1": from_ntp(sts), "ttl": ttl}


class Reflector:
    """
    The STAMP session reflector's state (RFC 8762 4.3, stateful): a
    sequence number of its own per session - a sender's address and port -
    so the sender can tell what was lost on the way here from what was lost
    on the way back. Sessions idle for IDLE seconds are forgotten.
    """
    IDLE = 60

    def __init__(self):
        self.sessions = {}

    def answer(self, data: bytes, peer, t2: float, ttl: int, now: float):
        """The reply to `data` from `peer`, received at `t2` with `ttl`,
        sent at `now`; None for a packet that is not a test packet."""
        sender = unpack_test(data)
        if sender is None:
            return None
        for k in [k for k, v in self.sessions.items()
                  if now - v[1] > self.IDLE]:
            del self.sessions[k]
        n = self.sessions.get(peer, (-1, now))[0] + 1
        self.sessions[peer] = (n, now)
        return pack_reflect(n, now, t2, sender, ttl, max(len(data),
                                                         STAMP_SIZE))


# ------------------------------------------------------------ ICMP packets

def icmp_checksum(data: bytes) -> int:
    """The Internet checksum (RFC 1071) of `data`."""
    if len(data) % 2:
        data += b"\0"
    s = sum(struct.unpack(f"!{len(data) // 2}H", data))
    while s >> 16:
        s = (s & 0xFFFF) + (s >> 16)
    return ~s & 0xFFFF


def pack_echo(ident: int, seq: int, v6=False) -> bytes:
    """An echo request (type 8, or 128 in ICMPv6) carrying 36 bytes, so it
    is the size of a STAMP probe. ICMPv6's checksum is the kernel's."""
    body = bytes(36)
    if v6:
        return struct.pack("!BBHHH", 128, 0, 0, ident & 0xFFFF,
                           seq & 0xFFFF) + body
    head = struct.pack("!BBHHH", 8, 0, 0, ident & 0xFFFF, seq & 0xFFFF)
    c = icmp_checksum(head + body)
    return struct.pack("!BBHHH", 8, 0, c, ident & 0xFFFF,
                       seq & 0xFFFF) + body


def unpack_echo_reply(data: bytes, v6=False):
    """(ident, seq) of an echo reply - IPv4's with its IP header, as a raw
    socket hands it, ICMPv6's without - or None for anything else."""
    if not v6:
        if len(data) < 20 or data[0] >> 4 != 4:
            return None
        data = data[(data[0] & 0x0F) * 4:]
    if len(data) < 8:
        return None
    typ, _code, _c, ident, seq = struct.unpack("!BBHHH", data[:8])
    if typ != (129 if v6 else 0):
        return None
    return ident, seq


# ------------------------------------------------------------ the figures

def figures(records: dict, now: float, window: float = WINDOW,
            timeout: float = TIMEOUT):
    """
    The figures of one path over the probes sent in the WINDOW seconds that
    ended `timeout` ago - every one of them answered or lost by now -
    from `records`, {seq: {"t1", and when answered "t4", and from STAMP
    "t2", "t3", "rseq"}}. None while no probe of that window was sent.

    loss is percent of the probes; latency the mean round trip, less what
    the reflector held a STAMP probe; jitter the mean difference between
    consecutive round trips (RFC 3550's idea, without its smoothing), both
    in ms. STAMP adds each direction: fwd_loss and bwd_loss from the
    reflector's own sequence numbers, fwd_jitter and bwd_jitter from the
    one-way delays, whose difference cancels the two clocks' offset.
    """
    lo, hi = now - timeout - window, now - timeout
    # In the order they were sent, not by number: ICMP's sequence is 16
    # bits and wraps every 6554 s at 10 probes a second.
    sent = sorted(((s, r) for s, r in records.items()
                   if lo <= r["t1"] < hi), key=lambda sr: sr[1]["t1"])
    if not sent:
        return None
    got = [(s, r) for s, r in sent if r.get("t4") is not None]
    out = {"sent": len(sent), "received": len(got),
           "loss": round(100.0 * (len(sent) - len(got)) / len(sent), 1),
           "latency": None, "jitter": None, "min": None, "max": None,
           "fwd_loss": None, "bwd_loss": None, "fwd_jitter": None,
           "bwd_jitter": None, "oneway": False}
    if not got:
        return out
    rtt = [((r["t4"] - r["t1"]) - ((r["t3"] - r["t2"])
                                   if r.get("t3") is not None else 0)) * 1e3
           for _, r in got]
    out["latency"] = round(sum(rtt) / len(rtt), 2)
    out["min"], out["max"] = round(min(rtt), 2), round(max(rtt), 2)
    out["jitter"] = _mean_step(rtt)
    stamp = [(s, r) for s, r in got if r.get("rseq") is not None]
    if len(stamp) == len(got):
        out["oneway"] = True
        out["fwd_jitter"] = _mean_step([(r["t2"] - r["t1"]) * 1e3
                                        for _, r in stamp])
        out["bwd_jitter"] = _mean_step([(r["t4"] - r["t3"]) * 1e3
                                        for _, r in stamp])
        if len(stamp) >= 2:
            span_s = stamp[-1][0] - stamp[0][0] + 1
            span_r = (stamp[-1][1]["rseq"] - stamp[0][1]["rseq"]) \
                % (1 << 32) + 1
            span_r = min(span_r, span_s)
            out["fwd_loss"] = round(100.0 * (span_s - span_r) / span_s, 1)
            out["bwd_loss"] = round(100.0 * (span_r - len(stamp)) / span_r,
                                    1)
    return out


def _mean_step(values):
    """The mean absolute difference between consecutive `values`, rounded
    to 0.01; 0.0 for fewer than two."""
    if len(values) < 2:
        return 0.0
    return round(sum(abs(b - a) for a, b in zip(values, values[1:]))
                 / (len(values) - 1), 2)


def thresholds(path: dict) -> dict:
    """{figure: threshold} of a path's configuration, the ones it has."""
    return {k: path[k] for k in FIGURES if path.get(k) is not None}


def _show(k, v):
    """One figure as a screen says it: `loss 12%`, `latency 180.2 ms`."""
    if k == "loss":
        return f"loss {v:g}%"
    return f"{k} {v:.1f} ms"


def judge(path: dict, fig):
    """
    (verdict, why) of a path's figures against its thresholds: "none" when
    it has no threshold (measured only), "measuring" with no figures yet,
    "over" when a figure is past its threshold - or nothing answered -
    "under" when every figure is under its threshold less the hysteresis,
    and "between" otherwise.
    """
    th = thresholds(path)
    if not th:
        return "none", ""
    if fig is None:
        return "measuring", ""
    if not fig["received"]:
        return "over", f"no probe answered in {WINDOW:g} s"
    over = [f"{_show(k, fig[k])} over {th[k]}{UNITS[k]}"
            for k in FIGURES if k in th and fig[k] is not None
            and fig[k] > th[k]]
    if over:
        return "over", ", ".join(over)
    keep = 1 - (path.get("hysteresis") or 0) / 100.0
    if all(fig[k] is not None and fig[k] <= th[k] * keep for k in th):
        return "under", ""
    return "between", ""


def score(path: dict, fig) -> float:
    """How bad a path is, for ordering the demoted ones: its worst figure
    over its threshold (1.0 is at the threshold); huge when nothing
    answered, 0.0 with no threshold."""
    th = thresholds(path)
    if not th or fig is None:
        return 0.0
    if not fig["received"]:
        return 1e9
    return max((fig[k] or 0.0) / th[k] for k in th)


def step(st: dict, verdict: str, why: str, now: float, hold: float):
    """
    One evaluation of a path's state `st` ({"status", "since", "over",
    "under", "reason"}) with `verdict` and `why` (judge()): (new state,
    event text or None). A path goes from good to demoted when it has been
    over its thresholds for `hold` seconds without a break, and back when
    it has been under them less the hysteresis for `hold` seconds; between
    the two levels nothing changes - that is the hysteresis.
    """
    st = dict(st or {"status": "measuring", "since": now})
    st.setdefault("over", None)
    st.setdefault("under", None)
    ev = None
    if st["status"] in ("measuring", "good"):
        if verdict not in ("measuring",) and st["status"] == "measuring":
            st["status"], st["since"] = "good", now
        if verdict == "over":
            st["over"] = st["over"] if st["over"] is not None else now
            if now - st["over"] >= hold:
                st.update(status="demoted", since=now, reason=why, over=None,
                          under=None)
                ev = f"demoted: {why}"
        else:
            st["over"] = None
        st["under"] = None
    elif st["status"] == "demoted":
        if verdict == "under":
            st["under"] = st["under"] if st["under"] is not None else now
            if now - st["under"] >= hold:
                ev = f"restored after {hold:g} s under its thresholds " \
                     f"less the hysteresis (demoted for {st.get('reason')})"
                st.update(status="good", since=now, reason="", over=None,
                          under=None)
        else:
            st["under"] = None
        st["over"] = None
    return st, ev


def rank(order, states: dict, scores: dict, now: float, swaps: dict,
         hysteresis: float, hold: float):
    """
    The demoted paths, best first: (order, swaps, events). A newly demoted
    path is placed by its score; two neighbours in the order change places
    only when the second has been better than the first by more than the
    hysteresis for `hold` seconds - so two bad paths of nearly the same
    quality do not take turns. `swaps` is {path: since when it has been
    better than the one before it}.
    """
    demoted = [n for n, s in states.items() if s.get("status") == "demoted"]
    order = [n for n in order if n in demoted]
    for n in sorted((n for n in demoted if n not in order),
                    key=lambda n: (scores.get(n, 0.0), n)):
        at = len(order)
        for i, m in enumerate(order):
            if scores.get(n, 0.0) < scores.get(m, 0.0):
                at = i
                break
        order.insert(at, n)
    swaps = {k: v for k, v in swaps.items() if k in order}
    events = []
    keep = 1 - hysteresis / 100.0
    for i in range(1, len(order)):
        a, b = order[i - 1], order[i]
        if scores.get(b, 0.0) < scores.get(a, 0.0) * keep:
            swaps[b] = swaps.get(b, now)
            if now - swaps[b] >= hold:
                order[i - 1], order[i] = b, a
                swaps.pop(b, None)
                events.append((b, f"now the best of the demoted paths, "
                                  f"ahead of {a}"))
        else:
            swaps.pop(b, None)
    return order, swaps, events


def action(order, name: str) -> dict:
    """What a demoted path's routes are given, by its place in `order`:
    {"local_preference", "prepend"}; {} for a path not demoted."""
    if name not in order:
        return {}
    i = order.index(name)
    return {"local_preference": max(LP_MIN, LP_TOP - i),
            "prepend": min(PREPEND_MAX, i + 1)}


# ------------------------------------------------------------ FRR

def bgp_blocks(lines) -> list:
    """
    The `router bgp` blocks of FRR's running configuration `lines`: [{
    "header", "asn", "groups" {neighbour: group}, "named" [neighbour],
    "out" {(af, who): map}}], `af` "ipv4 unicast" or "ipv6 unicast".
    """
    out, cur, af = [], None, None
    for line in lines:
        s = line.strip()
        if line.startswith("router bgp "):
            cur = {"header": s, "asn": s.split()[2], "groups": {},
                   "named": [], "out": {}}
            out.append(cur)
            af = None
            continue
        if cur is None:
            continue
        if line and not line[0].isspace():
            cur, af = None, None
            continue
        w = s.split()
        if w[:1] == ["address-family"]:
            af = " ".join(w[1:3])
            continue
        if s == "exit-address-family":
            af = None
            continue
        if len(w) >= 3 and w[0] == "neighbor":
            if af is None and w[2] == "peer-group" and len(w) == 4:
                cur["groups"][w[1]] = w[3]
            if af is None and w[2] in ("remote-as", "peer-group") \
                    and _is_address(w[1]) and w[1] not in cur["named"]:
                cur["named"].append(w[1])
            if af and len(w) == 5 and w[2] == "route-map" and w[4] == "out":
                cur["out"][(af, w[1])] = w[3]
    return out


def _is_address(text: str) -> bool:
    """Is `text` an address (a neighbour), not a peer-group's name?"""
    try:
        ipaddress.ip_address(text)
        return True
    except ValueError:
        return False


def map_out(peer: str) -> str:
    """The export map this daemon gives neighbour `peer`."""
    return MAP_OUT + peer.replace(":", "_")


def pq_maps(lines) -> dict:
    """
    The PQ- route-maps in FRR's running configuration `lines`: {name:
    {seq: {"peer", "lp", "prepend", "call", "community"}}}.
    """
    out, cur = {}, None
    for line in lines:
        s = line.strip()
        w = s.split()
        if line.startswith("route-map ") and len(w) == 4 \
                and w[1].startswith(PREFIX):
            cur = out.setdefault(w[1], {}).setdefault(int(w[3]), {})
            continue
        if cur is None:
            continue
        if line and not line[0].isspace():
            cur = None
            continue
        if w[:2] == ["match", "peer"] and len(w) == 3:
            cur["peer"] = w[2]
        elif w[:2] == ["set", "local-preference"] and len(w) == 3:
            cur["lp"] = int(w[2])
        elif w[:3] == ["set", "as-path", "prepend"]:
            cur["prepend"] = len(w) - 3
        elif w[:1] == ["call"] and len(w) == 2:
            cur["call"] = w[1]
        elif w[:2] == ["set", "community"]:
            cur["community"] = " ".join(w[2:])
    return out


def peers_over(networks, peers) -> list:
    """The neighbours of `peers` (addresses) inside any of `networks`."""
    nets = []
    for n in networks or []:
        try:
            nets.append(ipaddress.ip_network(n))
        except ValueError:
            pass
    out = []
    for p in peers:
        try:
            ip = ipaddress.ip_address(p)
        except ValueError:
            continue
        if any(ip.version == n.version and ip in n for n in nets):
            out.append(p)
    return sorted(set(out), key=_addr_key)


def _addr_key(a):
    """Sort key: IPv4 before IPv6, numerically."""
    ip = ipaddress.ip_address(a)
    return (ip.version, int(ip))


def bgp_peers(data) -> dict:
    """{address: {"vrf", "dynamic", "remote_as", "state"}} out of FRR's
    `show bgp vrf all neighbors json` (`data`, parsed)."""
    out = {}
    for vrf, peers in (data or {}).items():
        if not isinstance(peers, dict):
            continue
        for addr, p in peers.items():
            if not isinstance(p, dict) or not _is_address(addr):
                continue
            out[addr] = {"vrf": vrf, "dynamic": bool(p.get("dynamicPeer")),
                         "remote_as": p.get("remoteAs"),
                         "state": p.get("bgpState", "")}
    return out


def plan(paths: dict, order, peers: dict, lines) -> dict:
    """
    What FRR should hold for the demoted paths in `order`: {"in": {peer:
    local-preference}, "out": {peer: {"header", "asn", "prepend", "afs":
    {af: export map}}}, "notes": {path: [why something is not done]}}.
    `paths` is the conf's paths, `peers` bgp_peers(), `lines` FRR's
    running configuration. A named neighbour whose export comes from no
    route-map is not given one: with `bgp ebgp-requires-policy` a map
    where there was none would START sending, and that is a leak.
    """
    blocks = bgp_blocks(lines)
    pq = pq_maps(lines)
    want = {"in": {}, "out": {}, "notes": {}}
    for name in order:
        p = paths.get(name)
        if not p:
            continue
        act = action(order, name)
        notes = want["notes"].setdefault(name, [])
        over = peers_over(p.get("networks"), peers)
        if not over:
            notes.append("no BGP neighbour over this path")
        for peer in over:
            want["in"][peer] = act["local_preference"]
            if peers[peer]["dynamic"]:
                notes.append(f"{peer}: accepted from a listen range, so not "
                             f"prepended (FRR has no per-neighbour export "
                             f"for it)")
                continue
            for b in blocks:
                if peer not in b["named"]:
                    continue
                afs = {}
                for af in ("ipv4 unicast", "ipv6 unicast"):
                    m = b["out"].get((af, peer))
                    if m and m.startswith(MAP_OUT):
                        m = wrapper_of(pq, m).get("call")
                    if not m and b["groups"].get(peer):
                        m = b["out"].get((af, b["groups"][peer]))
                    if m:
                        afs[af] = m
                if not afs:
                    notes.append(f"{peer}: no export policy, so not "
                                 f"prepended")
                    continue
                want["out"][peer] = {"header": b["header"], "asn": b["asn"],
                                     "prepend": act["prepend"], "afs": afs}
    return want


def commands(lines, want: dict) -> list:
    """
    The vtysh configuration lines that take FRR from `lines` (its running
    configuration) to `want` (plan()); [] when it is there. PQ-IN is
    rewritten whole when it differs - one vtysh run, and FRR applies a
    route-map change after its delay timer, so the route-map is never seen
    half-written. An export map is changed in place and taken away only
    after the neighbour is given its own export back, because a neighbour
    pointed at a map that is not there sends nothing.
    """
    pq = pq_maps(lines)
    blocks = {b["header"]: b for b in bgp_blocks(lines)}
    have_in = {e["peer"]: e.get("lp") for s, e in pq.get(MAP_IN, {}).items()
               if s != SEQ_LAST and e.get("peer")}
    out = []
    if have_in != want["in"]:
        for s in sorted(pq.get(MAP_IN, {})):
            if s != SEQ_LAST:
                out.append(f"no route-map {MAP_IN} permit {s}")
        for i, peer in enumerate(sorted(want["in"], key=_addr_key), 1):
            out += [f"route-map {MAP_IN} permit {i * 10}",
                    f" match peer {peer}",
                    f" set local-preference {want['in'][peer]}", "exit"]
    have_out = {}
    for b in blocks.values():
        for (af, who), m in b["out"].items():
            if m.startswith(MAP_OUT):
                have_out.setdefault(who, {"header": b["header"],
                                          "afs": {}})["afs"][af] = m
    for peer, w in sorted(want["out"].items()):
        name = map_out(peer)
        e = wrapper_of(pq, name)
        calls = set(w["afs"].values())
        call = sorted(calls)[0]
        if len(calls) > 1:
            # One wrapper per family would be needed; the first family's
            # export is what it calls, the other family is left alone.
            w = dict(w, afs={af: m for af, m in w["afs"].items()
                             if m == call})
        if e.get("prepend") != w["prepend"] or e.get("call") != call \
                or e.get("community") != f"{COMMUNITY} additive":
            out += wrapper_lines(name, w["asn"], w["prepend"], call)
        need = [af for af in sorted(w["afs"])
                if (have_out.get(peer) or {}).get("afs", {}).get(af) != name]
        if need:
            out.append(w["header"])
            for af in need:
                out += [f" address-family {af}",
                        f"  neighbor {peer} route-map {name} out",
                        " exit-address-family"]
            out.append("exit")
    for peer, h in sorted(have_out.items()):
        if peer in want["out"]:
            continue
        b = blocks[h["header"]]
        e = wrapper_of(pq, map_out(peer))
        out.append(h["header"])
        for af, m in sorted(h["afs"].items()):
            group = b["groups"].get(peer)
            orig = e.get("call")
            out.append(f" address-family {af}")
            if orig and not (group and b["out"].get((af, group)) == orig):
                out.append(f"  neighbor {peer} route-map {orig} out")
            else:
                out.append(f"  no neighbor {peer} route-map {m} out")
            out.append(" exit-address-family")
        out.append("exit")
    for name in sorted(pq):
        if name.startswith(MAP_OUT) and name[len(MAP_OUT):].replace(
                "_", ":") not in want["out"]:
            out.append(f"no route-map {name}")
    return out


def refreshes(lines, want: dict, peers: dict) -> list:
    """
    The `clear bgp ... soft in` that make FRR apply a changed PQ-IN entry
    now, one per neighbour whose entry came, went or changed: [command].
    Measured on FRR 10.7.1 (the issue's experiment): a route-map change
    alone took 0.6 to 3.8 s to reach the routes - FRR's route-map delay
    timer - and with the neighbour asked to send its routes again, 0.6 s.
    """
    pq = pq_maps(lines)
    have = {e["peer"]: e.get("lp") for s, e in pq.get(MAP_IN, {}).items()
            if s != SEQ_LAST and e.get("peer")}
    out = []
    for peer in sorted(set(have) | set(want["in"]), key=_addr_key):
        if have.get(peer) == want["in"].get(peer):
            continue
        vrf = (peers.get(peer) or {}).get("vrf", "default")
        fam = "ipv6" if ":" in peer else "ipv4"
        out.append("clear bgp " + ("" if vrf == "default" else f"vrf {vrf} ")
                   + f"{fam} unicast {peer} soft in")
    return out


def wrapper_of(pq: dict, name: str) -> dict:
    """A PQ-OUT map of pq_maps() as one: {"call"} of its first clause,
    {"prepend", "community"} of its second."""
    m = pq.get(name) or {}
    first, second = m.get(10) or {}, m.get(20) or {}
    out = {}
    if first.get("call"):
        out["call"] = first["call"]
    for k in ("prepend", "community"):
        if k in second:
            out[k] = second[k]
    return out


def wrapper_lines(name: str, asn: str, prepend: int, call: str) -> list:
    """
    The export map PQ-OUT-<neighbour>: the export the neighbour had, called
    first - a route it rejects stays rejected, and its own match on the AS
    path sees the path before this box prepends - then the prepend and the
    community. A `set` replaces the one of its kind, so this is also how the
    map is changed in place.
    """
    return [f"route-map {name} permit 10", f" call {call}", " on-match next",
            "exit", f"route-map {name} permit 20",
            " set as-path prepend " + " ".join([asn] * prepend),
            f" set community {COMMUNITY} additive", "exit"]


def static_lines() -> list:
    """What the VTY hands FRR on a box with a measured path: PQ-IN's
    catch-all, so a route PQ-IN demotes nothing of passes through."""
    return [f"route-map {MAP_IN} permit {SEQ_LAST}", "exit"]


def hook_lines(rmap: str) -> list:
    """The clause an import map begins with on such a box: call PQ-IN,
    then go on to the policy's own terms."""
    return [f"route-map {rmap} permit {HOOK_SEQ}", f" call {MAP_IN}",
            " on-match next", "exit"]


def strip_running(lines) -> list:
    """
    FRR's running routing without what this daemon put there: every PQ-
    route-map, and a neighbour's PQ-OUT export put back to the one its
    wrapper calls - or taken out when that is its peer-group's. What is left
    is what the operator configured, which is what `show running-config`
    and `save` must say: a demotion is the measurement's, never a statement.
    """
    pq = pq_maps(lines)
    blocks = bgp_blocks(lines)
    out, inside, cur, af = [], False, None, None
    for line in lines:
        s = line.strip()
        if inside:
            if line and not line[0].isspace():
                inside = False
                if s == "exit":
                    continue
            else:
                continue
        if line.startswith("route-map ") and len(s.split()) >= 2 \
                and s.split()[1].startswith(PREFIX):
            inside = True
            continue
        if line.startswith("router bgp "):
            cur = next((b for b in blocks if b["header"] == s), None)
        elif line and not line[0].isspace():
            cur = None
        w = s.split()
        if w[:1] == ["address-family"]:
            af = " ".join(w[1:3])
        elif s == "exit-address-family":
            af = None
        if cur and af and len(w) == 5 and w[0] == "neighbor" \
                and w[2] == "route-map" and w[4] == "out" \
                and w[3].startswith(MAP_OUT):
            orig = wrapper_of(pq, w[3]).get("call")
            group = cur["groups"].get(w[1])
            if orig and not (group and cur["out"].get((af, group)) == orig):
                out.append(line.replace(w[3], orig))
            continue
        out.append(line)
    return out


def carry(lines, running) -> list:
    """
    `lines` - what a commit hands FRR's reload - with what this daemon holds
    in FRR's `running` configuration carried, so the reload neither undoes
    a demotion nor leaves the traffic on a bad path until the next tick:
    PQ-IN's entries, and each PQ-OUT map with its neighbour's line, while
    the configuration still measures a path (PQ-IN is in `lines`) and still
    has that neighbour with that export.
    """
    if f"route-map {MAP_IN} permit {SEQ_LAST}" not in lines:
        return list(lines)
    pq = pq_maps(running)
    extra = []
    for s in sorted(pq.get(MAP_IN, {})):
        e = pq[MAP_IN][s]
        if s == SEQ_LAST or not e.get("peer"):
            continue
        extra += [f"route-map {MAP_IN} permit {s}", f" match peer {e['peer']}",
                  f" set local-preference {e.get('lp')}", "exit"]
    out = list(lines)
    new = {b["header"]: b for b in bgp_blocks(lines)}
    for b in bgp_blocks(running):
        nb = new.get(b["header"])
        if nb is None:
            continue
        for (af, who), m in sorted(b["out"].items()):
            if not m.startswith(MAP_OUT) or who not in nb["named"]:
                continue
            e = wrapper_of(pq, m)
            orig = e.get("call")
            mine = nb["out"].get((af, who))
            group = nb["groups"].get(who)
            effective = mine or (nb["out"].get((af, group)) if group
                                 else None)
            if not orig or effective != orig:
                continue
            extra += wrapper_lines(m, b["asn"], int(e.get("prepend") or 1),
                                   orig)
            out = _set_neighbor_out(out, b["header"], af, who, m)
    return extra + out


def _set_neighbor_out(lines, header, af, peer, rmap) -> list:
    """`lines` with neighbour `peer`'s export in `af` of the bgp block
    `header` set to `rmap`: its own line replaced, or one added at the end
    of the family."""
    out, cur, here, done = [], False, False, False
    for line in lines:
        s = line.strip()
        if line.startswith("router bgp "):
            cur = s == header
        elif line and not line[0].isspace():
            cur = False
        if cur and s == f"address-family {af}":
            here = True
        elif cur and here and s == "exit-address-family":
            if not done:
                out.append(f"  neighbor {peer} route-map {rmap} out")
                done = True
            here = False
        w = s.split()
        if cur and here and len(w) == 5 and w[:2] == ["neighbor", peer] \
                and w[2] == "route-map" and w[4] == "out":
            if not done:
                out.append(line.replace(w[3], rmap))
                done = True
            continue
        out.append(line)
    return out


# ------------------------------------------------------------ the screens

def read_state(path: str = None, now: float = None):
    """(the prober's state, why it is unavailable or "")."""
    try:
        with open(path or STATE_PATH) as f:
            data = json.load(f)
    except (OSError, ValueError):
        return {}, "no prober has written its state: it runs while the box " \
                   "has a tunnel"
    age = (time.time() if now is None else now) - float(data.get("at", 0))
    if age > STALE:
        return data, f"the prober's state is {int(age)} s old"
    return data, ""


def _fig(v, unit=" ms"):
    """A figure for a screen, `-` for none."""
    if v is None:
        return "-"
    return f"{v:g}%" if unit == "%" else f"{v:.1f}{unit}"


def path_rows(name: str, conf: dict, state: dict, why: str = "") -> list:
    """
    `show tunnel`'s quality rows for tunnel `name`: how it is probed and
    which protocol gave the figures, the figures, its state and - when it
    is demoted - why, and what that did to its routes.
    """
    p = (conf.get("paths") or {}).get(name)
    if not p:
        return ["    quality       not measured (no 'quality probe')"]
    th = thresholds(p)
    kind = ("STAMP (RFC 8762), round trip and each direction"
            if p["probe"] == "stamp" else
            "ICMP echo, round trip only: no one-way figure")
    out = [f"    quality       probe {p['probe']} to {p['destination']}",
           f"                  {kind}"[:79]]
    if th:
        out.append("    thresholds    " + ", ".join(
            f"{k} {th[k]}{UNITS[k]}" for k in FIGURES if k in th)
            + f"; hold {p['hold']} s, hysteresis {p['hysteresis']}%")
    else:
        out.append("    thresholds    none: measured, never demoted")
    if why:
        out.append(f"    measured      not readable: {why}"[:79])
        return out
    s = (state.get("paths") or {}).get(name) or {}
    f = s.get("figures")
    if not f:
        out.append("    measured      nothing yet")
    else:
        out.append(f"    measured      loss {_fig(f['loss'], '%')}, latency "
                   f"{_fig(f['latency'])}, jitter {_fig(f['jitter'])} "
                   f"({f['sent']} probes)")
        if f.get("oneway"):
            out.append(f"    each way      out: loss "
                       f"{_fig(f['fwd_loss'], '%')}, jitter "
                       f"{_fig(f['fwd_jitter'])}; back: loss "
                       f"{_fig(f['bwd_loss'], '%')}, jitter "
                       f"{_fig(f['bwd_jitter'])}")
    out += state_rows(s)
    return out


def state_rows(s: dict) -> list:
    """The state rows of one path's reading `s`."""
    out = []
    st = s.get("status", "measuring")
    if st == "demoted":
        out.append(f"    path          DEMOTED {age(s.get('age'))} ago: "
                   f"{s.get('reason', '')}"[:79])
        a = s.get("action") or {}
        if a:
            out.append(f"    routes        learned over it: local-preference "
                       f"{a['local_preference']}")
            out.append(f"                  announced over it: prepended "
                       f"{a['prepend']}x, community {COMMUNITY}")
        if s.get("rank"):
            out.append(f"                  {s['rank']}"[:79])
    elif st == "good":
        out.append(f"    path          good for {age(s.get('age'))}")
    else:
        out.append(f"    path          {st}")
    if s.get("pending"):
        out += _wrap("", s["pending"])
    for n in s.get("notes") or []:
        out += _wrap("note", n)
    return out


def _wrap(label: str, text: str) -> list:
    """`text` under a screen's `label`, folded to 79 columns."""
    import textwrap
    rows = textwrap.wrap(text, 79 - 18) or [""]
    return [f"    {label:<13} {rows[0]}"] + [f"{'':18}{r}" for r in rows[1:]]


def age(seconds) -> str:
    """`12 s`, `4 min`, `3 h 5 min`."""
    if seconds is None:
        return "-"
    s = int(seconds)
    if s < 120:
        return f"{s} s"
    if s < 7200:
        return f"{s // 60} min"
    return f"{s // 3600} h {s % 3600 // 60} min"


def summary_rows(conf: dict, state: dict, why: str = "") -> list:
    """`show quality`: one row per measured path."""
    paths = conf.get("paths") or {}
    if not paths:
        return ["no tunnel is measured: 'quality probe stamp|icmp' under "
                "'interface tun<n>'"]
    out = []
    if why:
        out.append(f"prober: {why}"[:79])
    out.append(f"  {'tunnel':<7} {'by':<6} {'loss':>6} {'latency':>9} "
               f"{'jitter':>8}  state")
    for name in sorted(paths, key=lambda n: int(n[3:])
                       if is_number(n[3:]) else 0):
        s = (state.get("paths") or {}).get(name) or {}
        f = s.get("figures") or {}
        st = s.get("status", "-") if not why else "-"
        if st == "demoted":
            st = f"DEMOTED: {s.get('reason', '')}"
        out.append(f"  {name:<7} {paths[name]['probe']:<6} "
                   f"{_fig(f.get('loss'), '%'):>6} "
                   f"{_fig(f.get('latency')):>9} "
                   f"{_fig(f.get('jitter')):>8}  {st}"[:79])
    return out


def _num(v) -> float:
    """A figure for the API: -1 for none."""
    return -1.0 if v is None else float(v)


def api_fields(name: str, conf: dict, state: dict, why: str) -> dict:
    """ListTunnels' quality fields for tunnel `name`: {} when not measured."""
    p = (conf.get("paths") or {}).get(name)
    if not p:
        return {}
    s = {} if why else ((state.get("paths") or {}).get(name) or {})
    f = s.get("figures") or {}
    a = s.get("action") or {}
    num = _num
    return {"quality_probe": p["probe"],
            "quality_destination": p["destination"],
            "quality_state": s.get("status", ""),
            "quality_reason": s.get("reason", ""),
            "quality_loss_percent": num(f.get("loss")),
            "quality_latency_ms": num(f.get("latency")),
            "quality_jitter_ms": num(f.get("jitter")),
            "quality_out_loss_percent": num(f.get("fwd_loss")),
            "quality_back_loss_percent": num(f.get("bwd_loss")),
            "quality_out_jitter_ms": num(f.get("fwd_jitter")),
            "quality_back_jitter_ms": num(f.get("bwd_jitter")),
            "quality_probes": int(f.get("sent") or 0),
            "quality_local_preference": int(a.get("local_preference") or 0),
            "quality_prepend": int(a.get("prepend") or 0),
            "quality_since_seconds": int(s.get("age") or 0),
            "quality_unreadable": why}


# ------------------------------------------------------------ the prober

#: Linux's socket options, by number where Python's module lacks a name.
SO_TIMESTAMPNS = 35
IP_RECVTTL = 12
IP_TTL_CMSG = 2
IPV6_RECVHOPLIMIT = 51
IPV6_HOPLIMIT = 52
SO_BINDTODEVICE = 25


def cmsg_facts(ancdata):
    """(kernel receive time, TTL or hop limit) out of recvmsg's ancillary
    data; None for each one absent."""
    import socket
    t, ttl = None, None
    for level, typ, data in ancdata:
        if level == socket.SOL_SOCKET and typ == SO_TIMESTAMPNS \
                and len(data) >= 16:
            sec, ns = struct.unpack("qq", data[:16])
            t = sec + ns / 1e9
        elif (level, typ) in ((socket.IPPROTO_IP, IP_TTL_CMSG),
                              (socket.IPPROTO_IPV6, IPV6_HOPLIMIT)) \
                and len(data) >= 4:
            ttl = struct.unpack("i", data[:4])[0]
        elif level == socket.IPPROTO_IP and typ == IP_TTL_CMSG and data:
            ttl = data[0]
    return t, ttl


class Prober:
    """
    The prober: every measured path probed every INTERVAL, every tunnel's
    STAMP answered, each path judged once a second, FRR brought to what the
    judgement says, and the state written for the screens. `frr` is a
    function taking vtysh's arguments and returning (rc, text) - the VTY's
    Frr._exec - and `record` writes an event.
    """

    def __init__(self, frr, record=None, conf_path=None, state_path=None,
                 clock=time.time, steer=None):
        self.frr = frr
        # Steering by prefix and DSCP (#642): steering.Steerer, told each
        # second which paths are demoted - the same process, so a demotion
        # and the steered paths it takes off are one decision.
        self.steer = steer
        self.record = record or (lambda ev: None)
        self.conf_path = conf_path or CONF_PATH
        self.state_path = state_path or STATE_PATH
        self.clock = clock
        self.conf = {"paths": {}}
        self.mtime = None
        self.paths = {}       # name -> {"sock", "seq", "records", "next", ..}
        self.reflectors = {}  # name -> socket
        self.ifindex = {}     # name -> the device's index its sockets have
        self.reflector = Reflector()
        self.answered = {}
        self.states = {}
        self.order = []
        self.swaps = {}
        self.peers = {}
        self.running = []
        self.notes = {}
        self.figs = {}
        self.ident = os.getpid() & 0xFFFF
        self.last_frr = 0.0
        self.changed = True
        self.all_bad = False

    def load(self, now, devices=None):
        """Answer STAMP on every tunnel device there is (`devices`, the
        box's when None: names, or {name: index}); read the conf when it
        changed, and open and close the probes to match. True when the conf
        was read."""
        import socket
        if devices is None:
            try:
                devices = {n: i for i, n in socket.if_nameindex()}
            except OSError:
                devices = list(self.reflectors)
        index = devices if isinstance(devices, dict) \
            else {n: None for n in devices}
        want = set(tunnel_devices(index))
        # A DEVICE MADE AGAIN UNDER ITS NAME is another device. A tunnel that
        # follows a DHCP or PPPoE WAN is rebuilt when its address arrives, and
        # its Linux side with it; a socket bound to the old one is bound to an
        # index nothing has (`ss` printed `*%if13:862`), so it hears nothing.
        # On the EVE-NG lab's branch (0.157.7) both its WireGuard tunnels went
        # that way: the hub's probes reached the branch, nothing reflected
        # them, and the hub held two live paths demoted as "no probe answered".
        moved = {n for n in want if index.get(n) is not None
                 and self.ifindex.get(n) not in (None, index[n])}
        for name in list(self.reflectors):
            if name not in want or name in moved:
                self.reflectors.pop(name).close()
        for name in sorted(moved & set(self.paths)):
            path = self.paths[name]
            path["sock"].close()
            s = self.open_probe(name, path["conf"])
            if s is None:
                self.paths.pop(name)
                self.mtime = None       # opened again with the conf's next read
            else:
                path["sock"] = s
        for name in sorted(want - set(self.reflectors)):
            s = self.open_reflector(name)
            if s is not None:
                self.reflectors[name] = s
        for name in want:
            if index.get(name) is not None:
                self.ifindex[name] = index[name]
        try:
            m = os.stat(self.conf_path).st_mtime
        except OSError:
            m = None
        if m == self.mtime:
            return False
        self.mtime = m
        self.conf = read_conf(self.conf_path)
        for name in list(self.paths):
            if self.paths[name]["conf"] != self.conf["paths"].get(name):
                self.paths.pop(name)["sock"].close()
        for name, p in sorted(self.conf["paths"].items()):
            if name in self.paths:
                continue
            s = self.open_probe(name, p)
            if s is None:
                continue
            self.paths[name] = {"sock": s, "conf": p, "seq": 0,
                                "records": {}, "next": now,
                                "v6": ":" in p["destination"]}
            self.states.setdefault(name, {"status": "measuring",
                                          "since": now})
        for name in list(self.states):
            if name not in self.conf["paths"]:
                self.states.pop(name)
        self.changed = True
        return True

    # not a unit: opens a socket bound to a Linux device, which needs root
    # and the device; lab/sdwan-quality.sh runs it on every box
    def open_reflector(self, name):
        """A UDP socket on port 862 of tunnel `name`'s Linux side."""
        import socket
        for fam in (socket.AF_INET6, socket.AF_INET):
            try:
                s = socket.socket(fam, socket.SOCK_DGRAM)
                s.setsockopt(socket.SOL_SOCKET, SO_BINDTODEVICE,
                             name.encode())
                s.setsockopt(socket.SOL_SOCKET, SO_TIMESTAMPNS, 1)
                if fam == socket.AF_INET6:
                    s.setsockopt(socket.IPPROTO_IPV6, socket.IPV6_V6ONLY, 0)
                    s.setsockopt(socket.IPPROTO_IPV6, IPV6_RECVHOPLIMIT, 1)
                    s.setsockopt(socket.IPPROTO_IP, IP_RECVTTL, 1)
                    s.bind(("::", STAMP_PORT))
                else:
                    s.setsockopt(socket.IPPROTO_IP, IP_RECVTTL, 1)
                    s.bind(("0.0.0.0", STAMP_PORT))
                s.setblocking(False)
                return s
            except OSError:
                try:
                    s.close()
                except OSError:
                    pass
        return None

    # not a unit: as open_reflector
    def open_probe(self, name, p):
        """The socket path `name` is probed through: UDP for STAMP, a raw
        ICMP socket for ICMP, bound to the tunnel's Linux side."""
        import socket
        v6 = ":" in p["destination"]
        fam = socket.AF_INET6 if v6 else socket.AF_INET
        try:
            if p["probe"] == "stamp":
                s = socket.socket(fam, socket.SOCK_DGRAM)
            else:
                s = socket.socket(fam, socket.SOCK_RAW,
                                  socket.IPPROTO_ICMPV6 if v6
                                  else socket.IPPROTO_ICMP)
            s.setsockopt(socket.SOL_SOCKET, SO_BINDTODEVICE, name.encode())
            s.setsockopt(socket.SOL_SOCKET, SO_TIMESTAMPNS, 1)
            if p["probe"] == "stamp":
                s.bind((p["source"], 0))
            s.setblocking(False)
            return s
        except OSError:
            return None

    def send(self, name, now):
        """One probe on path `name`, recorded as sent at `now`."""
        path = self.paths[name]
        p = path["conf"]
        seq = path["seq"]
        path["seq"] = (seq + 1) & 0xFFFF if p["probe"] == "icmp" \
            else (seq + 1) & 0xFFFFFFFF
        t1 = self.clock()
        if p["probe"] == "stamp":
            data, to = pack_test(seq, t1), (p["destination"], STAMP_PORT)
        else:
            data, to = pack_echo(self.ident, seq, path["v6"]), \
                (p["destination"], 0)
        path["records"][seq] = {"t1": t1}
        try:
            path["sock"].sendto(data, to)
        except OSError:
            pass
        for s in [s for s, r in path["records"].items()
                  if now - r["t1"] > WINDOW + TIMEOUT + 2]:
            del path["records"][s]

    def received(self, name, data, t4):
        """A reply on path `name`'s socket, received at `t4`."""
        path = self.paths.get(name)
        if path is None:
            return
        if path["conf"]["probe"] == "stamp":
            r = unpack_reflect(data)
            if r is None:
                return
            rec = path["records"].get(r["seq"])
            if rec is None or rec.get("t4") is not None:
                return
            rec.update(t4=t4, t2=r["t2"], t3=r["t3"], rseq=r["rseq"])
        else:
            got = unpack_echo_reply(data, path["v6"])
            if got is None or got[0] != self.ident:
                return
            rec = path["records"].get(got[1])
            if rec is None or rec.get("t4") is not None:
                return
            rec["t4"] = t4

    def evaluate(self, now):
        """Judge every path; the events it made."""
        events = []
        for name, path in self.paths.items():
            p = path["conf"]
            fig = figures(path["records"], now)
            self.figs[name] = fig
            verdict, why = judge(p, fig)
            before = self.states.get(name, {}).get("status")
            st, ev = step(self.states.get(name), verdict, why, now,
                          p["hold"])
            self.states[name] = st
            if ev:
                events.append((name, st["status"], ev))
            if st["status"] != before:
                self.changed = True
        scores = {n: score(self.paths[n]["conf"], self.figs.get(n))
                  for n in self.paths}
        hyst = min((self.paths[n]["conf"]["hysteresis"] for n in self.paths),
                   default=HYSTERESIS_DEFAULT)
        hold = min((self.paths[n]["conf"]["hold"] for n in self.paths),
                   default=HOLD_DEFAULT)
        order, self.swaps, swapped = rank(self.order, self.states, scores,
                                          now, self.swaps, hyst, hold)
        if order != self.order:
            self.changed = True
        self.order = order
        for name, text in swapped:
            events.append((name, "rank", text))
        return events

    def say(self, events, now):
        """Each event into the box's record, in Prisma's words."""
        import events as ev_mod
        measured = [n for n in self.paths if thresholds(self.paths[n]["conf"])]
        for name, status, text in events:
            a = action(self.order, name)
            if status == "demoted":
                text = (f"path {name} {text}; routes over it now "
                        f"local-preference {a.get('local_preference')}, "
                        f"announced prepended {a.get('prepend')}x")
                sev = "warning"
            elif status == "good":
                text, sev = f"path {name} {text}", "notice"
            else:
                text, sev = f"path {name}: {text}", "info"
            self.record(ev_mod.make_event(
                "routing", sev, text, now=now, kind="quality",
                subject=name, reason=(self.states.get(name) or {})
                .get("reason", "")[:ev_mod.REASON_MAX]))
        bad = bool(measured) and all(
            self.states.get(n, {}).get("status") == "demoted"
            for n in measured)
        if bad and not self.all_bad and self.order:
            self.record(ev_mod.make_event(
                "routing", "warning",
                f"every measured path is bad; traffic stays on the best of "
                f"them, {self.order[0]}", now=now, kind="quality",
                subject=self.order[0]))
        self.all_bad = bad

    def reconcile(self, now, force=False):
        """Bring FRR to the plan; the commands sent."""
        if not (self.changed or force or now - self.last_frr >= 5):
            return []
        self.last_frr = now
        rc, text = self.frr(["-c", "show bgp vrf all neighbors json"])
        try:
            self.peers = bgp_peers(json.loads(text[text.index("{"):])) \
                if rc == 0 else {}
        except ValueError:
            self.peers = {}
        rc, text = self.frr(["-c", "show running-config"])
        if rc:
            return []
        self.running = text.splitlines()
        want = plan(self.conf["paths"], self.order, self.peers, self.running)
        self.notes = want["notes"]
        cmds = commands(self.running, want)
        if cmds:
            args = ["-c", "configure terminal"]
            for c in cmds:
                args += ["-c", c]
            self.frr(args)
            for c in refreshes(self.running, want, self.peers):
                self.frr(["-c", c])
        self.changed = False
        return cmds

    def snapshot(self, now) -> dict:
        """The state the screens read."""
        paths = {}
        for name, path in self.paths.items():
            st = self.states.get(name) or {}
            p = path["conf"]
            pending = ""
            if st.get("over") is not None:
                pending = (f"over its thresholds for {now - st['over']:.0f} "
                           f"of {p['hold']} s: {judge(p, self.figs.get(name))[1]}")
            elif st.get("under") is not None:
                pending = (f"under its thresholds for "
                           f"{now - st['under']:.0f} of {p['hold']} s")
            rank_text = ""
            if name in self.order and len(self.order) > 1:
                i = self.order.index(name)
                rank_text = (f"the best of {len(self.order)} demoted paths"
                             if i == 0 else
                             f"number {i + 1} of {len(self.order)} demoted "
                             f"paths")
            paths[name] = {"status": st.get("status", "measuring"),
                           "age": round(now - st.get("since", now)),
                           "reason": st.get("reason", ""),
                           "figures": self.figs.get(name),
                           "by": p["probe"], "pending": pending,
                           "action": action(self.order, name),
                           "rank": rank_text,
                           "notes": self.notes.get(name, [])}
        return {"at": round(now, 3), "pid": os.getpid(), "order": self.order,
                "paths": paths,
                "reflected": dict(self.answered)}

    def write(self, now):
        """The state, whole and by rename."""
        tmp = self.state_path + ".new"
        try:
            os.makedirs(os.path.dirname(self.state_path), exist_ok=True)
            with open(tmp, "w") as f:
                json.dump(self.snapshot(now), f, sort_keys=True)
            os.replace(tmp, self.state_path)
        except OSError:
            pass

    def demoted(self) -> dict:
        """{path: why} of the paths demoted now."""
        return {n: s.get("reason", "") for n, s in self.states.items()
                if s.get("status") == "demoted"}

    def steer_tick(self, now):
        """The Steerer's second (#642), after the demotions were judged;
        what it did. An exception is the next second's to retry, never the
        prober's end: the probes and the BGP half go on."""
        if self.steer is None:
            return []
        try:
            return self.steer.tick(now, self.demoted())
        except Exception:      # noqa: BLE001 - see the docstring
            return []

    def adopt(self, now):
        """A restarted prober keeps what the last one demoted, when its
        state is fresh: the demotion is still in FRR, and measuring again
        from 'good' would restore it after one hold time for no reason."""
        state, why = read_state(self.state_path, now)
        if why or not state:
            return
        for name, s in (state.get("paths") or {}).items():
            if s.get("status") == "demoted":
                self.states[name] = {"status": "demoted",
                                     "since": now - float(s.get("age") or 0),
                                     "reason": s.get("reason", "")}
        self.order = [n for n in state.get("order") or []
                      if n in self.states]

    # not a unit: the loop over real sockets and a real clock;
    # lab/sdwan-quality.sh runs it, and its parts are tested by name
    def run(self, once=False):
        """For ever: probe, answer, judge, reconcile, write."""
        import select
        now = self.clock()
        self.load(now)
        self.adopt(now)
        next_eval = now + 1.0
        while True:
            now = self.clock()
            if now >= next_eval:
                self.load(now)
                self.say(self.evaluate(now), now)
                try:
                    self.reconcile(now)
                except Exception:      # noqa: BLE001 - next second again
                    pass
                self.steer_tick(now)
                self.write(now)
                next_eval = now + 1.0
                if once:
                    return
            for name, path in self.paths.items():
                if now >= path["next"]:
                    self.send(name, now)
                    path["next"] = max(path["next"] + INTERVAL, now)
            socks = {path["sock"]: ("probe", n)
                     for n, path in self.paths.items()}
            socks.update({s: ("reflect", n)
                          for n, s in self.reflectors.items()})
            wake = min([next_eval] + [p["next"] for p in self.paths.values()])
            try:
                ready, _, _ = select.select(list(socks), [], [],
                                            max(0.0, wake - self.clock()))
            except (OSError, ValueError):
                ready = []
                time.sleep(0.05)
            for s in ready:
                kind, name = socks[s]
                try:
                    data, anc, _fl, addr = s.recvmsg(2048, 256)
                except OSError:
                    continue
                t, ttl = cmsg_facts(anc)
                t = t if t is not None else self.clock()
                if kind == "probe":
                    self.received(name, data, t)
                    continue
                reply = self.reflector.answer(data, addr[:2], t,
                                              ttl if ttl is not None else 255,
                                              self.clock())
                if reply is not None:
                    try:
                        s.sendto(reply, addr)
                        self.answered[name] = self.answered.get(name, 0) + 1
                    except OSError:
                        pass
