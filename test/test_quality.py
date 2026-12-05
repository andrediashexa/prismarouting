#!/usr/bin/env python3
"""
Path selection by link quality (#630), src/prismash/quality.py: the
statements, STAMP's and ICMP's packets, the figures, a path's state with its
hold time and hysteresis, the order of the demoted paths, the plan FRR is
brought to and the commands that get it there, what the VTY's read-back
takes out and its reload carries, the screens, and the prober's parts.
"""
import json
import os
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "src", "prismash"))
import quality as Q  # noqa: E402

fail = 0


def check(cond, msg):
    global fail
    if cond:
        print(f"  [ ok ] {msg}")
    else:
        print(f"  FAIL: {msg}")
        fail += 1


def st(text):
    q = Q.new_quality()
    return q, Q.quality_statement(q, text.split())


print("=== the statements ===")
check(not Q.said(Q.new_quality()), "nothing said")
q, why = st("quality probe stamp")
check(why == "" and q["probe"] == "stamp" and Q.said(q), "probe stamp")
q, why = st("quality probe icmp destination 2001:DB8::1")
check(why == "" and q["destination"] == "2001:db8::1",
      "probe icmp with a destination, kept canonical")
check(st("quality probe udp")[1].startswith("expected: quality probe"),
      "an unknown probe is refused")
check("unicast" in st("quality probe stamp destination 224.0.0.1")[1],
      "a multicast destination is refused")
check("unicast" in st("quality probe stamp destination nope")[1],
      "a non-address is refused")
check(st("quality probe stamp to 10.0.0.1")[1].startswith("expected"),
      "a third word that is not destination")
q, why = st("quality threshold loss 5 latency 150 jitter 30")
check(why == "" and (q["loss"], q["latency"], q["jitter"]) == (5, 150, 30),
      "three thresholds")
check("expected 1-100" in st("quality threshold loss 101")[1],
      "loss over 100% is refused")
check("expected 1-60000" in st("quality threshold latency 0")[1],
      "latency 0 is refused")
check(st("quality threshold loss 5 loss 6")[1].startswith("expected"),
      "a figure twice")
check(st("quality threshold loss")[1].startswith("expected"),
      "a figure with no value")
check(st("quality threshold speed 5")[1].startswith("expected"),
      "an unknown figure")
q, why = st("quality hold 0")
check(why == "" and q["hold"] == 0, "hold 0 is taken")
check("0-3600" in st("quality hold 3601")[1], "hold past an hour")
check("0-90" in st("quality hysteresis 95")[1], "hysteresis past 90%")
check(st("quality speed 1")[1].startswith("expected"), "an unknown word")
check(Q.quality_statement(Q.new_quality(), ["probe", "stamp"]) != "",
      "words that do not start with quality")
q = Q.new_quality()
for t in ("quality probe stamp destination 10.0.0.2",
          "quality threshold loss 5 jitter 30", "quality hold 5",
          "quality hysteresis 10"):
    Q.quality_statement(q, t.split())
lines = Q.quality_lines(q)
check(lines == [" quality probe stamp destination 10.0.0.2",
                " quality threshold loss 5 jitter 30", " quality hold 5",
                " quality hysteresis 10"], f"quality_lines: {lines}")
Q.quality_statement(q, "quality threshold loss".split(), neg=True)
check(q["loss"] is None and q["jitter"] == 30, "no quality threshold loss")
check(Q.quality_statement(q, "quality threshold speed".split(), neg=True)
      != "", "no quality threshold <unknown>")
Q.quality_statement(q, "quality threshold".split(), neg=True)
check(q["jitter"] is None, "no quality threshold clears them all")
Q.quality_statement(q, "quality hold".split(), neg=True)
check(q["hold"] is None, "no quality hold")
Q.quality_statement(q, "quality probe".split(), neg=True)
check(q["probe"] == "" and q["destination"] == "", "no quality probe")
Q.quality_statement(q, ["quality"], neg=True)
check(q == Q.new_quality(), "no quality clears everything")
check(Q.quality_lines(Q.new_quality()) == [], "nothing said, no line")
check(Q._int_in("5", 1, 9) == 5 and Q._int_in("x", 1, 9) is None
      and Q._int_in("10", 1, 9) is None, "_int_in")

print("\n=== the ends of a path ===")
check(Q.far_end("10.255.1.2/30") == "10.255.1.1", "/30")
check(Q.far_end("10.255.1.0/31") == "10.255.1.1", "/31")
check(Q.far_end("2001:db8::1/126") == "2001:db8::2", "/126")
check(Q.far_end("2001:db8::1/127") == "2001:db8::", "/127")
check(Q.far_end("10.255.1.2/24") is None, "a /24 has no one far end")
check(Q.far_end("nope") is None, "not an address")
p = Q.new_quality()
p["probe"] = "stamp"
check(Q.path_ends(p, ["10.255.1.2/30"]) == ("10.255.1.2", "10.255.1.1"),
      "path_ends: the far end of the /30")
p["destination"] = "10.9.9.9"
check(Q.path_ends(p, ["10.255.1.2/24"]) == ("10.255.1.2", "10.9.9.9"),
      "path_ends: a destination said")
check(Q.path_ends(p, ["2001:db8::1/64"]) == ("", "10.9.9.9"),
      "path_ends: no address of the destination's family")
p["destination"] = ""
check(Q.path_ends(p, ["10.255.1.2/24"]) == ("", ""), "path_ends: nothing")
check(Q.quality_error("tun0", Q.new_quality(), []) is None,
      "quality_error: nothing said")
q = Q.new_quality()
q["hold"] = 5
check("without a probe" in Q.quality_error("tun0", q, [])[0],
      "quality_error: a hold with no probe")
q["probe"] = "icmp"
check("no address to probe" in Q.quality_error("tun0", q, ["10.0.0.1/24"])[0],
      "quality_error: nothing to probe")
q["destination"] = "2001:db8::9"
check("family" in Q.quality_error("tun0", q, ["10.0.0.1/24"])[1],
      "quality_error: nothing to probe from")
q["destination"] = ""
check(Q.quality_error("tun0", q, ["10.0.0.1/30"]) is None,
      "quality_error: a /30 is enough")
for v in Q.quality_error("tun0", Q.new_quality() | {"hold": 1}, []):
    check(len(v) < 400, "quality_error's text is prose")

print("\n=== what the commit writes, and what is read back ===")
q = Q.new_quality()
for t in ("quality probe stamp", "quality threshold loss 5 latency 150",
          "quality hold 4"):
    Q.quality_statement(q, t.split())
tun = {"tun0": {}, "tun1": {}}
rec = Q.conf_record(tun, {"tun0": q, "tun1": Q.new_quality(),
                          "tun9": q}, {"tun0": ["10.255.1.2/30"]})
p0 = rec["paths"]["tun0"]
check(list(rec["paths"]) == ["tun0"], "conf_record: the measured tunnel only")
check(p0["source"] == "10.255.1.2" and p0["destination"] == "10.255.1.1"
      and p0["networks"] == ["10.255.1.0/30"] and p0["hold"] == 4
      and p0["hysteresis"] == Q.HYSTERESIS_DEFAULT and p0["jitter"] is None,
      f"conf_record: ends, networks, defaults ({p0})")
back = Q.statements_of(rec)
check(back["tun0"] == q, "statements_of: reads back what was said")
q2 = Q.new_quality()
Q.quality_statement(q2, "quality probe icmp destination 10.255.1.1".split())
Q.quality_statement(q2, "quality hold 10".split())
back = Q.statements_of(Q.conf_record(tun, {"tun1": q2},
                                     {"tun1": ["10.255.1.2/30"]}))
check(back["tun1"]["destination"] == "10.255.1.1" and
      back["tun1"]["hold"] is None,
      "statements_of: a said destination kept, a default hold is no line")
d = tempfile.mkdtemp()
path = os.path.join(d, "quality.json")
check(Q.read_conf(path) == {"paths": {}}, "read_conf: no file")
open(path, "w").write("[1]")
check(Q.read_conf(path) == {"paths": {}}, "read_conf: not a record")
json.dump(rec, open(path, "w"))
check(Q.read_conf(path)["paths"]["tun0"]["probe"] == "stamp",
      "read_conf: the record")
check(Q.tunnel_devices(["lo", "tun0", "tun12", "tun4096", "tun01", "tunx",
                        "eth0"]) == ["tun0", "tun12"],
      "tunnel_devices: the tunnels' Linux sides, not linux_cp's")

print("\n=== STAMP and ICMP packets ===")
t = 1764633600.25
check(abs(Q.from_ntp(Q.to_ntp(t)) - t) < 1e-6, "NTP time round trip")
pkt = Q.pack_test(7, t)
check(len(pkt) == Q.STAMP_SIZE, "a sender's packet is 44 bytes")
seq, ts, err = Q.unpack_test(pkt)
check(seq == 7 and abs(Q.from_ntp(ts) - t) < 1e-6 and err == 1,
      "unpack_test")
check(Q.unpack_test(b"short") is None, "a packet too short")
r = Q.pack_reflect(3, t + 0.002, t + 0.001, (seq, ts, err), 63)
check(len(r) == Q.STAMP_SIZE, "a reflector's packet is 44 bytes")
u = Q.unpack_reflect(r)
check(u["rseq"] == 3 and u["seq"] == 7 and u["ttl"] == 63 and
      abs(u["t2"] - (t + 0.001)) < 1e-6 and abs(u["t3"] - (t + 0.002)) < 1e-6
      and abs(u["t1"] - t) < 1e-6, "unpack_reflect")
check(Q.unpack_reflect(b"x" * 20) is None, "a reply too short")
check(len(Q.pack_reflect(1, t, t, (1, ts, 1), 64, 100)) == 100,
      "padded to the sender's size")
rf = Q.Reflector()
a1 = Q.unpack_reflect(rf.answer(pkt, ("10.0.0.1", 5000), t, 64, t))
a2 = Q.unpack_reflect(rf.answer(Q.pack_test(8, t), ("10.0.0.1", 5000), t,
                                64, t))
a3 = Q.unpack_reflect(rf.answer(Q.pack_test(1, t), ("10.0.0.9", 5000), t,
                                64, t))
check((a1["rseq"], a2["rseq"], a3["rseq"]) == (0, 1, 0),
      "the reflector counts per session")
check(rf.answer(b"tiny", ("10.0.0.1", 1), t, 64, t) is None,
      "and answers no non-packet")
rf.answer(pkt, ("10.0.0.2", 1), t + 100, 64, t + 100)
check(("10.0.0.1", 5000) not in rf.sessions, "an idle session is forgotten")
twl = Q.pack_test(1, t)[:14]
check(len(rf.answer(twl, ("10.0.0.3", 1), t, 64, t)) == Q.STAMP_SIZE,
      "a TWAMP Light 14-byte packet is answered at 44")
check(Q.icmp_checksum(b"\x08\x00\x00\x00\x00\x01\x00\x01") == 0xF7FD,
      "icmp_checksum")
check(Q.icmp_checksum(b"\x01") == 0xFEFF, "icmp_checksum of an odd length")
e = Q.pack_echo(0x1234, 5)
check(len(e) == 44 and e[0] == 8 and Q.icmp_checksum(e) == 0,
      "an echo request, checksummed")
check(Q.pack_echo(1, 2, v6=True)[0] == 128, "ICMPv6's")
reply = bytes([0x45] + [0] * 19) + bytes([0, 0, 0, 0, 0x12, 0x34, 0, 5])
check(Q.unpack_echo_reply(reply) == (0x1234, 5), "an IPv4 echo reply")
check(Q.unpack_echo_reply(bytes([129, 0, 0, 0, 0, 1, 0, 2]), v6=True)
      == (1, 2), "an ICMPv6 echo reply")
check(Q.unpack_echo_reply(e) is None, "a request is not a reply")
check(Q.unpack_echo_reply(b"\x45") is None and
      Q.unpack_echo_reply(b"\x81\0", v6=True) is None, "too short")

print("\n=== the figures ===")
now = 1000.0
recs = {}
for i in range(50):
    t1 = now - Q.TIMEOUT - Q.WINDOW + i * 0.1
    r = {"t1": t1}
    if i % 10 != 0:                 # 5 of 50 lost
        rt = 0.020 + (0.002 if i % 2 else 0.0)
        r.update(t4=t1 + rt + 0.001, t2=t1 + 0.010, t3=t1 + 0.011,
                 rseq=i - i // 10 - 1 if i % 10 else None)
    recs[i] = r
f = Q.figures(recs, now)
check(f["sent"] == 50 and f["received"] == 45 and f["loss"] == 10.0,
      f"loss 10% ({f['loss']})")
check(abs(f["latency"] - 21.0) < 0.2, f"latency less the reflector's hold "
                                      f"({f['latency']})")
check(f["jitter"] > 1.0 and f["min"] == 20.0 and f["max"] == 22.0,
      f"jitter, min, max ({f['jitter']}, {f['min']}, {f['max']})")
check(f["oneway"] and f["bwd_jitter"] > 1.0 and f["fwd_jitter"] == 0.0,
      "one-way jitter: the variation was on the way back")
check(f["fwd_loss"] is not None and f["bwd_loss"] is not None,
      f"each way's loss ({f['fwd_loss']}, {f['bwd_loss']})")
check(Q.figures({}, now) is None, "nothing sent: no figures")
check(Q.figures({1: {"t1": now - 0.2}}, now) is None,
      "a probe still in flight is not counted")
f0 = Q.figures({1: {"t1": now - 3}}, now)
check(f0["loss"] == 100.0 and f0["latency"] is None, "nothing answered")
icmp = {i: {"t1": now - 3 + i * 0.1, "t4": now - 3 + i * 0.1 + 0.03}
        for i in range(5)}
fi = Q.figures(icmp, now)
check(not fi["oneway"] and fi["fwd_loss"] is None and
      abs(fi["latency"] - 30.0) < 0.01, "ICMP: round trip only")
# Forward against backward loss from the reflector's sequence: of 10 sent,
# 2 never reached it (its sequence moves 8) and 1 reply came back lost.
rr, rs = {}, 0
for i in range(10):
    t1 = now - 3 + i * 0.1
    rr[i] = {"t1": t1}
    if i in (3, 4):
        continue                     # lost on the way out
    if i == 6:
        rs += 1
        continue                     # reflected, lost on the way back
    rr[i].update(t4=t1 + 0.01, t2=t1, t3=t1, rseq=rs)
    rs += 1
ff = Q.figures(rr, now)
check(ff["fwd_loss"] == 20.0 and ff["bwd_loss"] == 12.5,
      f"forward 2 of 10, backward 1 of 8 ({ff['fwd_loss']}, "
      f"{ff['bwd_loss']})")
wrap = {65535: {"t1": now - 3.0, "t4": now - 2.99},
        0: {"t1": now - 2.9, "t4": now - 2.87}}
check(Q.figures(wrap, now)["jitter"] == 20.0,
      "a wrapped ICMP sequence is read in the order sent")
check(Q._mean_step([1, 3, 2]) == 1.5 and Q._mean_step([5]) == 0.0,
      "_mean_step")

print("\n=== judging a path ===")
path = {"loss": 5, "latency": 100, "jitter": None, "hold": 10,
        "hysteresis": 20}
check(Q.thresholds(path) == {"loss": 5, "latency": 100}, "thresholds")
check(Q._show("loss", 12.0) == "loss 12%" and
      Q._show("latency", 180.25) == "latency 180.2 ms", "_show")
good = {"received": 50, "loss": 0.0, "latency": 20.0, "jitter": 1.0}
check(Q.judge(path, good) == ("under", ""), "under")
check(Q.judge(path, dict(good, latency=90.0)) == ("between", ""),
      "between the restore level (80) and the threshold (100)")
v, why = Q.judge(path, dict(good, loss=12.0, latency=180.2))
check(v == "over" and why == "loss 12% over 5%, latency 180.2 ms over "
      "100 ms", f"over, said ({why})")
check(Q.judge(path, dict(good, received=0, loss=100.0, latency=None))
      == ("over", "no probe answered in 5 s"), "nothing answered")
check(Q.judge(path, None) == ("measuring", ""), "no figures yet")
check(Q.judge({"hold": 1}, good) == ("none", ""), "no threshold")
check(Q.score(path, dict(good, loss=10.0)) == 2.0, "score: twice the loss")
check(Q.score(path, dict(good, received=0)) == 1e9, "score: dead")
check(Q.score({}, good) == 0.0 and Q.score(path, None) == 0.0,
      "score: nothing to judge")

print("\n=== a path's state: hold and hysteresis ===")
s, ev = Q.step(None, "measuring", "", 0, 10)
check(s["status"] == "measuring" and ev is None, "measuring at first")
s, ev = Q.step(s, "under", "", 5, 10)
check(s["status"] == "good", "good once judged")
s, ev = Q.step(s, "over", "loss 12% over 5%", 6, 10)
check(s["status"] == "good" and s["over"] == 6 and ev is None,
      "over: the hold starts")
s, ev = Q.step(s, "between", "", 10, 10)
check(s["over"] is None, "a break restarts the hold")
for t in range(11, 21):
    s, ev = Q.step(s, "over", "loss 12% over 5%", t, 10)
check(s["status"] == "good", "9 s over: still good")
s, ev = Q.step(s, "over", "loss 12% over 5%", 21, 10)
check(s["status"] == "demoted" and ev.startswith("demoted: loss 12%")
      and s["reason"] == "loss 12% over 5%", "10 s over: demoted, and why")
s, ev = Q.step(s, "between", "", 22, 10)
check(s["status"] == "demoted" and s["under"] is None,
      "between the levels a demoted path stays demoted")
for t in range(23, 33):
    s, ev = Q.step(s, "under", "", t, 10)
check(s["status"] == "demoted", "9 s under: still demoted")
s, ev = Q.step(s, "under", "", 33, 10)
check(s["status"] == "good" and "restored" in ev and s["reason"] == "",
      "10 s under: restored")
s, ev = Q.step({"status": "good", "since": 0}, "over", "x", 1, 0)
check(s["status"] == "demoted", "hold 0: at once")
s, ev = Q.step({"status": "good", "since": 0}, "none", "", 1, 0)
check(s["status"] == "good", "no threshold: never demoted")

print("\n=== the order of the demoted paths ===")
sts = {"tun0": {"status": "demoted"}, "tun1": {"status": "demoted"},
       "tun2": {"status": "good"}}
order, swaps, evs = Q.rank([], sts, {"tun0": 3.0, "tun1": 1.5}, 0, {}, 20,
                           10)
check(order == ["tun1", "tun0"] and not evs, "placed by score, best first")
check(Q.action(order, "tun1") == {"local_preference": 99, "prepend": 1}
      and Q.action(order, "tun0") == {"local_preference": 98,
                                      "prepend": 2}
      and Q.action(order, "tun2") == {}, "action by place")
order, swaps, evs = Q.rank(order, sts, {"tun0": 1.4, "tun1": 1.5}, 1, swaps,
                           20, 10)
check(order == ["tun1", "tun0"] and not swaps,
      "nearly as good is not better: no swap (hysteresis)")
order, swaps, evs = Q.rank(order, sts, {"tun0": 1.0, "tun1": 1.5}, 2, swaps,
                           20, 10)
check(order == ["tun1", "tun0"] and swaps == {"tun0": 2},
      "clearly better: the hold starts")
order, swaps, evs = Q.rank(order, sts, {"tun0": 1.0, "tun1": 1.5}, 12, swaps,
                           20, 10)
check(order == ["tun0", "tun1"] and evs and evs[0][0] == "tun0",
      "after the hold: swapped, and said")
sts["tun0"]["status"] = "good"
order, swaps, evs = Q.rank(order, sts, {}, 13, swaps, 20, 10)
check(order == ["tun1"], "a restored path leaves the order")
check(Q.action(["a"] * 0 + [f"t{i}" for i in range(120)], "t119")
      == {"local_preference": 1, "prepend": 10}, "the floor and the ceiling")

RUNNING = """frr version 10.7.1
route-map PQ-IN permit 10
 match peer 10.255.1.1
 set local-preference 99
exit
!
route-map PQ-IN permit 65535
exit
!
route-map PQ-OUT-10.255.1.1 permit 10
 call PO-OVERLAY-OUT-OUT
 on-match next
exit
!
route-map PQ-OUT-10.255.1.1 permit 20
 set as-path prepend 4200000011
 set community 65535:0 additive
exit
!
route-map PO-OVERLAY-OUT-OUT permit 10
exit
!
router bgp 4200000011
 bgp router-id 10.11.0.1
 neighbor HUBS peer-group
 neighbor HUBS remote-as external
 neighbor 10.255.1.1 peer-group HUBS
 neighbor 10.255.2.1 peer-group HUBS
 neighbor 10.9.0.1 remote-as 65000
 !
 address-family ipv4 unicast
  network 10.11.0.0/24
  neighbor HUBS route-map PO-OVERLAY-IN-IN in
  neighbor HUBS route-map PO-OVERLAY-OUT-OUT out
  neighbor 10.255.1.1 route-map PQ-OUT-10.255.1.1 out
  neighbor 10.9.0.1 route-map PO-UP-OUT out
 exit-address-family
exit
!
end""".splitlines()

print("\n=== reading FRR ===")
b = Q.bgp_blocks(RUNNING)
check(len(b) == 1 and b[0]["asn"] == "4200000011" and
      b[0]["groups"] == {"10.255.1.1": "HUBS", "10.255.2.1": "HUBS"} and
      b[0]["named"] == ["10.255.1.1", "10.255.2.1", "10.9.0.1"],
      f"bgp_blocks: groups and named neighbours ({b[0]['named']})")
check(b[0]["out"][("ipv4 unicast", "HUBS")] == "PO-OVERLAY-OUT-OUT" and
      b[0]["out"][("ipv4 unicast", "10.255.1.1")] == "PQ-OUT-10.255.1.1",
      "bgp_blocks: each export by family")
check(Q._is_address("10.0.0.1") and not Q._is_address("HUBS"),
      "_is_address")
check(Q.map_out("2001:db8::1") == "PQ-OUT-2001_db8__1", "map_out of IPv6")
pq = Q.pq_maps(RUNNING)
check(pq["PQ-IN"][10] == {"peer": "10.255.1.1", "lp": 99} and
      pq["PQ-OUT-10.255.1.1"][10]["call"] == "PO-OVERLAY-OUT-OUT" and
      pq["PQ-OUT-10.255.1.1"][20]["prepend"] == 1 and
      "PO-OVERLAY-OUT-OUT" not in pq, "pq_maps: PQ- maps only")
check(Q.wrapper_of(pq, "PQ-OUT-10.255.1.1") == {
    "call": "PO-OVERLAY-OUT-OUT", "prepend": 1,
    "community": "65535:0 additive"} and Q.wrapper_of(pq, "nope") == {},
      "wrapper_of: the call of the first clause, the sets of the second")
wl = Q.wrapper_lines("PQ-OUT-X", "65000", 2, "M")
check(wl[:4] == ["route-map PQ-OUT-X permit 10", " call M", " on-match next",
                 "exit"] and " set as-path prepend 65000 65000" in wl and
      wl.index(" call M") < wl.index(" set as-path prepend 65000 65000"),
      "wrapper_lines: the operator's export first, then the prepend")
check(Q.peers_over(["10.255.1.0/30", "bad"], ["10.255.1.1", "10.255.2.1",
                                              "x", "2001:db8::1"])
      == ["10.255.1.1"], "peers_over")
check(Q._addr_key("10.0.0.1") < Q._addr_key("::1"), "_addr_key")
NJ = {"default": {"vrfId": 0, "10.255.1.1": {"remoteAs": 4200000001,
                                             "bgpState": "Established"},
                  "10.255.1.6": {"dynamicPeer": True, "remoteAs": 4200000012,
                                 "bgpState": "Established"}},
      "red": {"10.9.9.1": {"remoteAs": 1}}, "junk": 5}
peers = Q.bgp_peers(NJ)
check(set(peers) == {"10.255.1.1", "10.255.1.6", "10.9.9.1"} and
      peers["10.255.1.6"]["dynamic"] and peers["10.9.9.1"]["vrf"] == "red",
      "bgp_peers")

print("\n=== the plan and the commands ===")
paths = {"tun0": {"networks": ["10.255.1.0/30"]},
         "tun1": {"networks": ["10.255.2.0/30"]},
         "tun5": {"networks": ["10.255.1.4/30"]},
         "tun7": {"networks": ["10.77.0.0/30"]}}
peers = Q.bgp_peers({"default": {"10.255.1.1": {}, "10.255.2.1": {},
                                 "10.255.1.6": {"dynamicPeer": True}}})
want = Q.plan(paths, ["tun1", "tun0", "tun5", "tun7"], peers, RUNNING)
check(want["in"] == {"10.255.2.1": 99, "10.255.1.1": 98, "10.255.1.6": 97},
      f"in: by place ({want['in']})")
check(want["out"]["10.255.1.1"]["afs"] == {"ipv4 unicast":
                                           "PO-OVERLAY-OUT-OUT"}
      and want["out"]["10.255.1.1"]["prepend"] == 2,
      "out: the wrapper calls what the neighbour had (read through PQ-OUT)")
check(want["out"]["10.255.2.1"]["afs"] == {"ipv4 unicast":
                                           "PO-OVERLAY-OUT-OUT"},
      "out: a group's export")
check("10.255.1.6" not in want["out"] and
      any("listen range" in n for n in want["notes"]["tun5"]),
      "a dynamic neighbour: inbound only, and said")
check(any("no BGP neighbour" in n for n in want["notes"]["tun7"]),
      "a path with no neighbour: said")
nopol = [l for l in RUNNING if "PO-OVERLAY-OUT-OUT out" not in l]
w2 = Q.plan(paths, ["tun1"], peers, nopol)
check(not w2["out"] and any("no export policy" in n
                            for n in w2["notes"]["tun1"]),
      "no export policy: not given one (it would start a leak)")
check(Q.plan({}, ["tun0"], peers, RUNNING)["in"] == {},
      "a path no longer configured")
cmds = Q.commands(RUNNING, want)
txt = "\n".join(cmds)
check("no route-map PQ-IN permit 10" in cmds and
      "route-map PQ-IN permit 10" in cmds and
      " match peer 10.255.1.6" in cmds, "PQ-IN rewritten whole")
check("route-map PQ-OUT-10.255.2.1 permit 10" in cmds and
      " set as-path prepend 4200000011" in cmds and
      " call PO-OVERLAY-OUT-OUT" in cmds and
      "  neighbor 10.255.2.1 route-map PQ-OUT-10.255.2.1 out" in cmds,
      "a new wrapper and its neighbour line")
check(" set as-path prepend 4200000011 4200000011" in cmds and
      "route-map PQ-OUT-10.255.1.1 permit 20" in cmds,
      "the existing wrapper changed in place: prepended twice")
check("no route-map PQ-OUT-10.255.1.1" not in txt, "and kept")
ref = Q.refreshes(RUNNING, want, dict(peers, **{"10.255.2.1": {
    "vrf": "red"}}))
check(ref == ["clear bgp ipv4 unicast 10.255.1.1 soft in",
              "clear bgp ipv4 unicast 10.255.1.6 soft in",
              "clear bgp vrf red ipv4 unicast 10.255.2.1 soft in"],
      f"refreshes: each neighbour whose entry changed, in its VRF ({ref})")
check(Q.refreshes(RUNNING, {"in": {"10.255.1.1": 99}}, peers) == [],
      "refreshes: none when nothing changed")
check(Q.refreshes([], {"in": {"2001:db8::1": 99}}, {}) ==
      ["clear bgp ipv6 unicast 2001:db8::1 soft in"], "refreshes: IPv6")
calm = Q.plan(paths, ["tun0"], peers, RUNNING)
check(Q.commands(RUNNING, calm) == [], "already there: nothing to send")
off = Q.commands(RUNNING, {"in": {}, "out": {}, "notes": {}})
check(off == ["no route-map PQ-IN permit 10", "router bgp 4200000011",
              " address-family ipv4 unicast",
              "  no neighbor 10.255.1.1 route-map PQ-OUT-10.255.1.1 out",
              " exit-address-family", "exit",
              "no route-map PQ-OUT-10.255.1.1"],
      f"restored: the group's export back, then the map goes ({off})")
own = [l.replace("neighbor 10.255.1.1 peer-group HUBS",
                 "neighbor 10.255.1.1 remote-as 1") for l in RUNNING]
off2 = Q.commands(own, {"in": {}, "out": {}, "notes": {}})
check("  neighbor 10.255.1.1 route-map PO-OVERLAY-OUT-OUT out" in off2,
      "restored: a neighbour's own export is put back")
mixed = dict(want)
mixed["out"] = {"10.255.2.1": dict(want["out"]["10.255.2.1"],
                                   afs={"ipv4 unicast": "A",
                                        "ipv6 unicast": "B"})}
mc = Q.commands(RUNNING, mixed)
check(" call A" in mc and not any("ipv6" in c for c in mc),
      "two families with two exports: the first family only")

print("\n=== the VTY's read-back and reload ===")
stripped = Q.strip_running(RUNNING)
s = "\n".join(stripped)
check("PQ-" not in s, "strip_running: no PQ- object or line left")
check("route-map PO-OVERLAY-OUT-OUT permit 10" in s and
      "  neighbor 10.9.0.1 route-map PO-UP-OUT out" in s,
      "and everything else kept")
check(not any(l.strip() == "exit" and i and stripped[i - 1].strip() == "!"
              and stripped[i - 2].strip() == "!" for i, l in
              enumerate(stripped)), "no PQ block's exit left behind")
own_strip = "\n".join(Q.strip_running(own))
check("  neighbor 10.255.1.1 route-map PO-OVERLAY-OUT-OUT out" in own_strip,
      "a neighbour's own export read back through its wrapper")
check(Q.static_lines() == ["route-map PQ-IN permit 65535", "exit"],
      "static_lines")
check(Q.hook_lines("PO-X-IN") == ["route-map PO-X-IN permit 1",
                                  " call PQ-IN", " on-match next", "exit"],
      "hook_lines")
handed = Q.static_lines() + [l for l in stripped if l.strip()
                             and not l.startswith(("frr ", "end"))]
carried = Q.carry(handed, RUNNING)
c = "\n".join(carried)
check(" match peer 10.255.1.1" in c and
      "route-map PQ-OUT-10.255.1.1 permit 10" in c and
      "  neighbor 10.255.1.1 route-map PQ-OUT-10.255.1.1 out" in c,
      "carry: the demotion survives a reload")
check(Q.carry(stripped, RUNNING) == stripped,
      "carry: nothing when no path is measured any more")
gone = [l for l in handed if "10.255.1.1" not in l]
check("PQ-OUT-10.255.1.1" not in "\n".join(Q.carry(gone, RUNNING)),
      "carry: not for a neighbour the commit removes")
own_handed = Q.static_lines() + [l for l in Q.strip_running(own)
                                 if l.strip()]
oc = Q.carry(own_handed, own)
check(sum("neighbor 10.255.1.1 route-map" in l for l in oc) == 1 and
      "  neighbor 10.255.1.1 route-map PQ-OUT-10.255.1.1 out" in oc,
      "carry: an own export replaced, not doubled")
check(Q._set_neighbor_out(["router bgp 1", " address-family ipv4 unicast",
                           " exit-address-family", "exit"], "router bgp 1",
                          "ipv4 unicast", "10.0.0.1", "M")
      == ["router bgp 1", " address-family ipv4 unicast",
          "  neighbor 10.0.0.1 route-map M out", " exit-address-family",
          "exit"], "_set_neighbor_out adds a line where there was none")

print("\n=== the screens and the API ===")
conf = {"paths": {"tun0": {"probe": "stamp", "destination": "10.255.1.1",
                           "loss": 5, "latency": 150, "jitter": None,
                           "hold": 10, "hysteresis": 20},
                  "tun1": {"probe": "icmp", "destination": "10.255.2.1",
                           "loss": None, "latency": None, "jitter": None,
                           "hold": 10, "hysteresis": 20}}}
fig = {"sent": 50, "received": 44, "loss": 12.0, "latency": 31.5,
       "jitter": 2.25, "fwd_loss": 10.0, "bwd_loss": 2.0, "fwd_jitter": 1.0,
       "bwd_jitter": 1.5, "oneway": True, "min": 30.0, "max": 40.0}
state = {"at": 100, "paths": {
    "tun0": {"status": "demoted", "age": 42, "reason": "loss 12% over 5%",
             "figures": fig, "by": "stamp", "pending": "",
             "action": {"local_preference": 99, "prepend": 1},
             "rank": "the best of 2 demoted paths",
             "notes": ["10.255.1.6: accepted from a listen range, so not "
                       "prepended (FRR has no per-neighbour export for it)"]},
    "tun1": {"status": "good", "age": 300, "reason": "",
             "figures": dict(fig, loss=0.0, oneway=False, fwd_loss=None),
             "by": "icmp", "pending": "under its thresholds for 3 of 10 s",
             "action": {}, "rank": "", "notes": []}}}
rows = Q.path_rows("tun0", conf, state)
t = "\n".join(rows)
check(all(len(r) <= 79 for r in rows), "path_rows fit 79 columns")
check("STAMP (RFC 8762), round trip and each direction" in t and
      "DEMOTED 42 s ago: loss 12% over 5%" in t and
      "local-preference 99" in t and "community 65535:0" in t and
      "each way      out: loss 10%" in t and "the best of 2" in t,
      "path_rows: who measured, the state, why, and what it did")
r1 = "\n".join(Q.path_rows("tun1", conf, state))
check("ICMP echo, round trip only: no one-way figure" in r1 and
      "each way" not in r1 and "measured, never demoted" in r1 and
      "good for 5 min" in r1 and "under its thresholds for 3" in r1,
      "path_rows: ICMP says it has no one-way figure")
check("not measured" in Q.path_rows("tun9", conf, state)[0],
      "path_rows: a tunnel not measured")
check("not readable: gone" in "\n".join(Q.path_rows("tun0", conf, {},
                                                    "gone")),
      "path_rows: a prober that is not there")
check("nothing yet" in "\n".join(Q.path_rows("tun0", conf, {})),
      "path_rows: nothing measured yet")
check(Q.state_rows({"status": "measuring"}) == [
    "    path          measuring"], "state_rows: measuring")
check(Q.age(None) == "-" and Q.age(5) == "5 s" and Q.age(600) == "10 min"
      and Q.age(11100) == "3 h 5 min", "age")
check(Q._fig(None) == "-" and Q._fig(12.0, "%") == "12%" and
      Q._fig(3.14159) == "3.1 ms", "_fig")
srows = Q.summary_rows(conf, state)
s = "\n".join(srows)
check(all(len(r) <= 79 for r in srows) and "DEMOTED: loss 12% over 5%" in s
      and "icmp" in s, "summary_rows")
check("prober: gone" in "\n".join(Q.summary_rows(conf, {}, "gone")),
      "summary_rows: a prober that is not there")
check("no tunnel is measured" in Q.summary_rows({}, {})[0],
      "summary_rows: nothing measured")
api = Q.api_fields("tun0", conf, state, "")
check(api["quality_state"] == "demoted" and
      api["quality_loss_percent"] == 12.0 and
      api["quality_local_preference"] == 99 and
      api["quality_out_loss_percent"] == 10.0 and
      api["quality_probes"] == 50, "api_fields")
check(Q.api_fields("tun1", conf, state, "")["quality_out_loss_percent"]
      == -1.0, "api_fields: no one-way figure is -1")
check(Q.api_fields("tun9", conf, state, "") == {}, "api_fields: not measured")
check(Q._num(None) == -1.0 and Q._num(3) == 3.0, "_num")
import config  # noqa: E402
_c = config.Config.parse("")
check(not config.quality_on(_c), "quality_on: nothing measured")
_c.quality = {"tun0": dict(Q.new_quality(), probe="icmp")}
check(config.quality_on(_c), "quality_on: a probe said")
check(Q.api_fields("tun0", conf, state, "gone")["quality_state"] == "",
      "api_fields: unreadable is empty, not good")
sp = os.path.join(d, "state.json")
check(Q.read_state(sp)[1].startswith("no prober"), "read_state: none")
json.dump({"at": 100}, open(sp, "w"))
check("old" in Q.read_state(sp, 200)[1] and Q.read_state(sp, 101)[1] == "",
      "read_state: stale and fresh")

print("\n=== the prober's parts ===")
import socket  # noqa: E402
anc = [(socket.SOL_SOCKET, Q.SO_TIMESTAMPNS,
        (5).to_bytes(8, sys.byteorder) + (500000000).to_bytes(8,
                                                              sys.byteorder)),
       (socket.IPPROTO_IP, Q.IP_TTL_CMSG, (63).to_bytes(4, sys.byteorder))]
check(Q.cmsg_facts(anc) == (5.5, 63), "cmsg_facts: kernel time and TTL")
check(Q.cmsg_facts([(socket.IPPROTO_IP, Q.IP_TTL_CMSG, b"\x40")]) ==
      (None, 64), "cmsg_facts: a one-byte TTL")
check(Q.cmsg_facts([]) == (None, None), "cmsg_facts: nothing")


class Sock:
    def __init__(self):
        self.sent = []
        self.closed = False

    def sendto(self, data, to):
        self.sent.append((data, to))

    def close(self):
        self.closed = True


frr_calls = []


def frr(args):
    frr_calls.append(args)
    if args == ["-c", "show bgp vrf all neighbors json"]:
        return 0, json.dumps({"default": {"10.255.1.1": {}}})
    if args == ["-c", "show running-config"]:
        return 0, "\n".join(l for l in RUNNING if "PQ" not in l)
    return 0, ""


recorded = []
cp = os.path.join(d, "conf.json")
pr = Q.Prober(frr, record=recorded.append, conf_path=cp,
              state_path=os.path.join(d, "run", "q.json"),
              clock=lambda: 50.0)
pr.open_reflector = lambda name: Sock()
pr.open_probe = lambda name, p: Sock()
json.dump({"paths": {"tun0": dict(conf["paths"]["tun0"], source="10.255.1.2",
                                  networks=["10.255.1.0/30"], hold=2)}},
          open(cp, "w"))
check(pr.load(0.0, devices=["tun0", "tun4096", "eth0"]) and
      list(pr.reflectors) == ["tun0"] and list(pr.paths) == ["tun0"],
      "load: a reflector per tunnel device, a probe per measured path")
check(not pr.load(0.0, devices=["tun0"]), "load: an unchanged conf is not "
                                          "read again")
pr.load(0.0, devices={"tun0": 13})
r13, p13 = pr.reflectors["tun0"], pr.paths["tun0"]["sock"]
pr.load(0.0, devices={"tun0": 13})
check(pr.reflectors["tun0"] is r13 and not r13.closed,
      "load: the same device keeps its sockets")
pr.load(0.0, devices={"tun0": 21})
check(r13.closed and p13.closed and pr.reflectors["tun0"] is not r13
      and pr.paths["tun0"]["sock"] is not p13 and not pr.paths["tun0"]["sock"].closed,
      "load: a tunnel made again under its name (another index) has its "
      "reflector and its probe opened again (EVE-NG lab, 0.157.7)")
old = pr.reflectors["tun0"]
pr.load(0.0, devices=[])
check(old.closed and not pr.reflectors, "load: a tunnel gone, its reflector "
                                        "closed")
for i in range(3):
    pr.send("tun0", 50.0)
sock = pr.paths["tun0"]["sock"]
check(len(sock.sent) == 3 and sock.sent[0][1] == ("10.255.1.1", 862) and
      Q.unpack_test(sock.sent[2][0])[0] == 2, "send: STAMP to 862, in order")
reply = Q.pack_reflect(0, 50.011, 50.010, Q.unpack_test(sock.sent[0][0]), 64)
pr.received("tun0", reply, 50.021)
rec0 = pr.paths["tun0"]["records"][0]
check(rec0.get("t4") == 50.021 and rec0.get("rseq") == 0, "received: STAMP")
pr.received("tun0", reply, 50.5)
check(rec0["t4"] == 50.021, "a duplicate reply is not taken twice")
pr.received("tun9", reply, 50.5)
pr.received("tun0", b"junk", 50.5)
check(True, "a reply for no path, or junk, is ignored")
pr.paths["tun0"]["records"] = {}
ev = []
for t in range(0, 80):         # nothing answers: demoted after hold 2 s
    pr.paths["tun0"]["records"][t] = {"t1": 50 + t * 0.1}
for t in (57, 58, 59, 60):
    ev += pr.evaluate(float(t))
check(pr.states["tun0"]["status"] == "demoted" and pr.order == ["tun0"],
      f"evaluate: nothing answers, demoted after the hold ({ev})")
pr.say(ev, 60.0)
check(recorded and recorded[0]["kind"] == "quality" and
      recorded[0]["severity"] == "warning" and
      "local-preference 99" in recorded[0]["text"] and
      any("every measured path is bad" in r["text"] for r in recorded),
      "say: the demotion and the all-bad case into the record")
n = len(recorded)
pr.say([], 61.0)
check(len(recorded) == n, "say: the all-bad case said once")
cmds = pr.reconcile(60.0)
check(any("match peer 10.255.1.1" in c for c in cmds) and
      ["-c", "configure terminal", "-c", "route-map PQ-IN permit 10"] in
      [a[:4] for a in frr_calls] and
      frr_calls[-1] == ["-c", "clear bgp ipv4 unicast 10.255.1.1 soft in"],
      "reconcile: FRR told through vtysh, then the neighbour asked again")
check(pr.reconcile(60.5) == [], "reconcile: nothing changed, not asked")
snap = pr.snapshot(61.0)
check(snap["paths"]["tun0"]["status"] == "demoted" and
      snap["paths"]["tun0"]["action"]["local_preference"] == 99,
      "snapshot")
pr.write(61.0)
got, why = Q.read_state(pr.state_path, 61.0)
check(why == "" and got["order"] == ["tun0"], "write, read back")
pr2 = Q.Prober(frr, conf_path=cp, state_path=pr.state_path)
pr2.adopt(61.0)
check(pr2.states["tun0"]["status"] == "demoted" and pr2.order == ["tun0"],
      "adopt: a restarted prober keeps the demotion")
pr3 = Q.Prober(frr, conf_path=cp, state_path=os.path.join(d, "none.json"))
pr3.adopt(61.0)
check(pr3.states == {}, "adopt: no state, nothing kept")
pr.paths["tun0"]["conf"]["probe"] = "icmp"
pr.paths["tun0"]["v6"] = False
pr.paths["tun0"]["records"] = {}
pr.send("tun0", 50.5)
seq = max(pr.paths["tun0"]["records"])
echo = bytes([0x45] + [0] * 19) + bytes([0, 0, 0, 0]) + \
    pr.ident.to_bytes(2, "big") + seq.to_bytes(2, "big")
pr.received("tun0", echo, 70.03)
check(pr.paths["tun0"]["records"][seq].get("t4") == 70.03,
      "received: an ICMP echo reply of ours")

# Steering's second (#642): told the demoted paths, and never the prober's
# end when it raises.
check(pr2.demoted() == {"tun0": pr2.states["tun0"].get("reason", "")},
      "demoted: the paths demoted now, with why")
check(pr.steer_tick(1.0) == [], "steer_tick: no Steerer, nothing")


class _Steer:
    def __init__(self, boom=False):
        self.boom, self.told = boom, None

    def tick(self, now, demoted):
        if self.boom:
            raise RuntimeError("x")
        self.told = demoted
        return ["did"]


pr2.steer = _Steer()
check(pr2.steer_tick(2.0) == ["did"] and "tun0" in pr2.steer.told,
      "steer_tick: the Steerer told the demoted paths")
pr2.steer = _Steer(boom=True)
check(pr2.steer_tick(3.0) == [], "steer_tick: a Steerer that raises is "
      "the next second's")

print()
print("ALL TESTS PASSED" if not fail else f"{fail} FAILURES")
sys.exit(1 if fail else 0)
