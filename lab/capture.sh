#!/bin/sh
# The capture of one subscriber's packets (#706).
#
#   sh tools/lab.sh capture        the subscriber captured is the one sending
#   sh tools/lab.sh capture off    the capture is of an address that sends
#                                  nothing - the capture checks MUST fail
#
# What a unit test cannot say: that the nodes are on the inside interface's
# arcs while a capture runs and off them when it has ended, that the upload of
# the subscriber is kept before the CGNAT and its download after it, that
# ANOTHER subscriber's packets are not, that the pcap carries only the
# subscriber's, that the table per port counts what went through, and that a
# second capture while one runs, a prefix and an IPv6 address are refused.
#
# OFF-RED-AT-LEAST: 4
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
vppctl set ip neighbor pg0 100.64.0.5 02:00:00:00:00:05
vppctl set ip neighbor pg0 100.64.0.6 02:00:00:00:00:06
vppctl set interface bpa in2out pg0
vppctl set interface bpa out2in pg1

$HX -c "configure" -c "nat" -c "cgnat" -c "pool lab" \
    -c "prefix-inside 100.64.0.0/22" -c "prefix-outside 200.150.0.16/30" \
    -c "block-size 4096" -c "mode deterministic" -c "exit" -c "exit" -c "exit" \
    -c "commit" >/dev/null 2>&1


# the pool is the pfxset lab's: a deterministic one, two subscribers on it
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


TARGET=100.64.0.5
[ "$MODE" = off ] && TARGET=100.64.0.9

echo "=========== 1. refusals, before anything runs ==========="
R_PREFIX=$($HX -c "capture 100.64.0.0/22" 2>&1)
R_V6=$($HX -c "capture 2001:db8:1::5" 2>&1)
R_NONE=$($HX -c "capture" 2>&1)
R_WIDE=$($HX -c "capture 100.64.0.5 packets 900000" 2>&1)
echo "  prefix:  $(echo "$R_PREFIX" | head -2 | tr '\n' ' ')"
echo "  ipv6:    $(echo "$R_V6" | head -2 | tr '\n' ' ')"
FEAT_BEFORE=$(vppctl show interface features pg0 | grep -c "bpa-capture")
echo "  bpa-capture nodes on pg0 before a capture: $FEAT_BEFORE"

echo
echo "=========== 2. start: the nodes are on the inside interface ==========="
rm -f /tmp/cap.pcap /tmp/capture.pcap /tmp/capout.txt
vppctl packet-generator capture pg1 pcap /tmp/cap.pcap count 40 >/dev/null
$HX -c "capture $TARGET packets 1000 seconds 9 file /tmp/capture.pcap" > /tmp/capout.txt 2>&1 &
sleep 4
vppctl show bpa capture | sed 's/^/  /'
FEAT_UP=$(vppctl show interface features pg0 | grep -c "bpa-capture-up")
FEAT_DOWN=$(vppctl show interface features pg0 | grep -c "bpa-capture-down")
echo "  pg0: up node $FEAT_UP, down node $FEAT_DOWN"
R_SECOND=$($HX -c "capture 100.64.0.7" 2>&1)
echo "  a second, while it runs: $(echo "$R_SECOND" | head -2 | tr '\n' ' ')"

echo
echo "=========== 3. traffic: two subscribers, only one is the capture's ==========="
for i in 1 2 3 4 5 6; do send4 100.64.0.5 8.8.8.8 3074 30000; done
sleep 1
WIRE=$(wire)
echo "  the subscriber's flow on the wire: $WIRE"
for i in 1 2 3 4; do send4 100.64.0.6 8.8.8.8 3074 30000; done
PUB=$(echo $WIRE | awk '{print $1}'); PORT=$(echo $WIRE | awk '{print $2}')
echo "  three replies to it, from outside, to $PUB:$PORT"
for i in 1 2 3; do reply4 8.8.8.8 "$PUB" "$PORT"; done

echo
echo "=========== 4. the capture ends by its own bound ==========="
n=0
until [ "$(vppctl show bpa capture | grep -c ended)" = 1 ] || [ "$n" -ge 20 ]; do sleep 1; n=$((n+1)); done
sleep 1
vppctl show bpa capture | sed 's/^/  /'
FEAT_AFTER=$(vppctl show interface features pg0 | grep -c "bpa-capture")
echo "  bpa-capture nodes on pg0 after it ended: $FEAT_AFTER"
cat /tmp/capout.txt | sed 's/^/  | /'

echo
echo "=========== 5. what the pcap holds ==========="
if [ -f /tmp/capture.pcap ]; then
  tcpdump -nr /tmp/capture.pcap 2>/dev/null | sed 's/^/  /' | head -14
  N_ALL=$(tcpdump -nr /tmp/capture.pcap 2>/dev/null | wc -l)
  N_SUB=$(tcpdump -nr /tmp/capture.pcap 2>/dev/null | grep -c "100.64.0.5.3074 >")
  N_DOWN=$(tcpdump -nr /tmp/capture.pcap 2>/dev/null | grep -c "> 100.64.0.5.3074")
  N_OTHER=$(tcpdump -nr /tmp/capture.pcap 2>/dev/null | grep -c "100.64.0.6")
else
  N_ALL=0; N_SUB=0; N_OTHER=0; N_DOWN=0
fi
echo "  packets $N_ALL, the subscriber's uploads $N_SUB, downloads $N_DOWN, the other's $N_OTHER"

echo
echo "=========== checks ==========="
fails=0
ck() { if [ "$2" = "$3" ]; then echo "  [ ok ] $1"; else echo "  [FAIL] $1 (got '$2', want '$3')"; fails=$((fails+1)); fi; }
ck "a prefix is refused"                           "$(echo "$R_PREFIX" | grep -c 'not an address')" 1
ck "an IPv6 address is refused, and says why"      "$(echo "$R_V6" | grep -c 'IPv4')" 1
ck "no subscriber is refused"                      "$(echo "$R_NONE" | grep -c 'no subscriber')" 1
ck "more packets than the cap is refused"          "$(echo "$R_WIDE" | grep -c 'packets: 1 to')" 1
ck "no node on the arcs before a capture"          "$FEAT_BEFORE" 0
ck "a capture puts the upload node on the inside interface" "$FEAT_UP" 1
ck "and the download node on its output arc"       "$FEAT_DOWN" 1
ck "a second capture while one runs is refused"    "$(echo "$R_SECOND" | grep -c 'one at a time')" 1
ck "it ended by its own bound"                     "$(vppctl show bpa capture | grep -c ended)" 1
ck "no node on the arcs after it ended"           "$FEAT_AFTER" 0
ck "the pcap holds the subscriber's six uploads"   "$N_SUB" 6
ck "and its three downloads, seen after the CGNAT rewrote them" "$N_DOWN" 3
ck "and none of the other subscriber's"            "$N_OTHER" 0
ck "the screen counts six out and three in"        "$(grep 'udp/3074' /tmp/capout.txt | awk '{print $2, $3}')" "6 3"
ck "the screen names the port and the packets"     "$(grep -c 'udp/3074' /tmp/capout.txt)" 1
echo
if [ "$fails" -eq 0 ]; then echo "LAB PASSED"; else echo "LAB FAILED: $fails check(s)"; exit 1; fi
