#!/bin/sh
# OFF-RED-AT-LEAST: 28
# (the off run of 2026-12-04, 28 red: no host watcher on box a, so pppd
# dials and the dataplane is never given the session - no address on
# pppoe-client0, no default route in FRR (nor the lease's on WAN2), no
# tunnel from it, no resolvers, nothing in show log; the BNG beside it,
# the refusals and the BNG's guard stay green)
# A branch's WAN by PPPoE (#643): pppd in the pppoe-client container, the session in the dataplane.
#
#   sh tools/lab.sh pppoe-client       -> LAB PASSED
#   sh tools/lab.sh pppoe-client off   -> LAB FAILED: the same box with no
#                                         host watcher, so the session pppd
#                                         dials never reaches the dataplane
#
#   netns a: Prisma a (a branch)              netns i: the ISPs and a path         netns b: Prisma b (the hub)
#   host-a-w1 ipv4 address pppoe, dist 10 --- i-w1: rp-pppoe pppoe-server (PAP, then CHAP), 100.64.0.1
#   host-a-w2 ipv4 address dhcp, dist 20 ---- i-w2 198.51.100.1/24, dnsmasq     i-b 203.0.113.1/24 --- host-b-u 203.0.113.2/24
#   tun0 wireguard 10.255.0.1/30 ===== source host-a-w1 ============================================ tun0 (no destination)
#   eBGP 4200000001 over tun0, loop0 10.1.0.1/24                                                     eBGP 4200000002, loop0 10.2.0.1/24
#   host-a-acc: the BNG's access interface (`pppoe` > `interface`) ------ netns s: a subscriber, pppd, CHAP
#
# EVERYTHING ON BOX A IS TYPED AT ITS VTY, and nothing on it is played but
# docker: lab/pppoe-shim runs the pppoe-client container's entrypoint
# (appliance/prisma-pppoe-client-entrypoint -> src/ike/pppoed.py) and the
# BNG's (appliance/prisma-bng-entrypoint -> accel-pppd, built here as the
# image builds it and kept in /cache) where docker would, the host's
# appliance/prisma-pppoe-client and appliance/prisma-bng starting them as on
# a box. The client's /etc/ppp is its own (a mount namespace), as a
# container's is. Box a runs the host's watcher (`prismash --watch-events`,
# prisma-routing-events-watch.service), which is what hands the dataplane
# each session pppd agrees - the off run does not start it.
#
# Asked: the session (show pppoe client: state, id, concentrator, address,
# resolvers), Linux's ppp0 without the address, FRR's two defaults by
# distance and the dataplane's FIB leaving by pppoe-client0, traffic sent BY
# VPP through the session and seen as PPPoE at the concentrator, a WireGuard
# tunnel sourced from the session's address carrying eBGP; the concentrator
# restarted (redial, traffic back, timed); a wrong password refused with
# pppd's reason on show pppoe client and in show log; the concentrator gone
# and the default on WAN2, then back (timed); CHAP; the BNG on the same box
# answering a subscriber on another interface while WAN1 carries traffic;
# then save, the box stopped and started empty, load, and all of it again.
MODE=${1:-on}
set -u
. /src/lab/lib.sh
. /src/lab/verdict.sh
mkdir -p /run/vpp /vpp_plugins /etc/prisma-routing /tmp/pc
(cd /src/.build-vpp && ninja >/dev/null 2>&1) || {
  mkdir -p /src/.build-vpp && cd /src/.build-vpp && cmake -G Ninja /src >/dev/null && ninja >/dev/null
}
cd /src
use_binary_api
VPP_PIN=$(dpkg-query -W -f='${Version}' vpp)
apt-get -o Dir::Cache::archives=/cache/apt install -y -qq \
  "vpp-crypto-engines=$VPP_PIN" >/dev/null 2>&1
apt-get -o Dir::Cache::archives=/cache/apt install -y -qq --no-install-recommends \
  ppp pppoe dnsmasq-base wireguard-tools $(sh /src/build/accel-ppp-build.sh --deps) \
  >/dev/null 2>&1
for p in vpp-crypto-engines ppp pppoe dnsmasq-base wireguard-tools; do
  dpkg -s "$p" >/dev/null 2>&1 || { echo "$p did not install"; exit 1; }
done
# accel-ppp-ng, the BNG's control plane, built by the recipe the image is
# built with and kept by the pin and this tree's delta to it: a rerun builds
# nothing and fetches nothing.
ACCEL_KEY=$(cat /src/build/accel-ppp-build.sh /src/build/accel-ppp-ng.patch \
  /src/build/prisma_rate.c /src/build/prisma_trail.c | sha256sum | cut -c1-16)
ACCEL_ROOT=/cache/accel-root-$ACCEL_KEY
if [ ! -x "$ACCEL_ROOT/usr/sbin/accel-pppd" ]; then
  rm -rf "$ACCEL_ROOT.new"
  if sh /src/build/accel-ppp-build.sh "$ACCEL_ROOT.new" > /tmp/pc/accel-build.log 2>&1; then
    mv "$ACCEL_ROOT.new" "$ACCEL_ROOT"
  else
    echo "  accel-ppp did not build:"; tail -10 /tmp/pc/accel-build.log | sed 's/^/    /'
  fi
fi
[ -d "$ACCEL_ROOT" ] && cp -a "$ACCEL_ROOT/." /
install -D -m 0755 /src/appliance/prisma-bng-session /usr/lib/prisma-bng/session
install -D -m 0755 /src/appliance/prisma-bng-cli /usr/bin/prisma-bng-cli
install -D -m 0755 /src/appliance/prisma-bng-entrypoint /usr/local/bin/prisma-bng-entrypoint
# The IKE image's daemons, where it puts them: the PPPoE client's is one.
mkdir -p /usr/lib/prisma-ike && cp /src/src/ike/*.py /usr/lib/prisma-ike/
modprobe ppp_generic 2>/dev/null; modprobe pppoe 2>/dev/null
[ -c /dev/ppp ] || mknod /dev/ppp c 108 0
umount /etc/resolv.conf 2>/dev/null
printf '# the container image'"'"'s\nnameserver 127.0.0.53\n' > /etc/resolv.conf

now() { date +%s.%N; }
since() { awk -v a="$1" -v b="$(now)" 'BEGIN { printf "%.1f", b - a }'; }
wait_for() { _end=$(( $(date +%s) + $1 )); shift
  until "$@" || [ "$(date +%s)" -ge "$_end" ]; do sleep 0.2; done; "$@"; }

# ------------------------------------------------------------ the docker stand-in
# Both containers through lab/pppoe-shim, started by the host's scripts.
mkdir -p /opt/shim
ln -sf /src/lab/pppoe-shim /opt/shim/docker
ln -sf /src/lab/pppoe-shim /opt/shim/docker-compose
cp /src/appliance/compose.yaml /etc/prisma-routing/compose.yaml
mkdir -p /run/prisma-routing
# /run AS A BOX HAS IT (#645): Debian mounts /run noexec, and pppoed first
# wrote pppd's ip-up under /run/prisma-routing/pppoe - which this lab's /run
# ran and an installed box's refused, so no session ever reached the
# dataplane there and this lab stayed green. Mounted before anything is
# written under it.
mount -t tmpfs -o noexec,nosuid,nodev tmpfs /run/prisma-routing
printf 'PRISMA_VERSION=%s\nPRISMA_VPP_GID=%s\n' "$(cat /src/VERSION)" \
  "$(getent group vpp | cut -d: -f3)" > /run/prisma-routing/compose.env
unset PRISMA_VERSION
export PRISMA_COMPOSE=/opt/shim/docker-compose PRISMA_DOCKER=/opt/shim/docker
export PRISMA_BNG_CTL=/src/appliance/prisma-bng
export PRISMA_PPPOE_CLIENT_CTL=/src/appliance/prisma-pppoe-client
export PRISMA_MODPROBE=true
# The client container's /etc/ppp is its own: the concentrator here reads
# the lab's.
cat > /tmp/pc/client-entry <<'EOF'
#!/bin/sh
rm -rf /tmp/pc/etc-ppp; mkdir -p /tmp/pc/etc-ppp
cp -a /etc/ppp/options /tmp/pc/etc-ppp/ 2>/dev/null
exec unshare -m sh -c 'mount --make-rprivate /; mount --bind /tmp/pc/etc-ppp /etc/ppp
  exec /src/appliance/prisma-pppoe-client-entrypoint'
EOF
chmod 755 /tmp/pc/client-entry
export PPPOE_CLIENT_SHIM_ENTRY=/tmp/pc/client-entry
export PPPOE_CLIENT_SHIM_LOG=/tmp/pc/client-container.log
export PPPOE_SHIM_LOG=/tmp/pc/bng-container.log

# ------------------------------------------------------------ the boxes
# Box a on the dataplane's own paths - the BNG's accel-pppd reaches it there,
# as on a box - in netns a; box b on paths of its own, as lab/wireguard.sh.
startup_for() {   # <box> -> the path of the generated file
  if [ "$1" = a ]; then
    cp "$(startup_conf lcp)" /tmp/startup-a.conf
  else
    mkdir -p "/run/vpp/$1"
    sed -e "s#cli-listen /run/vpp/cli.sock#runtime-dir /run/vpp/$1\n  cli-listen /run/vpp/$1/cli.sock#" \
        -e "s#^api-segment {#api-segment {\n  prefix hx$1#" \
        "$(startup_conf lcp)" > "/tmp/startup-$1.conf"
    printf 'socksvr { socket-name /run/vpp/%s/api.sock }\n' "$1" >> "/tmp/startup-$1.conf"
    printf 'statseg { socket-name /run/vpp/%s/stats.sock }\n' "$1" >> "/tmp/startup-$1.conf"
  fi
  echo "/tmp/startup-$1.conf"
}
sock() { if [ "$1" = a ]; then echo /run/vpp/cli.sock; else echo "/run/vpp/$1/cli.sock"; fi; }
vb() { _b=$1; shift; vppctl -s "$(sock "$_b")" "$@" | tr -d '\r'; }
start_vpp() {  # <box>
  _conf=$(startup_for "$1")
  ip netns exec "$1" vpp -c "$_conf" > "/tmp/vpp-$1.log" 2>&1 &
  echo $! > "/tmp/pc/vpp-$1.pid"
  _n=0
  until vppctl -s "$(sock "$1")" show version >/dev/null 2>&1 \
        || [ "$_n" -ge 30 ]; do sleep 1; _n=$((_n + 1)); done
  vppctl -s "$(sock "$1")" show version >/dev/null 2>&1 || {
    echo "VPP did not start"; tail -20 "/tmp/vpp-$1.log"; exit 1; }
  # The ports at fixed MACs, as cards have.
  if [ "$1" = a ]; then
    _m=1
    for w in w1 w2 acc; do
      vb a create host-interface name "a-$w" hw-addr "02:00:00:00:0e:0$_m" >/dev/null
      # The WANs are NOT brought up here (#645): the operator's `no
      # shutdown` at the VTY does it, as on a box, where a WAN left shut
      # never dials. The access port is the BNG's, out of this lab's way.
      [ "$w" = acc ] && vb a set interface state "host-a-$w" up
      _m=$((_m + 1))
    done
  else
    vb b create host-interface name b-u hw-addr 02:00:00:00:0e:0b >/dev/null
    vb b set interface state host-b-u up
  fi
}
stop_vpp() {  # <box>, by the pid start_vpp recorded, never by pattern
  _p=$(cat "/tmp/pc/vpp-$1.pid" 2>/dev/null)
  [ -n "$_p" ] && kill "$_p" 2>/dev/null
  _n=0
  while [ -n "$_p" ] && kill -0 "$_p" 2>/dev/null && [ "$_n" -lt 20 ]; do
    sleep 1; _n=$((_n + 1))
  done
  kill -0 "$_p" 2>/dev/null && { kill -9 "$_p"; sleep 1; }
  rm -f "$(sock "$1")" "/tmp/pc/vpp-$1.pid"
  [ "$1" = a ] && rm -f /run/vpp/api.sock /dev/shm/global_vm /dev/shm/vpe-api
  [ "$1" = b ] && rm -f /run/vpp/b/api.sock /dev/shm/hxb-*
}
FRR_DAEMONS="zebra mgmtd staticd bgpd"
ns_arg() { [ "$1" = a ] || echo "-N $1"; }
frr_run() { if [ "$1" = a ]; then echo /var/run/frr; else echo "/var/run/frr/$1"; fi; }
frr_etc() { if [ "$1" = a ]; then echo /etc/frr; else echo "/etc/frr/$1"; fi; }
start_frr_box() {  # <box>
  _e=$(frr_etc "$1"); _r=$(frr_run "$1")
  mkdir -p "$_e" "$_r"
  : > "$_e/vtysh.conf"
  for _d in $FRR_DAEMONS; do printf 'hostname %s\n' "$1" > "$_e/$_d.conf"; done
  chown -R frr:frr "$_e" "$_r"
  for _d in $FRR_DAEMONS; do
    # mgmtd and staticd take no file of their own (lab/branch-wan.sh).
    case $_d in
      mgmtd|staticd)
        # shellcheck disable=SC2046
        ip netns exec "$1" "/usr/lib/frr/$_d" -d $(ns_arg "$1") -A 127.0.0.1 2>/dev/null ;;
      *)
        # shellcheck disable=SC2046
        ip netns exec "$1" "/usr/lib/frr/$_d" -d $(ns_arg "$1") -A 127.0.0.1 \
          -f "$_e/$_d.conf" 2>/dev/null ;;
    esac
  done
  _n=0
  until [ -S "$_r/mgmtd_fe.sock" ] || [ "$_n" -ge 10 ]; do sleep 1; _n=$((_n + 1)); done
}
stop_frr_box() {  # <box>, by each daemon's pid file
  _r=$(frr_run "$1")
  for _d in $FRR_DAEMONS; do
    [ -f "$_r/$_d.pid" ] && kill "$(cat "$_r/$_d.pid")" 2>/dev/null
  done
  sleep 2
  rm -f "$_r"/*.pid
}
printf '#!/bin/sh\nexec vppctl -s /run/vpp/b/cli.sock "$@"\n' > /usr/local/bin/vppctl-b
printf '#!/bin/sh\nexec vat2 -s hxb "$@"\n' > /usr/local/bin/vat2-b
printf '#!/bin/sh\nexec vtysh -N b "$@"\n' > /usr/local/bin/vtysh-b
cat > /usr/local/bin/frr-reload-b.py <<'EOF'
import runpy, sys
sys.argv = ["/usr/lib/frr/frr-reload.py", "--pathspace", "b"] + sys.argv[1:]
runpy.run_path("/usr/lib/frr/frr-reload.py", run_name="__main__")
EOF
chmod +x /usr/local/bin/vppctl-b /usr/local/bin/vat2-b /usr/local/bin/vtysh-b
mkdir -p /etc/prisma-routing/b/rollback /run/prisma-routing/b /var/log/prisma-routing/b
benv() {
  _e=/etc/prisma-routing/b
  echo "VPPCTL=/usr/local/bin/vppctl-b VAT2=/usr/local/bin/vat2-b" \
       "PRISMA_API_SEGMENT=/dev/shm/hxb-global_vm PRISMA_API_SOCKET=/run/vpp/b/api.sock" \
       "VTYSH=/usr/local/bin/vtysh-b FRR_RELOAD=/usr/local/bin/frr-reload-b.py" \
       "PRISMA_CONFIG=$_e/prisma-routing.conf PRISMA_ROLLBACK=$_e/rollback" \
       "PRISMA_CONFIRM=$_e/confirm-pending PRISMA_CONFIG_STATE=$_e/config-state" \
       "PRISMA_STATIC_DESC=$_e/static-route-descriptions" \
       "PRISMA_LIST_DESC=$_e/prefix-list-descriptions" \
       "PRISMA_WG_ENDPOINTS=$_e/wireguard-endpoints PRISMA_WAN=$_e/wan.json" \
       "PRISMA_PEER_CONFIG=$_e/peer.conf PRISMA_DOORS=/tmp/no-doors.sock" \
       "PRISMA_EVENTS=/var/log/prisma-routing/b/events.log" \
       "PRISMA_CONFIG_PENDING=/run/prisma-routing/b/config-pending.json" \
       "PRISMA_PPPOE_CLIENT_DIR=$_e/pppoe-client" \
       "PRISMA_PPPOE_CLIENT_RECORD=$_e/pppoe-client.json" \
       "PRISMA_PPPOE_STATE=/run/prisma-routing/b/pppoe"
}
hx() {  # <box> <prismash arguments...>
  _b=$1; shift
  if [ "$_b" = a ]; then
    ip netns exec a env PRISMA_DOORS=/tmp/no-doors.sock \
      python3 /src/src/prismash/prismash.py "$@"
  else
    # shellcheck disable=SC2046
    ip netns exec b env $(benv) python3 /src/src/prismash/prismash.py "$@"
  fi
}
vt() { _b=$1; shift
  if [ "$_b" = a ]; then ip netns exec a vtysh -c "$*" 2>/dev/null
  else ip netns exec "$_b" vtysh -N "$_b" -c "$*" 2>/dev/null; fi; }

watch_start() {  # box a's host watcher; the off run never starts it
  [ "$MODE" = off ] && { echo "  OFF: no watcher on box a"; return; }
  ip netns exec a env PRISMA_DOORS=/tmp/no-doors.sock \
    python3 /src/src/prismash/prismash.py --watch-events >> /tmp/pc/watch-a.log 2>&1 &
  echo $! > /tmp/pc/watch-a.pid
}
watch_stop() {
  _p=$(cat /tmp/pc/watch-a.pid 2>/dev/null)
  [ -n "$_p" ] && kill "$_p" 2>/dev/null
  rm -f /tmp/pc/watch-a.pid
}

# ------------------------------------------------------------ the ISPs
# The concentrator: rp-pppoe's pppoe-server in netns i, PAP or CHAP.
SECRET=lab643-branch-pass
cat > /etc/ppp/pap-secrets <<EOF
branch1 * $SECRET *
sub1 * lab643-subscriber *
EOF
cp /etc/ppp/pap-secrets /etc/ppp/chap-secrets
chmod 600 /etc/ppp/pap-secrets /etc/ppp/chap-secrets
ac_start() {  # <pap|chap>
  printf 'require-%s\nlcp-echo-interval 5\nlcp-echo-failure 3\nms-dns 192.0.2.53\nms-dns 192.0.2.54\nnoipdefault\n' \
    "$1" > /tmp/pc/server-options
  ip netns exec i pppoe-server -I i-w1 -L 100.64.0.1 -R 100.64.0.10 -N 10 -F \
    -O /tmp/pc/server-options >> /tmp/pc/server.log 2>&1 &
  echo $! > /tmp/pc/server.pid
}
ac_stop() {  # the server and every session of it, by their pids in netns i
  for _p in $(ip netns pids i); do
    case "$(cat "/proc/$_p/comm" 2>/dev/null)" in
      pppoe-server|pppoe|pppd) kill "$_p" 2>/dev/null ;;
    esac
  done
  _n=0
  while [ "$_n" -lt 20 ]; do
    _left=0
    for _p in $(ip netns pids i); do
      case "$(cat "/proc/$_p/comm" 2>/dev/null)" in
        pppoe-server|pppoe|pppd) _left=1 ;;
      esac
    done
    [ "$_left" = 0 ] && break
    sleep 0.5; _n=$((_n + 1))
  done
}

for x in a b i s; do ip netns add "$x"; ip netns exec "$x" ip link set lo up; done
for w in w1 w2; do
  ip link add "a-$w" type veth peer name "i-$w"
  ip link set "a-$w" netns a; ip link set "i-$w" netns i
  ip netns exec a ip link set "a-$w" up
  ip netns exec a ip link set "a-$w" arp off
  ip netns exec i ip link set "i-$w" up
done
ip link add a-acc type veth peer name s-acc
ip link set a-acc netns a; ip link set s-acc netns s
ip netns exec a sh -c 'ip link set a-acc up; ip link set a-acc arp off'
ip netns exec s ip link set s-acc up
ip link add b-u type veth peer name i-b
ip link set b-u netns b; ip link set i-b netns i
ip netns exec b sh -c 'ip link set b-u up; ip link set b-u arp off'
ip netns exec i sh -c 'ip addr add 198.51.100.1/24 dev i-w2
  ip addr add 203.0.113.1/24 dev i-b; ip link set i-b up
  sysctl -qw net.ipv4.ip_forward=1'
# No segmentation offload toward the dataplane (lab/pppoe.sh): VPP cannot
# take a 64 kB GSO frame from a veth and put it in a PPPoE session.
for x in i-w1 i-w2 i-b; do ip netns exec i ethtool -K "$x" tso off gso off gro off >/dev/null 2>&1; done
ip netns exec i dnsmasq --no-daemon --port=0 --interface=i-w2 --bind-interfaces \
  --dhcp-authoritative --dhcp-range=198.51.100.100,198.51.100.110,255.255.255.0,2m \
  --dhcp-option=3,198.51.100.1 --dhcp-option=6,198.51.100.53 \
  --dhcp-leasefile=/tmp/pc/leases > /tmp/pc/dnsmasq.log 2>&1 &
ac_start pap
ACMAC=$(ip netns exec i cat /sys/class/net/i-w1/address)
for x in a b; do start_vpp "$x"; start_frr_box "$x"; done
echo "  VPP $VPP_PIN, FRR $(dpkg-query -W -f='${Version}' frr), ppp $(dpkg-query -W -f='${Version}' ppp), rp-pppoe $(dpkg-query -W -f='${Version}' pppoe)"
echo "  concentrator MAC $ACMAC; accel-pppd $([ -x /usr/sbin/accel-pppd ] && echo built || echo MISSING)"

KA=$(wg genkey); PA=$(echo "$KA" | wg pubkey)
KB=$(wg genkey); PB=$(echo "$KB" | wg pubkey)

echo
echo "=========== box b, the hub, typed at its VTY ==========="
CFG_B=$(hx b -c configure \
  -c "interface host-b-u" -c "ipv4 address 203.0.113.2/24" -c exit \
  -c "interface loop0" -c "ipv4 address 10.2.0.1/24" -c "no shutdown" -c exit \
  -c "interface tun0" -c "tunnel mode wireguard" -c "tunnel source 203.0.113.2" \
  -c "tunnel wireguard private-key $KB" -c "tunnel wireguard peer-public-key $PA" \
  -c "ipv4 address 10.255.0.2/30" -c "mtu 1400" -c exit \
  -c "router static" -c "0.0.0.0/0 next-hop 203.0.113.1" -c exit \
  -c "router bgp 4200000002" -c "bgp router-id 10.2.0.1" -c "no bgp ebgp-requires-policy" \
  -c "neighbor 10.255.0.1 remote-as external" -c "neighbor 10.255.0.1 timers 3 9" \
  -c "neighbor 10.255.0.1 timers connect 5" \
  -c "address-family ipv4 unicast" -c "network 10.2.0.0/24" -c exit -c exit \
  -c commit 2>&1)
case "$CFG_B" in
  *"commit complete"*) echo "$CFG_B" | tail -2 | sed 's/^/  b: /' ;;
  *) echo "$CFG_B" | sed 's/^/  b: /' ;;
esac
expect_in "box b commits" "commit complete" "$CFG_B"

echo
echo "=========== box a: what commit check refuses ==========="
# A WAN with no password, and a WAN named as the BNG's access interface too.
NOPW=$(hx a -c configure -c "interface host-a-w1" -c "ipv4 address pppoe" \
  -c "pppoe username branch1" -c exit -c "commit check" 2>&1)
echo "$NOPW" | grep -E "error|refus|password" | head -4 | sed 's/^/  /'
expect_said "commit check refuses a PPPoE WAN with no password" "no pppoe password" "$NOPW"
ACC=$(hx a -c configure -c "interface host-a-w1" -c "ipv4 address pppoe" \
  -c "pppoe username branch1" -c "pppoe password $SECRET" -c exit \
  -c "pppoe" -c "interface host-a-w1" -c "gateway 100.65.0.1" \
  -c "local-user sub1 password lab643-subscriber" -c exit -c "commit check" 2>&1)
expect_said "and one that is also the BNG's access interface" \
  "a WAN that is also a PPPoE access interface" "$ACC"
TWO=$(hx a -c configure -c "interface host-a-w1" -c "ipv4 address pppoe" \
  -c "pppoe username branch1" -c "pppoe password $SECRET" \
  -c "ipv4 address dhcp" -c exit -c "commit check" 2>&1)
expect_said "and one whose address is leased too" "two ways to the same IPv4 address" "$TWO"
EARLY=$(hx a -c configure -c "interface host-a-w2" -c "pppoe username x" -c exit 2>&1)
expect_said "pppoe statements come after ipv4 address pppoe" \
  "this interface does not dial; 'ipv4 address pppoe' comes first" "$EARLY"

echo
echo "=========== box a, the branch: WAN1 by PPPoE, WAN2 by DHCP, the BNG, a tunnel ==========="
watch_start
T_COMMIT=$(now)
CFG_A=$(hx a -c configure \
  -c "interface host-a-w1" -c "no shutdown" -c "ipv4 address pppoe" -c "pppoe username branch1" \
  -c "pppoe password $SECRET" -c "pppoe default-route distance 10" -c exit \
  -c "interface host-a-w2" -c "no shutdown" -c "ipv4 address dhcp" -c "dhcp default-route distance 20" -c exit \
  -c "interface loop0" -c "ipv4 address 10.1.0.1/24" -c "no shutdown" -c exit \
  -c "interface tun0" -c "tunnel mode wireguard" -c "tunnel source host-a-w1" \
  -c "tunnel destination 203.0.113.2" -c "tunnel wireguard private-key $KA" \
  -c "tunnel wireguard peer-public-key $PB" -c "tunnel wireguard keepalive 5" \
  -c "ipv4 address 10.255.0.1/30" -c "mtu 1400" -c exit \
  -c "nat" -c "cgnat" -c "pool subs" -c "prefix-inside 100.65.0.0/24" \
  -c "prefix-outside 192.0.2.200/30" -c exit -c exit -c exit \
  -c "pppoe" -c "interface host-a-acc" -c "gateway 100.65.0.1" \
  -c "address-pool 100.65.0.10-100.65.0.20" \
  -c "local-user sub1 password lab643-subscriber" -c exit \
  -c "router bgp 4200000001" -c "bgp router-id 10.1.0.1" -c "no bgp ebgp-requires-policy" \
  -c "neighbor 10.255.0.2 remote-as external" -c "neighbor 10.255.0.2 timers 3 9" \
  -c "neighbor 10.255.0.2 timers connect 5" \
  -c "address-family ipv4 unicast" -c "network 10.1.0.0/24" -c exit -c exit \
  -c "commit check" -c commit 2>&1)
echo "$CFG_A" | sed 's/^/  a: /'
expect_in "box a commits" "commit complete" "$CFG_A"
expect_not_in "and the password is not echoed" "$SECRET" "$CFG_A"

# ------------------------------------------------------------ the session
dp_up() { vb a show bpa pppoe-client | grep -q "wan host-a-w1 pair .* up$"; }
session_of() { vb a show bpa pppoe-client | sed -n 's/^ *session \([0-9]*\) peer.*/\1/p' | head -1; }
addr_of() { vb a show interface addr pppoe-client0 | sed -n 's/^ *L3 \([0-9.]*\)\/32.*/\1/p' | head -1; }
ipcp_at() { python3 -c 'import json,sys; d=json.load(open(sys.argv[1])); print(d["at"] if d.get("up") else "")' \
  /run/prisma-routing/pppoe/host-a-w1.ipcp 2>/dev/null; }
wait_for 60 dp_up
T_UP=$(now)
SID=$(session_of); A1=$(addr_of); IPCP=$(ipcp_at)
echo "  dial: the dataplane carries session ${SID:-none} on ${A1:-no address} $(since "$T_COMMIT") s after the commit"
[ -n "$IPCP" ] && echo "  the watcher's part: session up in the dataplane $(awk -v a="$IPCP" -v b="$T_UP" 'BEGIN{printf "%.1f", b - a}') s after pppd's ip-up"
expect "the dataplane carries WAN1's session" dp_up
expect "with the session's address on pppoe-client0 (${A1:-none})" test -n "$A1"
SPC=$(hx a -c "show pppoe client" 2>&1); echo "$SPC" | sed 's/^/  /'
expect_in "show pppoe client: WAN1 up" "host-a-w1  up" "$SPC"
expect_in "its session and the concentrator" "session       ${SID:-x}, concentrator $ACMAC" "$SPC"
expect_in "its address and peer" "address       ${A1:-x}, peer 100.64.0.1" "$SPC"
expect_in "its resolvers" "resolvers     192.0.2.53, 192.0.2.54" "$SPC"
expect_in "its distance, preferred" "default route at distance 10, preferred" "$SPC"
expect_not_in "and never the password" "$SECRET" "$SPC"
PPPDEV=$(ip netns exec a ip -o link show type ppp 2>/dev/null | awk -F': ' '{print $2; exit}')
expect "Linux's ${PPPDEV:-ppp0} keeps the link and has no IPv4 address" \
  sh -c "[ -n '$PPPDEV' ] && ! ip netns exec a ip -4 addr show dev '$PPPDEV' | grep -q inet"
expect "pppoe-client0's Linux end holds the address (lcp-sync)" \
  sh -c "ip netns exec a ip -4 addr show pppoe-client0 | grep -q 'inet ${A1:-x}'"

frr_default() { vt a "show ip route" | grep '0\.0\.0\.0/0'; }
dfl_dev() {  # the interface the FIB's lcp-rt default leaves by
  vb a show ip fib 0.0.0.0/0 | awk '/^  lcp-rt/ {f = 1; next}
    f && /^  [a-zA-Z]/ {f = 0} f {print}' \
    | grep -oE '(pppoe-client0|host-a-w2)' | head -1
}
via_pppoe() { [ "$(dfl_dev)" = pppoe-client0 ]; }
via_w2() { [ "$(dfl_dev)" = host-a-w2 ]; }
wait_for 20 via_pppoe
T_ROUTE=$(now)
[ -n "$IPCP" ] && echo "  FRR's default through the session in the FIB $(awk -v a="$IPCP" -v b="$T_ROUTE" 'BEGIN{printf "%.1f", b - a}') s after pppd's ip-up"
FD=$(frr_default); echo "$FD" | sed 's/^/  frr: /'
vb a show ip fib 0.0.0.0/0 | sed -n '1,12p' | sed 's/^/  fib: /'
# Through the concentrator, onlink (#645): an interface route made VPP's
# default ATTACHED, with a drop beside its path on an installed box.
expect_in "FRR has the session's default at distance 10, through the concentrator" "[10/0] via 100.64.0.1, pppoe-client0 onlink" "$FD"
expect_in "and WAN2's lease at 20, standing by" "[20/0] via 198.51.100.1, host-a-w2" "$FD"
expect "the dataplane's default leaves by pppoe-client0" via_pppoe
# AND FORWARDS (#645): on an installed box the path was in the list with a
# drop beside it that won, and every transit packet was dropped - a check
# for the path alone stayed green.
FWD=$(vb a show ip fib 0.0.0.0/0 | sed -n '/forwarding:/,$p')
expect "and the dataplane's default forwards, not a drop" \
  sh -c "! printf '%s' \"\$1\" | grep -q 'dpo-drop'" _ "$FWD"
# tun0's far end out of WAN1, the WAN it names (#646), through the
# concentrator onlink as the default is.
pin_ok() { vt a "show ip route 203.0.113.2/32" | grep -q "100.64.0.1, via pppoe-client0 onlink"; }
wait_for 20 pin_ok
expect "tun0's far end is pinned to the PPPoE WAN it names (#646)" pin_ok
if ! pin_ok; then
  vt a "show ip route 203.0.113.2/32" | sed 's/^/    pin: /'
  tail -30 /tmp/pc/watch-a.log | sed 's/^/    watch: /'
fi
RC=$(hx a -c "show running-config" 2>&1)
echo "$RC" | sed -n '/^interface host-a-w1/,/exit/p' | sed 's/^/  /'
expect_in "the running configuration says ipv4 address pppoe" " ipv4 address pppoe" "$RC"
expect_in "the username" " pppoe username branch1" "$RC"
expect_in "the password, masked" " pppoe password <set, not shown>" "$RC"
expect_in "the distance" " pppoe default-route distance 10" "$RC"
expect_not_in "no block for the session interface" "interface pppoe-client0" "$RC"
expect_not_in "nor the session's address" "${A1:-x}/32" "$RC"
expect_not_in "nor the password" "$SECRET" "$RC"
expect "the credentials file is mode 0600" \
  sh -c "[ \"\$(stat -c %a /etc/prisma-routing/pppoe-client/secrets)\" = 600 ]"
expect_not_in "and pppd's command line carries no password" "$SECRET" \
  "$(ps -eo args | grep '[p]ppd')"
_n=0; until grep -q 192.0.2.53 /etc/resolv.conf || [ "$_n" -ge 20 ]; do sleep 0.5; _n=$((_n + 1)); done
expect "the resolvers are the session's (the preferred default)" grep -q "nameserver 192.0.2.53" /etc/resolv.conf

echo
echo "=========== traffic sent by VPP through the session ==========="
pings() {  # <destination> [source] -> answered of 5, sent by VPP a
  vb a ping "$1" ${2:+source $2} repeat 5 interval 0.2 \
    | sed -n 's/.*Statistics: [0-9]* sent, \([0-9]*\) received.*/\1/p'; }
ip netns exec i timeout 6 tcpdump -lni i-w1 -e 'ether proto 0x8864' > /tmp/pc/at-ac.txt 2>/dev/null &
TD=$!; sleep 1
P=$(pings 203.0.113.2)
sleep 1; kill $TD 2>/dev/null; wait $TD 2>/dev/null
echo "  VPP pings the hub's address: ${P:-0}/5"
head -2 /tmp/pc/at-ac.txt | cut -c1-160 | sed 's/^/  at the concentrator: /'
expect "VPP reaches the hub through the session (${P:-0}/5)" test "${P:-0}" = 5
expect "as PPPoE session frames at the concentrator, from WAN1's MAC" \
  grep -q "02:00:00:00:0e:01 > $ACMAC, ethertype PPPoE S" /tmp/pc/at-ac.txt

echo
echo "=========== a WireGuard tunnel from the session's address, eBGP over it ==========="
bgp_up() { vt a "show bgp neighbors 10.255.0.2 json" | grep -q '"bgpState":"Established"'; }
wait_for 60 bgp_up
expect "eBGP over tun0 is Established" bgp_up
in_fib() { vb a show ip fib 10.2.0.0/24 | grep -q "tun0"; }
wait_for 20 in_fib
expect "the hub's 10.2.0.0/24 is in box a's dataplane via tun0" in_fib
P=$(pings 10.2.0.1 loop0)
expect "loop0 reaches the hub's loop0 through it (${P:-0}/5)" test "${P:-0}" = 5
ST=$(hx a -c "show tunnel tun0" 2>&1)
expect_in "show tunnel: its source is the session's address, followed" \
  "source        ${A1:-x}, host-a-w1's, followed" "$ST"
LOG=$(hx a -c "show log kind pppoe-client" 2>&1); echo "$LOG" | tail -3 | sed 's/^/  /'
expect_said "show log says the session came up" "host-a-w1 dialled session ${SID:-x} with $ACMAC" "$LOG"

echo
echo "=========== the BNG on the same box, another interface as access ==========="
ip netns exec s sh -c "timeout 120 pppd plugin rp-pppoe.so nic-s-acc user sub1 \
  noauth nodefaultroute noipdefault nodetach > /tmp/pc/sub1.log 2>&1 &"
sub_up() { grep -q "local  IP address" /tmp/pc/sub1.log; }
wait_for 40 sub_up
SUBIP=$(sed -n 's/.*local  IP address \([0-9.]*\).*/\1/p' /tmp/pc/sub1.log | head -1)
SESS=$(hx a -c "show pppoe sessions" 2>&1); echo "$SESS" | head -4 | sed 's/^/  /'
expect "a subscriber dials the BNG on host-a-acc (${SUBIP:-none})" test -n "$SUBIP"
expect_in "show pppoe sessions lists it" "sub1" "$SESS"
P=$(pings 203.0.113.2)
expect "and WAN1's session still carries traffic beside it (${P:-0}/5)" test "${P:-0}" = 5
GUARD=$(vb a show bpa pppoe-access)
expect_in "the BNG's guard names host-a-acc" "host-a-acc" "$GUARD"
expect_not_in "and not the WAN" "host-a-w1" "$GUARD"

echo
echo "=========== the concentrator restarted: pppd redials ==========="
ac_stop
T_KILL=$(now)
ac_start pap
dp_down() { ! dp_up; }
wait_for 30 dp_down
# A new session is one pppd's ip-up announced after the concentrator went:
# rp-pppoe hands out session ids from 1 again, so the id may well be the
# same one.
new_session() { dp_up && awk -v a="$(ipcp_at)" -v b="$T_KILL" 'BEGIN { exit !(a > b) }'; }
wait_for 60 new_session
T_BACK=$(now)
hub_one() { [ "$(vb a ping 203.0.113.2 repeat 1 | sed -n 's/.*Statistics: [0-9]* sent, \([0-9]*\) received.*/\1/p')" = 1 ]; }
wait_for 30 hub_one
REDIAL=$(since "$T_KILL")
SID=$(session_of); A1=$(addr_of)
echo "  redialled: session ${SID:-none} on ${A1:-none} $(awk -v a="$T_KILL" -v b="$T_BACK" 'BEGIN{printf "%.1f", b - a}') s after the concentrator went; traffic again after $REDIAL s"
expect "a new session after the concentrator's restart (session ${SID:-none})" new_session
expect "and VPP reaches the hub through it again" hub_one
wait_for 60 bgp_up
expect "eBGP comes back over the tunnel" bgp_up

echo
echo "=========== a wrong password: refused, and said why ==========="
WRONG=$(hx a -c configure -c "interface host-a-w1" -c "pppoe password not-the-password" \
  -c exit -c commit 2>&1)
expect_in "the change commits" "commit complete" "$WRONG"
said_refused() { hx a -c "show pppoe client host-a-w1" 2>&1 | grep -q "last failure  PAP authentication failed"; }
wait_for 60 said_refused
SPC=$(hx a -c "show pppoe client host-a-w1" 2>&1); echo "$SPC" | sed 's/^/  /'
expect_in "show pppoe client says pppd's reason" "last failure  PAP authentication failed" "$SPC"
expect "the dataplane holds no session" dp_down
wait_for 20 via_w2
expect "and the default leaves by WAN2" via_w2
LOG=$(hx a -c "show log kind pppoe-client" 2>&1)
expect_said "show log says it could not dial, and why" \
  "host-a-w1 could not dial: PAP authentication failed" "$LOG"
T_FIX=$(now)
FIX=$(hx a -c configure -c "interface host-a-w1" -c "pppoe password $SECRET" -c exit -c commit 2>&1)
wait_for 60 dp_up
expect "the right password again: the session is back" dp_up
wait_for 20 via_pppoe
echo "  the default back on the session $(since "$T_FIX") s after the password was put right"
expect "and the default with it" via_pppoe
if ! via_pppoe; then
  frr_default | sed 's/^/    frr: /'
  vb a show ip fib 0.0.0.0/0 | sed -n '1,14p' | sed 's/^/    fib: /'
  vb a show interface pppoe-client0 | head -3 | sed 's/^/    if: /'
  ip netns exec a ip link show pppoe-client0 | sed 's/^/    linux: /'
  tail -5 /tmp/pc/watch-a.log | sed 's/^/    watch: /'
fi

echo
echo "=========== the concentrator gone: the default moves to WAN2, and back ==========="
wait_for 20 via_pppoe
ac_stop
T_GONE=$(now)
wait_for 60 via_w2
GONE=$(since "$T_GONE")
wait_for 20 hub_one
HUB2=$(since "$T_GONE")
P=$(pings 203.0.113.2)
echo "  default on WAN2 $GONE s after the concentrator went, the hub reached over it after $HUB2 s: ${P:-0}/5"
expect "the default leaves by WAN2" via_w2
expect "and VPP reaches the hub over it (${P:-0}/5)" test "${P:-0}" = 5
if [ "${P:-0}" != 5 ]; then
  vb a show ip fib 0.0.0.0/0 | sed -n '1,16p' | sed 's/^/    fib 0\/0: /'
  vb a show ip fib 203.0.113.2/32 | sed -n '1,12p' | sed 's/^/    fib: /'
  vb a clear trace >/dev/null; vb a trace add af-packet-input 10 >/dev/null
  vb a ping 203.0.113.2 repeat 2 >/dev/null
  vb a show trace | grep -E "^[0-9:]+: |drop|error|ip4-|lookup" | head -30 | sed 's/^/    trace: /'
  vb a show errors | awk 'NR>1 && $1+0>0' | sed 's/^/    errors: /'
fi
FD=$(frr_default)
expect_not_in "the session's route is out of FRR" "pppoe-client0" "$FD"
_n=0; until grep -q 198.51.100.53 /etc/resolv.conf || [ "$_n" -ge 20 ]; do sleep 0.5; _n=$((_n + 1)); done
expect "the resolvers are WAN2's now" grep -q "nameserver 198.51.100.53" /etc/resolv.conf
ac_start chap
T_AGAIN=$(now)
wait_for 60 via_pppoe
echo "  CHAP this time: back on WAN1 $(since "$T_AGAIN") s after the concentrator came back"
expect "the default is back on the session" via_pppoe
expect "authenticated by CHAP" grep -q "CHAP authentication succeeded" \
  /var/log/prisma-routing/pppoe-client/host-a-w1.log
expect "and the hub is reached through it" hub_one

echo
echo "=========== saved, box a stopped, started empty and loaded ==========="
SAVE=$(hx a -c save 2>&1); echo "$SAVE" | tail -1 | sed 's/^/  /'
SAVED=$(cat /etc/prisma-routing/prisma-routing.conf)
expect_in "the saved file holds ipv4 address pppoe" " ipv4 address pppoe" "$SAVED"
expect_in "and the password, for the boot to dial with" " pppoe password $SECRET" "$SAVED"
expect_not_in "and no session interface" "pppoe-client0" "$SAVED"
watch_stop
sh /opt/shim/docker-compose stop pppoe-client >/dev/null 2>&1
sh /opt/shim/docker-compose stop bng >/dev/null 2>&1
stop_frr_box a; stop_vpp a
rm -rf /run/prisma-routing/pppoe
start_vpp a; start_frr_box a
T_LOAD=$(now)
LOAD=$(hx a --load /etc/prisma-routing/prisma-routing.conf 2>&1)
echo "$LOAD" | tail -3 | sed 's/^/  load: /'
watch_start
wait_for 60 dp_up
echo "  after the load: session up $(since "$T_LOAD") s after the load began"
expect "after the load: WAN1 dials and the dataplane carries it" dp_up
wait_for 20 via_pppoe
expect "after the load: the default leaves by the session" via_pppoe
wait_for 60 bgp_up
expect "after the load: eBGP over the tunnel" bgp_up
loop_one() { [ "$(vb a ping 10.2.0.1 source loop0 repeat 1 | sed -n 's/.*Statistics: [0-9]* sent, \([0-9]*\) received.*/\1/p')" = 1 ]; }
wait_for 60 loop_one
echo "  after the load: loop0 reaches the hub's across the tunnel $(since "$T_LOAD") s after the load began"
P=$(pings 10.2.0.1 loop0)
expect "after the load: loop0 reaches the hub's (${P:-0}/5)" test "${P:-0}" = 5
if [ "${P:-0}" != 5 ]; then
  for x in a b; do
    vb $x show wireguard peer | sed "s/^/    $x wg: /"
    vb $x show ip fib 10.255.0.0/30 | sed -n '1,10p' | sed "s/^/    $x fib: /"
  done
  tail -20 /tmp/pc/watch-a.log | sed 's/^/    watch: /'
  hx a -c "show log kind dhcp" 2>&1 | tail -6 | sed 's/^/    log: /'
fi

if [ "$VERDICT_FAILURES" -gt 0 ]; then
  echo "--- watcher"; tail -20 /tmp/pc/watch-a.log
  echo "--- client container"; tail -30 /tmp/pc/client-container.log
  echo "--- pppd"; tail -30 /var/log/prisma-routing/pppoe-client/host-a-w1.log 2>/dev/null
  echo "--- state"; cat /run/prisma-routing/pppoe/*.state /run/prisma-routing/pppoe/*.ipcp 2>/dev/null
  echo "--- dataplane"; vb a show bpa pppoe-client; vb a show lcp; vb a show errors | awk 'NR>1 && $1+0>0'
fi
watch_stop
sh /opt/shim/docker-compose stop pppoe-client >/dev/null 2>&1
sh /opt/shim/docker-compose stop bng >/dev/null 2>&1
ac_stop
verdict
