#!/bin/sh
# Traffic counted per named set of prefixes (#701).
#
#   sh tools/lab.sh pfxset        the sets are loaded
#   sh tools/lab.sh pfxset off    no set is loaded - the counting checks MUST fail
#
# What a unit test cannot say: that the node is on the interfaces' arcs while a
# table is loaded and off them when it is not, that a packet from a subscriber
# is counted against the set of its DESTINATION before the CGNAT rewrites it,
# that the reply is counted against the set of its SOURCE, that the longest
# prefix wins on the wire, that a file with a bad line changes nothing, and that
# a reload starts the counters again.
#
# OFF-RED-AT-LEAST: 8
#
# A FLOOR, as in lab/bypass.sh: measured on the first off run.
set -u
MODE=${1:-on}

mkdir -p /run/vpp /vpp_plugins /var/log/prisma-routing /etc/prisma-routing
(cd /src/.build-vpp && ninja >/dev/null 2>&1) || {
  mkdir -p /src/.build-vpp && cd /src/.build-vpp && cmake -G Ninja /src >/dev/null && ninja
}
cd /src
. /src/lab/lib.sh   # startup_conf, start_frr, use_binary_api
use_binary_api
HX="python3 /src/src/prismash/prismash.py"

mkdir -p /var/run/frr /etc/frr
printf 'hostname prisma-routing\n' > /etc/frr/zebra.conf
chown -R frr:frr /var/run/frr /etc/frr 2>/dev/null
start_frr

vpp -c "$(startup_conf test)" > /tmp/vpp.log 2>&1 &
n=0
until vppctl show version >/dev/null 2>&1 || [ "$n" -ge 30 ]; do sleep 1; n=$((n+1)); done
vppctl show version >/dev/null 2>&1 || { echo "VPP did not start"; tail -20 /tmp/vpp.log; exit 1; }

vppctl create packet-generator interface pg0 >/dev/null
vppctl create packet-generator interface pg1 >/dev/null
vppctl set interface state pg0 up
vppctl set interface state pg1 up
vppctl set interface ip address pg0 100.64.3.254/22
vppctl set interface ip address pg1 200.150.0.1/24
vppctl set ip neighbor pg1 200.150.0.2 02:00:00:00:00:02
vppctl ip route add 8.8.0.0/16 via 200.150.0.2 pg1
vppctl ip route add 9.9.9.9/32 via 200.150.0.2 pg1
vppctl set interface ip address pg0 2001:db8:1::1/64
vppctl set interface ip address pg1 2001:db8:2::1/64
vppctl set ip neighbor pg1 2001:db8:2::2 02:00:00:00:00:02
vppctl ip route add 2001:db8:ffff::/48 via 2001:db8:2::2 pg1
vppctl set interface bpa in2out pg0
vppctl set interface bpa out2in pg1

$HX -c "configure" -c "nat" -c "cgnat" -c "pool lab" \
    -c "prefix-inside 100.64.0.0/22" -c "prefix-outside 200.150.0.16/30" \
    -c "block-size 4096" -c "mode deterministic" -c "exit" -c "exit" -c "exit" \
    -c "commit" >/dev/null 2>&1

cat > /tmp/sets.txt <<'EOF'
# a catalogue in miniature: NF holds a /16, YT a /24 inside it
NF 8.8.0.0/16
YT 8.8.8.0/24
V6 2001:db8:ffff::/48
EMPTY -
EOF

# <set> -> "packets-in packets-out" from `show bpa pfxset`
cnt() { vppctl show bpa pfxset | awk -v s="$1" '$1==s {print $3, $5}'; }
isloaded() { vppctl show bpa pfxset | grep -q "no prefix sets loaded" && echo no || echo yes; }

send4() { # send4 <src> <dst> <sport> [<dport>]
  vppctl packet-generator new "name s limit 1 node ip4-input interface pg0 \
      size 60-60 data { UDP: $1 -> $2 \
                        UDP: $3 -> ${4:-53} \
                        incrementing 8 }" >/dev/null
  vppctl packet-generator enable >/dev/null
  sleep 0.3
  vppctl packet-generator delete s >/dev/null 2>&1
}
send6() { # send6 <src> <dst>
  vppctl packet-generator new "name s limit 1 node ip6-input interface pg0 \
      size 80-80 data { UDP: $1 -> $2 \
                        UDP: 40000 -> 53 \
                        incrementing 8 }" >/dev/null
  vppctl packet-generator enable >/dev/null
  sleep 0.3
  vppctl packet-generator delete s >/dev/null 2>&1
}
reply4() { # reply4 <src> <pub-dst> <pub-port>: a packet from outside, to a translated address
  vppctl packet-generator new "name r limit 1 node ip4-input interface pg1 \
      size 60-60 data { UDP: $1 -> $2 \
                        UDP: 53 -> $3 \
                        incrementing 8 }" >/dev/null
  vppctl packet-generator enable >/dev/null
  sleep 0.3
  vppctl packet-generator delete r >/dev/null 2>&1
}
# the translated source address and port of the last packet leaving pg1
wire() { python3 - <<'EOF'
import struct
try:
    d = open("/tmp/cap.pcap", "rb").read()
except FileNotFoundError:
    print("none 0"); raise SystemExit
e = "<" if d[:4] in (b"\xd4\xc3\xb2\xa1", b"\x4d\x3c\xb2\xa1") else ">"
link = struct.unpack(e + "I", d[20:24])[0]
off, out = 24, "none 0"
while off + 16 <= len(d):
    _, _, caplen, _ = struct.unpack(e + "IIII", d[off:off+16])
    off += 16
    p = d[off:off+caplen]; off += caplen
    ip = p[14:] if link == 1 else p
    if len(ip) >= 28 and (ip[0] >> 4) == 4 and ip[9] == 17:
        out = ".".join(str(b) for b in ip[12:16]) + " " + str(struct.unpack(">H", ip[20:22])[0])
print(out)
EOF
}

echo "=========== 1. before any set: nothing is counted, nothing is on the arcs ==========="
echo "  $(vppctl show bpa pfxset)"
FEAT_OFF=$(vppctl show interface features pg0 | grep -c "bpa-pfxset")
echo "  bpa-pfxset nodes on pg0's arcs: $FEAT_OFF"

echo
echo "=========== 2. load: the node is on the arcs, the counters are at zero ==========="
if [ "$MODE" != off ]; then
  vppctl set bpa pfxset /tmp/sets.txt
fi
echo "  loaded: $(isloaded)"
vppctl show bpa pfxset | sed 's/^/  /'
FEAT_ON=$(vppctl show interface features pg0 | grep -c "bpa-pfxset-out")
FEAT_ON1=$(vppctl show interface features pg1 | grep -c "bpa-pfxset-in")
echo "  pg0 (inside) has bpa-pfxset-out: $FEAT_ON; pg1 (outside) has bpa-pfxset-in: $FEAT_ON1"

echo
echo "=========== 3. upload: the destination decides, the longest prefix wins ==========="
rm -f /tmp/cap.pcap
vppctl packet-generator capture pg1 pcap /tmp/cap.pcap count 10 >/dev/null
for i in 1 2 3; do send4 100.64.0.5 8.8.8.8 $((41000+i)); done      # YT (/24 inside NF's /16)
for i in 1 2;   do send4 100.64.0.6 8.8.9.9 $((42000+i)); done      # NF only
send4 100.64.0.7 9.9.9.9 43001                                        # no set: other
sleep 1
vppctl show version >/dev/null 2>&1 || { echo "  VPP IS DOWN after the first packets:"; grep -E "received signal|SIG|abort|assert|Assertion|#[0-9]+ " /tmp/vpp.log | head -30; tail -30 /tmp/vpp.log; }
A_YT=$(cnt YT); A_NF=$(cnt NF); A_OT=$(cnt other)
echo "  YT packets in/out: $A_YT   NF: $A_NF   other: $A_OT"
WIRE=$(wire)
echo "  last translated flow on the wire: $WIRE"

echo
echo "=========== 4. download: the source decides, counted before the CGNAT rewrites ==========="
PUB=$(echo $WIRE | awk '{print $1}'); PORT=$(echo $WIRE | awk '{print $2}')
reply4 8.8.8.8 "$PUB" "$PORT"
reply4 8.8.9.9 "$PUB" "$PORT"
reply4 8.8.9.9 "$PUB" "$PORT"
sleep 1
B_YT=$(cnt YT); B_NF=$(cnt NF)
echo "  YT packets in/out: $B_YT   NF: $B_NF"

echo
echo "=========== 5. IPv6 is counted on the same arcs ==========="
send6 2001:db8:1::5 2001:db8:ffff::9
send6 2001:db8:1::5 2001:db8:ffff::9
sleep 1
C_V6=$(cnt V6)
echo "  V6 packets in/out: $C_V6"

echo
echo "=========== 6. a file with a bad line changes nothing ==========="
BEFORE=$(cnt YT)
printf 'YT 8.8.8.0/24\nBAD 8.8.8.1/24\n' > /tmp/bad.txt
BADOUT=$(vppctl set bpa pfxset /tmp/bad.txt 2>&1)
echo "  refused: $BADOUT"
AFTER=$(cnt YT)
echo "  YT before $BEFORE, after $AFTER"

echo
echo "=========== 7. reload: the counters start again ==========="
vppctl set bpa pfxset /tmp/sets.txt
D_YT=$(cnt YT)
echo "  YT after reload: $D_YT"

echo
echo "=========== 8. off: nothing is counted and nothing is on the arcs ==========="
vppctl set bpa pfxset off
send4 100.64.0.5 8.8.8.8 44001
sleep 1
echo "  $(vppctl show bpa pfxset)"
FEAT_END=$(vppctl show interface features pg0 | grep -c "bpa-pfxset")
echo "  bpa-pfxset nodes on pg0's arcs: $FEAT_END"
echo "  the packet still translated: $(vppctl show bpa session | grep -o 'total: [0-9]*')"

echo
echo "=========== checks ==========="
fails=0
ck() { if [ "$2" = "$3" ]; then echo "  [ ok ] $1"; else echo "  [FAIL] $1 (got '$2', want '$3')"; fails=$((fails+1)); fi; }
ck "no node on the arcs before a load"             "$FEAT_OFF" 0
ck "the load puts the out node on the inside interface, on both arcs" "$FEAT_ON" 2
ck "and the in node on the outside interface, on both arcs" "$FEAT_ON1" 2
ck "the longest prefix wins: YT counts the /24's three uploads" "$(echo $A_YT | awk '{print $2}')" 3
ck "NF counts only what the /24 does not hold"     "$(echo $A_NF | awk '{print $2}')" 2
ck "traffic in no set is counted as other"         "$(echo $A_OT | awk '{print $2}')" 1
ck "a reply from the /24 is counted against YT's download" "$(echo $B_YT | awk '{print $1}')" 1
ck "and one from the /16 against NF's"             "$(echo $B_NF | awk '{print $1}')" 2
ck "IPv6 is counted against its /48 (uploads)"     "$(echo $C_V6 | awk '{print $2}')" 2
ck "a bad line is refused and names the line"      "$(echo "$BADOUT" | grep -c 'line 2')" 1
ck "and leaves the counters as they were"          "$BEFORE" "$AFTER"
ck "a reload starts the counters again"            "$D_YT" "0 0"
ck "off: nothing is on the arcs"                   "$FEAT_END" 0
ck "off: the screen says so"                       "$(vppctl show bpa pfxset | grep -c 'no prefix sets loaded')" 1
echo
if [ "$fails" -eq 0 ]; then echo "LAB PASSED"; else echo "LAB FAILED: $fails check(s)"; exit 1; fi
