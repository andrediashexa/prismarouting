#!/bin/sh
# SD-WAN 1: a tunnel on a box whose WAN is also the CGNAT's outside (#625).
#
# A MEASUREMENT, NOT A PASS OR FAIL. Its table is in docs/sdwan.md section 2
# and it is listed in tools/run-all-labs.sh as not a suite lab.
#
#   sh tools/lab.sh sdwan-cgnat              every tunnel type, both pool modes, ~2 minutes
#   sh tools/lab.sh sdwan-cgnat wg           one tunnel type
#
#   netns sub                 box a (VPP + bpa)                    box b (VPP)          netns blan
#   100.64.0.10/22 --- host-a-sub 100.64.0.1/22        host-b-lan 10.2.0.1/24 --- 10.2.0.10/24
#                      (bpa in2out)                                   loop0 203.0.113.9 "the internet"
#                      host-a-u 192.0.2.1/30 (WAN, bpa out2in) --- host-b-u 192.0.2.2/30
#                      tunnel 10.255.0.1/30 ========================= 10.255.0.2/30
#
# Pool: inside 100.64.0.0/22, outside 198.18.0.0/28, deterministic (block 512)
# or BPA (mode dynamic). b routes the pool to a's WAN, and 100.64.0.0/22 and
# 10.255.0.0/30 through the tunnel, so an UNtranslated packet returns through
# the tunnel and a translated one through the WAN.
#
# Asked of every row:
#   outer     the tunnel's own packets (VPP to VPP, on the WAN that carries
#             out2in): does a ping across the tunnel work with the CGNAT on?
#   internet  the control: the subscriber reaches 203.0.113.9 via the WAN,
#             translated (a session appears).
#   overlay   the subscriber pings 10.2.0.10 THROUGH the tunnel: which source
#             does b's LAN see (tcpdump in blan), and does the reply arrive?
#   reverse   b's LAN pings the subscriber through the tunnel.
# and then the same with "bpa bypass <pool> destination 10.2.0.0/24".
set -u
mkdir -p /run/vpp /vpp_plugins /var/log/vpp
(cd /src/.build-vpp && ninja >/dev/null 2>&1) || {
  mkdir -p /src/.build-vpp && cd /src/.build-vpp && cmake -G Ninja /src >/dev/null && ninja
}
cd /src
. /src/lab/sdwan-boxes.inc
TYPES=${*:-wg gre ipsec}
apt-get install -y -qq vpp-crypto-engines=26.06-release >/dev/null 2>&1
apt-get install -y -qq --no-install-recommends wireguard-tools >/dev/null 2>&1
dpkg -s vpp-crypto-engines >/dev/null 2>&1 || { echo "vpp-crypto-engines did not install"; exit 1; }
K=0123456789abcdef0123456789abcdef0123456789abcdef0123456789abcdef
echo "=== conditions ==="
echo "  VPP $(dpkg-query -W -f='${Version}' vpp), bpa plugin built from this tree"
echo "  load average at start: $(cat /proc/loadavg)"

veth_to() {  # <box> <box side name> <netns> <netns side name> <netns address/len> <gw>
  ip netns add "$3" 2>/dev/null
  ip link add "$2" type veth peer name "$4"
  ip link set "$2" netns "$1"; ip link set "$4" netns "$3"
  ip netns exec "$1" ip link set "$2" up
  ip netns exec "$3" sh -c "ip link set lo up; ip link set $4 up; ip addr add $5 dev $4; ip route add default via $6"
  vb "$1" create host-interface name "$2" >/dev/null
  vb "$1" set interface state "host-$2" up
}

setup() {  # <type> <det|bpa>
  sd_down
  sd_box a 2 "plugin bpa_plugin.so { enable }"
  sd_box b 4 "plugin bpa_plugin.so { disable }"
  sd_veth a b
  vb a set interface ip address host-a-u 192.0.2.1/30
  vb b set interface ip address host-b-u 192.0.2.2/30
  veth_to a a-sub sub sub0 100.64.0.10/22 100.64.0.1
  vb a set interface ip address host-a-sub 100.64.0.1/22
  veth_to b b-lan blan lan0 10.2.0.10/24 10.2.0.1
  vb b set interface ip address host-b-lan 10.2.0.1/24
  vb b create loopback interface >/dev/null
  vb b set interface state loop0 up
  vb b set interface ip address loop0 203.0.113.9/32
  vb a ip route add 203.0.113.0/24 via 192.0.2.2 host-a-u
  vb b ip route add 198.18.0.0/28 via 192.0.2.1 host-b-u
  # The tunnel.
  for x in a b; do
    if [ $x = a ]; then S=192.0.2.1; D=192.0.2.2; IP=10.255.0.1; O=10; I=20
    else S=192.0.2.2; D=192.0.2.1; IP=10.255.0.2; O=20; I=10; fi
    case "$1" in
      wg)
        eval "K_$x=\$(wg genkey)"
        T=$(vb $x wireguard create listen-port 51820 private-key "$(eval echo \$K_$x)" src $S) ;;
      gre) T=$(vb $x create gre tunnel src $S dst $D) ;;
      ipsec)
        T=$(vb $x create ipip tunnel src $S dst $D)
        vb $x ipsec sa add 10 spi 1010 esp crypto-alg aes-gcm-256 crypto-key $K salt 0x11223344
        vb $x ipsec sa add 20 spi 1020 esp crypto-alg aes-gcm-256 crypto-key $K salt 0x55667788
        vb $x ipsec tunnel protect "$T" sa-out $O sa-in $I ;;
    esac
    T=$(echo "$T" | tr -d ' ')
    vb $x set interface state "$T" up
    vb $x set interface ip address "$T" $IP/30
  done
  if [ "$1" = wg ]; then
    PA=$(echo "$K_a" | wg pubkey); PB=$(echo "$K_b" | wg pubkey)
    vb a wireguard peer add "$T" public-key "$PB" endpoint 192.0.2.2 allowed-ip 0.0.0.0/0 dst-port 51820 persistent-keepalive 5 >/dev/null
    vb b wireguard peer add "$T" public-key "$PA" endpoint 192.0.2.1 allowed-ip 0.0.0.0/0 dst-port 51820 persistent-keepalive 5 >/dev/null
  fi
  vb a ip route add 10.255.0.2/32 via 10.255.0.2 "$T"
  vb b ip route add 10.255.0.1/32 via 10.255.0.1 "$T"
  vb a ip route add 10.2.0.0/24 via 10.255.0.2 "$T"
  vb b ip route add 100.64.0.0/22 via 10.255.0.1 "$T"
  # The CGNAT, the way lab/throughput.sh and lab/dynamic.sh configure it.
  if [ "$2" = bpa ]; then MODE="mode dynamic"; BLK=64; else MODE=""; BLK=512; fi
  r=$(vb a bpa pool cg inside 100.64.0.0/22 outside 198.18.0.0/28 block $BLK $MODE 2>&1)
  [ -n "$r" ] && echo "    pool: $r"
  vb a show bpa pool | grep -q "pool cg" || echo "    !! the pool was refused; the rows below mean nothing"
  vb a set interface bpa in2out host-a-sub
  vb a set interface bpa out2in host-a-u
  TUN=$T
}

sessions() { vb a show bpa session | sed -n 's/^ *total: \([0-9][0-9]*\).*/\1/p' | head -1; }

row() {  # <label>
  sleep 2
  o=$(vb a ping 10.255.0.2 repeat 5 interval 0.2 | sed -n 's/.*Statistics: [0-9]* sent, \([0-9]*\) received.*/\1/p')
  s0=$(sessions)
  i=$(ip netns exec sub ping -c 3 -i 0.2 -W 1 203.0.113.9 2>/dev/null | sed -n 's/.* \([0-9]*\) received.*/\1/p')
  s1=$(sessions)
  ip netns exec blan timeout 5 tcpdump -lni lan0 -c 3 icmp 2>/dev/null > /tmp/blan.txt &
  td=$!
  sleep 1
  ov=$(ip netns exec sub ping -c 3 -i 0.3 -W 1 10.2.0.10 2>/dev/null | sed -n 's/.* \([0-9]*\) received.*/\1/p')
  # The tcpdump by its PID: a bare "wait" also waits for both dataplanes,
  # which sd_box started in the background, and the first run hung there.
  wait "$td"
  seen=$(awk '/echo request/ {print $3; exit}' /tmp/blan.txt)
  rv=$(ip netns exec blan ping -c 3 -i 0.3 -W 1 100.64.0.10 2>/dev/null | sed -n 's/.* \([0-9]*\) received.*/\1/p')
  echo "  ROW $1: outer ${o:-0}/5 | internet ${i:-0}/3, sessions ${s0:-0}->${s1:-0} | overlay sub->10.2.0.10 ${ov:-0}/3, blan saw src ${seen:-nothing} | reverse blan->sub ${rv:-0}/3"
}

for typ in $TYPES; do
  for mode in det bpa; do
    echo
    echo "=========== $typ, $mode pool ==========="
    setup "$typ" "$mode"
    row "$typ $mode"
    vb a bpa bypass cg destination 10.2.0.0/24 >/dev/null 2>&1
    vb a show bpa config | grep -i bypass | sed 's/^/    /'
    row "$typ $mode, bypass dst 10.2.0.0/24"
    vb a show errors | awk 'NR>1 && $1+0>0' | grep -iE "bpa|esp|wg|gre|ipip" | sed 's/^/    a: /'
  done
done

echo
echo "=========== a pool that holds the WAN address ==========="
# A branch with one public address would want the CGNAT to share it. Is that
# a pool this product accepts?
setup wg det
r=$(vb a bpa pool wan inside 100.65.0.0/22 outside 192.0.2.1/32 block 512 2>&1)
echo "  ROW pool outside = the WAN address 192.0.2.1/32: ${r:-accepted}"
vb a show bpa pool | grep -E "^pool" | sed 's/^/    /'

echo
echo "  load average at end: $(cat /proc/loadavg)"
sd_down
echo "MEASURE DONE"
