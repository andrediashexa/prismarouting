#!/usr/bin/env python3
"""
Monta um datagrama UDP partido em dois fragmentos IP, em hex.

The second fragment carries no UDP header: that is why it matches no session
at all unless shallow virtual reassembly has kept the ports from the
first.
"""
import ipaddress, struct, sys

def csum(b):
    if len(b) % 2:
        b += b"\x00"
    s = sum(struct.unpack(f"!{len(b)//2}H", b))
    while s >> 16:
        s = (s & 0xFFFF) + (s >> 16)
    return (~s) & 0xFFFF

def ip4(src, dst, proto, payload, frag_off, mf, ident=0x1234):
    flags_off = (0x2000 if mf else 0) | (frag_off // 8)
    h = struct.pack("!BBHHHBBH4s4s", 0x45, 0, 20 + len(payload), ident,
                    flags_off, 64, proto, 0,
                    ipaddress.IPv4Address(src).packed,
                    ipaddress.IPv4Address(dst).packed)
    h = h[:10] + struct.pack("!H", csum(h)) + h[12:]
    return h + payload

src, dst = sys.argv[1], sys.argv[2]
sport, dport = int(sys.argv[3]), int(sys.argv[4])
which = sys.argv[5]

data = bytes(range(8)) * 2          # 16 bytes de carga
# A sixth argument "tcp" cuts a TCP segment instead (#672): the first fragment
# holds the 20-byte TCP header (ACK set), the second holds payload only.
proto = sys.argv[6] if len(sys.argv) > 6 else "udp"
if proto == "tcp":
    l4 = struct.pack("!HHIIBBHHH", sport, dport, 1, 1, 5 << 4, 0x10, 8192,
                     0, 0)
    ipproto, hdr_len, cut = 6, len(l4), 4   # 20 + 4 = 24, a multiple of 8
else:
    l4 = struct.pack("!HHHH", sport, dport, 8 + len(data), 0)
    ipproto, hdr_len, cut = 17, len(l4), 8

if which == "first":
    # the L4 header plus the first half of the payload
    pkt = ip4(src, dst, ipproto, l4 + data[:cut], 0, mf=1)
else:
    # only the second half: no L4 header at all. The offset is the header's
    # length plus the first half, a multiple of 8 as a fragment offset must be.
    pkt = ip4(src, dst, ipproto, data[cut:], hdr_len + cut, mf=0)
print("0x" + pkt.hex())
