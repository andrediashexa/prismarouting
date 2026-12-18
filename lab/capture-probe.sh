#!/bin/sh
# Probe, not a test: what VPP's own `pcap trace` selects (#706); it asserts nothing
set -u
. /src/lab/lib.sh
mkdir -p /run/vpp /vpp_plugins
(cd /src/.build-vpp && ninja >/dev/null 2>&1) || { mkdir -p /src/.build-vpp && cd /src/.build-vpp && cmake -G Ninja /src >/dev/null && ninja; }
cd /src
vpp -c "$(startup_conf test workers)" > /tmp/vpp.log 2>&1 &
n=0; until vppctl show version >/dev/null 2>&1 || [ "$n" -ge 30 ]; do sleep 1; n=$((n+1)); done
vppctl create packet-generator interface pg0 >/dev/null
vppctl create packet-generator interface pg1 >/dev/null
vppctl set interface state pg0 up; vppctl set interface state pg1 up
vppctl set interface ip address pg0 100.64.3.254/22
vppctl set interface ip address pg1 200.150.0.1/24
vppctl set ip neighbor pg1 200.150.0.2 02:00:00:00:00:02
vppctl set ip neighbor pg0 100.64.3.253 02:00:00:00:00:01
vppctl set interface mac address pg0 02:fe:00:00:00:00
vppctl ip route add 8.8.8.8/32 via 200.150.0.2 pg1
vppctl bpa pool lab inside 100.64.0.0/22 outside 200.150.0.16/30 block 512
vppctl set interface bpa in2out pg0; vppctl set interface bpa out2in pg1
sendp() { vppctl packet-generator new "name p$1 limit 20 node ethernet-input interface pg0 size 80-80 data { IP4: 02:00:00:00:00:01 -> 02:fe:00:00:00:00 UDP: 100.64.0.$1 -> 8.8.8.8 UDP: 3074 -> 30000 incrementing 8 }" >/dev/null; }
run() {  # $1 label
  vppctl packet-generator enable >/dev/null; sleep 1
  vppctl pcap trace off >/dev/null 2>&1
  printf '%s: ' "$1"; tcpdump -nr /tmp/cap.pcap 2>/dev/null | wc -l
  tcpdump -nr /tmp/cap.pcap 2>/dev/null | awk '{print $3}' | sort | uniq -c | head -6 | sed 's/^/    /'
  for s in 5 6; do vppctl packet-generator delete p$s >/dev/null 2>&1; done
}
echo "=== 1. no filter, rx tx on pg0 (whole interface)"
rm -f /tmp/cap.pcap; vppctl pcap trace rx tx max 1000 intfc pg0 file cap.pcap >/dev/null
sendp 5; sendp 6; run "unfiltered"
echo "=== 2. classify filter on ip4 src 100.64.0.5"
vppctl classify filter pcap mask l3 ip4 src match l3 ip4 src 100.64.0.5 2>&1 | head -3
rm -f /tmp/cap.pcap; vppctl pcap trace rx tx max 1000 intfc pg0 file cap.pcap filter 2>&1 | head -2
sendp 5; sendp 6; run "filter src .5"
vppctl classify filter pcap del >/dev/null 2>&1
echo "=== 3. where does the file land"
ls -la /tmp/cap.pcap /tmp/*.pcap 2>&1 | head -3
echo done
