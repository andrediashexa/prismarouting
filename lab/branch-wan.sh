#!/bin/sh
# OFF-RED-AT-LEAST: 20
# (the off run of 2026-12-01: no lease route in FRR, no resolvers written,
# no tunnel made from the lease's address or following it when it changes,
# nothing in show log, and three of the four tunnels dark after the load)
# A branch's WAN links (#631): DHCP on the dataplane, and tunnels that follow it.
#
#   sh tools/lab.sh branch-wan       -> LAB PASSED
#   sh tools/lab.sh branch-wan off   -> LAB FAILED: the same boxes with no
#                                       host watcher on the branch, so no
#                                       lease's route reaches FRR, nothing
#                                       follows a lease that changes, and
#                                       the resolvers are never written
#
#   netns a: Prisma a (a branch)            netns i: two ISPs and a path      netns b: Prisma b (the hub)
#   host-a-w1 by DHCP, distance 10 ---- i-w1 192.0.2.1/24, dnsmasq (2 min)
#   host-a-w2 by DHCP, distance 20 ---- i-w2 198.51.100.1/24, dnsmasq     i-b 203.0.113.1/24 ---- host-b-u 203.0.113.2/24
#   tun0 gre  10.255.0.1/30 ======== source host-a-w1 ========================== tun0 10.255.0.2/30
#   tun1 ipip 10.255.1.1/30 ======== source host-a-w1 ========================== tun1 10.255.1.2/30
#   tun2 wireguard 10.255.2.1/30 === source host-a-w1, keepalive 5 =========== tun2 (no destination)
#   tun3 ipsec 10.255.3.1/30 ======= source host-a-w1, PSK ===================== tun3 (no destination)
#
# EVERYTHING ON THE TWO BOXES IS TYPED AT THE VTY. Box a's WANs take their
# addresses from two dnsmasq servers; its four tunnels name host-a-w1 as their
# source, committed BEFORE the lease arrives, so the first thing measured is
# a tunnel made with no address to send from and followed when one comes.
# Box a runs the host's watcher (`prismash --watch-events`, as
# prisma-routing-events-watch.service does), which is what installs a
# lease's route in FRR and follows its address; each box's IKE daemon is the
# prisma-ike entrypoint in its namespace, as lab/ipsec.sh runs it.
#
# Asked: the address, the route and the resolvers learned; the preferred
# default in FRR and in the dataplane's FIB; traffic across the four tunnels;
# the lease CHANGED (the server restarted with another range) and the time
# each tunnel takes to carry traffic again - GRE and IPIP once the hub has
# been told the new address, since nothing tells it; WireGuard and IPsec by
# themselves; WAN1 losing its lease and the default moving to WAN2; WAN1
# back; then save, both boxes stopped and started empty, load, and traffic
# again.
MODE=${1:-on}
# How long the watcher's memory is watched at the end (#639), in seconds:
# `sh tools/lab.sh branch-wan on 600` for the ten minutes of the fix's proof.
MEM_SECONDS=${2:-180}
set -u
. /src/lab/lib.sh
. /src/lab/verdict.sh
mkdir -p /run/vpp /vpp_plugins /etc/prisma-routing /tmp/wan
(cd /src/.build-vpp && ninja >/dev/null 2>&1) || {
  mkdir -p /src/.build-vpp && cd /src/.build-vpp && cmake -G Ninja /src >/dev/null && ninja >/dev/null
}
cd /src
use_binary_api
VPP_PIN=$(dpkg-query -W -f='${Version}' vpp)
apt-get -o Dir::Cache::archives=/cache/apt install -y -qq \
  "vpp-crypto-engines=$VPP_PIN" >/dev/null 2>&1
apt-get -o Dir::Cache::archives=/cache/apt install -y -qq --no-install-recommends \
  strongswan-charon strongswan-swanctl libstrongswan-standard-plugins \
  dnsmasq-base >/dev/null 2>&1
for p in vpp-crypto-engines strongswan-charon strongswan-swanctl dnsmasq-base; do
  dpkg -s "$p" >/dev/null 2>&1 || { echo "$p did not install"; exit 1; }
done
cp /src/appliance/strongswan-prisma.conf /etc/strongswan.d/zz-prisma.conf
mkdir -p /usr/lib/prisma-ike && cp /src/src/ike/*.py /usr/lib/prisma-ike/
# Docker bind-mounts its own resolv.conf, and a rename onto a mount point is
# EBUSY; a box has a plain file there (lab/dns.sh).
umount /etc/resolv.conf 2>/dev/null
printf '# the container image'"'"'s\nnameserver 127.0.0.53\n' > /etc/resolv.conf

now() { date +%s.%N; }
since() { awk -v a="$1" -v b="$(now)" 'BEGIN { printf "%.1f", b - a }'; }

# ------------------------------------------------------------ the boxes
# lab/ipsec.sh's arrangement: each box a VPP in its own namespace with its
# own runtime directory, API segment and sockets, an FRR of its own, and a
# prismash that reaches those and no other.
startup_for() {   # <box> -> the path of the generated file
  mkdir -p "/run/vpp/$1"
  sed -e "s#cli-listen /run/vpp/cli.sock#runtime-dir /run/vpp/$1\n  cli-listen /run/vpp/$1/cli.sock#" \
      -e "s#^api-segment {#api-segment {\n  prefix hx$1#" \
      "$(startup_conf lcp)" > "/tmp/startup-$1.conf"
  printf 'socksvr { socket-name /run/vpp/%s/api.sock }\n' "$1" >> "/tmp/startup-$1.conf"
  printf 'statseg { socket-name /run/vpp/%s/stats.sock }\n' "$1" >> "/tmp/startup-$1.conf"
  echo "/tmp/startup-$1.conf"
}
vb() { _b=$1; shift; vppctl -s "/run/vpp/$_b/cli.sock" "$@" | tr -d '\r'; }
start_vpp() {  # <box>
  _conf=$(startup_for "$1")
  ip netns exec "$1" vpp -c "$_conf" > "/tmp/vpp-$1.log" 2>&1 &
  echo $! > "/run/vpp/$1/vpp.pid"
  _n=0
  until vppctl -s "/run/vpp/$1/cli.sock" show version >/dev/null 2>&1 \
        || [ "$_n" -ge 30 ]; do sleep 1; _n=$((_n + 1)); done
  vppctl -s "/run/vpp/$1/cli.sock" show version >/dev/null 2>&1 || {
    echo "VPP did not start"; tail -20 "/tmp/vpp-$1.log"; exit 1; }
  # The WANs at fixed MACs, as cards have (lab/tunnel.sh says why); the
  # server then leases the same address to the same box after a restart.
  if [ "$1" = a ]; then
    for w in 1 2; do
      vb a create host-interface name "a-w$w" hw-addr "02:00:00:00:0d:0$w" >/dev/null
      vb a set interface state "host-a-w$w" up
    done
  else
    vb b create host-interface name b-u hw-addr 02:00:00:00:0d:0b >/dev/null
    vb b set interface state host-b-u up
  fi
}
stop_vpp() {  # <box>, by the pid start_vpp recorded, never by pattern
  _p=$(cat "/run/vpp/$1/vpp.pid" 2>/dev/null)
  [ -n "$_p" ] && kill "$_p" 2>/dev/null
  _n=0
  while [ -n "$_p" ] && kill -0 "$_p" 2>/dev/null && [ "$_n" -lt 20 ]; do
    sleep 1; _n=$((_n + 1))
  done
  kill -0 "$_p" 2>/dev/null && { kill -9 "$_p"; sleep 1; }
  rm -f "/run/vpp/$1/cli.sock" "/run/vpp/$1/api.sock" "/run/vpp/$1/vpp.pid" "/dev/shm/hx$1-"*
}
FRR_DAEMONS="zebra mgmtd staticd"
start_frr_box() {  # <box>
  mkdir -p "/etc/frr/$1" "/var/run/frr/$1"
  : > "/etc/frr/$1/vtysh.conf"
  for _d in $FRR_DAEMONS; do printf 'hostname %s\n' "$1" > "/etc/frr/$1/$_d.conf"; done
  chown -R frr:frr "/etc/frr/$1" "/var/run/frr/$1"
  for _d in $FRR_DAEMONS; do
    case $_d in
      mgmtd|staticd) ip netns exec "$1" "/usr/lib/frr/$_d" -d -N "$1" -A 127.0.0.1 2>/dev/null ;;
      *) ip netns exec "$1" "/usr/lib/frr/$_d" -d -N "$1" -A 127.0.0.1 \
           -f "/etc/frr/$1/$_d.conf" 2>/dev/null ;;
    esac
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
  printf '#!/bin/sh\nexec vppctl -s /run/vpp/%s/cli.sock "$@"\n' "$1" > "/usr/local/bin/vppctl-$1"
  printf '#!/bin/sh\nexec vat2 -s hx%s "$@"\n' "$1" > "/usr/local/bin/vat2-$1"
  printf '#!/bin/sh\nexec vtysh -N %s "$@"\n' "$1" > "/usr/local/bin/vtysh-$1"
  cat > "/usr/local/bin/frr-reload-$1.py" <<EOF
import runpy, sys
sys.argv = ["/usr/lib/frr/frr-reload.py", "--pathspace", "$1"] + sys.argv[1:]
runpy.run_path("/usr/lib/frr/frr-reload.py", run_name="__main__")
EOF
  chmod +x "/usr/local/bin/vppctl-$1" "/usr/local/bin/vat2-$1" "/usr/local/bin/vtysh-$1"
  mkdir -p "/etc/prisma-routing/$1/rollback" "/run/prisma-routing/$1/ike" \
           "/etc/prisma-routing/$1/ike" "/var/log/prisma-routing/$1/ike" \
           "/var/log/prisma-routing/$1/events"
}
boxenv() {  # <box>: the environment a box's prismash reads
  _e=/etc/prisma-routing/$1
  _v=/var/log/prisma-routing/$1/events
  echo "VPPCTL=/usr/local/bin/vppctl-$1 VAT2=/usr/local/bin/vat2-$1" \
       "PRISMA_API_SEGMENT=/dev/shm/hx$1-global_vm" \
       "PRISMA_API_SOCKET=/run/vpp/$1/api.sock" \
       "VTYSH=/usr/local/bin/vtysh-$1 FRR_RELOAD=/usr/local/bin/frr-reload-$1.py" \
       "PRISMA_CONFIG=$_e/prisma-routing.conf PRISMA_ROLLBACK=$_e/rollback" \
       "PRISMA_CONFIRM=$_e/confirm-pending PRISMA_CONFIG_STATE=$_e/config-state" \
       "PRISMA_STATIC_DESC=$_e/static-route-descriptions" \
       "PRISMA_LIST_DESC=$_e/prefix-list-descriptions" \
       "PRISMA_WG_ENDPOINTS=$_e/wireguard-endpoints PRISMA_WAN=$_e/wan.json" \
       "PRISMA_IKE_DIR=$_e/ike PRISMA_IPSEC_RECORD=$_e/ike/tunnels.json" \
       "PRISMA_IKE_STATE=/run/prisma-routing/$1/ike/sas.json" \
       "PRISMA_PEER_CONFIG=$_e/peer.conf" \
       "PRISMA_CONFIG_PENDING=/run/prisma-routing/$1/config-pending.json" \
       "PRISMA_EVENTS=$_v/events.log PRISMA_EVENTS_STATE=$_v/events.state" \
       "PRISMA_WATCH_STATE=$_v/events-watch.state PRISMA_DOORS=/tmp/no-doors.sock" \
       "PRISMA_WTMP=/tmp/wan/wtmp PRISMA_BTMP=/tmp/wan/btmp" \
       "PRISMA_FRR_STARTED=/var/run/frr/$1/zebra.pid" \
       "PRISMA_QUALITY_CONF=$_e/quality.json" \
       "PRISMA_QUALITY_STATE=/run/prisma-routing/$1/quality.json"
}
hx() {  # <box> <prismash arguments...>
  _b=$1; shift
  # shellcheck disable=SC2046
  ip netns exec "$_b" env $(boxenv "$_b") python3 /src/src/prismash/prismash.py "$@"
}
vt() { _b=$1; shift; ip netns exec "$_b" vtysh -N "$_b" -c "$*" 2>/dev/null; }

# The host's watcher on box a: what installs a lease's route, writes its
# resolvers and follows its address. The off run never starts it.
watch_start() {
  [ "$MODE" = off ] && { echo "  OFF: no watcher on box a"; return; }
  # shellcheck disable=SC2046
  ip netns exec a env $(boxenv a) python3 /src/src/prismash/prismash.py \
    --watch-events >> /tmp/wan/watch-a.log 2>&1 &
  echo $! > /tmp/wan/watch-a.pid
}
watch_stop() {
  _p=$(cat /tmp/wan/watch-a.pid 2>/dev/null)
  [ -n "$_p" ] && kill "$_p" 2>/dev/null
  rm -f /tmp/wan/watch-a.pid
}
ike_start() {  # <box>: lab/ipsec.sh's, the prisma-ike entrypoint in the box's namespace
  mkdir -p "/tmp/runkeep-$1" /etc/prisma-routing/ike /var/log/prisma-routing/ike
  ip netns exec "$1" unshare -m sh -c "
    mount --make-rprivate /
    mount --rbind /run /tmp/runkeep-$1
    mount -t tmpfs tmpfs /run
    mkdir -p /run/vpp /run/prisma-routing/ike
    mount --rbind /tmp/runkeep-$1/vpp /run/vpp
    mount --bind /tmp/runkeep-$1/prisma-routing/$1/ike /run/prisma-routing/ike
    mount --bind /etc/prisma-routing/$1/ike /etc/prisma-routing/ike
    mount --bind /var/log/prisma-routing/$1/ike /var/log/prisma-routing/ike
    exec env PRISMA_API_SOCKET=/run/vpp/$1/api.sock \
      PRISMA_STATS_SOCKET=/run/vpp/$1/stats.sock /src/appliance/prisma-ike-entrypoint
  " >> "/tmp/wan/ike-$1.log" 2>&1 &
  echo $! > "/tmp/wan/ike-$1.pid"
  _n=0
  until [ -S "/run/prisma-routing/$1/ike/charon.vici" ] || [ "$_n" -ge 20 ]; do
    sleep 1; _n=$((_n + 1)); done
}
ike_stop() {  # <box>: SIGTERM, as docker stop sends it
  _p=$(cat "/tmp/wan/ike-$1.pid" 2>/dev/null)
  [ -n "$_p" ] && kill "$_p" 2>/dev/null
  _n=0
  while [ -n "$_p" ] && kill -0 "$_p" 2>/dev/null && [ "$_n" -lt 20 ]; do
    sleep 1; _n=$((_n + 1)); done
  rm -f "/tmp/wan/ike-$1.pid" "/run/prisma-routing/$1/ike/charon.vici"
}

# ------------------------------------------------------------ the ISPs
# dnsmasq_start <n> <first> <last>: WAN<n>'s server, leasing from that
# range, two minutes - dnsmasq's floor - so a renewal comes at one.
dnsmasq_start() {
  if [ "$1" = 1 ]; then net=192.0.2; else net=198.51.100; fi
  ip netns exec i dnsmasq --no-daemon --port=0 --interface="i-w$1" \
    --bind-interfaces --dhcp-authoritative --log-dhcp \
    --dhcp-range="$net.$2,$net.$3,255.255.255.0,2m" \
    --dhcp-option=3,"$net.1" --dhcp-option=6,"$net.53" \
    --dhcp-leasefile="/tmp/wan/leases-$1" > "/tmp/wan/dnsmasq-$1.log" 2>&1 &
  echo $! > "/tmp/wan/dnsmasq-$1.pid"
}
dnsmasq_stop() {
  _p=$(cat "/tmp/wan/dnsmasq-$1.pid" 2>/dev/null)
  [ -n "$_p" ] && kill "$_p" 2>/dev/null
  rm -f "/tmp/wan/dnsmasq-$1.pid"
  sleep 1
}

for x in a b i; do ip netns add "$x"; ip netns exec "$x" ip link set lo up; done
for x in a b; do seams "$x"; done
for w in 1 2; do
  ip link add "a-w$w" type veth peer name "i-w$w"
  ip link set "a-w$w" netns a; ip link set "i-w$w" netns i
  ip netns exec a ip link set "a-w$w" up
  # THE VETH UNDER A WAN MUST NOT ANSWER ARP (lab/ipsec.sh): the lease's
  # address is on the pair in the same namespace.
  ip netns exec a ip link set "a-w$w" arp off
done
ip link add b-u type veth peer name i-b
ip link set b-u netns b; ip link set i-b netns i
ip netns exec b sh -c 'ip link set b-u up; ip link set b-u arp off'
ip netns exec i sh -c 'ip addr add 192.0.2.1/24 dev i-w1; ip link set i-w1 up
  ip addr add 198.51.100.1/24 dev i-w2; ip link set i-w2 up
  ip addr add 203.0.113.1/24 dev i-b; ip link set i-b up
  sysctl -qw net.ipv4.ip_forward=1'
dnsmasq_start 1 100 110
dnsmasq_start 2 100 110
for x in a b; do start_vpp "$x"; start_frr_box "$x"; ike_start "$x"; done
echo "  VPP $VPP_PIN, FRR $(dpkg-query -W -f='${Version}' frr), dnsmasq $(dpkg-query -W -f='${Version}' dnsmasq-base)"

KA=$(python3 -c 'import sys; sys.path.insert(0, "/src/src/prismash"); import wgkeys
k = wgkeys.generate_private(); print(k, wgkeys.public_key(k))')
KB=$(python3 -c 'import sys; sys.path.insert(0, "/src/src/prismash"); import wgkeys
k = wgkeys.generate_private(); print(k, wgkeys.public_key(k))')
PSK=lab631-branch-wan-preshared-key-not-a-secret

echo
echo "=========== box b, the hub, typed at its VTY ==========="
CFG_B=$(hx b -c configure \
  -c "interface host-b-u" -c "ipv4 address 203.0.113.2/24" -c exit \
  -c "interface tun2" -c "tunnel mode wireguard" -c "tunnel source 203.0.113.2" \
  -c "tunnel wireguard private-key ${KB% *}" -c "tunnel wireguard peer-public-key ${KA#* }" \
  -c "ipv4 address 10.255.2.2/30" -c "mtu 1400" -c exit \
  -c "interface tun3" -c "tunnel mode ipsec" -c "tunnel source 203.0.113.2" \
  -c "tunnel ipsec preshared-key $PSK" -c "ipv4 address 10.255.3.2/30" -c "mtu 1400" -c exit \
  -c "router static" -c "0.0.0.0/0 next-hop 203.0.113.1" -c exit \
  -c commit 2>&1)
echo "$CFG_B" | tail -3 | sed 's/^/  b: /'
expect_in "box b commits" "commit complete" "$CFG_B"

echo
echo "=========== box a, the branch: two WANs by DHCP, four tunnels on WAN1 ==========="
watch_start
T_COMMIT=$(now)
CFG_A=$(hx a -c configure \
  -c "interface host-a-w1" -c "ipv4 address dhcp" -c "dhcp default-route distance 10" -c exit \
  -c "interface host-a-w2" -c "ipv4 address dhcp" -c "dhcp default-route distance 20" -c exit \
  -c "interface loop0" -c "ipv4 address 10.1.0.1/24" -c "no shutdown" -c exit \
  -c "interface tun0" -c "tunnel mode gre" -c "tunnel source host-a-w1" \
  -c "tunnel destination 203.0.113.2" -c "ipv4 address 10.255.0.1/30" -c "mtu 1400" -c exit \
  -c "interface tun1" -c "tunnel mode ipip" -c "tunnel source host-a-w1" \
  -c "tunnel destination 203.0.113.2" -c "ipv4 address 10.255.1.1/30" -c "mtu 1400" -c exit \
  -c "interface tun2" -c "tunnel mode wireguard" -c "tunnel source host-a-w1" \
  -c "tunnel destination 203.0.113.2" -c "tunnel wireguard private-key ${KA% *}" \
  -c "tunnel wireguard peer-public-key ${KB#* }" -c "tunnel wireguard keepalive 5" \
  -c "ipv4 address 10.255.2.1/30" -c "mtu 1400" -c exit \
  -c "interface tun3" -c "tunnel mode ipsec" -c "tunnel source host-a-w1" \
  -c "tunnel destination 203.0.113.2" -c "tunnel ipsec preshared-key $PSK" \
  -c "ipv4 address 10.255.3.1/30" -c "mtu 1400" -c exit \
  -c "commit check" -c commit 2>&1)
echo "$CFG_A" | sed 's/^/  a: /'
expect_in "box a commits" "commit complete" "$CFG_A"
expect_said "commit check says a tunnel waits for its source's address" \
  "a tunnel waits for its source's address tun0: host-a-w1 holds none now" "$CFG_A"
expect_said "and that a GRE far end is not told a new lease" \
  "a tunnel's far end is not told a new lease tun0 follows host-a-w1's lease" "$CFG_A"
expect_not_in "and no IPsec or WireGuard far end needs telling" \
  "tun2 follows host-a-w1's lease" "$CFG_A"

# A PPPoE client with no credentials is refused, saying which (#643; until
# then every `ipv4 address pppoe` was, docs/sdwan.md 2.3 - the client
# itself is lab/pppoe-client.sh's).
PP=$(hx a -c configure -c "interface host-a-w2" -c "no ipv4 address dhcp" \
       -c "ipv4 address pppoe" -c exit -c "commit check" 2>&1)
expect_said "commit check refuses a PPPoE client with no username" \
  "no pppoe username interface host-a-w2:" "$PP"
expect_said "nor password" "no pppoe password interface host-a-w2:" "$PP"

# ------------------------------------------------------------ the leases
lease_of() {  # <wan n> -> the address box a's dataplane leased there, or ""
  vb a show dhcp client | sed -n "s/.*host-a-w$1 .*state DHCP_BOUND.* addr \([0-9.]*\)\/.*/\1/p"
}
wait_lease() {  # <wan n> <seconds>
  _n=0
  until [ -n "$(lease_of "$1")" ] || [ "$_n" -ge "$(( $2 * 5 ))" ]; do
    sleep 0.2; _n=$((_n + 1)); done
}
wait_lease 1 30; wait_lease 2 30
A1=$(lease_of 1); A2=$(lease_of 2)
echo "  leases after $(since "$T_COMMIT") s: WAN1 $A1, WAN2 $A2"
expect "WAN1 took an address from its server ($A1)" test -n "$A1"
expect "WAN2 too ($A2)" test -n "$A2"
expect "and the Linux end of WAN1's pair holds it (lcp-sync)" \
  sh -c "ip netns exec a ip -4 addr show host-a-w1 | grep -q 'inet $A1/24'"

# The hub's GRE and IPIP ends name the branch's address: nothing else can
# tell them, and the lab is the hub's operator here.
hub_points() {  # <address>: box b's GRE and IPIP tunnels to it
  hx b -c configure \
    -c "interface tun0" -c "tunnel mode gre" -c "tunnel source 203.0.113.2" \
    -c "tunnel destination $1" -c "ipv4 address 10.255.0.2/30" -c "mtu 1400" -c exit \
    -c "interface tun1" -c "tunnel mode ipip" -c "tunnel source 203.0.113.2" \
    -c "tunnel destination $1" -c "ipv4 address 10.255.1.2/30" -c "mtu 1400" -c exit \
    -c commit 2>&1 | tail -1
}
echo "  b: $(hub_points "$A1")"

dfl_dev() {  # <box>: the interface FRR's default route leaves by, in the FIB
  # The lcp-rt source's path, not the first path of the entry: VPP's own
  # DHCP route stands in the same entry as two equal paths, and the first
  # of those named WAN1 in the off run, where FRR had no route at all.
  vb "$1" show ip fib 0.0.0.0/0 | awk '/^  lcp-rt/ {f = 1; next}
    f && /^  [a-zA-Z]/ {f = 0} f && / via / {print; exit}' \
    | sed -n 's/.* via [0-9.]* \(host-[a-z0-9-]*\).*/\1/p'
}
frr_default() { vt a "show ip route" | grep '0\.0\.0\.0/0'; }
wait_for() { _s=$1; shift; _n=0
  until "$@" || [ "$_n" -ge "$_s" ]; do sleep 1; _n=$((_n + 1)); done; "$@"; }
via_w1() { [ "$(dfl_dev a)" = host-a-w1 ]; }
via_w2() { [ "$(dfl_dev a)" = host-a-w2 ]; }
wait_for 20 via_w1
echo
echo "=========== the default routes, as FRR and the dataplane have them ==========="
FD=$(frr_default); echo "$FD" | sed 's/^/  frr: /'
vb a show ip fib 0.0.0.0/0 | sed -n '1,14p' | sed 's/^/  fib: /'
expect_in "FRR has WAN1's lease route at distance 10" "[10/0] via 192.0.2.1, host-a-w1" "$FD"
# Each tunnel's far end out of its own WAN (#646): the tunnels name
# host-a-w1 as their source, so 203.0.113.2/32 goes by WAN1's lease router
# whatever the default does - in FRR, and in the dataplane.
pin_ok() { vt a "show ip route 203.0.113.2/32" | grep -q "via 192.0.2.1, host-a-w1"; }
wait_for 20 pin_ok
PIN=$(vt a "show ip route 203.0.113.2/32"); echo "$PIN" | grep -E "via|Known" | sed 's/^/  pin: /'
expect "the tunnels' far end is pinned to WAN1, the WAN they name (#646)" pin_ok
PINF=$(vb a show ip fib 203.0.113.2/32 | sed -n '/forwarding:/,$p')
expect "and the dataplane forwards it out of WAN1" \
  sh -c "printf '%s' \"\$1\" | grep -q 'via 192.0.2.1 host-a-w1'" _ "$PINF"
expect_in "and WAN2's at 20, standing by" "[20/0] via 198.51.100.1, host-a-w2" "$FD"
expect "the dataplane's default leaves by WAN1, the preferred" via_w1
RC=$(hx a -c "show running-config" 2>&1)
echo "$RC" | sed -n '/^interface host-a-w1/,/exit/p;/^interface tun0/,/exit/p' | sed 's/^/  /'
expect_in "the running configuration says ipv4 address dhcp" " ipv4 address dhcp" "$RC"
expect_in "with the distance" " dhcp default-route distance 10" "$RC"
expect_in "and the tunnel's source as the interface" " tunnel source host-a-w1" "$RC"
expect_not_in "and not the leased address" "ipv4 address $A1" "$RC"
expect_not_in "nor the lease's route" "3631631631" "$RC"
RESOLV=$(cat /etc/resolv.conf)
echo "$RESOLV" | sed 's/^/  resolv.conf: /'
expect_in "the resolvers are the preferred lease's" "nameserver 192.0.2.53" "$RESOLV"
SD=$(hx a -c "show dhcp client" 2>&1); echo "$SD" | sed 's/^/  /'
expect_in "show dhcp client: WAN1 bound" "host-a-w1  bound" "$SD"
expect_in "its router, distance, and that it is preferred" \
  "192.0.2.1, default route at distance 10, preferred" "$SD"
expect_in "its server and resolvers" "resolvers     192.0.2.53" "$SD"
expect_in "and the tunnels that follow it" "followed by   tun0, tun1, tun2, tun3" "$SD"

# ------------------------------------------------------------ the tunnels
pings() {  # <destination> <source interface> -> answered of 5, sent by VPP a
  vb a ping "$1" source "$2" repeat 5 interval 0.2 \
    | sed -n 's/.*Statistics: [0-9]* sent, \([0-9]*\) received.*/\1/p'; }
one() {  # <n>: one ping across tun<n>, sent by VPP a
  [ "$(vb a ping "10.255.$1.2" source "tun$1" repeat 1 \
       | sed -n 's/.*Statistics: [0-9]* sent, \([0-9]*\) received.*/\1/p')" = 1 ]; }
NAMES="gre ipip wireguard ipsec"
name_of() { echo "$NAMES" | cut -d' ' -f$(( $1 + 1 )); }
all_up() { for n in 0 1 2 3; do one $n || return 1; done; }
wait_for 60 all_up
echo
echo "=========== traffic across the four tunnels, followed from no address ==========="
UP_AFTER=$(since "$T_COMMIT")
for n in 0 1 2 3; do
  P=$(pings "10.255.$n.2" "tun$n")
  expect "tun$n ($(name_of $n)) forwards from $A1 (${P:-0}/5)" test "${P:-0}" = 5
done
echo "  all four forwarding $UP_AFTER s after the commit that preceded the lease"
ST=$(hx a -c "show tunnel tun0" 2>&1); echo "$ST" | sed 's/^/  /'
expect_in "show tunnel says whose address the source is" \
  "source        $A1, host-a-w1's, followed" "$ST"
if ! all_up; then
  vb a show gre tunnel | sed 's/^/    a: /'; vb a show ipip tunnel | sed 's/^/    a: /'
  tail -20 /tmp/wan/watch-a.log | sed 's/^/    watch: /'
fi

# ------------------------------------------------------------ a lease that changes
echo
echo "=========== WAN1's server restarted with another range: the lease changes ==========="
dnsmasq_stop 1; rm -f /tmp/wan/leases-1
dnsmasq_start 1 120 130
T_ASKED=$(now)
_n=0; T_GONE=""
until { B1=$(lease_of 1); [ -n "$B1" ] && [ "$B1" != "$A1" ]; } || [ "$_n" -ge 900 ]; do
  [ -z "$B1" ] && [ -z "$T_GONE" ] && T_GONE=$(now)
  sleep 0.2; _n=$((_n + 1)); done
T_CHANGE=$(now)
echo "  WAN1: $A1 -> ${B1:-none}, $(since "$T_ASKED") s after the server changed (its renewal)"
[ -n "$T_GONE" ] && echo "  without an address for $(awk -v a="$T_GONE" -v b="$T_CHANGE" 'BEGIN { printf "%.1f", b - a }') s between the two (NAK, then DISCOVER)"
expect "WAN1's address changed ($A1 -> ${B1:-none})" test -n "$B1" -a "$B1" != "$A1"
# Each tunnel probed every half second from the moment the dataplane holds
# the new address; the hub told the new address for GRE and IPIP at once.
PROBES=""
for n in 0 1 2 3; do
  ( _k=0
    until one $n || [ "$_k" -ge 240 ]; do sleep 0.5; _k=$((_k + 1)); done
    one $n && since "$T_CHANGE" > "/tmp/wan/back-$n" ) &
  PROBES="$PROBES $!"
done
echo "  b: $(hub_points "$B1") ($(since "$T_CHANGE") s after the change)"
T_REPOINT=""
_n=0
until vb a show gre tunnel | grep -q "src $B1" || [ "$_n" -ge 150 ]; do
  sleep 0.2; _n=$((_n + 1)); done
vb a show gre tunnel | grep -q "src $B1" && T_REPOINT=$(since "$T_CHANGE")
# shellcheck disable=SC2086
wait $PROBES
for n in 0 1 2 3; do
  BACK=$(cat "/tmp/wan/back-$n" 2>/dev/null)
  echo "  tun$n ($(name_of $n)): traffic again ${BACK:-never} s after the address changed"
  expect "tun$n ($(name_of $n)) carries traffic again after the change" test -n "$BACK"
done
if [ ! -s /tmp/wan/back-2 ]; then
  for x in a b; do
    echo "    -- box $x, WireGuard, as it stands (lab keys):"
    vb $x show wireguard interface | sed 's/^/      /'
    vb $x show wireguard peer | sed 's/^/      /'
    vb $x show ip fib 10.255.2.2/32 | sed -n '1,8p' | sed 's/^/      /'
    vb $x show errors | awk 'NR>1 && $1+0>0' | sed 's/^/      /'
  done
  vb b clear trace >/dev/null; vb b trace add af-packet-input 20 >/dev/null
  vb a clear trace >/dev/null; vb a trace add af-packet-input 20 >/dev/null
  vb a ping 10.255.2.2 source tun2 repeat 2 >/dev/null
  vb b show trace | grep -E 'wg|wireguard|udp|drop|error|ip4-' | head -40 | sed 's/^/      b: /'
  vb a show trace | grep -E 'wg|wireguard|udp|drop|error|ip4-' | head -40 | sed 's/^/      a: /'
fi
echo "  box a's GRE tunnel re-pointed to $B1 after ${T_REPOINT:-never} s"
expect "box a's tunnels follow the new address by themselves" test -n "$T_REPOINT"
LOG=$(hx a -c "show log kind dhcp" 2>&1); echo "$LOG" | tail -8 | sed 's/^/  /'
expect_said "show log says the address changed" \
  "address changed from $A1/24 to $B1/24" "$LOG"
expect_said "and that tun3 followed" "tunnel tun3 follows host-a-w1 to $B1" "$LOG"

# ------------------------------------------------------------ WAN1 lost
echo
echo "=========== WAN1's server gone: the lease expires, the default moves ==========="
dnsmasq_stop 1
T_LOST=$(now)
_n=0
until [ -z "$(lease_of 1)" ] || [ "$_n" -ge 900 ]; do sleep 0.2; _n=$((_n + 1)); done
echo "  WAN1's lease gone $(since "$T_LOST") s after its server"
wait_for 10 via_w2
# zebra marks the route through WAN1 inactive the moment its address goes;
# the watcher's next pass takes it away.
no_w1() { ! frr_default | grep -q host-a-w1; }
wait_for 5 no_w1
FD=$(frr_default); echo "$FD" | sed 's/^/  frr: /'
expect "WAN1's lease expired" test -z "$(lease_of 1)"
expect "the dataplane's default now leaves by WAN2" via_w2
expect_not_in "the watcher took WAN1's lease route out of FRR" "host-a-w1" "$FD"
P=$(vb a ping 203.0.113.2 repeat 5 interval 0.2 | sed -n 's/.*Statistics: [0-9]* sent, \([0-9]*\) received.*/\1/p')
expect "the hub is reached over WAN2 (${P:-0}/5)" test "${P:-0}" = 5
_n=0; until grep -q 198.51.100.53 /etc/resolv.conf || [ "$_n" -ge 10 ]; do sleep 1; _n=$((_n + 1)); done
expect "the resolvers are now WAN2's" grep -q "nameserver 198.51.100.53" /etc/resolv.conf
# A loss is held ten seconds before it is said (wan.LOSS_HOLD): a NAK and
# the next lease are one change, not a loss and a lease.
said_lost() { hx a -c "show log kind dhcp" 2>&1 | tr '\n' ' ' | tr -s ' ' \
                | grep -q "host-a-w1 lost its lease"; }
wait_for 20 said_lost
LOG=$(hx a -c "show log kind dhcp" 2>&1)
expect_said "show log says WAN1 lost its lease" "host-a-w1 lost its lease" "$LOG"

echo
echo "=========== WAN1's server back: the preferred default returns ==========="
dnsmasq_start 1 120 130
T_BACK=$(now)
wait_lease 1 120
wait_for 10 via_w1
echo "  WAN1 leased again $(since "$T_BACK") s after its server came back"
expect "WAN1 holds a lease again ($(lease_of 1))" test -n "$(lease_of 1)"
expect "and the default leaves by it again" via_w1

# ------------------------------------------------------------ save, and a reboot
echo
echo "=========== saved, both boxes stopped, and the saved files loaded ==========="
for x in a b; do hx "$x" -c save 2>&1 | tail -1 | sed "s/^/  $x: /"; done
SAVED=$(cat /etc/prisma-routing/a/prisma-routing.conf)
expect_in "box a's saved file holds ipv4 address dhcp" "ipv4 address dhcp" "$SAVED"
expect_in "and the tunnel's source as the interface" "tunnel source host-a-w1" "$SAVED"
expect_not_in "and no leased address" "$(lease_of 1)/24" "$SAVED"
watch_stop
for x in a b; do ike_stop "$x"; stop_frr_box "$x"; stop_vpp "$x"; done
for x in a b; do start_vpp "$x"; start_frr_box "$x"; ike_start "$x"; done
T_LOAD=$(now)
for x in a b; do
  LOAD=$(hx "$x" --load "/etc/prisma-routing/$x/prisma-routing.conf" 2>&1)
  echo "$LOAD" | tail -3 | sed "s/^/  $x load: /"
done
watch_start
wait_lease 1 30
wait_for 90 all_up
echo "  all four forwarding $(since "$T_LOAD") s after the load began"
for n in 0 1 2 3; do
  P=$(pings "10.255.$n.2" "tun$n")
  expect "after the load: tun$n ($(name_of $n)) forwards (${P:-0}/5)" test "${P:-0}" = 5
done
wait_for 10 via_w1
expect "after the load: the default leaves by WAN1" via_w1

# ------------------------------------------------------------ the watcher's memory
# #639: the 0.157.0 gate's medium died of the OOM killer, and the suspects
# were this watcher's children since 0.156.14 - the lease pass every second,
# `prismash --follow-wan`, and `prismash --watch-quality` (0.156.16). A
# measured path on tun0 makes the prober measure as well as answer; the
# leases (2 min) renew under it. Each is read every 10 s for MEM_SECONDS:
# the watcher's and the prober's RSS, the watcher's children, and the
# processes on the box. Measured with the fix's ten minutes: flat.
echo
echo "=========== the watcher's memory over ${MEM_SECONDS} s, with a lease and a measured path ==========="
QP=$(hx a -c configure -c "interface tun0" -c "quality probe icmp" -c exit \
       -c commit 2>&1)
expect_in "box a measures tun0 by ICMP" "commit complete" "$QP"
WPID=$(cat /tmp/wan/watch-a.pid 2>/dev/null)
rss_of() { awk '/^VmRSS:/ {print $2}' "/proc/$1/status" 2>/dev/null || echo 0; }
kids_of() { pgrep -P "$1" 2>/dev/null | wc -l; }
prober_of() {  # the watcher's child running --watch-quality, by its argv
  for _c in $(pgrep -P "$1" 2>/dev/null); do
    tr '\0' ' ' < "/proc/$_c/cmdline" 2>/dev/null | grep -q -- --watch-quality \
      && { echo "$_c"; return; }
  done
}
has_prober() { [ -n "$(prober_of "$WPID")" ]; }
wait_for 30 has_prober
measured() { python3 -c 'import json, sys
s = json.load(open("/run/prisma-routing/a/quality.json"))
sys.exit(s["paths"]["tun0"]["status"] != "good")' 2>/dev/null; }
wait_for 30 measured
expect "the watcher runs the prober, and it measures tun0" measured
sleep 20
W0=$(rss_of "$WPID"); Q0=$(rss_of "$(prober_of "$WPID")")
P0=$(ls -d /proc/[0-9]* | wc -l)
KMAX=0; ZOMB=0; _t=0
while [ "$_t" -lt "$MEM_SECONDS" ]; do
  sleep 10; _t=$((_t + 10))
  _k=$(kids_of "$WPID"); [ "$_k" -gt "$KMAX" ] && KMAX=$_k
  _z=$(ps -o stat= --ppid "$WPID" 2>/dev/null | grep -c '^Z')
  ZOMB=$((ZOMB + _z))
  [ $((_t % 60)) = 0 ] && echo "  ${_t}s: watcher $(rss_of "$WPID") kB," \
    "prober $(rss_of "$(prober_of "$WPID")") kB, $_k child(ren)," \
    "$(ls -d /proc/[0-9]* | wc -l) processes"
done
W1=$(rss_of "$WPID"); Q1=$(rss_of "$(prober_of "$WPID")")
P1=$(ls -d /proc/[0-9]* | wc -l)
echo "  watcher ${W0} -> ${W1} kB, prober ${Q0} -> ${Q1} kB," \
     "processes ${P0} -> ${P1}, at most ${KMAX} child(ren)"
expect "the watcher's memory is flat over ${MEM_SECONDS} s (${W0} -> ${W1} kB)" \
  test "$((W1 - W0))" -lt 4096
expect "and the prober's (${Q0} -> ${Q1} kB)" test "$((Q1 - Q0))" -lt 4096
expect "the watcher never held more than its prober and one follow (${KMAX})" \
  test "$KMAX" -le 2
expect "and left no child unreaped (${ZOMB} zombie readings)" test "$ZOMB" = 0
expect "the box's processes did not pile up (${P0} -> ${P1})" \
  test "$((P1 - P0))" -lt 10

echo
watch_stop
for x in a b; do ike_stop "$x"; stop_frr_box "$x"; stop_vpp "$x"; done
for w in 1 2; do dnsmasq_stop "$w"; done
verdict
