#!/bin/sh
# SD-WAN 1: BGP, BFD and OSPF over each tunnel type through linux_cp, and the
# underlay in a VRF of its own (#625).
#
# A MEASUREMENT, NOT A PASS OR FAIL. Its table is in docs/sdwan.md section 5
# and it is listed in tools/run-all-labs.sh as not a suite lab.
#
#   sh tools/lab.sh sdwan-routing                  every tunnel, both underlays, ~5 minutes
#   sh tools/lab.sh sdwan-routing wg gre           only those tunnel types
#
#   netns a                                                   netns b
#   VPP a + FRR a (-N a)                                      VPP b + FRR b (-N b)
#   loop0 10.1.0.1/24 (BGP)                                   loop0 10.2.0.1/24
#   loop1 10.11.0.1/24 (OSPF)                                 loop1 10.12.0.1/24
#   tunnel 10.255.0.1/30 ===================================== 10.255.0.2/30
#   host-a-u 192.0.2.1/30 ------------ veth ----------------- host-b-u 192.0.2.2/30
#            (table 0, or table 10 in the VRF rows)
#
# Per tunnel type (wg, ipip, gre, ipsec = IPIP protected by two static ESP SAs)
# the tunnel is paired to Linux with "lcp create ... tun", and FRR on each end
# runs eBGP (AS 4200000001/2) with BFD between the tunnel addresses and OSPF
# (point-to-point, with BFD) on the tunnel. BGP carries loop0's prefix and
# OSPF loop1's, so each protocol's route is a different prefix and the
# traffic check can tell which one the dataplane is using.
#
# What "up" means here, row by row: the adjacency as FRR reports it, the route
# in VPP's FIB (via linux_nl, which is the only way a protocol's route reaches
# the dataplane), and a ping between the two loops SENT BY VPP. A session that
# FRR calls Established while the dataplane drops the traffic is not a pass.
set -u
mkdir -p /run/vpp /vpp_plugins
. /src/lab/sdwan-boxes.inc
TYPES=${*:-wg ipip gre ipsec}
apt-get install -y -qq vpp-crypto-engines=26.06-release >/dev/null 2>&1
apt-get install -y -qq --no-install-recommends wireguard-tools >/dev/null 2>&1
dpkg -s vpp-crypto-engines >/dev/null 2>&1 || { echo "vpp-crypto-engines did not install"; exit 1; }
SD_EXTRA_CONF="linux-cp { lcp-sync }"
PLUGINS="plugin linux_cp_plugin.so { enable }
  plugin linux_nl_plugin.so { enable }
  plugin af_packet_plugin.so { enable }
  plugin bpa_plugin.so { disable }"
K=0123456789abcdef0123456789abcdef0123456789abcdef0123456789abcdef
echo "=== conditions ==="
echo "  VPP $(dpkg-query -W -f='${Version}' vpp), FRR $(dpkg-query -W -f='${Version}' frr)"
echo "  load average at start: $(cat /proc/loadavg)"

frr_down() {
  for d in bfdd ospfd bgpd staticd mgmtd zebra; do
    for p in $(pgrep -x "$d"); do kill "$p" 2>/dev/null; done
  done
  sleep 1
}

# boxes <underlay table>: two dataplanes, the veth, two loops each.
boxes() {
  frr_down; sd_down
  sd_box a 2 "$PLUGINS"
  sd_box b 4 "$PLUGINS"
  ip link add a-u type veth peer name b-u
  ip link set a-u netns a; ip link set b-u netns b
  for x in a b; do
    ip netns exec $x ip link set $x-u up
    vb $x create host-interface name $x-u >/dev/null
    if [ "$1" != 0 ]; then
      vb $x ip table add "$1"
      vb $x set interface ip table host-$x-u "$1"
    fi
    vb $x set interface state host-$x-u up
  done
  vb a set interface ip address host-a-u 192.0.2.1/30
  vb b set interface ip address host-b-u 192.0.2.2/30
  for x in a b; do
    n=1; [ $x = b ] && n=2
    vb $x create loopback interface >/dev/null
    vb $x create loopback interface >/dev/null
    vb $x set interface state loop0 up; vb $x set interface state loop1 up
    # Paired FIRST and addressed after: lcp-sync copies an address that is
    # added to a paired interface, and measured, one that was there before
    # the pairing never reached Linux (lo0 had only its fe80::).
    vb $x lcp create loop0 host-if lo0 >/dev/null
    vb $x lcp create loop1 host-if lo1 >/dev/null
    vb $x set interface ip address loop0 10.$n.0.1/24
    vb $x set interface ip address loop1 10.1$n.0.1/24
  done
}

# tunnel <type> <underlay table>: tunnel "tun" in VPP, paired as Linux "tun0".
tunnel() {
  OT=""; [ "$2" != 0 ] && OT="outer-table-id $2"
  for x in a b; do
    if [ $x = a ]; then S=192.0.2.1; D=192.0.2.2; IP=10.255.0.1; P=10.255.0.2; O=10; I=20
    else S=192.0.2.2; D=192.0.2.1; IP=10.255.0.2; P=10.255.0.1; O=20; I=10; fi
    case "$1" in
      wg)
        # VPP's WireGuard has no outer-table option on create; in the VRF rows
        # the source address simply lives in table 10, and that is the test.
        eval "K_$x=\$(wg genkey)"
        TUN=$(vb $x wireguard create listen-port 51820 private-key "$(eval echo \$K_$x)" src $S)
        ;;
      ipip)  TUN=$(vb $x create ipip tunnel src $S dst $D $OT) ;;
      gre)   TUN=$(vb $x create gre tunnel src $S dst $D $OT) ;;
      ipsec)
        TUN=$(vb $x create ipip tunnel src $S dst $D $OT)
        vb $x ipsec sa add 10 spi 1010 esp crypto-alg aes-gcm-256 crypto-key $K salt 0x11223344
        vb $x ipsec sa add 20 spi 1020 esp crypto-alg aes-gcm-256 crypto-key $K salt 0x55667788
        vb $x ipsec tunnel protect "$TUN" sa-out $O sa-in $I
        ;;
    esac
    TUN=$(echo "$TUN" | tr -d ' ')
    vb $x set interface state "$TUN" up
    r=$(vb $x lcp create "$TUN" host-if tun0 tun)
    [ -n "$r" ] && echo "    $x: lcp create $TUN tun: $r"
    vb $x set interface ip address "$TUN" $IP/30
  done
  if [ "$1" = wg ]; then
    PA=$(echo "$K_a" | wg pubkey); PB=$(echo "$K_b" | wg pubkey)
    vb a wireguard peer add "$TUN" public-key "$PB" endpoint 192.0.2.2 allowed-ip 0.0.0.0/0 dst-port 51820 persistent-keepalive 5 >/dev/null
    vb b wireguard peer add "$TUN" public-key "$PA" endpoint 192.0.2.1 allowed-ip 0.0.0.0/0 dst-port 51820 persistent-keepalive 5 >/dev/null
    # lab/sdwan-engines.sh measured that wg0's connected /30 blackholes: only
    # a route via the peer reaches its midchain adjacency. Added in VPP here,
    # because that is what a product would have to add for the session's own
    # next hop; whatever FRR learns arrives "via 10.255.0.x" anyway.
    vb a ip route add 10.255.0.2/32 via 10.255.0.2 "$TUN"
    vb b ip route add 10.255.0.1/32 via 10.255.0.1 "$TUN"
  fi
  T=$TUN
}

frr_up() {
  for x in a b; do
    n=1; [ $x = b ] && n=2
    mkdir -p /etc/frr/$x /var/run/frr/$x
    : > /etc/frr/$x/vtysh.conf
    printf 'hostname %s\n' $x > /etc/frr/$x/zebra.conf
    printf 'hostname %s\n' $x > /etc/frr/$x/bfdd.conf
    P=10.255.0.2; [ $x = b ] && P=10.255.0.1
    cat > /etc/frr/$x/bgpd.conf <<CONF
hostname $x
router bgp 420000000$n
 bgp router-id 10.$n.0.1
 no bgp ebgp-requires-policy
 no bgp network import-check
 neighbor $P remote-as external
 neighbor $P bfd
 neighbor $P timers 3 9
 address-family ipv4 unicast
  network 10.$n.0.0/24
 exit-address-family
CONF
    cat > /etc/frr/$x/ospfd.conf <<CONF
hostname $x
interface tun0
 ip ospf network ${OSPF_NET:-point-to-point}
 ip ospf hello-interval 1
 ip ospf dead-interval 4
 ip ospf bfd
interface lo1
 ip ospf passive
router ospf
 ospf router-id 10.$n.0.1
 $( [ -n "${OSPF_NBR:-}" ] && echo "neighbor $P" )
 network 10.255.0.0/30 area 0
 network 10.1$n.0.0/24 area 0
CONF
    chown -R frr:frr /etc/frr/$x /var/run/frr/$x
    for d in zebra mgmtd staticd bgpd ospfd bfdd; do
      if [ -f /etc/frr/$x/$d.conf ]; then
        ip netns exec $x /usr/lib/frr/$d -d -N $x -A 127.0.0.1 -f /etc/frr/$x/$d.conf 2>/dev/null
      else
        ip netns exec $x /usr/lib/frr/$d -d -N $x -A 127.0.0.1 2>/dev/null
      fi
    done
  done
}
vt() { _x=$1; shift; ip netns exec "$_x" vtysh -N "$_x" -c "$*" 2>&1; }

bgp_state() { vt a "show bgp neighbors 10.255.0.2 json" | python3 -c '
import json,sys
try: print(json.load(sys.stdin)["10.255.0.2"]["bgpState"])
except Exception: print("?")'; }
ospf_state() { vt a "show ip ospf neighbor json" | python3 -c '
import json,sys
try:
  d=json.load(sys.stdin)["neighbors"]; print(",".join(n[0].get("nbrState", n[0].get("state","?")) for n in d.values()) or "none")
except Exception: print("none")'; }
bfd_state() { vt a "show bfd peers json" | python3 -c '
import json,sys
try: print(",".join(p["status"] for p in json.load(sys.stdin)) or "none")
except Exception: print("none")'; }

ping_from_vpp() {  # <dst> <src interface>
  vb a ping "$1" source "$2" repeat 5 interval 0.2 | sed -n 's/.*Statistics: [0-9]* sent, \([0-9]*\) received.*/\1/p'
}

measure() {  # <type> <underlay table>
  label="$1, underlay table $2${OSPF_NET:+, ospf $OSPF_NET}"
  boxes "$2"
  tunnel "$1" "$2"
  sleep 2
  t=$(vb a ping 10.255.0.2 repeat 5 interval 0.2 | sed -n 's/.*Statistics: [0-9]* sent, \([0-9]*\) received.*/\1/p')
  lx=$(ip netns exec a ping -c 3 -i 0.2 -W 1 10.255.0.2 2>/dev/null | sed -n 's/.* \([0-9]*\) received.*/\1/p')
  frr_up
  # Up to 60 s for both protocols' routes to be in VPP's FIB through the
  # tunnel; the first version waited for the adjacencies only and pinged
  # before OSPF's route had arrived (2 of 5 answered).
  _n=0; tb=-; to=-
  while [ "$_n" -lt 60 ]; do
    [ "$tb" = - ] && vb a show ip fib 10.2.0.0/24 | grep -q "$T" && tb=$_n
    [ "$to" = - ] && vb a show ip fib 10.12.0.0/24 | grep -q "$T" && to=$_n
    [ "$tb" != - ] && [ "$to" != - ] && break
    sleep 1; _n=$((_n + 1))
  done
  bgp=$(bgp_state); ospf=$(ospf_state); bfd=$(bfd_state)
  rb=$(vb a show ip fib 10.2.0.0/24 | grep -c "$T")
  ro=$(vb a show ip fib 10.12.0.0/24 | grep -c "$T")
  pb=$(ping_from_vpp 10.2.0.1 loop0); po=$(ping_from_vpp 10.12.0.1 loop1)
  echo "  ROW $label: tunnel ping VPP ${t:-0}/5, Linux ${lx:-0}/3 | BGP $bgp, BFD $bfd, OSPF $ospf | route in VPP FIB after: bgp ${tb}s ospf ${to}s | traffic loop0->10.2.0.1 ${pb:-0}/5, loop1->10.12.0.1 ${po:-0}/5"
  if [ "${pb:-0}" != 5 ] || [ "${po:-0}" != 5 ] || [ "$bgp" != Established ]; then
    echo "    -- a's Linux side:"; ip netns exec a ip -br addr | sed 's/^/      /'
    ip netns exec a ip route | sed 's/^/      /'
    echo "    -- a's FIB for b's prefixes:"
    vb a show ip fib 10.2.0.0/24 | sed -n '1,6p' | sed 's/^/      /'
    vb a show ip fib 10.12.0.0/24 | sed -n '1,6p' | sed 's/^/      /'
    echo "    -- FRR a:"; vt a "show bgp summary" | tail -4 | sed 's/^/      /'
    vt a "show ip ospf interface tun0" | grep -E "State|Hello|Neighbor Count|Network Type" | sed 's/^/      /'
    echo "    -- errors:"
    for x in a b; do vb $x show errors | awk 'NR>1 && $1+0>0' | sed "s/^/      $x: /"; done
    vb a show lcp | sed 's/^/      /'
  fi
}

for typ in $TYPES; do
  echo
  echo "=========== $typ ==========="
  measure "$typ" 0
  measure "$typ" 10
  if [ "$typ" = wg ]; then
    # OSPF's hellos go to 224.0.0.5, and a WireGuard peer is chosen by
    # allowed-ips: a multicast destination has no peer. Unicast hellos to a
    # configured neighbour are the variant that could still work.
    OSPF_NET="point-to-multipoint non-broadcast"; OSPF_NBR=1
    measure wg 0
    unset OSPF_NET OSPF_NBR
  fi
done
echo
echo "  load average at end: $(cat /proc/loadavg)"
frr_down; sd_down
echo "MEASURE DONE"
