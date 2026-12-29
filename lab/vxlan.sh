#!/bin/sh
# OFF-RED-AT-LEAST: 12
# Layer-2 segments over VXLAN (#758, stage 1 of #746), against VXLAN endpoints
# of LINUX, which are not Prisma's.
#
#   sh tools/lab.sh vxlan        -> LAB PASSED
#   sh tools/lab.sh vxlan off    -> LAB FAILED: no `segment`
#
#   ns h1 [eh1 172.16.0.1, VLAN 7 172.16.7.1] --- cust [VPP] upl 10.0.0.1 ---+
#                                                                           |
#   ns l1 10.0.0.2  vni 100: 172.16.0.2   vni 107: 172.16.7.2  -------------+ sw
#   ns l2 10.0.0.3  vni 100: 172.16.0.3   vni 107: 172.16.7.3  -------------+
#
# VLAN 7 and VLAN 5 of one port are two segments, vni 107 and 100. The far ends
# hold both, WITH THE SAME ADDRESSES on purpose in 172.16.9.0/24, so a frame that
# crossed from one VNI to the other would be answered.
#
# Asserted on traffic: unicast, a broadcast that arrives once, a frame from one
# far end that is never sent to the other, two VNIs that do not meet, a full
# frame that does not fit the network underneath, IPv6 underneath, a far end
# taken away, a dataplane that starts again.
MODE=${1:-on}
set -u
. /src/lab/lib.sh
. /src/lab/verdict.sh
mkdir -p /run/vpp /vpp_plugins /etc/prisma-routing
(cd /src/.build-vpp && ninja >/dev/null 2>&1) || {
  mkdir -p /src/.build-vpp && cd /src/.build-vpp && cmake -G Ninja /src >/dev/null && ninja >/dev/null
}
cd /src
HX="python3 /src/src/prismash/prismash.py"
export PRISMA_CONFIG=/etc/prisma-routing/prisma-routing.conf
v() { vppctl "$@" | tr -d '\r'; }
# A veth leaves a checksum to an offload that never runs (lab/flowspec.sh).
nocs() { ip netns exec "$1" python3 - "$2" <<'PY'
import array, fcntl, socket, struct, sys
ev = array.array("I", [0x17, 0])
fcntl.ioctl(socket.socket(), 0x8946, struct.pack("16sP8x", sys.argv[1].encode(), ev.buffer_info()[0]))
PY
}
for n in h1 l1 l2 sw; do ip netns add $n; ip netns exec $n ip link set lo up; done
ip netns exec sw ip link add br0 type bridge; ip netns exec sw ip link set br0 up
ip link add cust type veth peer name eh1 netns h1; ip link set cust up
ip netns exec h1 sh -c 'ip link set eh1 up
  for t in 5:0 7:7; do ip link add link eh1 name eh1.${t%:*} type vlan id ${t%:*}; ip link set eh1.${t%:*} up
    ip addr add 172.16.${t#*:}.1/24 dev eh1.${t%:*}; done'
ip link add upl type veth peer name pu netns sw; ip link set upl up
ip netns exec sw ip link set pu master br0 up
i=1
for l in l1 l2; do
  i=$((i + 1)); ip link add tmpv type veth peer name p$l netns sw; ip link set tmpv netns $l name u0
  ip netns exec sw ip link set p$l master br0 up
  ip netns exec $l sh -c "ip link set u0 up; ip addr add 10.0.0.$i/24 dev u0; ip -6 addr add 2001:db8::$i/64 dev u0 nodad
    ip link add vx100 type vxlan id 100 dstport 4789 local 10.0.0.$i remote 10.0.0.1; ip link set vx100 up mtu 1500
    ip link add vx107 type vxlan id 107 dstport 4789 local 10.0.0.$i remote 10.0.0.1; ip link set vx107 up mtu 1500
    ip addr add 172.16.0.$i/24 dev vx100; ip addr add 172.16.7.$i/24 dev vx107"
  nocs $l u0
done
nocs h1 eh1; nocs sw pu
start() {  # the dataplane, and its two ports
  vpp -c "$(startup_conf lcp)" > /tmp/vpp.log 2>&1 & VPPPID=$!
  wait_vpp /tmp/vpp.log || exit 1
  for x in cust upl; do v create host-interface v2 name $x >/dev/null; v set interface state host-$x up; done
}
start
use_binary_api
mkdir -p /var/run/frr /etc/frr; echo "hostname prisma-routing" > /etc/frr/zebra.conf
chown -R frr:frr /var/run/frr /etc/frr; start_frr >/dev/null 2>&1

commit() {  # <statement>...: typed, committed and saved
  set -- "$@" commit exit save; _a=""; for _s in configure "$@"; do _a="$_a -c '$_s'"; done
  eval "$HX $_a" 2>&1
}
pings() { ip netns exec "$1" ping -c 4 -i 0.2 -W 1 ${3:-} "$2" 2>/dev/null | grep -oE '[0-9]+ received' | cut -d' ' -f1; }
works() { _g=$(pings "$2" "$3" "${4:-}"); expect "$1 (${_g:-0} of 4)" test "${_g:-0}" -ge 3; }
nothing() { _g=$(pings "$2" "$3" "${4:-}"); expect "$1 (${_g:-0} of 4)" test "${_g:-0}" = 0; }

echo "=========== the ports, and no segment ==========="
OUT=$(commit "interface host-upl" "mtu 1500" "ipv4 address 10.0.0.1/24" "ipv6 address 2001:db8::1/64" "no shutdown" exit \
  "interface host-cust" "mtu 1500" "no shutdown" exit \
  "interface host-cust.5" "vlan 5" "no shutdown" exit "interface host-cust.7" "vlan 7" "no shutdown" exit)
echo "$OUT" | tail -3 | sed 's/^/  /'
nothing "with no segment, nothing crosses" h1 172.16.0.2

echo "=========== two segments ==========="
if [ "$MODE" != off ]; then
  OUT=$(commit "segment blue vni 100" "segment blue source 10.0.0.1" "segment blue remote 10.0.0.2" \
    "segment blue remote 10.0.0.3" "segment blue interface host-cust.5" \
    "segment red vni 107" "segment red source 10.0.0.1" "segment red remote 10.0.0.2" \
    "segment red remote 10.0.0.3" "segment red interface host-cust.7")
  echo "$OUT" | sed 's/^/  /' | tail -12
  expect_in "the commit takes them" "commit complete" "$OUT"
  expect_in "and warns that a full frame does not fit underneath" "takes 1550 bytes" "$OUT"
fi
SHOW=$($HX -c "show segment" 2>&1); echo "$SHOW" | sed 's/^/  /'
expect_in "show segment: both, read from the dataplane" "segment red: vni 107" "$SHOW"
expect_not_in "nothing of them is missing" "NOT IN THE DATAPLANE" "$SHOW"
works "VLAN 5 reaches the first far end by vni 100" h1 172.16.0.2
works "and the second" h1 172.16.0.3
works "VLAN 7 reaches its own by vni 107" h1 172.16.7.2
nothing "a far end does not reach the other through this box (split horizon)" l1 172.16.0.3
works "a full 1500-byte packet crosses, in fragments underneath" h1 172.16.0.2 "-s 1472"

expect "the counters of a far end count it" sh -c "$HX -c 'show segment blue' | grep -qE '10.0.0.2 +rx [1-9][0-9]* packets, tx [1-9]'"

echo "=========== a broadcast arrives once, and only in its segment ==========="
ip netns exec l2 timeout 5 tcpdump -nn -l -i vx100 arp > /tmp/arp100 2>/dev/null &
ip netns exec l2 timeout 5 tcpdump -nn -l -i vx107 arp > /tmp/arp107 2>/dev/null &
sleep 1; ip netns exec h1 ping -c 1 -W 1 172.16.0.77 >/dev/null 2>&1; sleep 5
A=$(grep -c 'who-has 172.16.0.77' /tmp/arp100); B=$(grep -c 'who-has 172.16.0.77' /tmp/arp107)
S=$(grep 'who-has 172.16.0.77' /tmp/arp100 | awk '{print $1}' | sort | uniq -d | wc -l)
expect "the far end hears each request, no copy of it ($A heard, $S doubled)" test "$A" -ge 1 -a "$A" -le 3 -a "$S" = 0
expect "and the other segment hears none ($B)" test "$B" = 0

echo "=========== the MAC addresses ==========="
MAC=$($HX -c "show segment blue mac" 2>&1); echo "$MAC" | sed 's/^/  /'
expect_in "the host is behind its port" "host-cust.5" "$MAC"
expect_in "and a far host behind its endpoint" "remote 10.0.0.2" "$MAC"

# The table is walked whole, 5 to 25 ms: the workers must not wait for it.
v event-logger trace api barrier >/dev/null; v event-logger clear >/dev/null
$HX -c "show segment blue mac" >/dev/null 2>&1
expect_in "reading them stops no worker" "(mp-safe): l2_fib_table_dump" "$(v show event-logger 4000)"
v event-logger trace api barrier disable >/dev/null

echo "=========== the management API, over gRPC ==========="
C=/tmp/api; mkdir -p $C/box
openssl req -x509 -newkey rsa:2048 -nodes -days 2 -subj "/CN=lab CA" -keyout $C/ca.key -out $C/ca.crt 2>/dev/null
for n in prisma-api:serverAuth root:clientAuth; do
  openssl req -newkey rsa:2048 -nodes -subj "/CN=${n%:*}" -keyout $C/${n%:*}.key -out $C/${n%:*}.csr 2>/dev/null
  printf 'subjectAltName=DNS:%s\nextendedKeyUsage=%s\n' "${n%:*}" "${n#*:}" > $C/ext
  openssl x509 -req -in $C/${n%:*}.csr -CA $C/ca.crt -CAkey $C/ca.key -CAcreateserial -days 2 \
    -extfile $C/ext -out $C/${n%:*}.crt 2>/dev/null
done
cp $C/prisma-api.key $C/box/server.key; cp $C/prisma-api.crt $C/box/server.crt; cp $C/ca.crt $C/box/clients-ca.crt
sh tools/gen-api.sh /tmp/apistubs >/dev/null 2>&1
commit "api permit-root yes" >/dev/null
sleep 300 | python3 src/prismash/apiserver.py --listen 127.0.0.1:50551 --dir $C/box \
  --stubs /tmp/apistubs --stop-on-eof > /tmp/apiserver.log 2>&1 &
n=0; until grep -q "prisma.v1 on" /tmp/apiserver.log || [ $n -ge 30 ]; do sleep 0.5; n=$((n+1)); done
API=$(python3 - /tmp/apistubs $C <<'PY' 2>&1
import sys
sys.path.insert(0, sys.argv[1])
import grpc
from prisma.v1 import prisma_pb2 as pb, prisma_pb2_grpc as rpc
f = lambda n: open(f"{sys.argv[2]}/{n}", "rb").read()
ops = rpc.OperationalServiceStub(grpc.secure_channel(
    "127.0.0.1:50551", grpc.ssl_channel_credentials(f("ca.crt"), f("root.key"), f("root.crt")),
    options=(("grpc.ssl_target_name_override", "prisma-api"),)))
r = ops.ListSegments(pb.ListSegmentsRequest(), timeout=60)
for s in r.segments:
    print("SEGMENT", s.name, s.vni, s.source, s.in_dataplane,
          [(p.interface, p.in_dataplane) for p in s.ports],
          [(t.address, t.in_dataplane, t.rx_packets > 0) for t in s.remotes])
m = ops.ListSegmentMacs(pb.ListSegmentMacsRequest(name="blue"), timeout=60)
print("MACS", m.found, sorted({x.interface or x.remote for x in m.macs}))
print("NONE", ops.ListSegmentMacs(pb.ListSegmentMacsRequest(name="nobody"), timeout=60).found)
PY
)
echo "$API" | tail -6 | sed 's/^/  /'
expect_in "ListSegments: the port and both far ends, with traffic" \
  "SEGMENT blue 100 10.0.0.1 True [('host-cust.5', True)] [('10.0.0.2', True, True), ('10.0.0.3', True, True)]" "$API"
expect_in "ListSegmentMacs: what each MAC is behind" "MACS True ['10.0.0.2', '10.0.0.3', 'host-cust.5']" "$API"
expect_in "and a name that is no segment is not found" "NONE False" "$API"

if [ "$MODE" != off ]; then
  echo "=========== a far end taken away ==========="
  OUT=$(commit "no segment blue remote 10.0.0.3")
  expect_in "a segment that carries traffic is changed" "commit complete" "$OUT"
  nothing "it is not reached any more" h1 172.16.0.3
  works "and the one that stays is" h1 172.16.0.2
  OUT=$(commit "segment blue remote 10.0.0.3")
  expect_in "put back" "commit complete" "$OUT"
  works "and reached again" h1 172.16.0.3
  echo "=========== refused ==========="
  OUT=$(commit "interface host-cust.5" "ipv4 address 172.16.0.9/24" exit)
  expect_in "an address on a port of a segment is refused by name" "it has an address" "$OUT"
  echo "=========== the dataplane starts again ==========="
  kill $VPPPID; wait $VPPPID 2>/dev/null; sleep 1; start; use_binary_api
  $HX --load $PRISMA_CONFIG 2>&1 | tail -3 | sed 's/^/  /'
  works "the saved file brings the segments back" h1 172.16.0.2
  works "both of them" h1 172.16.7.3
  echo "=========== IPv6 underneath ==========="
  for l in l1 l2; do n=2; [ $l = l2 ] && n=3
    ip netns exec $l sh -c "ip link del vx107; ip link add vx107 type vxlan id 107 dstport 4789 local 2001:db8::$n remote 2001:db8::1
      ip link set vx107 up mtu 1430; ip addr add 172.16.7.$n/24 dev vx107"; done
  OUT=$(commit "no segment red" "segment red vni 107" "segment red source 2001:db8::1" "segment red remote 2001:db8::2" \
    "segment red remote 2001:db8::3" "segment red interface host-cust.7")
  expect_in "the commit takes the same segment over IPv6" "commit complete" "$OUT"
  # The far ends were made again, with new MAC addresses the host has not heard.
  ip netns exec h1 ip neigh flush all
  works "the segment crosses an IPv6 network" h1 172.16.7.2
  works "and the other far end" h1 172.16.7.3
  echo "=========== all of it taken away ==========="
  OUT=$(commit "no segment")
  expect_in "the commit takes it" "commit complete" "$OUT"
  nothing "nothing crosses" h1 172.16.0.2
  expect_not_in "no bridge domain is left" "vxlan_tunnel" "$(v show bridge-domain 100 detail 2>&1; v show interface)"
  expect_in "and the screen says there is none" "no segment is configured" "$($HX -c "show segment" 2>&1)"
fi
verdict
