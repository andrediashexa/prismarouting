#!/bin/sh
# OFF-RED-AT-LEAST: 16
# (the off run of 2026-12-01: the same four sites with no import or export
# policy and `no bgp ebgp-requires-policy`, so the third-party branch's WAN
# prefix and default, the tunnel subnets and the ISP's routes cross into the
# overlay and the overlay's LANs reach the ISP - the eight leak checks red in
# both rounds. 21 went red: also the backup's prepended path, and the cut
# tunnel, which took 3496 ms with branches acting as transit)
# SD-WAN (#629): two hubs and two branches, eBGP with BFD over the tunnels.
#
#   sh tools/lab.sh sdwan-hubs       -> LAB PASSED
#   sh tools/lab.sh sdwan-hubs off   -> LAB FAILED: no anti-leak policy
#
#   netns w: a bridge (the WAN, 192.0.2.0/24) and the ISP, a plain FRR,
#            AS 64500, 192.0.2.254, sending a default and 203.0.113.0/24
#   ha  hub A, Prisma, AS 4200000001, WAN 192.0.2.1 in table 0 with an eBGP
#       session to the ISP; loop0 10.1.0.1/24
#         tun0 gre  -> b1  10.255.1.1/30     tun1 gre  -> b2  10.255.1.5/30
#         bgp listen range 10.255.1.0/24 peer-group SPOKES
#   hb  hub B, Prisma, AS 4200000002, WAN 192.0.2.2 in vrf 10 (the tunnels'
#       `tunnel underlay vrf 10`); loop0 10.2.0.1/24; announces with its AS
#       prepended, so both branches prefer hub A
#         tun0 gre  -> b1  10.255.2.1/30     tun1 ipip -> b2  10.255.2.5/30
#         bgp listen range 10.255.2.0/24 peer-group SPOKES
#   b1  branch 1, Prisma, AS 4200000011, WAN 192.0.2.11 in vrf 10; LAN
#       loop0 10.11.0.1/24; tun0 gre to hub A, tun1 gre to hub B
#   b2  branch 2, NOT a Prisma: Linux GRE and IPIP and a plain FRR, AS
#       4200000012, WAN 192.0.2.12; LAN dummy 10.12.0.1/24. It is written to
#       leak, as a third party may: `redistribute connected` (its WAN, its
#       tunnel subnets) and a default route to both hubs
#
# Every Prisma box is configured AT ITS VTY: tunnels, addresses, the policy
# under policy-options, BGP with the listen range on the hubs. The hubs name
# no branch: each branch's session is accepted from the range.
#
# What is asserted: each hub accepts both branches as dynamic neighbours,
# limited by `bgp listen limit` (hub B starts at 1); BFD up on every
# session; branch-to-branch traffic crosses hub A (the route's next hop, the
# AS path, and hub A's tunnel counters); nothing leaks between the overlay
# and the underlay in either direction; a tunnel cut and a dead hub move the
# traffic by BFD, with the outage measured from a 100-a-second ping; save,
# every Prisma stopped and loaded again; a listen range removed and rolled
# back.
MODE=${1:-on}
set -u
. /src/lab/lib.sh
. /src/lab/verdict.sh
mkdir -p /run/vpp /vpp_plugins /etc/prisma-routing
(cd /src/.build-vpp && ninja >/dev/null 2>&1) || {
  mkdir -p /src/.build-vpp && cd /src/.build-vpp && cmake -G Ninja /src >/dev/null && ninja >/dev/null
}
cd /src
use_binary_api

PRISMAS="ha hb b1"
# ------------------------------------------------------------ the boxes
# The arrangement lab/tunnel.sh uses, for three Prisma boxes: each a VPP in
# its own namespace with its own runtime directory, API segment and sockets,
# and a prismash reaching that VPP and that FRR and no other.
startup_for() {   # <box> -> the path of the generated file
  mkdir -p "/run/vpp/$1"
  sed -e "s#cli-listen /run/vpp/cli.sock#runtime-dir /run/vpp/$1\n  cli-listen /run/vpp/$1/cli.sock#" \
      -e "s#^api-segment {#api-segment {\n  prefix hx$1#" \
      "$(startup_conf lcp)" > "/tmp/startup-$1.conf"
  printf 'socksvr { socket-name /run/vpp/%s/api.sock }\n' "$1" >> "/tmp/startup-$1.conf"
  printf 'statseg { socket-name /run/vpp/%s/stats.sock }\n' "$1" >> "/tmp/startup-$1.conf"
  echo "/tmp/startup-$1.conf"
}
vb() {  # <box> <vppctl arguments...>
  _b=$1; shift
  vppctl -s "/run/vpp/$_b/cli.sock" "$@" | tr -d '\r'
}
mac_of() { case $1 in ha) echo 01;; hb) echo 02;; b1) echo 11;; esac; }
start_vpp() {  # <box>
  _conf=$(startup_for "$1")
  ip netns exec "$1" vpp -c "$_conf" > "/tmp/vpp-$1.log" 2>&1 &
  echo $! > "/run/vpp/$1/vpp.pid"
  _n=0
  until vppctl -s "/run/vpp/$1/cli.sock" show version >/dev/null 2>&1 \
        || [ "$_n" -ge 30 ]; do sleep 1; _n=$((_n + 1)); done
  vppctl -s "/run/vpp/$1/cli.sock" show version >/dev/null 2>&1 || {
    echo "VPP did not start"; tail -20 "/tmp/vpp-$1.log"; exit 1; }
  # A fixed MAC, as a card has (lab/tunnel.sh measured why).
  vb "$1" create host-interface name "$1-u" hw-addr "02:00:00:00:0a:$(mac_of "$1")" >/dev/null
  vb "$1" set interface state "host-$1-u" up
}
stop_vpp() {  # <box>, by the pid start_vpp recorded
  _p=$(cat "/run/vpp/$1/vpp.pid" 2>/dev/null)
  [ -n "$_p" ] && kill "$_p" 2>/dev/null
  _n=0
  while [ -n "$_p" ] && kill -0 "$_p" 2>/dev/null && [ "$_n" -lt 20 ]; do
    sleep 1; _n=$((_n + 1))
  done
  [ -n "$_p" ] && kill -0 "$_p" 2>/dev/null && { kill -9 "$_p"; sleep 1; }
  rm -f "/run/vpp/$1/cli.sock" "/run/vpp/$1/api.sock" "/run/vpp/$1/vpp.pid" "/dev/shm/hx$1-"*
}
FRR_DAEMONS="zebra mgmtd staticd bgpd bfdd"
start_frr_box() {  # <box>
  mkdir -p "/etc/frr/$1" "/var/run/frr/$1"
  : > "/etc/frr/$1/vtysh.conf"
  for _d in $FRR_DAEMONS; do printf 'hostname %s\n' "$1" > "/etc/frr/$1/$_d.conf"; done
  chown -R frr:frr "/etc/frr/$1" "/var/run/frr/$1"
  for _d in $FRR_DAEMONS; do
    ip netns exec "$1" "/usr/lib/frr/$_d" -d -N "$1" -A 127.0.0.1 \
      -f "/etc/frr/$1/$_d.conf" 2>/dev/null
  done
  _n=0
  until [ -S "/var/run/frr/$1/mgmtd_fe.sock" ] || [ "$_n" -ge 10 ]; do
    sleep 1; _n=$((_n + 1))
  done
}
stop_frr_box() {  # <box>, by each daemon's pid file
  for _d in $FRR_DAEMONS; do
    [ -f "/var/run/frr/$1/$_d.pid" ] && kill "$(cat "/var/run/frr/$1/$_d.pid")" 2>/dev/null
  done
  sleep 2
  rm -f /var/run/frr/"$1"/*.pid
}
seams() {  # <box>
  cat > "/usr/local/bin/vppctl-$1" <<EOF
#!/bin/sh
exec vppctl -s /run/vpp/$1/cli.sock "\$@"
EOF
  cat > "/usr/local/bin/vat2-$1" <<EOF
#!/bin/sh
exec vat2 -s hx$1 "\$@"
EOF
  cat > "/usr/local/bin/vtysh-$1" <<EOF
#!/bin/sh
exec vtysh -N $1 "\$@"
EOF
  cat > "/usr/local/bin/frr-reload-$1.py" <<EOF
import runpy, sys
sys.argv = ["/usr/lib/frr/frr-reload.py", "--pathspace", "$1"] + sys.argv[1:]
runpy.run_path("/usr/lib/frr/frr-reload.py", run_name="__main__")
EOF
  chmod +x "/usr/local/bin/vppctl-$1" "/usr/local/bin/vat2-$1" "/usr/local/bin/vtysh-$1"
  mkdir -p "/etc/prisma-routing/$1/rollback" "/run/prisma-routing/$1"
}
hx() {  # <box> <prismash arguments...>
  _b=$1; shift
  _e=/etc/prisma-routing/$_b
  env VPPCTL="/usr/local/bin/vppctl-$_b" VAT2="/usr/local/bin/vat2-$_b" \
      PRISMA_API_SEGMENT="/dev/shm/hx$_b-global_vm" \
      PRISMA_API_SOCKET="/run/vpp/$_b/api.sock" \
      VTYSH="/usr/local/bin/vtysh-$_b" FRR_RELOAD="/usr/local/bin/frr-reload-$_b.py" \
      PRISMA_CONFIG="$_e/prisma-routing.conf" PRISMA_ROLLBACK="$_e/rollback" \
      PRISMA_CONFIRM="$_e/confirm-pending" PRISMA_CONFIG_STATE="$_e/config-state" \
      PRISMA_STATIC_DESC="$_e/static-route-descriptions" \
      PRISMA_LIST_DESC="$_e/prefix-list-descriptions" \
      PRISMA_PEER_CONFIG="$_e/peer.conf" PRISMA_POLICY_PATH="$_e/policy-options" \
      PRISMA_CONFIG_PENDING="/run/prisma-routing/$_b/config-pending.json" \
    ip netns exec "$_b" python3 /src/src/prismash/prismash.py "$@"
}
vt() { _b=$1; shift; ip netns exec "$_b" vtysh -N "$_b" -c "$*" 2>/dev/null; }

# ------------------------------------------------------------ the WAN
ip netns add w; ip netns exec w ip link set lo up
ip netns exec w ip link add br0 type bridge
ip netns exec w ip addr add 192.0.2.254/24 dev br0
ip netns exec w ip link set br0 up
ip netns exec w ip link add inet0 type dummy
ip netns exec w ip addr add 203.0.113.1/24 dev inet0
ip netns exec w ip link set inet0 up
for x in ha hb b1 b2; do
  ip netns add "$x"; ip netns exec "$x" ip link set lo up
  ip link add "$x-u" type veth peer name "w-$x"
  ip link set "$x-u" netns "$x"; ip link set "w-$x" netns w
  ip netns exec w ip link set "w-$x" master br0
  ip netns exec w ip link set "w-$x" up
  ip netns exec "$x" ip link set "$x-u" up
done
for x in $PRISMAS; do seams "$x"; start_vpp "$x"; start_frr_box "$x"; done
for x in w b2; do start_frr_box "$x"; done
echo "  VPP $(dpkg-query -W -f='${Version}' vpp), FRR $(dpkg-query -W -f='${Version}' frr)"

# ------------------------------------------------------------ the ISP
vt w "configure terminal
router bgp 64500
 bgp router-id 192.0.2.254
 no bgp ebgp-requires-policy
 neighbor 192.0.2.1 remote-as 4200000001
 address-family ipv4 unicast
  network 203.0.113.0/24
  neighbor 192.0.2.1 default-originate
 exit-address-family
exit" >/dev/null

# ------------------------------------------------------------ branch 2: not a Prisma
# Linux tunnels and a plain FRR, configured as a third party might, leaks
# and all: every connected network and a default route to both hubs.
ip netns exec b2 ip addr add 192.0.2.12/24 dev b2-u
ip netns exec b2 ip link add gre-a type gre local 192.0.2.12 remote 192.0.2.1 ttl 64
ip netns exec b2 ip addr add 10.255.1.6/30 dev gre-a
ip netns exec b2 ip link set gre-a mtu 1400 up
ip netns exec b2 ip link add ipip-b type ipip local 192.0.2.12 remote 192.0.2.2 ttl 64
ip netns exec b2 ip addr add 10.255.2.6/30 dev ipip-b
ip netns exec b2 ip link set ipip-b mtu 1400 up
ip netns exec b2 ip link add lan0 type dummy
ip netns exec b2 ip addr add 10.12.0.1/24 dev lan0
ip netns exec b2 ip link set lan0 up
ip netns exec b2 sysctl -qw net.ipv4.ip_forward=1
# Linux leaves the inner TCP and UDP checksums to an offload the veth never
# does, and VPP checks them where the packet is for itself: measured on the
# first run, hub A's ip4-local counted 301 "bad tcp checksum" and 575 "bad
# udp checksum", and BGP and BFD to branch 2 never came up while its pings
# crossed. A router's NIC computes them; here they are turned off with
# SIOCETHTOOL ETHTOOL_STXCSUM, since the image has no ethtool.
ip netns exec b2 python3 - gre-a ipip-b b2-u <<'PY'
import array, fcntl, socket, struct, sys
for name in sys.argv[1:]:
    ev = array.array("I", [0x17, 0])
    fcntl.ioctl(socket.socket(), 0x8946,
                struct.pack("16sP", name.encode(), ev.buffer_info()[0]))
PY
vt b2 "configure terminal
router bgp 4200000012
 bgp router-id 10.12.0.1
 no bgp ebgp-requires-policy
 neighbor 10.255.1.5 remote-as external
 neighbor 10.255.1.5 bfd
 neighbor 10.255.1.5 timers 3 9
 neighbor 10.255.1.5 timers connect 5
 neighbor 10.255.2.5 remote-as external
 neighbor 10.255.2.5 bfd
 neighbor 10.255.2.5 timers 3 9
 neighbor 10.255.2.5 timers connect 5
 address-family ipv4 unicast
  redistribute connected
  neighbor 10.255.1.5 default-originate
  neighbor 10.255.2.5 default-originate
 exit-address-family
exit" >/dev/null

# ------------------------------------------------------------ the Prisma boxes
# The anti-leak policy, the same on every Prisma box, as docs/sdwan.md gives
# it. MODE=off types none of it, and lets eBGP exchange without a policy.
policy() {  # <box> -> prismash -c arguments, one per line
  _prep=""; _own=""; _asp=""
  [ "$1" = hb ] && _prep="set as-path-prepend 4200000002"
  # A branch exports its own routes only, never what one hub taught it: the
  # first run, without this, had hub A holding hub B's LAN through branch 1
  # (path 4200000011 4200000002) - a branch as transit between the hubs.
  [ "$1" = b1 ] && { _own="from as-path LOCAL"; _asp="as-path LOCAL ^\$"; }
  cat <<EOF
policy-options
${_asp}
prefix-list UNDERLAY
0.0.0.0/0
192.0.2.0/24
exit
policy-statement OVERLAY-IN
term underlay
from prefix-list UNDERLAY
then reject
exit
term tunnels
from route-filter 10.255.0.0/16 orlonger
then reject
exit
term lans
from route-filter 10.0.0.0/8 upto /24
then accept
exit
default-action reject
exit
policy-statement OVERLAY-OUT
term tunnels
from route-filter 10.255.0.0/16 orlonger
then reject
exit
term lans
from route-filter 10.0.0.0/8 upto /24
${_own}
${_prep}
then accept
exit
default-action reject
exit
policy-statement UNDERLAY-IN
term overlay
from route-filter 10.0.0.0/8 orlonger
then reject
exit
default-action accept
exit
policy-statement UNDERLAY-OUT
term overlay
from route-filter 10.0.0.0/8 orlonger
then reject
exit
default-action reject
exit
exit
EOF
}
hub_lines() {  # <box> <n> <underlay: 0 or 10>
  _b=$1; n=$2; ul=$3
  if [ "$ul" = 10 ]; then V="vrf 10"; U="tunnel underlay vrf 10"; else V="description wan"; U="description gre"; fi
  M2=gre; [ "$_b" = hb ] && M2=ipip
  LIM=10; [ "$_b" = hb ] && LIM=1
  cat <<EOF
interface host-$_b-u
$V
ipv4 address 192.0.2.$n/24
exit
interface loop0
ipv4 address 10.$n.0.1/24
no shutdown
exit
interface tun0
tunnel mode gre
tunnel source 192.0.2.$n
tunnel destination 192.0.2.11
$U
ipv4 address 10.255.$n.1/30
mtu 1400
exit
interface tun1
tunnel mode $M2
tunnel source 192.0.2.$n
tunnel destination 192.0.2.12
$U
ipv4 address 10.255.$n.5/30
mtu 1400
exit
EOF
  [ "$MODE" != off ] && policy "$_b"
  cat <<EOF
router bgp 420000000$n
bgp router-id 10.$n.0.1
neighbor SPOKES peer-group
neighbor SPOKES remote-as external
neighbor SPOKES bfd
neighbor SPOKES timers 3 9
bgp listen range 10.255.$n.0/24 peer-group SPOKES
bgp listen limit $LIM
EOF
  [ "$MODE" = off ] && echo "no bgp ebgp-requires-policy"
  [ "$_b" = ha ] && cat <<EOF
neighbor 192.0.2.254 remote-as 64500
neighbor 192.0.2.254 description isp
EOF
  echo "address-family ipv4 unicast"
  echo "network 10.$n.0.0/24"
  echo "neighbor SPOKES maximum-prefix 100"
  [ "$_b" = ha ] && echo "neighbor 192.0.2.254 maximum-prefix 1000"
  if [ "$MODE" != off ]; then
    echo "neighbor SPOKES import OVERLAY-IN"
    echo "neighbor SPOKES export OVERLAY-OUT"
    if [ "$_b" = ha ]; then
      echo "neighbor 192.0.2.254 import UNDERLAY-IN"
      echo "neighbor 192.0.2.254 export UNDERLAY-OUT"
    fi
  fi
  echo exit; echo exit
}
branch_lines() {
  cat <<EOF
interface host-b1-u
vrf 10
ipv4 address 192.0.2.11/24
exit
interface loop0
ipv4 address 10.11.0.1/24
no shutdown
exit
interface tun0
tunnel mode gre
tunnel source 192.0.2.11
tunnel destination 192.0.2.1
tunnel underlay vrf 10
ipv4 address 10.255.1.2/30
mtu 1400
exit
interface tun1
tunnel mode gre
tunnel source 192.0.2.11
tunnel destination 192.0.2.2
tunnel underlay vrf 10
ipv4 address 10.255.2.2/30
mtu 1400
exit
EOF
  [ "$MODE" != off ] && policy b1
  cat <<EOF
router bgp 4200000011
bgp router-id 10.11.0.1
neighbor HUBS peer-group
neighbor HUBS remote-as external
neighbor HUBS bfd
neighbor HUBS timers 3 9
neighbor HUBS timers connect 5
neighbor 10.255.1.1 peer-group HUBS
neighbor 10.255.2.1 peer-group HUBS
EOF
  [ "$MODE" = off ] && echo "no bgp ebgp-requires-policy"
  echo "address-family ipv4 unicast"
  echo "network 10.11.0.0/24"
  echo "neighbor HUBS maximum-prefix 100"
  if [ "$MODE" != off ]; then
    echo "neighbor HUBS import OVERLAY-IN"
    echo "neighbor HUBS export OVERLAY-OUT"
  fi
  echo exit; echo exit
}
type_at() {  # <box> <file of lines>: typed at the VTY, then commit
  _args=$(mktemp)
  { echo configure; cat "$2"; echo "commit check"; echo commit; } > "$_args"
  _b=$1
  # One -c per line, as an operator types them.
  python3 - "$_args" "$_b" <<'PY' > "$_args.sh"
import shlex, sys
lines = [l.rstrip("\n") for l in open(sys.argv[1]) if l.strip()]
print("hx " + sys.argv[2] + " " + " ".join("-c " + shlex.quote(l) for l in lines))
PY
  . "$_args.sh" 2>&1
  rm -f "$_args" "$_args.sh"
}

echo
echo "=========== the configuration, typed at each Prisma's VTY ($MODE) ==========="
hub_lines ha 1 0 > /tmp/cfg-ha; hub_lines hb 2 10 > /tmp/cfg-hb; branch_lines > /tmp/cfg-b1
CFG_HA=$(type_at ha /tmp/cfg-ha); CFG_HB=$(type_at hb /tmp/cfg-hb); CFG_B1=$(type_at b1 /tmp/cfg-b1)
for x in HA HB B1; do
  eval "_c=\$CFG_$x"
  printf '%s\n' "$_c" | grep -v '^ \{4\}' | tail -6 | sed "s/^/  $x: /"
done
expect_in "hub A commits it" "commit complete" "$CFG_HA"
expect_in "hub B commits it" "commit complete" "$CFG_HB"
expect_in "branch 1 commits it" "commit complete" "$CFG_B1"
RC=$(hx ha -c "show running-config" 2>&1)
expect_in "hub A's running configuration reads the range back from FRR" \
  "bgp listen range 10.255.1.0/24 peer-group SPOKES" "$RC"
expect_in "and the limit" "bgp listen limit 10" "$RC"

# ------------------------------------------------------------ helpers
bgp_state() {  # <box> <neighbour>
  vt "$1" "show bgp neighbors $2 json" | python3 -c '
import json, sys
try: print(json.load(sys.stdin)[sys.argv[1]]["bgpState"])
except Exception: print("none")' "$2"; }
est() { [ "$(bgp_state "$1" "$2")" = Established ]; }
dyn_est() {  # <hub> -> how many dynamic sessions are Established
  vt "$1" "show bgp ipv4 unicast summary json" | python3 -c '
import json, sys
try: p = json.load(sys.stdin).get("peers", {})
except Exception: p = {}
print(sum(1 for v in p.values() if v.get("dynamicPeer") and v.get("state") == "Established"))'; }
dyn_is() { [ "$(dyn_est "$1")" = "$2" ]; }
bfd_up() { vt "$1" "show bfd peer $2 json" | grep -q '"status":"up"'; }
bfd_down() { vt "$1" "show bfd peer $2 json" | grep -q '"status":"down"'; }
wait_for() {  # <seconds> <cmd...>
  _s=$1; shift; _n=0
  until "$@" || [ "$_n" -ge "$_s" ]; do sleep 1; _n=$((_n + 1)); done
  "$@"
}
bgp_prefixes() {  # <box> -> the IPv4 prefixes in its BGP table, one per line
  vt "$1" "show bgp ipv4 unicast json" | python3 -c '
import json, sys
try: print("\n".join(sorted(json.load(sys.stdin).get("routes", {}))))
except Exception: pass'; }
aspath_of() {  # <box> <prefix> -> the best path's AS path
  vt "$1" "show bgp ipv4 unicast $2 json" | python3 -c '
import json, sys
try:
    for p in json.load(sys.stdin).get("paths", []):
        if p.get("bestpath", {}).get("overall"):
            print(p.get("aspath", {}).get("string", "")); break
except Exception: pass'; }
tun_counter() {  # <box> <tun> <rx|tx> -> packets
  vb "$1" show interface "$2" | sed -n "s/.*$3 packets *\([0-9]*\).*/\1/p" | head -1; }
pings() {  # <box> <destination> <source interface> -> answered of 5, sent by VPP
  vb "$1" ping "$2" source "$3" repeat 5 interval 0.2 \
    | sed -n 's/.*Statistics: [0-9]* sent, \([0-9]*\) received.*/\1/p'; }
lan_ping() {  # -> answered of 5, branch 2's LAN to branch 1's
  ip netns exec b2 ping -n -q -c 5 -i 0.2 -W 1 -I 10.12.0.1 10.11.0.1 \
    | sed -n 's/.* \([0-9]*\) received.*/\1/p'; }

all_up() {  # <label>
  echo
  echo "=========== the overlay up: $1 ==========="
  wait_for 90 est b1 10.255.1.1; wait_for 30 est b1 10.255.2.1
  wait_for 60 est b2 10.255.1.5; wait_for 60 est b2 10.255.2.5
  wait_for 30 dyn_is ha 2; wait_for 30 dyn_is hb 2
  expect "$1: branch 1 Established with hub A ($(bgp_state b1 10.255.1.1))" est b1 10.255.1.1
  expect "$1: branch 1 Established with hub B ($(bgp_state b1 10.255.2.1))" est b1 10.255.2.1
  expect "$1: branch 2 (plain FRR) Established with hub A" est b2 10.255.1.5
  expect "$1: branch 2 Established with hub B" est b2 10.255.2.5
  expect "$1: hub A holds both as dynamic neighbours ($(dyn_est ha))" dyn_is ha 2
  expect "$1: hub B holds both as dynamic neighbours ($(dyn_est hb))" dyn_is hb 2
  wait_for 20 bfd_up ha 10.255.1.2; wait_for 20 bfd_up hb 10.255.2.6
  for p in "ha 10.255.1.2" "ha 10.255.1.6" "hb 10.255.2.2" "hb 10.255.2.6" \
           "b1 10.255.1.1" "b1 10.255.2.1" "b2 10.255.1.5" "b2 10.255.2.5"; do
    # shellcheck disable=SC2086
    # Each waited for: a session hub B's limit had just let in came up
    # with BFD still in Init, measured on the second run.
    wait_for 20 bfd_up $p
    # shellcheck disable=SC2086
    expect "$1: BFD up, $p" bfd_up $p
  done
  wait_for 30 sh -c "vppctl -s /run/vpp/b1/cli.sock show ip fib 10.12.0.0/24 | grep -q tun0"
  F12=$(vb b1 show ip fib 10.12.0.0/24)
  expect_in "$1: branch 1's dataplane reaches branch 2's LAN via hub A's tunnel" \
    "tun0" "$F12"
  echo "$F12" | grep -q tun0 || echo "$F12" | sed 's/^/      b1: /'
  vt b1 "show bgp ipv4 unicast 10.12.0.0/24" | grep -q tun0 2>/dev/null || \
    vt b1 "show bgp ipv4 unicast 10.12.0.0/24" | sed 's/^/      b1 bgp: /' | head -20
  PL=$(lan_ping); PV=$(pings b1 10.12.0.1 loop0)
  expect "$1: branch 2's LAN to branch 1's (${PL:-0}/5)" test "${PL:-0}" = 5
  expect "$1: and branch 1's dataplane to branch 2's LAN (${PV:-0}/5)" test "${PV:-0}" = 5
  if [ "${PL:-0}" != 5 ] || ! dyn_is ha 2; then
    for x in ha hb b1; do
      echo "    -- $x:"; vt "$x" "show bgp summary" | tail -8 | sed 's/^/      /'
      vb "$x" show ip fib 10.12.0.0/24 | sed -n '1,4p' | sed 's/^/      /'
    done
    ip netns exec b2 ip route | sed 's/^/      b2: /'
  fi
}

# ------------------------------------------------------------ the limit
echo
echo "=========== a hub takes no more branches than its limit ==========="
wait_for 90 est b1 10.255.1.1; wait_for 60 est b2 10.255.1.5
wait_for 30 dyn_is hb 1
sleep 15
SUM_HB=$(vt hb "show bgp summary")
echo "$SUM_HB" | tail -5 | sed 's/^/  hb: /'
expect "hub B, limit 1: one branch Established, the other refused ($(dyn_est hb))" dyn_is hb 1
expect_in "and FRR says the limit" "limit 1" "$SUM_HB"
LIM=$(hx hb -c configure -c "router bgp 4200000002" -c "bgp listen limit 10" \
        -c exit -c commit 2>&1)
expect_in "the limit raised to 10 commits" "commit complete" "$LIM"
all_up "after the commit"

# ------------------------------------------------------------ what the hub says
echo
echo "=========== what the hub says ==========="
SUMA=$(hx ha -c "show bgp summary" 2>&1); echo "$SUMA" | sed 's/^/  /'
expect_in "show bgp summary marks a session the range accepted" "*10.255.1.2" "$SUMA"
expect_in "with its private 4-byte ASN in its column" "4200000011 Established" "$SUMA"
expect_in "and counts them against the limit" \
  "* accepted from a listen range: 2 of at most 10" "$SUMA"
GRP=$(vt ha "show bgp peer-group SPOKES")
echo "$GRP" | sed 's/^/  ha: /'
expect_in "FRR lists the branches under the group" "10.255.1.6" "$GRP"

# ------------------------------------------------------------ through the hub
echo
echo "=========== branch to branch, through hub A ==========="
RT=$(ip netns exec b2 ip route get 10.11.0.1 from 10.12.0.1)
echo "  b2: $RT"
expect_in "branch 2's route to branch 1's LAN is via hub A's tunnel end" \
  "via 10.255.1.5 dev gre-a" "$RT"
AP2=$(aspath_of b2 10.11.0.0/24); AP1=$(aspath_of b1 10.12.0.0/24)
echo "  b2 -> 10.11.0.0/24: $AP2    b1 -> 10.12.0.0/24: $AP1"
expect "and its AS path is hub A then branch 1 ($AP2)" test "$AP2" = "4200000001 4200000011"
expect "branch 1's path to branch 2 is hub A then branch 2 ($AP1)" test "$AP1" = "4200000001 4200000012"
APB=$(vt b1 "show bgp ipv4 unicast 10.12.0.0/24 json" | grep -o '"string":"[0-9 ]*"' | tr '\n' ' ')
expect_in "and hub B's path is there too, prepended (the backup)" \
  "4200000002 4200000002 4200000012" "$APB"
RX0=$(tun_counter ha tun1 rx); TX0=$(tun_counter ha tun0 tx)
ip netns exec b2 ping -n -q -c 100 -i 0.01 -I 10.12.0.1 10.11.0.1 >/dev/null
RX1=$(tun_counter ha tun1 rx); TX1=$(tun_counter ha tun0 tx)
echo "  hub A tun1 rx $RX0 -> $RX1, tun0 tx $TX0 -> $TX1"
expect "hub A received the 100 pings from branch 2 ($((RX1 - RX0)))" test $((RX1 - RX0)) -ge 100
expect "and sent them on to branch 1 ($((TX1 - TX0)))" test $((TX1 - TX0)) -ge 100

# ------------------------------------------------------------ no leak
leaks() {  # <label>
  echo
  echo "=========== nothing crosses between overlay and underlay: $1 ==========="
  HA_P=$(bgp_prefixes ha); B1_P=$(bgp_prefixes b1); HB_P=$(bgp_prefixes hb)
  W_P=$(bgp_prefixes w)
  echo "  hub A's BGP table: $(echo $HA_P)"
  echo "  branch 1's:        $(echo $B1_P)"
  echo "  the ISP's:         $(echo $W_P)"
  expect "$1: hub A did not take branch 2's WAN prefix (192.0.2.0/24)" \
    sh -c "! echo '$HA_P' | grep -qx 192.0.2.0/24"
  expect "$1: nor its default route: hub A's default is the ISP's" \
    sh -c "vtysh -N ha -c 'show bgp ipv4 unicast 0.0.0.0/0 json' | grep -q '\"peerId\":\"192.0.2.254\"' && ! vtysh -N ha -c 'show bgp ipv4 unicast 0.0.0.0/0 json' | grep -q '\"peerId\":\"10.255'"
  expect "$1: nor a tunnel subnet" sh -c "! echo '$HA_P' | grep -q '^10.255'"
  expect "$1: hub B took none of them either" \
    sh -c "! echo '$HB_P' | grep -qE '^(0.0.0.0/0|192.0.2.0/24|10.255)'"
  expect "$1: branch 1 got no underlay route: no default, no WAN, no ISP prefix" \
    sh -c "! echo '$B1_P' | grep -qE '^(0.0.0.0/0|192.0.2.0/24|203.0.113.0/24|10.255)'"
  expect "$1: and so no default route in its dataplane" \
    sh -c "! vppctl -s /run/vpp/b1/cli.sock show ip fib 0.0.0.0/0 | grep -q tun"
  expect "$1: branch 2 got none from the hubs (its own default aside)" \
    sh -c "! ip netns exec b2 ip route | grep -qE '^(203.0.113.0/24|192.0.2.0/24 via)'"
  expect "$1: the ISP got no overlay prefix from hub A" \
    sh -c "! echo '$W_P' | grep -q '^10\\.'"
  expect "$1: hub B's underlay table (vrf 10) holds no overlay prefix" \
    sh -c "! vppctl -s /run/vpp/hb/cli.sock show ip fib table 10 | grep -qE '^10\\.(1|2|11|12)\\.0\\.0/24'"
  expect "$1: and branch 1's underlay table neither" \
    sh -c "! vppctl -s /run/vpp/b1/cli.sock show ip fib table 10 | grep -qE '^10\\.(1|2|11|12)\\.0\\.0/24'"
  expect "$1: while the overlay's LANs are all in branch 1's BGP" \
    sh -c "echo '$B1_P' | grep -qx 10.1.0.0/24 && echo '$B1_P' | grep -qx 10.2.0.0/24 && echo '$B1_P' | grep -qx 10.12.0.0/24"
}
leaks "after the commit"

# ------------------------------------------------------------ failover
# A ping at 100 a second from branch 2's LAN to branch 1's, for a fixed
# window; the cut happens 5 s in. The outage is the packets lost times the
# interval actually achieved (the window over the packets sent).
WINDOW=25
measure() {  # <label> <action...> -> sets OUT_MS
  _lbl=$1; shift
  ip netns exec b2 ping -n -q -i 0.01 -w "$WINDOW" -I 10.12.0.1 10.11.0.1 > /tmp/fo.txt 2>&1 &
  _pp=$!
  sleep 5
  "$@"
  wait "$_pp"
  _tx=$(sed -n 's/^\([0-9]*\) packets transmitted.*/\1/p' /tmp/fo.txt)
  _rx=$(sed -n 's/.* \([0-9]*\) received.*/\1/p' /tmp/fo.txt)
  OUT_MS=$(( (${_tx:-1} - ${_rx:-0}) * WINDOW * 1000 / ${_tx:-1} ))
  echo "  $_lbl: $_tx sent, $_rx answered: $((${_tx:-0} - ${_rx:-0})) lost, ${OUT_MS} ms without traffic"
}
cut_tunnel() {  # branch 1 <-> hub A, outer packets dropped on the WAN both ways
  ip netns exec w tc qdisc add dev w-b1 ingress
  ip netns exec w tc filter add dev w-b1 parent ffff: protocol ip prio 1 u32 \
    match ip src 192.0.2.11/32 match ip dst 192.0.2.1/32 action drop
  ip netns exec w tc qdisc add dev w-ha ingress
  ip netns exec w tc filter add dev w-ha parent ffff: protocol ip prio 1 u32 \
    match ip src 192.0.2.1/32 match ip dst 192.0.2.11/32 action drop
}
mend_tunnel() {
  ip netns exec w tc qdisc del dev w-b1 ingress
  ip netns exec w tc qdisc del dev w-ha ingress
}
kill_hub_a() { stop_vpp ha; stop_frr_box ha; }

echo
echo "=========== a tunnel cut: branch 1 to hub A ==========="
measure "tunnel cut" cut_tunnel
CUT_MS=$OUT_MS
expect "branch 1's BFD to hub A went down" bfd_down b1 10.255.1.1
FIB=$(vb b1 show ip fib 10.12.0.0/24)
expect_in "branch 1 now reaches branch 2 via hub B's tunnel" "tun1" "$FIB"
expect "the traffic moved in under 3 s, by BFD and not the 9 s hold time (${CUT_MS} ms)" \
  test "$CUT_MS" -lt 3000
mend_tunnel
all_up "the tunnel mended"

# ------------------------------------------------------------ save, and a dead hub
echo
echo "=========== saved on every Prisma ==========="
for x in $PRISMAS; do hx "$x" -c save 2>&1 | tail -1 | sed "s/^/  $x: /"; done
SAVED=$(cat /etc/prisma-routing/ha/prisma-routing.conf)
expect_in "hub A's saved file holds its listen range" \
  "bgp listen range 10.255.1.0/24 peer-group SPOKES" "$SAVED"

echo
echo "=========== a dead hub: hub A's dataplane and FRR stopped ==========="
measure "hub A dead" kill_hub_a
HUB_MS=$OUT_MS
wait_for 10 bfd_down b1 10.255.1.1
expect "branch 1's BFD to hub A went down" bfd_down b1 10.255.1.1
FIB=$(vb b1 show ip fib 10.12.0.0/24)
expect_in "branch 1 reaches branch 2 via hub B" "tun1" "$FIB"
RT=$(ip netns exec b2 ip route get 10.11.0.1 from 10.12.0.1)
expect_in "and branch 2 reaches branch 1 via hub B" "dev ipip-b" "$RT"
expect "the traffic moved to hub B in under 3 s (${HUB_MS} ms)" test "$HUB_MS" -lt 3000

echo
echo "=========== every Prisma stopped, started empty, and loaded ==========="
for x in hb b1; do stop_frr_box "$x"; stop_vpp "$x"; done
for x in $PRISMAS; do start_vpp "$x"; start_frr_box "$x"; done
expect "the restarted hub A has no tunnel until the file is loaded" \
  sh -c "! vppctl -s /run/vpp/ha/cli.sock show interface | grep -q '^tun0'"
for x in $PRISMAS; do
  LOAD=$(hx "$x" --load "/etc/prisma-routing/$x/prisma-routing.conf" 2>&1)
  echo "$LOAD" | tail -2 | sed "s/^/  $x load: /"
done
RC=$(vt ha "show running-config")
expect_in "hub A's FRR has the range again, from the saved file" \
  "bgp listen range 10.255.1.0/24 peer-group SPOKES" "$RC"
all_up "after save and restart"
leaks "after save and restart"

# ------------------------------------------------------------ rollback
echo
echo "=========== a range removed, and rolled back ==========="
RM=$(hx hb -c configure -c "router bgp 4200000002" \
        -c "no bgp listen range 10.255.2.0/24 peer-group SPOKES" -c exit -c commit 2>&1)
expect_in "the range's removal commits" "commit complete" "$RM"
wait_for 30 dyn_is hb 0
expect "hub B has no branch left ($(dyn_est hb))" dyn_is hb 0
RB=$(hx hb -c configure -c "rollback 1" -c commit 2>&1)
expect_in "rollback 1 commits" "commit complete" "$RB"
wait_for 60 dyn_is hb 2
expect "both branches are back on hub B ($(dyn_est hb))" dyn_is hb 2

# ------------------------------------------------------------ the prompt
echo
echo "=========== what the prompt refuses ==========="
BAD=$(hx ha -c configure -c "router bgp 4200000001" \
        -c "bgp listen range 10.9.9.1/24 peer-group SPOKES" -c exit \
        -c "commit check" 2>&1)
expect_said "a range with host bits is refused, naming the network FRR keeps" \
  "FRR keeps it as 10.9.9.0/24" "$BAD"
NOG=$(hx ha -c configure -c "router bgp 4200000001" -c "no neighbor SPOKES" 2>&1)
expect_said "a group a range names is not removed" \
  "a listen range names this peer-group" "$NOG"

echo
echo "  measured: a tunnel cut moved the traffic in ${CUT_MS} ms, a dead hub in ${HUB_MS} ms"
for x in $PRISMAS; do stop_frr_box "$x"; stop_vpp "$x"; done
for x in w b2; do stop_frr_box "$x"; done
verdict
