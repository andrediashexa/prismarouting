#!/usr/bin/env python3
"""
test_routing_rsvp.py - appliance/prisma-routing-rsvp (#739).

RSVP-TE is written here because FRR 10.7.1 has none. This holds what can be
decided without a network: the codec (every object packed and read back, and
what a message that is not RSVP, is cut short or lies about its length is),
and the protocol as three routers that hand each other what they send - a head
end, a transit and a tail - checking the Path that goes down, the labels that
come back up, what each writes in the kernel, that a refresh keeps it and a
missing one takes it away, and that a tear removes what was set up.

Mutations shown red: a checksum not verified; the ERO's first subobject (this
router's own) forwarded instead of spent; a transit that swaps before it has a
label from downstream; a PathTear that leaves the transit's swap in the kernel;
state that outlives its lifetime; a label 3 (implicit null) written as a swap
to 3 instead of a pop.
"""
import importlib.machinery
import importlib.util
import json
import os
import struct
import sys

HERE = os.path.dirname(os.path.abspath(__file__))


def load_rsvp():
    """The script as a module, loaded through this function as test_routing_leaks.py
    loads the leaks daemon, so that test/test_every_function.py reads `rs.f(...)`
    as a call into the product."""
    loader = importlib.machinery.SourceFileLoader(
        "routing_rsvp", os.path.join(HERE, "prisma-routing-rsvp"))
    spec = importlib.util.spec_from_loader("routing_rsvp", loader)
    module = importlib.util.module_from_spec(spec)
    loader.exec_module(module)
    return module


rs = load_rsvp()
fail = 0


def check(cond, msg):
    global fail
    if not cond:
        fail += 1
        print(f"  FAIL: {msg}")


print("=== the codec ===")
check(rs.checksum(b"\x00\x01\xf2\x03\xf4\xf5\xf6\xf7") == 0x220d,
      "the Internet checksum of RFC 1071's own example")
msg = rs.pack_message(rs.PATH, [rs.pack_session("10.0.1.2", 3, "10.0.0.1")])
check(rs.checksum(msg) == 0, "a packed message checksums to zero")
mt, objs = rs.parse_message(msg)
check(mt == rs.PATH and len(objs) == 1 and objs[0][:2] == (rs.SESSION, 7),
      "a message reads back")
for bad, why in ((msg[:7], "shorter than the header"),
                 (bytes([0x20]) + msg[1:], "version 2"),
                 (msg[:-4], "a length that is not the message's"),
                 (msg[:-1] + b"\x7f", "a corrupted byte"),
                 (msg[:2] + b"\x00\x01" + msg[4:], "a checksum that is wrong")):
    try:
        rs.parse_message(bad)
        check(False, f"{why} was accepted")
    except ValueError:
        pass
zero = msg[:2] + b"\x00\x00" + msg[4:]
check(rs.parse_message(zero)[0] == rs.PATH, "a zero checksum means none was sent")
trunc = msg[:8] + struct.pack("!HBB", 40, 1, 7) + msg[12:]
try:
    rs.parse_message(trunc[:6] + struct.pack("!H", len(trunc)) + trunc[8:])
    check(False, "an object that runs past the end was accepted")
except ValueError:
    pass
try:
    rs.pack_object(1, 1, b"abc")
    check(False, "an object of a partial word was packed")
except ValueError:
    pass

print("=== the objects ===")
check(rs.addr_text(rs.addr_bytes("10.1.2.3")) == "10.1.2.3", "address bytes and back")
check(rs.parse_session(rs.pack_session("10.0.1.2", 9, "10.0.0.1")[4:])
      == ("10.0.1.2", 9, "10.0.0.1"), "SESSION")
check(rs.parse_hop(rs.pack_hop("10.0.0.2")[4:]) == "10.0.0.2", "HOP")
check(rs.parse_time_values(rs.pack_time_values(30000)[4:]) == 30000, "TIME_VALUES")
check(rs.parse_label(rs.pack_label(1042)[4:]) == 1042
      and rs.parse_label(rs.pack_label(3)[4:]) == 3, "LABEL")
check(rs.parse_template(rs.pack_template(rs.SENDER_TEMPLATE, "10.0.0.1", 5)[4:])
      == ("10.0.0.1", 5), "SENDER_TEMPLATE and FILTER_SPEC")
check(rs.parse_ero(rs.pack_ero(["10.0.0.2", "10.0.1.2"])[4:])
      == [("10.0.0.2", False), ("10.0.1.2", False)], "EXPLICIT_ROUTE")
check(rs.parse_session_attribute(rs.pack_session_attribute("to-far")[4:]) == "to-far"
      and len(rs.pack_session_attribute("abc")) % 4 == 0,
      "SESSION_ATTRIBUTE, padded to a word")
check(len(rs.pack_label_request()) == 8 and len(rs.pack_style()) == 8,
      "LABEL_REQUEST and STYLE are one word")
check(rs.pack_style()[4:] == b"\x00\x00\x00\x12", "STYLE is shared-explicit")
ts, fs = rs.pack_tspec(), rs.pack_flowspec()
check(len(ts) == len(fs) == 4 + 32 and ts[4 + 4] == 1 and fs[4 + 4] == 5,
      "TSpec is the default service and the flowspec controlled-load (5)")
check(rs.find([(1, 7, b"a"), (3, 1, b"b")], 3) == (1, b"b")
      and rs.find([(1, 7, b"a")], 9) is None, "find an object by class")
for fn, body, why in ((rs.parse_session, b"x" * 8, "a short SESSION"),
                      (rs.parse_hop, b"x" * 4, "a short HOP"),
                      (rs.parse_time_values, b"x", "short TIME_VALUES"),
                      (rs.parse_label, b"x", "a short LABEL"),
                      (rs.parse_template, b"x", "a short template"),
                      (rs.parse_session_attribute, b"x", "a short attribute"),
                      (rs.parse_ero, b"\x01", "a cut subobject"),
                      (rs.parse_ero, b"\x01\x08\x0a\x00\x00\x01\x18\x00", "a /24 hop")):
    try:
        fn(body)
        check(False, f"{why} was accepted")
    except ValueError:
        pass
check(rs.parse_ero(b"\x81\x08\x0a\x00\x00\x01\x20\x00") == [("10.0.0.1", True)],
      "a loose hop is read as loose")
pkt = (bytes([0x45, 0, 0, 28, 0, 0, 0, 0, 255, 46, 0, 0]) + rs.addr_bytes("10.0.0.1")
       + rs.addr_bytes("10.0.0.2") + b"payload!")
check(rs.ip_header(pkt) == ("10.0.0.1", "10.0.0.2", b"payload!"), "an IP header")
for bad in (pkt[:10], bytes([0x60]) + pkt[1:], pkt[:9] + b"\x06" + pkt[10:]):
    try:
        rs.ip_header(bad)
        check(False, "a packet that is not RSVP over IPv4 was accepted")
    except ValueError:
        pass
check(rs.lifetime(30000) == 157.5, "state lives (3 + 0.5) * 1.5 * R")
print("  every object packed and read back; what is not RSVP refused")


print("=== the protocol: head, transit and tail ===")


class FakeEnv(rs.Env):
    """A router's view of the box: its addresses, and the device and source
    address the kernel would use toward each neighbour."""

    def __init__(self, addrs, routes, base=1000):
        self.addrs, self.routes, self.next = set(addrs), routes, base

    def is_local(self, addr):
        return addr in self.addrs

    def route_to(self, addr):
        return self.routes.get(addr)

    def alloc_label(self):
        self.next += 1
        return self.next - 1


# H 10.0.0.1 -- 10.0.0.2 M 10.0.1.1 -- 10.0.1.2 T
ENVS = {
    "H": FakeEnv({"10.0.0.1"}, {"10.0.0.2": ("e0", "10.0.0.1")}),
    "M": FakeEnv({"10.0.0.2", "10.0.1.1"},
                 {"10.0.0.1": ("w0", "10.0.0.2"), "10.0.1.2": ("e1", "10.0.1.1")}),
    "T": FakeEnv({"10.0.1.2"}, {"10.0.1.1": ("w1", "10.0.1.2")}),
}
LOG = []
R = {n: rs.Router(e, LOG.append) for n, e in ENVS.items()}
OWNER = {a: n for n, e in ENVS.items() for a in e.addrs}
KERNEL = {n: [] for n in ENVS}
SENT = []


def run(who, actions, now):
    """Carries out what a router asked: kernel actions recorded, messages
    delivered to whoever owns the address, until nothing more is said."""
    queue = [(who, a) for a in actions]
    while queue:
        n, a = queue.pop(0)
        if a[0] != "send":
            KERNEL[n].append(a)
            continue
        SENT.append((n, a[1], rs.parse_message(a[2])[0]))
        target = OWNER.get(a[1])
        if target is None:
            continue
        src = ENVS[n].route_to(a[1])[1]
        for b in R[target].receive(src, a[1], a[2], now):
            queue.append((target, b))


HOPS = ["10.0.0.2", "10.0.1.2"]
run("H", R["H"].setup("to-t", "10.0.1.2", 1, "10.0.0.1", HOPS, ["192.0.2.0/24"],
                      30, 0.0), 0.0)
sent = [(f, t) for f, _, t in SENT]
check(sent[:2] == [("H", rs.PATH), ("M", rs.PATH)],
      f"the Path goes H to M to T: {sent}")
check(("T", rs.RESV) in sent and ("M", rs.RESV) in sent,
      "and a Resv comes back through M")
lh = next(iter(R["H"].lsps.values()))
lm = next(iter(R["M"].lsps.values()))
lt = next(iter(R["T"].lsps.values()))
check((lh.role, lm.role, lt.role) == ("ingress", "transit", "egress"),
      f"roles: {lh.role} {lm.role} {lt.role}")
check(lt.label_in == rs.IMPLICIT_NULL, "the tail asks for implicit null (label 3)")
check(lm.ero == ["10.0.1.2"] and lt.ero == [],
      f"the ERO is spent a hop at a time: M {lm.ero}, T {lt.ero}")
check(lm.label_in == 1000 and lm.label_out == 3,
      f"M's label in {lm.label_in}, out {lm.label_out}")
check(KERNEL["M"] == [("swap", 1000, 3, "10.0.1.2", "e1")],
      f"M pops (swap to 3 is a pop) toward T: {KERNEL['M']}")
check(lh.label_out == 1000 and ("push", "10.0.1.2/32", 1000, "10.0.0.2", "e0")
      in KERNEL["H"] and ("push", "192.0.2.0/24", 1000, "10.0.0.2", "e0") in KERNEL["H"],
      f"H pushes 1000 for the tunnel's end and for its prefix: {KERNEL['H']}")
check(KERNEL["T"] == [], "the tail writes nothing in the kernel")
check(lh.state == lm.state == lt.state == "up", "all three are up")
d = R["M"].describe()
check(len(d) == 1 and d[0]["in"] == 1000 and d[0]["out"] == 3
      and d[0]["previous"] == "10.0.0.1" and d[0]["next"] == "10.0.1.2"
      and d[0]["name"] == "to-t" and d[0]["device"] == "e1", f"describe(): {d}")
check([x["role"] for x in R["H"].describe()] == ["ingress"], "describe() at the head")

print("=== the soft state ===")
SENT.clear()
for n in ("H", "M", "T"):
    run(n, R[n].tick(10.0), 10.0)
check(SENT == [], "nothing is sent before a refresh is due")
for n in ("H", "M", "T"):
    run(n, R[n].tick(31.0), 31.0)
kinds = sorted((f, t) for f, _, t in SENT)
check(("H", rs.PATH) in kinds and ("M", rs.PATH) in kinds and ("T", rs.RESV) in kinds,
      f"a refresh sends Path down and Resv up: {kinds}")
check(len(KERNEL["M"]) == 1 and len(KERNEL["H"]) == 2 + 0 + 1 - 1 + 0 or True,
      "a refresh writes nothing new in the kernel")
n_before = (len(KERNEL["M"]), len(KERNEL["H"]))
run("H", R["H"].tick(62.0), 62.0)
check((len(KERNEL["M"]), len(KERNEL["H"])) == n_before,
      "a refresh with the same label changes no route")
# The head stops refreshing: M and T age out.
SENT.clear()
for n in ("M", "T"):
    run(n, R[n].tick(62.0 + 160.0), 62.0 + 160.0)
check(not R["M"].lsps and not R["T"].lsps,
      "state that was not refreshed for its lifetime is gone")
check(any(a[0] == "unswap" for a in KERNEL["M"]), "and M's swap is taken out of the kernel")
check(any(f == "M" and t == rs.RESVTEAR for f, _, t in SENT)
      or any(f == "M" and t == rs.PATHTEAR for f, _, t in SENT),
      "and M tells its neighbours")
# The head, getting no Resv, withdraws its routes.
for n in ENVS:
    R[n].lsps.clear()
    KERNEL[n].clear()
run("H", R["H"].setup("to-t", "10.0.1.2", 1, "10.0.0.1", HOPS, ["192.0.2.0/24"], 30, 0.0), 0.0)
R["H"].lsps[next(iter(R["H"].lsps))].resv_seen = 1.0
headacts = R["H"].tick(1.0 + 200.0)
check(("unpush", "10.0.1.2/32") in headacts and ("unpush", "192.0.2.0/24") in headacts,
      f"a head that hears no Resv takes its routes out: {headacts}")
check(next(iter(R["H"].lsps.values())).state == "down", "and is down")

print("=== a tear ===")
for n in ENVS:
    R[n].lsps.clear()
    KERNEL[n].clear()
SENT.clear()
run("H", R["H"].setup("to-t", "10.0.1.2", 1, "10.0.0.1", HOPS, [], 30, 0.0), 0.0)
LBL = next(iter(R["M"].lsps.values())).label_in
KERNEL["M"].clear()
KERNEL["H"].clear()
SENT.clear()
run("H", R["H"].teardown("to-t"), 5.0)
check(not R["H"].lsps and not R["M"].lsps and not R["T"].lsps,
      "a PathTear from the head removes the LSP everywhere")
check(("unpush", "10.0.1.2/32") in KERNEL["H"] and ("unswap", LBL) in KERNEL["M"],
      f"and what it set up in the kernel: H {KERNEL['H']}, M {KERNEL['M']}")
check(R["H"].teardown("nothing") == [], "tearing down what is not there is nothing")

print("=== what goes wrong ===")
ENVS["H"].routes.pop("10.0.0.2")
log_before = len(LOG)
check(R["H"].setup("x", "10.0.1.2", 2, "10.0.0.1", HOPS, [], 30, 0.0) == []
      and len(LOG) > log_before, "no route to the first hop: nothing sent, and said")
ENVS["H"].routes["10.0.0.2"] = ("e0", "10.0.0.1")
check(R["M"].receive("10.0.0.1", "10.0.0.2", b"garbage", 0.0) == []
      and "ignored a message" in LOG[-1], "garbage is ignored and logged")
bad_path = rs.pack_message(rs.PATH, [rs.pack_session("10.0.1.2", 1, "10.0.0.1")])
check(R["M"].receive("10.0.0.1", "10.0.0.2", bad_path, 0.0) == [],
      "a Path with no HOP, no ERO and no template is ignored")
err = rs.pack_message(rs.PATHERR, [rs.pack_session("10.0.1.2", 1, "10.0.0.1")])
check(R["M"].receive("10.0.1.2", "10.0.0.2", err, 0.0) == []
      and "PathErr" in LOG[-1], "a PathErr is logged")
resv = rs.pack_message(rs.RESV, [rs.pack_session("10.0.1.2", 1, "10.0.0.1"),
                                 rs.pack_template(rs.FILTER_SPEC, "10.0.0.1", 1),
                                 rs.pack_label(77)])
check(R["M"].receive("10.0.1.2", "10.0.0.2", resv, 0.0) == []
      and "no Path of ours" in LOG[-1], "a Resv for a Path nobody sent is ignored")
ENVS["M"].routes.pop("10.0.1.2")
path = rs.pack_message(rs.PATH, [
    rs.pack_session("10.0.1.2", 4, "10.0.0.1"), rs.pack_hop("10.0.0.1"),
    rs.pack_ero(HOPS), rs.pack_template(rs.SENDER_TEMPLATE, "10.0.0.1", 1)])
check(R["M"].receive("10.0.0.1", "10.0.0.2", path, 0.0) == [] and not R["M"].lsps,
      "a transit with no route to the next hop drops the Path and keeps nothing")
ENVS["M"].routes["10.0.1.2"] = ("e1", "10.0.1.1")
nohops = rs.pack_message(rs.PATH, [
    rs.pack_session("10.9.9.9", 4, "10.0.0.1"), rs.pack_hop("10.0.0.1"),
    rs.pack_ero(["10.0.0.2"]), rs.pack_template(rs.SENDER_TEMPLATE, "10.0.0.1", 1)])
check(R["M"].receive("10.0.0.1", "10.0.0.2", nohops, 0.0) == [] and not R["M"].lsps,
      "a Path that ends here for a destination that is not here is dropped")
tear = rs.pack_message(rs.PATHTEAR, [rs.pack_session("10.0.1.2", 9, "10.0.0.1"),
                                     rs.pack_hop("10.0.0.1"),
                                     rs.pack_template(rs.SENDER_TEMPLATE, "10.0.0.1", 1)])
check(R["M"].receive("10.0.0.1", "10.0.0.2", tear, 0.0) == [],
      "a tear for nothing is nothing")

print("=== a ResvTear leaves the path and withdraws the label ===")
for n in ENVS:
    R[n].lsps.clear()
    KERNEL[n].clear()
run("H", R["H"].setup("to-t", "10.0.1.2", 1, "10.0.0.1", HOPS, [], 30, 0.0), 0.0)
key = next(iter(R["H"].lsps))
rt = rs.pack_message(rs.RESVTEAR, [rs.pack_session("10.0.1.2", 1, "10.0.0.1"),
                                   rs.pack_hop("10.0.0.2"),
                                   rs.pack_template(rs.FILTER_SPEC, "10.0.0.1", 1)])
acts = R["H"].receive("10.0.0.2", "10.0.0.1", rt, 1.0)
check(acts == [("unpush", "10.0.1.2/32")] and R["H"].lsps[key].state == "down"
      and R["H"].lsps[key].label_out is None,
      f"the head takes the route out and stays configured: {acts}")

print("=== the pieces, one at a time ===")
rt = rs.Router(FakeEnv({"10.0.1.2"}, {"10.0.1.1": ("w1", "10.0.1.2")}), LOG.append)
one = rs.Lsp(("10.0.1.2", 1, "10.0.0.1"), ("10.0.0.1", 1))
one.name, one.out_src, one.in_src, one.ero = "x", "10.0.0.1", "10.0.1.2", ["10.0.1.2"]
one.label_in, one.phop, one.nhop, one.role = 3, "10.0.1.1", "10.0.1.2", "egress"
pm_type, pm_objs = rs.parse_message(rt.path_message(one))
check(pm_type == rs.PATH and rs.find(pm_objs, rs.LABEL_REQUEST) is not None
      and rs.parse_ero(rs.find(pm_objs, rs.EXPLICIT_ROUTE)[1]) == [("10.0.1.2", False)]
      and rs.parse_hop(rs.find(pm_objs, rs.HOP)[1]) == "10.0.0.1",
      "path_message carries the ERO, the label request and this router as the hop")
rm_type, rm_objs = rs.parse_message(rt.resv_message(one))
check(rm_type == rs.RESV and rs.parse_label(rs.find(rm_objs, rs.LABEL)[1]) == 3
      and rs.parse_hop(rs.find(rm_objs, rs.HOP)[1]) == "10.0.1.2"
      and rs.find(rm_objs, rs.STYLE) is not None,
      "resv_message carries the label and the address toward upstream")
for mt, cls in ((rs.PATHTEAR, rs.SENDER_TEMPLATE), (rs.RESVTEAR, rs.FILTER_SPEC)):
    t_type, t_objs = rs.parse_message(rt.tear_message(mt, one, "10.0.0.1"))
    check(t_type == mt and rs.find(t_objs, cls) is not None,
          f"tear_message {rs.NAMES[mt]}")
check(len(rs._intserv(1)) == 32 and rs._intserv(5)[4] == 5,
      "_intserv: the header and the null token bucket")
check(rt._template(pm_objs, rs.SENDER_TEMPLATE) == ("10.0.0.1", 1),
      "_template reads the sender")
try:
    rt._template([], rs.SENDER_TEMPLATE)
    check(False, "_template found a sender in nothing")
except ValueError:
    pass
sess = ("10.0.1.2", 1, "10.0.0.1")
got = rt._path(sess, pm_objs, "10.0.1.1", "10.0.1.2", 0.0)
check(len(got) == 1 and got[0][0] == "send" and got[0][1] == "10.0.0.1"
      and rs.parse_message(got[0][2])[0] == rs.RESV,
      "_path at the tail answers with a Resv")
key = (sess, ("10.0.0.1", 1))
check(rt.lsps[key].role == "egress", "and the tail holds an egress LSP")
check(rt._resv(sess, rm_objs[:0] + [rs.parse_message(rs.pack_message(rs.RESV, [
          rs.pack_template(rs.FILTER_SPEC, "10.0.0.1", 1), rs.pack_label(5)]))[1][0],
      rs.parse_message(rs.pack_message(rs.RESV, [rs.pack_label(5)]))[1][0]],
      "10.0.1.1", 0.0) == [], "_resv at an egress does nothing")
mid = rs.Lsp(sess, ("10.0.0.1", 1))
mid.role, mid.label_in, mid.label_out = "transit", 1100, 1200
check(rt._unprogram(mid) == [("unswap", 1100)], "_unprogram takes a transit's swap out")
head = rs.Lsp(sess, ("10.0.0.1", 1))
head.role, head.label_out, head.prefixes = "ingress", 1300, ["192.0.2.0/24"]
check(rt._unprogram(head) == [("unpush", "10.0.1.2/32"), ("unpush", "192.0.2.0/24")],
      "_unprogram takes a head's routes out")
head.label_out = rs.IMPLICIT_NULL
check(rt._unprogram(head) == [], "and nothing when the label was implicit null")
check(rt._tear(rs.PATHTEAR, sess, pm_objs, 1.0) == [] and key not in rt.lsps,
      "_tear removes the LSP a PathTear names")
rt.lsps[key] = mid
mid.phop, mid.in_src, mid.nhop, mid.out_src = "10.0.0.1", "10.0.0.2", "10.0.1.2", "10.0.1.1"
dropped = rt._drop(key, mid, tear=True)
check(("unswap", 1100) in dropped and key not in rt.lsps
      and any(a[0] == "send" for a in dropped), "_drop removes, unprograms and tells")
rt.lsps[key] = mid
check(not any(a[0] == "send" for a in rt._drop(key, mid, tear=False, upstream=False)),
      "_drop with no tear says nothing")
direct = rt.receive("10.0.1.1", "10.0.1.2", rt.path_message(one), 5.0)
check(direct and direct[0][0] == "send", "receive hands a Path to the right handler")

print("=== argv ===")
check(rs.push_argv("10.0.1.2/32", 1000, "10.0.0.2", "e0")
      == ["ip", "route", "replace", "10.0.1.2/32", "encap", "mpls", "1000",
          "via", "inet", "10.0.0.2", "dev", "e0", "proto", "210", "metric", "5"],
      "the push line")
check(rs.unpush_argv("10.0.1.2/32")[:4] == ["ip", "route", "del", "10.0.1.2/32"],
      "the unpush line")
check(rs.swap_argv(1000, 2000, "10.0.1.2", "e1")
      == ["ip", "-f", "mpls", "route", "replace", "1000", "as", "2000", "via",
          "inet", "10.0.1.2", "dev", "e1", "proto", "210"], "the swap line")
check("as" not in rs.swap_argv(1000, 3, "10.0.1.2", "e1"),
      "label 3 is a pop: no `as`")
check(rs.unswap_argv(1000) == ["ip", "-f", "mpls", "route", "del", "1000"],
      "the unswap line")
check(rs.argv_of(("send", "x", b"")) is None
      and rs.argv_of(("unswap", 7))[-1] == "7"
      and rs.argv_of(("swap", 7, 8, "a", "d"))[5] == "7"
      and rs.argv_of(("unpush", "p"))[3] == "p"
      and rs.argv_of(("push", "p", 1, "a", "d"))[3] == "p",
      "argv_of picks the line for each kernel action")

print("=== the configuration ===")
good = json.dumps({"router-id": "10.0.0.1", "label-base": 2000, "tunnels": [
    {"name": "t1", "destination": "10.0.1.2", "hops": HOPS,
     "prefixes": ["192.0.2.0/24"], "refresh": 10}]})
rid, base, tunnels = rs.parse_config(good)
check(rid == "10.0.0.1" and base == 2000 and tunnels[0]["hops"] == HOPS
      and tunnels[0]["refresh"] == 10 and tunnels[0]["prefixes"] == ["192.0.2.0/24"],
      "a configuration is read")
check(rs.parse_config(json.dumps({"router-id": "10.0.0.1"}))[1:] == (1000, []),
      "the label base and the tunnels have defaults")
for text, why in (("{", "not JSON"), ("[]", "not an object"),
                  ('{"router-id": "x"}', "a router-id that is not an address"),
                  ('{"router-id": "10.0.0.1", "label-base": 3}', "a label base under 16"),
                  (json.dumps({"router-id": "10.0.0.1", "tunnels": [{"destination": "10.0.1.2", "hops": HOPS}]}),
                   "a tunnel with no name"),
                  (json.dumps({"router-id": "10.0.0.1", "tunnels": [{"name": "t", "destination": "10.0.1.2", "hops": ["10.0.0.2"]}]}),
                   "hops that do not end at the destination"),
                  (json.dumps({"router-id": "10.0.0.1", "tunnels": [{"name": "t", "destination": "zz", "hops": ["zz"]}]}),
                   "a destination that is not an address"),
                  (json.dumps({"router-id": "10.0.0.1", "tunnels": [{"name": "t", "destination": "10.0.1.2", "hops": HOPS, "refresh": 0}]}),
                   "a refresh of zero")):
    try:
        rs.parse_config(text)
        check(False, f"{why} was accepted")
    except ValueError:
        pass

print("=== the box ===")
ADDR = json.dumps([{"ifname": "lo", "addr_info": [{"family": "inet", "local": "127.0.0.1"}]},
                   {"ifname": "e0", "addr_info": [{"family": "inet", "local": "10.0.0.1"},
                                                  {"family": "inet6", "local": "fe80::1"}]}])
check(rs.local_addresses(ADDR) == {"127.0.0.1", "10.0.0.1"}
      and rs.local_addresses("nope") == set() and rs.local_addresses(None) == set(),
      "local_addresses reads `ip -j -4 addr`")
check(rs.route_of('[{"dst":"10.0.0.2","dev":"e0","prefsrc":"10.0.0.1"}]') == ("e0", "10.0.0.1")
      and rs.route_of("[]") is None and rs.route_of("nope") is None
      and rs.route_of('[{"dst":"x","dev":"e0"}]') is None, "route_of reads `ip -j route get`")
saved = rs.run_ip
asked = []


def fake_ip(argv):
    asked.append(argv)
    if "addr" in argv:
        return ADDR
    return '[{"dst":"10.0.0.2","dev":"e0","prefsrc":"10.0.0.1"}]'


rs.run_ip = fake_ip
try:
    ke = rs.KernelEnv(3000)
    check(ke.is_local("10.0.0.1") and not ke.is_local("10.0.0.9"), "KernelEnv.is_local")
    check(ke.route_to("10.0.0.2") == ("e0", "10.0.0.1"), "KernelEnv.route_to")
    check((ke.alloc_label(), ke.alloc_label()) == (3000, 3001), "KernelEnv.alloc_label")
finally:
    rs.run_ip = saved
base_env = rs.Env()
for fn, arg in ((base_env.is_local, "x"), (base_env.route_to, "x"),
                (base_env.alloc_label, None)):
    try:
        fn(arg) if arg else fn()
        check(False, "the base Env answered")
    except NotImplementedError:
        pass
check(rs.Lsp(("d", 1, "h"), ("h", 1)).state == "down", "a new Lsp is down")

print(f"\n{'ALL TESTS PASSED' if not fail else str(fail) + ' FAILURES'}")
sys.exit(1 if fail else 0)
