#!/usr/bin/env python3
"""
Writes a pcap of generated IPv4 packets for lab/fuzz-node.sh (#676).

STRUCTURE-AWARE, NOT BYTE MUTATION, and that is the claim's limit. Every
packet is a well-formed IPv4 header (the checksum right, so ip4-input passes
it to the plugin) around an L4 part drawn from what an internet or a
subscriber sends: TCP, UDP, ICMP, enhanced and plain GRE, ESP and other
protocols, with fields random, headers truncated at random, and datagrams cut
into fragments the way any IPv4 sender may. Fragmentation is part of IPv4,
not a hint about any defect. A byte-level mutator is not what this measures.

    mkfuzz.py <seed> <count> <out.pcap>

The same seed writes the same file, so a run that killed the dataplane is
reproduced by its seed and batch number.
"""
import random
import struct
import sys

def csum(b):
    if len(b) % 2:
        b += b"\x00"
    s = sum(struct.unpack(f"!{len(b) // 2}H", b))
    while s >> 16:
        s = (s & 0xFFFF) + (s >> 16)
    return (~s) & 0xFFFF

def ip4(r, src, dst, proto, payload, ident, frag_off=0, mf=False):
    ihl = 5
    opts = b""
    if r.random() < 0.03:
        ihl = r.randint(6, 15)
        opts = b"\x01" * ((ihl - 5) * 4)
    flags = (0x2000 if mf else 0) | (frag_off // 8)
    h = struct.pack("!BBHHHBBH4s4s", 0x40 | ihl, 0, ihl * 4 + len(payload),
                    ident, flags, r.choice((64, 64, 64, 2, 255)), proto, 0,
                    struct.pack("!I", src), struct.pack("!I", dst)) + opts
    h = h[:10] + struct.pack("!H", csum(h)) + h[12:]
    return h + payload

def l4(r):
    kind = r.choices(("tcp", "udp", "icmp", "gre", "esp", "other"),
                     (35, 30, 15, 6, 6, 8))[0]
    pay = bytes(r.getrandbits(8) for _ in range(r.choice((0, 0, 4, 16, 64))))
    sport, dport = r.randint(1, 65535), r.choice((53, 80, 443, 21, 554, 5060,
                                                   1723, r.randint(1, 65535)))
    if kind == "tcp":
        off = r.choice((5, 5, 5, 6, 8, 15, 4, 0))
        flags = r.choice((0x02, 0x10, 0x18, 0x11, 0x04, 0x12, r.getrandbits(8)))
        hdr = struct.pack("!HHIIBBHHH", sport, dport, r.getrandbits(32),
                          r.getrandbits(32), off << 4, flags, 8192, 0, 0)
        if off > 5:
            hdr += bytes([2, 4, 0x05, 0xb4]) + b"\x01" * ((off - 5) * 4 - 4) \
                if r.random() < 0.7 else bytes(r.getrandbits(8)
                                                for _ in range((off - 5) * 4))
        return 6, hdr + pay
    if kind == "udp":
        return 17, struct.pack("!HHHH", sport, dport, 8 + len(pay), 0) + pay
    if kind == "icmp":
        t = r.choice((8, 0, 3, 11, r.getrandbits(8)))
        return 1, struct.pack("!BBHHH", t, 0, 0, r.getrandbits(16), 1) + pay
    if kind == "gre":
        if r.random() < 0.7:
            return 47, struct.pack("!BBHHH", 0x30, 0x81, 0x880B, len(pay),
                                   r.getrandbits(16)) + pay
        return 47, struct.pack("!HH", 0, 0x0800) + pay
    if kind == "esp":
        return 50, struct.pack("!II", r.getrandbits(32), 1) + pay
    return r.choice((2, 4, 41, 89, 103, 132, 255)), pay

def packets(r, inside, outside):
    src = inside[0] + r.randint(1, inside[1] - 2) if r.random() < 0.9 \
        else r.getrandbits(32)
    dst = r.choice(outside)
    proto, body = l4(r)
    ident = r.getrandbits(16)
    if r.random() < 0.15:
        body = body[:r.randint(0, len(body))]
    if r.random() < 0.3 and len(body) >= 16:
        cut = r.randrange(8, len(body), 8)
        first = ip4(r, src, dst, proto, body[:cut], ident, 0, True)
        second = ip4(r, src, dst, proto, body[cut:], ident, cut, False)
        return r.choice(([first, second], [first, second], [second],
                         [second, first]))
    return [ip4(r, src, dst, proto, body, ident)]

def main():
    seed, count, out = int(sys.argv[1]), int(sys.argv[2]), sys.argv[3]
    r = random.Random(seed)
    inside = (0x64400000, 1024)                  # 100.64.0.0/22
    outside = [0x08080808, 0x01010101, 0xC6336401, r.getrandbits(32)]
    pkts = []
    while len(pkts) < count:
        pkts.extend(packets(r, inside, outside))
    with open(out, "wb") as f:
        f.write(struct.pack("<IHHiIII", 0xA1B2C3D4, 2, 4, 0, 0, 65535, 101))
        for p in pkts[:count]:
            f.write(struct.pack("<IIII", 0, 0, len(p), len(p)) + p)

main()
