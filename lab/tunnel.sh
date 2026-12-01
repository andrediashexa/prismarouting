#!/bin/sh
# OFF-RED-AT-LEAST: 34
# (the off run of 2026-12-01: every routing, BFD and traffic check of both
# rounds, the screens that name the table, the clamp on the wire, the
# rollback and rebuild adjacencies, and the commit check's warning)
# Tunnels (#626): GRE and IPIP as interfaces of the product, on two boxes.
#
#   sh tools/lab.sh tunnel       -> LAB PASSED
#   sh tools/lab.sh tunnel off   -> LAB FAILED: the same two boxes with no
#                                   `tunnel underlay vrf 10`, so the outer
#                                   packets are routed in table 0, where the
#                                   WAN is not, and nothing crosses
#
#   netns a: VPP a, FRR a, prismash a          netns b: VPP b, FRR b, prismash b
#   loop0 10.1.0.1/24  (BGP's)                 loop0 10.2.0.1/24
#   loop1 10.11.0.1/24 (OSPF's)                loop1 10.12.0.1/24
#   tun0 gre   10.255.0.1/30 2001:db8:ff::1/64 ==== 10.255.0.2/30 ::2
#   tun1 ipip  10.255.1.1/30 ===================== 10.255.1.2/30
#   host-a-u 192.0.2.1/30, vrf 10 ---- veth ---- host-b-u 192.0.2.2/30, vrf 10
#
# EVERYTHING ON BOTH BOXES IS TYPED AT THE VTY: the tunnels, their ends and
# underlay table, the addresses, the MTU, the clamp, BGP with BFD on both
# tunnels, OSPF with BFD on both. Nothing here runs `lcp create` - the pairs
# FRR routes over are the product's (TUN pairs; a TAP pair of a tunnel is
# refused by linux_cp with -73, measured for #625). The WAN is in table 10
# and the tunnels and loopbacks in table 0: the underlay in a VRF of its own,
# the shape docs/sdwan.md section 3 asks for.
#
# "Up" is read three ways, as lab/sdwan-routing.sh reads it: the adjacency
# as FRR reports it, the route in the DATAPLANE's table, and a ping between
# the loopbacks sent by VPP. Then each box's configuration is saved, both
# dataplanes and both FRRs are stopped and started empty, the saved files
# are loaded the way prisma-routing.service does at boot, and the same is
# asked again. Then a rollback, a rebuild (an IPIP tunnel made GRE) and the
# screens: show tunnel, show interface, the running configuration, IF-MIB.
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

# ------------------------------------------------------------ two boxes
# Each box: a VPP in its own namespace with its own runtime directory, API
# segment and socket, derived from lab/startup-lcp.conf (lcp-sync, the
# plugins) - the arrangement lab/ha-failover.sh uses - and a prismash that
# reaches that VPP and that FRR and no other, through the seams the VTY
# reads (VPPCTL, VAT2, PRISMA_API_*, VTYSH, FRR_RELOAD) and its own files.
startup_for() {   # <box> -> the path of the generated file
  mkdir -p "/run/vpp/$1"
  sed -e "s#cli-listen /run/vpp/cli.sock#runtime-dir /run/vpp/$1\n  cli-listen /run/vpp/$1/cli.sock#" \
      -e "s#^api-segment {#api-segment {\n  prefix hx$1#" \
      "$(startup_conf lcp)" > "/tmp/startup-$1.conf"
  printf 'socksvr { socket-name /run/vpp/%s/api.sock }\n' "$1" >> "/tmp/startup-$1.conf"
  printf 'statseg { socket-name /run/vpp/%s/stats.sock }\n' "$1" >> "/tmp/startup-$1.conf"
  echo "/tmp/startup-$1.conf"
}
vb() {  # <box> <vppctl arguments...>, carriage returns off (lib.sh's vc)
  _b=$1; shift
  vppctl -s "/run/vpp/$_b/cli.sock" "$@" | tr -d '\r'
}
start_vpp() {  # <box>
  # The file first and not inside the `&`: there it is made in the
  # background job, and on a first start the pid file below was written
  # before its directory existed - so stop_vpp had no pid and killed nothing.
  _conf=$(startup_for "$1")
  ip netns exec "$1" vpp -c "$_conf" > "/tmp/vpp-$1.log" 2>&1 &
  # `ip netns exec` execs vpp, so this is VPP's own pid.
  echo $! > "/run/vpp/$1/vpp.pid"
  _n=0
  until vppctl -s "/run/vpp/$1/cli.sock" show version >/dev/null 2>&1 \
        || [ "$_n" -ge 30 ]; do sleep 1; _n=$((_n + 1)); done
  vppctl -s "/run/vpp/$1/cli.sock" show version >/dev/null 2>&1 || {
    echo "VPP did not start"; tail -20 "/tmp/vpp-$1.log"; exit 1; }
  # The WAN card, which on a box is the NIC the dataplane claimed at start.
  # AT A FIXED MAC, as a card has: af_packet otherwise makes one up at every
  # creation, the running configuration reads it back as `mac-address`, and
  # the saved file then gives the restarted box the last one's. Measured: the
  # rewrites carried the old MAC, the interface the new, the far end's frames
  # were dropped as `l3 mac mismatch`, and the tunnels forwarded 0 of 3.
  _m=1; [ "$1" = b ] && _m=2
  vb "$1" create host-interface name "$1-u" hw-addr "02:00:00:00:0a:0$_m" >/dev/null
  vb "$1" set interface state "host-$1-u" up
}
stop_vpp() {  # <box>, by the pid start_vpp recorded, never by pattern
  # The first version found the box by `pgrep -x vpp_main` and `ip netns
  # identify`, killed nothing, and started a second VPP on the same veth:
  # both took the WAN's frames and every tunnel forwarded 0 to 2 of 5. A
  # VPP still running is said, and the lab stops rather than measure two.
  _p=$(cat "/run/vpp/$1/vpp.pid" 2>/dev/null)
  [ -n "$_p" ] && kill "$_p" 2>/dev/null
  _n=0
  while [ -n "$_p" ] && kill -0 "$_p" 2>/dev/null && [ "$_n" -lt 20 ]; do
    sleep 1; _n=$((_n + 1))
  done
  kill -0 "$_p" 2>/dev/null && { echo "  VPP $1 ($_p) would not stop"; kill -9 "$_p"; sleep 1; }
  if vppctl -s "/run/vpp/$1/cli.sock" show version >/dev/null 2>&1; then
    echo "  VPP $1 still answers after its stop; not measuring two of it"; exit 1
  fi
  rm -f "/run/vpp/$1/cli.sock" "/run/vpp/$1/api.sock" "/run/vpp/$1/vpp.pid" "/dev/shm/hx$1-"*
}
FRR_DAEMONS="zebra mgmtd staticd bgpd ospfd bfdd"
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
seams() {  # <box>: the wrappers the box's prismash reaches its own with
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
hx() {  # <box> <prismash arguments...>, in the box's namespace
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
      PRISMA_PEER_CONFIG="$_e/peer.conf" \
      PRISMA_CONFIG_PENDING="/run/prisma-routing/$_b/config-pending.json" \
    ip netns exec "$_b" python3 /src/src/prismash/prismash.py "$@"
}
vt() { _b=$1; shift; ip netns exec "$_b" vtysh -N "$_b" -c "$*" 2>/dev/null; }

for x in a b; do ip netns add "$x"; ip netns exec "$x" ip link set lo up; seams "$x"; done
ip link add a-u type veth peer name b-u
ip link set a-u netns a; ip link set b-u netns b
ip netns exec a ip link set a-u up; ip netns exec b ip link set b-u up
for x in a b; do start_vpp "$x"; start_frr_box "$x"; done
echo "  VPP $(dpkg-query -W -f='${Version}' vpp), FRR $(dpkg-query -W -f='${Version}' frr)"

# ------------------------------------------------------------ the configuration
# One batch per box, as an operator types it. MODE=off is the same batch with
# `tunnel underlay vrf 10` left out of both tunnels and nothing else changed.
configure() {  # <box> -> the commit's output
  if [ "$1" = a ]; then n=1; me=1; peer=2; else n=2; me=2; peer=1; fi
  UL="-c"; ULV="tunnel underlay vrf 10"
  [ "$MODE" = off ] && ULV="description no underlay table"
  hx "$1" -c configure \
    -c "interface host-$1-u" -c "vrf 10" -c "ipv4 address 192.0.2.$me/30" -c exit \
    -c "interface loop0" -c "ipv4 address 10.$n.0.1/24" -c "no shutdown" -c exit \
    -c "interface loop1" -c "ipv4 address 10.1$n.0.1/24" -c "no shutdown" \
    -c "ip ospf passive" -c exit \
    -c "interface tun0" -c "tunnel mode gre" -c "tunnel source 192.0.2.$me" \
    -c "tunnel destination 192.0.2.$peer" $UL "$ULV" \
    -c "ipv4 address 10.255.0.$me/30" -c "ipv6 address 2001:db8:ff::$me/64" \
    -c "mtu 1400" -c "tcp-mss 1300" \
    -c "ip ospf network point-to-point" -c "ip ospf hello-interval 1" \
    -c "ip ospf dead-interval 4" -c "ip ospf bfd" -c exit \
    -c "interface tun1" -c "tunnel mode ipip" -c "tunnel source 192.0.2.$me" \
    -c "tunnel destination 192.0.2.$peer" $UL "$ULV" \
    -c "ipv4 address 10.255.1.$me/30" -c "mtu 1400" \
    -c "ip ospf network point-to-point" -c "ip ospf hello-interval 1" \
    -c "ip ospf dead-interval 4" -c "ip ospf bfd" -c exit \
    -c "router bgp 420000000$n" -c "bgp router-id 10.$n.0.1" \
    -c "no bgp ebgp-requires-policy" \
    -c "neighbor 10.255.0.$peer remote-as external" \
    -c "neighbor 10.255.0.$peer bfd" -c "neighbor 10.255.0.$peer timers 3 9" \
    -c "neighbor 10.255.1.$peer remote-as external" \
    -c "neighbor 10.255.1.$peer bfd" -c "neighbor 10.255.1.$peer timers 3 9" \
    -c "address-family ipv4 unicast" -c "network 10.$n.0.0/24" -c exit -c exit \
    -c "router ospf" -c "ospf router-id 10.$n.0.1" \
    -c "network 10.255.0.0/30 area 0" -c "network 10.255.1.0/30 area 0" \
    -c "network 10.1$n.0.0/24 area 0" -c exit \
    -c "commit check" -c commit 2>&1
}

echo
echo "=========== the configuration, typed at each box's VTY ($MODE) ==========="
CFG_A=$(configure a); CFG_B=$(configure b)
echo "$CFG_A" | sed 's/^/  a: /'
echo "$CFG_B" | tail -4 | sed 's/^/  b: /'
expect_in "box a commits it" "commit complete" "$CFG_A"
expect_in "box b commits it" "commit complete" "$CFG_B"
expect_not_said "commit check finds each tunnel's source on its underlay" \
  "its source is not held here" "$CFG_A"

# ------------------------------------------------------------ what "up" is
bgp_state() {  # <box> <neighbour>
  vt "$1" "show bgp neighbors $2 json" | python3 -c '
import json, sys
try: print(json.load(sys.stdin)[sys.argv[1]]["bgpState"])
except Exception: print("none")' "$2"; }
ospf_full() {  # <box> <interface>: Full on that interface
  vt "$1" "show ip ospf neighbor json" | python3 -c '
import json, sys
try:
    d = json.load(sys.stdin)["neighbors"]
    ok = any(n.get("ifaceName", "").startswith(sys.argv[1])
             and "Full" in n.get("nbrState", n.get("converged", ""))
             for ns in d.values() for n in ns)
except Exception:
    ok = False
sys.exit(0 if ok else 1)' "$2"; }
bfd_up() {  # <box> <peer>
  vt "$1" "show bfd peer $2 json" | grep -q '"status":"up"'; }
in_fib_via() {  # <box> <prefix> <interface>: the DATAPLANE's route
  vb "$1" show ip fib "$2" | grep -q "$3"; }
pings() {  # <box> <destination> <source interface> -> answered of 5, sent by VPP
  vb "$1" ping "$2" source "$3" repeat 5 interval 0.2 \
    | sed -n 's/.*Statistics: [0-9]* sent, \([0-9]*\) received.*/\1/p'; }
wait_for() {  # <seconds> <cmd...>
  _s=$1; shift; _n=0
  until "$@" || [ "$_n" -ge "$_s" ]; do sleep 1; _n=$((_n + 1)); done
  "$@"
}
est() { [ "$(bgp_state "$1" "$2")" = Established ]; }

assert_up() {  # <label>
  echo
  echo "=========== routing over the tunnels: $1 ==========="
  wait_for 60 est a 10.255.0.2; wait_for 30 est a 10.255.1.2
  wait_for 60 ospf_full a tun0; wait_for 30 ospf_full a tun1
  wait_for 30 in_fib_via a 10.2.0.0/24 tun; wait_for 30 in_fib_via a 10.12.0.0/24 tun
  expect "$1: BGP Established over the GRE tunnel ($(bgp_state a 10.255.0.2))" est a 10.255.0.2
  expect "$1: BGP Established over the IPIP tunnel ($(bgp_state a 10.255.1.2))" est a 10.255.1.2
  expect "$1: OSPF Full on the GRE tunnel" ospf_full a tun0
  expect "$1: OSPF Full on the IPIP tunnel" ospf_full a tun1
  wait_for 20 bfd_up a 10.255.0.2; wait_for 20 bfd_up a 10.255.1.2
  expect "$1: BFD up across the GRE tunnel" bfd_up a 10.255.0.2
  expect "$1: BFD up across the IPIP tunnel" bfd_up a 10.255.1.2
  expect "$1: BGP's route (10.2.0.0/24) is in box a's dataplane, via a tunnel" \
    in_fib_via a 10.2.0.0/24 tun
  expect "$1: OSPF's route (10.12.0.0/24) is in box a's dataplane, via a tunnel" \
    in_fib_via a 10.12.0.0/24 tun
  P0=$(pings a 10.255.0.2 tun0); P1=$(pings a 10.255.1.2 tun1)
  P6=$(vb a ping 2001:db8:ff::2 source tun0 repeat 5 interval 0.2 \
       | sed -n 's/.*Statistics: [0-9]* sent, \([0-9]*\) received.*/\1/p')
  PB=$(pings a 10.2.0.1 loop0); PO=$(pings a 10.12.0.1 loop1)
  expect "$1: the GRE tunnel forwards (${P0:-0}/5 to 10.255.0.2)" test "${P0:-0}" = 5
  expect "$1: the IPIP tunnel forwards (${P1:-0}/5 to 10.255.1.2)" test "${P1:-0}" = 5
  expect "$1: and IPv6 inside the GRE tunnel (${P6:-0}/5 to 2001:db8:ff::2)" test "${P6:-0}" = 5
  expect "$1: traffic on BGP's route, VPP to VPP (${PB:-0}/5)" test "${PB:-0}" = 5
  expect "$1: traffic on OSPF's route, VPP to VPP (${PO:-0}/5)" test "${PO:-0}" = 5
  if [ "${PB:-0}" != 5 ] || [ "${PO:-0}" != 5 ] || ! est a 10.255.0.2; then
    echo "    -- box a, as it stands:"
    vb a show interface | sed 's/^/      /'
    vb a show ip fib 10.2.0.0/24 | sed -n '1,6p' | sed 's/^/      /'
    ip netns exec a ip -br addr | sed 's/^/      linux: /'
    ip netns exec a ip route | sed 's/^/      linux: /'
    vt a "show bgp summary" | tail -5 | sed 's/^/      frr: /'
    vt a "show ip ospf neighbor" | sed 's/^/      frr: /'
    for x in a b; do vb $x show errors | awk 'NR>1 && $1+0>0' | sed "s/^/      $x: /"; done
  fi
}
assert_up "after the commit"

# ------------------------------------------------------------ the screens
echo
echo "=========== what the box says about them ==========="
ST=$(hx a -c "show tunnel" 2>&1); echo "$ST" | sed 's/^/  /'
SI=$(hx a -c "show interface" 2>&1); echo "$SI" | sed 's/^/  /'
RC=$(hx a -c "show running-config" 2>&1)
echo "$RC" | sed -n '/^interface tun0/,/exit/p' | sed 's/^/  /'
expect_in "show tunnel names the GRE tunnel as not encrypted" "tun0  gre, NOT ENCRYPTED" "$ST"
expect_in "and the IPIP tunnel" "tun1  ipip, NOT ENCRYPTED" "$ST"
expect_in "and the underlay table" "underlay vrf  10" "$ST"
expect_in "and what GRE costs a packet" "1400, 1424 on the underlay (24 bytes of gre)" "$ST"
expect_in "and the clamp" "tcp-mss       1300" "$ST"
expect_in "show interface says it too, under its table" "tun0: tunnel, gre, NOT ENCRYPTED" "$SI"
expect_in "the running configuration reads the tunnel back from the box" \
  "tunnel destination 192.0.2.2" "$RC"
expect_in "with its underlay table" "tunnel underlay vrf 10" "$RC"
expect_in "and its clamp" "tcp-mss 1300" "$RC"
expect_not_in "and no TUN end of a pair as an interface of its own" "interface tun4096" "$RC"
CLAMP=$(vb a show interface tcp-mss-clamp)
expect_in "the dataplane clamps tun0 (IPv6 20 less): $CLAMP" "ip4: 1300 ip6: 1280" "$CLAMP"
LCPA=$(vb a show lcp)
expect_in "the tunnel's Linux end is a TUN pair the product made" "tun0 tun" "$LCPA"
# The clamp, on the wire: a SYN from box a's Linux (whose own MSS, at an MTU
# of 1400, is 1360) crosses tun0 and is captured where box b's Linux gets it.
# To the far end of tun0 itself, which only tun0 reaches: aimed at b's
# loopback it took whichever tunnel BGP preferred that run, and two runs of
# five sent it over tun1, which has no clamp and was not being captured.
for _try in 1 2 3; do
  ip netns exec b timeout 8 tcpdump -lni tun0 -c 1 'tcp[tcpflags] & tcp-syn != 0' \
    > /tmp/syn.txt 2>/dev/null &
  sleep 2
  ip netns exec a timeout 3 python3 -c 'import socket; s=socket.socket(); s.settimeout(2)
try: s.connect(("10.255.0.2", 5999))
except Exception: pass' 2>/dev/null
  sleep 2
  grep -q mss /tmp/syn.txt && break
done
SYN=$(cat /tmp/syn.txt)
echo "  the SYN at box b: $SYN"
expect_in "a SYN crossing tun0 arrives with its MSS lowered to 1300" "mss 1300" "$SYN"

# IF-MIB: the tunnel as a row of its own, ifType tunnel(131).
mkdir -p /etc/snmp /var/lib/snmp
install -D -m 0755 /src/appliance/prisma-routing-snmp-agent /usr/lib/prisma-routing/snmp-agent
IFROWS=$(ip netns exec a env PRISMA_VPPCTL=/usr/local/bin/vppctl-a \
  VPPCTL=/usr/local/bin/vppctl-a PRISMA_STATS_SOCKET=/run/vpp/a/stats.sock \
  python3 - <<'EOF' 2>&1
import importlib.machinery, importlib.util, os
path = "/usr/lib/prisma-routing/snmp-agent"
loader = importlib.machinery.SourceFileLoader("agent", path)
spec = importlib.util.spec_from_loader("agent", loader)
agent = importlib.util.module_from_spec(spec)
loader.exec_module(agent)
rows = agent.INTERFACES.refresh()
d = {o: v for o, t, v in rows}
for o, v in sorted(d.items()):
    if o.startswith(agent.IF_MIB + ".2.1.2."):
        i = o.rsplit(".", 1)[1]
        print(v, d.get(f"{agent.IF_MIB}.2.1.3.{i}"),
              d.get(f"{agent.IF_MIB}.2.1.7.{i}"), d.get(f"{agent.IF_MIB}.2.1.8.{i}"))
EOF
)
echo "$IFROWS" | sed 's/^/  IF-MIB (ifDescr ifType ifAdmin ifOper): /'
expect_in "IF-MIB lists tun0 as a tunnel, up (ifType 131)" "tun0 131 1 1" "$IFROWS"
expect_in "and tun1" "tun1 131 1 1" "$IFROWS"
expect_not_in "and not the pair's TUN end" "tun4096" "$IFROWS"

# ------------------------------------------------------------ save, and a reboot
echo
echo "=========== saved, both boxes stopped, and the saved files loaded ==========="
for x in a b; do hx "$x" -c save 2>&1 | tail -1 | sed "s/^/  $x: /"; done
SAVED=$(cat /etc/prisma-routing/a/prisma-routing.conf)
expect_in "box a's saved file holds the GRE tunnel" "tunnel mode gre" "$SAVED"
expect_in "and its underlay table" "tunnel underlay vrf 10" "$SAVED"
for x in a b; do stop_frr_box "$x"; stop_vpp "$x"; done
for x in a b; do start_vpp "$x"; start_frr_box "$x"; done
expect "the restarted dataplane has no tunnel until the file is loaded" \
  sh -c "! vppctl -s /run/vpp/a/cli.sock show interface | grep -q '^tun0'"
for x in a b; do
  LOAD=$(hx "$x" --load "/etc/prisma-routing/$x/prisma-routing.conf" 2>&1)
  echo "$LOAD" | tail -3 | sed "s/^/  $x load: /"
done
expect "box a's load brought tun0 back" sh -c "vppctl -s /run/vpp/a/cli.sock show interface | grep -q '^tun0'"
assert_up "after save and restart"

# ------------------------------------------------------------ rollback
echo
echo "=========== removed, and rolled back ==========="
RM=$(hx a -c configure -c "no interface tun1" -c commit 2>&1)
expect_in "no interface tun1 commits" "commit complete" "$RM"
expect "the dataplane no longer has tun1" \
  sh -c "! vppctl -s /run/vpp/a/cli.sock show interface | grep -q '^tun1 '"
expect "and Linux no longer has its end" sh -c "! ip netns exec a ip link show tun1"
RB=$(hx a -c configure -c "rollback 1" -c commit 2>&1)
expect_in "rollback 1 commits" "commit complete" "$RB"
expect "tun1 is back, an IPIP tunnel" \
  sh -c "vppctl -s /run/vpp/a/cli.sock show ipip tunnel | grep -q 192.0.2.2"
wait_for 60 ospf_full a tun1
expect "and OSPF is Full on it again" ospf_full a tun1
expect "with its address on the Linux end" \
  sh -c "ip netns exec a ip -4 addr show tun1 | grep -q 10.255.1.1/30"

# ------------------------------------------------------------ a rebuild
echo
echo "=========== tun1 made GRE: deleted and created, with what it carried ==========="
# A GRE tun1 on tun0's ends would be tun0 again - the dataplane refuses the
# second with -79, and commit check says so first - so it moves to a second
# address of each WAN as it changes mode: its kind and both ends at once.
TWIN=$(hx a -c configure -c "interface tun1" -c "tunnel mode gre" -c exit \
          -c "commit check" 2>&1)
expect_in "commit check refuses a GRE tun1 on tun0's ends" \
  "error: interface tun1: a tunnel already made" "$TWIN"
for x in a b; do
  if [ $x = a ]; then me=5; peer=6; else me=6; peer=5; fi
  RE=$(hx "$x" -c configure -c "interface host-$x-u" \
          -c "ipv4 address 198.51.100.$me/30" -c exit -c "interface tun1" \
          -c "tunnel mode gre" -c "tunnel source 198.51.100.$me" \
          -c "tunnel destination 198.51.100.$peer" -c exit -c commit 2>&1)
  echo "$RE" | grep -v '^ \{4\}' | tail -6 | sed "s/^/  $x: /"
  expect_in "box $x commits the new mode" "commit complete" "$RE"
done
ST2=$(hx a -c "show tunnel tun1" 2>&1); echo "$ST2" | sed 's/^/  /'
expect_in "tun1 is now GRE" "tun1  gre, NOT ENCRYPTED" "$ST2"
expect_in "between the new ends" "destination   198.51.100.6" "$ST2"
expect_in "and kept its address" "10.255.1.1/30" "$ST2"
expect_in "and its MTU" "mtu           1400" "$ST2"
wait_for 60 ospf_full a tun1
expect "OSPF is Full over the rebuilt tunnel" ospf_full a tun1
P1=$(pings a 10.255.1.2 tun1)
expect "and it forwards (${P1:-0}/5)" test "${P1:-0}" = 5
if [ "${P1:-0}" != 5 ]; then
  for x in a b; do
    echo "    -- box $x after the rebuild:"
    vb $x show gre tunnel | sed 's/^/      /'
    vb $x show ip neighbors | sed 's/^/      /'
    vb $x show int addr | sed 's/^/      /'
    vb $x show ip fib table 10 198.51.100.0/30 | sed -n '1,12p' | sed 's/^/      /'
    vb $x show errors | awk 'NR>1 && $1+0>0' | sed 's/^/      /'
  done
  vb a clear trace >/dev/null; vb b clear trace >/dev/null
  vb b trace add af-packet-input 10 >/dev/null
  vb a ping 10.255.1.2 source tun1 repeat 2 interval 0.3 >/dev/null
  vb b show trace | sed -n '1,80p' | sed 's/^/      b: /'
fi

echo
for x in a b; do stop_frr_box "$x"; stop_vpp "$x"; done
verdict
