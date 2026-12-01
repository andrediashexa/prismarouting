#!/bin/sh
# OFF-RED-AT-LEAST: 1
# (the off run: the Linux peer behind NAT sends no keepalive, and after 45 s
# idle under a 20 s NAT timeout box a reaches it 0/5 - the measurement this
# lab exists to make about keepalive)
# WireGuard tunnels (#627): two boxes and a Linux peer behind NAT, eBGP over all.
#
#   sh tools/lab.sh wireguard       -> LAB PASSED
#   sh tools/lab.sh wireguard off   -> LAB FAILED: the Linux peer behind NAT
#                                      sends no keepalive, and the NAT forgets
#                                      it while the tunnel is idle
#
#   netns a: Prisma a            netns b: Prisma b           netns c: Linux, kernel WireGuard
#   loop0 10.1.0.1/24            loop0 10.2.0.1/24           dummy0 10.3.0.1/24, FRR bgpd
#   tun0 10.255.0.1/30 ===wg=== tun0 10.255.0.2/30 (psk)
#   tun1 10.255.1.1/30 =================wg================== wg0 10.255.1.2/30
#   host-a-u 192.0.2.1/24        host-b-u 192.0.2.2/24       c-i 172.16.0.2/24
#        \______________ bridge wan ______________/              |
#                            \__ n-o 192.0.2.3/24 [netns n: masquerade] n-i 172.16.0.1/24
#
# EVERYTHING ON THE TWO BOXES IS TYPED AT THE VTY. Box a's two private keys
# and the a-b preshared key are made by `generate`; box b is given a key typed
# whole; the Linux peer is wireguard-tools and the kernel's WireGuard, the
# third party. Box a does not know where the Linux peer is: its tun1 has no
# destination, and it learns the NAT's address and port from the peer's
# handshake. The NAT's UDP timeout is 20 s, so what holds its mapping through
# an idle minute is the peer's keepalive (10 s), and the off run takes it away.
#
# Asked of each box, as lab/tunnel.sh asks it: BGP Established, the routes in
# the DATAPLANE's table via the tunnel, pings sent by VPP between loopbacks;
# then the screens - the keys masked on every one of them, the handshake and
# the bytes on `show tunnel`, in the SNMP agent's rows and in the reading
# ListTunnels serves; then save, both boxes stopped and started empty, load,
# and all again; then the NAT left idle.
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
# The crypto engines this release adds to the dataplane image (#627), at the
# pin, and the Linux peer's tools. Kept in /var/cache/prisma/sdwan (/cache)
# with #625's, so a rerun fetches nothing.
VPP_PIN=$(dpkg-query -W -f='${Version}' vpp)
apt-get -o Dir::Cache::archives=/cache/apt install -y -qq \
  "vpp-crypto-engines=$VPP_PIN" >/dev/null 2>&1
apt-get -o Dir::Cache::archives=/cache/apt install -y -qq \
  --no-install-recommends wireguard-tools iptables conntrack >/dev/null 2>&1
for p in vpp-crypto-engines wireguard-tools iptables; do
  dpkg -s "$p" >/dev/null 2>&1 || { echo "$p did not install"; exit 1; }
done

# ------------------------------------------------------------ the boxes
# lab/tunnel.sh's arrangement: each box a VPP in its own namespace with its
# own runtime directory, API segment and sockets, and a prismash that reaches
# that VPP and that FRR and no other.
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
  # At a fixed MAC, as a card has (lab/tunnel.sh says why).
  _m=1; [ "$1" = b ] && _m=2
  vb "$1" create host-interface name "$1-u" hw-addr "02:00:00:00:0b:0$_m" >/dev/null
  vb "$1" set interface state "host-$1-u" up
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
FRR_DAEMONS="zebra mgmtd staticd bgpd"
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
  printf '#!/bin/sh\nexec vppctl -s /run/vpp/%s/cli.sock "$@"\n' "$1" > "/usr/local/bin/vppctl-$1"
  printf '#!/bin/sh\nexec vat2 -s hx%s "$@"\n' "$1" > "/usr/local/bin/vat2-$1"
  printf '#!/bin/sh\nexec vtysh -N %s "$@"\n' "$1" > "/usr/local/bin/vtysh-$1"
  cat > "/usr/local/bin/frr-reload-$1.py" <<EOF
import runpy, sys
sys.argv = ["/usr/lib/frr/frr-reload.py", "--pathspace", "$1"] + sys.argv[1:]
runpy.run_path("/usr/lib/frr/frr-reload.py", run_name="__main__")
EOF
  chmod +x "/usr/local/bin/vppctl-$1" "/usr/local/bin/vat2-$1" "/usr/local/bin/vtysh-$1"
  mkdir -p "/etc/prisma-routing/$1/rollback" "/run/prisma-routing/$1"
}
boxenv() {  # <box>: the environment a box's prismash and the agent read
  _e=/etc/prisma-routing/$1
  echo "VPPCTL=/usr/local/bin/vppctl-$1 VAT2=/usr/local/bin/vat2-$1" \
       "PRISMA_API_SEGMENT=/dev/shm/hx$1-global_vm" \
       "PRISMA_API_SOCKET=/run/vpp/$1/api.sock" \
       "VTYSH=/usr/local/bin/vtysh-$1 FRR_RELOAD=/usr/local/bin/frr-reload-$1.py" \
       "PRISMA_CONFIG=$_e/prisma-routing.conf PRISMA_ROLLBACK=$_e/rollback" \
       "PRISMA_CONFIRM=$_e/confirm-pending PRISMA_CONFIG_STATE=$_e/config-state" \
       "PRISMA_STATIC_DESC=$_e/static-route-descriptions" \
       "PRISMA_LIST_DESC=$_e/prefix-list-descriptions" \
       "PRISMA_WG_ENDPOINTS=$_e/wireguard-endpoints" \
       "PRISMA_PEER_CONFIG=$_e/peer.conf" \
       "PRISMA_CONFIG_PENDING=/run/prisma-routing/$1/config-pending.json"
}
hx() {  # <box> <prismash arguments...>
  _b=$1; shift
  # shellcheck disable=SC2046
  ip netns exec "$_b" env $(boxenv "$_b") python3 /src/src/prismash/prismash.py "$@"
}
vt() { _b=$1; shift; ip netns exec "$_b" vtysh -N "$_b" -c "$*" 2>/dev/null; }

# ------------------------------------------------------------ the wire
for x in a b c n; do ip netns add "$x"; ip netns exec "$x" ip link set lo up; done
for x in a b; do seams "$x"; done
ip link add wan type bridge; ip link set wan up
for x in a b n; do
  e=$x-u; [ $x = n ] && e=n-o
  ip link add "$e" type veth peer name "$x-br"
  ip link set "$x-br" master wan; ip link set "$x-br" up
  ip link set "$e" netns "$x"; ip netns exec "$x" ip link set "$e" up
done
ip netns exec n ip addr add 192.0.2.3/24 dev n-o
ip link add n-i type veth peer name c-i
ip link set n-i netns n; ip link set c-i netns c
ip netns exec n ip addr add 172.16.0.1/24 dev n-i; ip netns exec n ip link set n-i up
ip netns exec c ip addr add 172.16.0.2/24 dev c-i; ip netns exec c ip link set c-i up
ip netns exec c ip route add default via 172.16.0.1
ip netns exec n sysctl -qw net.ipv4.ip_forward=1
ip netns exec n iptables -t nat -A POSTROUTING -o n-o -j MASQUERADE
# THE NAT FORGETS AN IDLE FLOW IN 20 s, both kinds: conntrack calls a UDP flow
# that has seen replies a "stream" and keeps it 120 s by default, and the
# point here is what a keepalive does on a NAT shorter than the idle time.
ip netns exec n sysctl -qw net.netfilter.nf_conntrack_udp_timeout=20
ip netns exec n sysctl -qw net.netfilter.nf_conntrack_udp_timeout_stream=20
for x in a b; do start_vpp "$x"; start_frr_box "$x"; done
start_frr_box c
echo "  VPP $VPP_PIN, FRR $(dpkg-query -W -f='${Version}' frr), $(vb a show crypto engines | awk 'NR>1{printf "%s ", $1}')"

# ------------------------------------------------------------ the keys
# Box b's and the Linux peer's are made with wireguard-tools, here, now, and
# exist only in this container. Box a makes its own.
KB=$(wg genkey); PB=$(echo "$KB" | wg pubkey)
KC=$(wg genkey); PC=$(echo "$KC" | wg pubkey)

echo
echo "=========== box a, typed at its VTY, its keys made by 'generate' ==========="
CFG_A=$(hx a -c configure \
  -c "interface host-a-u" -c "ipv4 address 192.0.2.1/24" -c exit \
  -c "interface loop0" -c "ipv4 address 10.1.0.1/24" -c "no shutdown" -c exit \
  -c "interface tun0" -c "tunnel mode wireguard" -c "tunnel source 192.0.2.1" \
  -c "tunnel destination 192.0.2.2" -c "tunnel wireguard private-key generate" \
  -c "tunnel wireguard peer-public-key $PB" -c "tunnel wireguard keepalive 10" \
  -c "tunnel wireguard preshared-key generate" \
  -c "ipv4 address 10.255.0.1/30" -c "mtu 1420" -c exit \
  -c "interface tun1" -c "tunnel mode wireguard" -c "tunnel source 192.0.2.1" \
  -c "tunnel wireguard listen-port 51821" -c "tunnel wireguard private-key generate" \
  -c "tunnel wireguard peer-public-key $PC" \
  -c "ipv4 address 10.255.1.1/30" -c "mtu 1420" -c exit \
  -c "router bgp 4200000001" -c "bgp router-id 10.1.0.1" -c "no bgp ebgp-requires-policy" \
  -c "neighbor 10.255.0.2 remote-as external" -c "neighbor 10.255.0.2 timers 3 9" \
  -c "neighbor 10.255.0.2 timers connect 5" \
  -c "neighbor 10.255.1.2 remote-as external" -c "neighbor 10.255.1.2 timers 3 9" \
  -c "neighbor 10.255.1.2 timers connect 5" \
  -c "address-family ipv4 unicast" -c "network 10.1.0.0/24" -c exit -c exit \
  -c "commit check" -c commit 2>&1)
echo "$CFG_A" | sed 's/^/  a: /'
expect_in "box a commits two WireGuard tunnels" "commit complete" "$CFG_A"
expect_not_in "and commit check finds the crypto engines" "no crypto engine" "$CFG_A"
# The two public keys `generate` printed, in the order they were made.
PA0=$(echo "$CFG_A" | grep -A2 "tun0: a private key was generated" | tail -1 | tr -d ' ')
PA1=$(echo "$CFG_A" | grep -A2 "tun1: a private key was generated" | tail -1 | tr -d ' ')
PSK=$(echo "$CFG_A" | grep -A2 "preshared key was generated" | tail -1 | tr -d ' ')
expect "generate printed tun0's public key ($PA0)" test "${#PA0}" = 44
expect "and tun1's" test "${#PA1}" = 44
expect "and the preshared key, once" test "${#PSK}" = 44

echo
echo "=========== box b, its key typed whole, the preshared key box a made ==========="
CFG_B=$(hx b -c configure \
  -c "interface host-b-u" -c "ipv4 address 192.0.2.2/24" -c exit \
  -c "interface loop0" -c "ipv4 address 10.2.0.1/24" -c "no shutdown" -c exit \
  -c "interface tun0" -c "tunnel mode wireguard" -c "tunnel source 192.0.2.2" \
  -c "tunnel destination 192.0.2.1" -c "tunnel wireguard private-key $KB" \
  -c "tunnel wireguard peer-public-key $PA0" -c "tunnel wireguard preshared-key $PSK" \
  -c "ipv4 address 10.255.0.2/30" -c "mtu 1420" -c exit \
  -c "router bgp 4200000002" -c "bgp router-id 10.2.0.1" -c "no bgp ebgp-requires-policy" \
  -c "neighbor 10.255.0.1 remote-as external" -c "neighbor 10.255.0.1 timers 3 9" \
  -c "neighbor 10.255.0.1 timers connect 5" \
  -c "address-family ipv4 unicast" -c "network 10.2.0.0/24" -c exit -c exit \
  -c commit 2>&1)
echo "$CFG_B" | tail -3 | sed 's/^/  b: /'
expect_in "box b commits" "commit complete" "$CFG_B"
expect_not_in "and its typed key is not echoed back" "$KB" "$CFG_B"

echo
echo "=========== the Linux peer, behind the NAT, kernel WireGuard ==========="
KEEP=10; [ "$MODE" = off ] && KEEP=0
ip netns exec c ip link add wg0 type wireguard
printf '%s\n' "$KC" > /tmp/kc; chmod 600 /tmp/kc
ip netns exec c wg set wg0 private-key /tmp/kc peer "$PA1" endpoint 192.0.2.1:51821 \
  allowed-ips 0.0.0.0/0 persistent-keepalive "$KEEP"
rm -f /tmp/kc
ip netns exec c ip addr add 10.255.1.2/30 dev wg0
ip netns exec c ip link set wg0 up
ip netns exec c ip link add dummy0 type dummy
ip netns exec c ip addr add 10.3.0.1/24 dev dummy0; ip netns exec c ip link set dummy0 up
ip netns exec c vtysh -N c -c "conf t" -c "router bgp 4200000003" \
  -c "bgp router-id 10.3.0.1" -c "no bgp ebgp-requires-policy" \
  -c "neighbor 10.255.1.1 remote-as external" -c "neighbor 10.255.1.1 timers 3 9" \
  -c "neighbor 10.255.1.1 timers connect 5" \
  -c "address-family ipv4 unicast" -c "network 10.3.0.0/24" -c end >/dev/null 2>&1
echo "  c: keepalive $KEEP s, endpoint 192.0.2.1:51821"

# ------------------------------------------------------------ what "up" is
bgp_state() {
  vt "$1" "show bgp neighbors $2 json" | python3 -c '
import json, sys
try: print(json.load(sys.stdin)[sys.argv[1]]["bgpState"])
except Exception: print("none")' "$2"; }
est() { [ "$(bgp_state "$1" "$2")" = Established ]; }
in_fib_via() { vb "$1" show ip fib "$2" | grep -q "$3"; }
pings() {  # <box> <destination> <source interface> -> answered of 5, sent by VPP
  vb "$1" ping "$2" source "$3" repeat 5 interval 0.2 \
    | sed -n 's/.*Statistics: [0-9]* sent, \([0-9]*\) received.*/\1/p'; }
wait_for() { _s=$1; shift; _n=0
  until "$@" || [ "$_n" -ge "$_s" ]; do sleep 1; _n=$((_n + 1)); done; "$@"; }

assert_up() {  # <label>
  echo
  echo "=========== over the tunnels: $1 ==========="
  wait_for 60 est a 10.255.0.2; wait_for 60 est a 10.255.1.2
  wait_for 30 in_fib_via a 10.2.0.0/24 tun0; wait_for 30 in_fib_via a 10.3.0.0/24 tun1
  expect "$1: BGP Established box to box ($(bgp_state a 10.255.0.2))" est a 10.255.0.2
  expect "$1: BGP Established to the Linux peer behind NAT ($(bgp_state a 10.255.1.2))" \
    est a 10.255.1.2
  expect "$1: box b's route in box a's dataplane, via tun0" in_fib_via a 10.2.0.0/24 tun0
  expect "$1: the Linux peer's route in box a's dataplane, via tun1" in_fib_via a 10.3.0.0/24 tun1
  PB_=$(pings a 10.2.0.1 loop0); PC_=$(pings a 10.3.0.1 loop0)
  expect "$1: loopback to loopback, box to box, VPP to VPP (${PB_:-0}/5)" test "${PB_:-0}" = 5
  expect "$1: and to the Linux peer's network (${PC_:-0}/5)" test "${PC_:-0}" = 5
  LX=$(ip netns exec c ping -c 3 -i 0.2 -I 10.3.0.1 10.1.0.1 2>&1 | sed -n 's/.* \([0-9]*\) received.*/\1/p')
  expect "$1: and the Linux peer reaches box a's loopback (${LX:-0}/3)" test "${LX:-0}" = 3
  if [ "${PC_:-0}" != 5 ] || ! est a 10.255.1.2; then
    echo "    -- as it stands:"
    hx a -c "show tunnel" | sed 's/^/      a: /'
    ip netns exec c wg show wg0 | grep -v -i key | sed 's/^/      c: /'
    vb a show errors | awk 'NR>1 && $1+0>0' | sed 's/^/      a: /'
    ip netns exec n conntrack -L 2>/dev/null | sed 's/^/      n: /'
  fi
}
assert_up "after the commit"

# ------------------------------------------------------------ the screens
echo
echo "=========== what box a says, and what it never says ==========="
ST=$(hx a -c "show tunnel" 2>&1); echo "$ST" | sed 's/^/  /'
expect_in "show tunnel: tun0 is WireGuard, not called unencrypted" "tun0  wireguard" "$ST"
expect_in "it gives this end's public key, the one generate printed" "public key    $PA0" "$ST"
expect_in "and tun1's" "public key    $PA1" "$ST"
expect_in "the private key is set and not shown" "private key   set, not shown" "$ST"
expect_in "so is the preshared key" "preshared key set, not shown" "$ST"
expect_in "the peer is established" "peer state    established" "$ST"
expect_in "box a learned the Linux peer at the NAT's address" "peer now      192.0.2.3:" "$ST"
expect "the last handshake is on the screen, in seconds" \
  sh -c "echo \"\$0\" | grep -q 'handshake     [0-9]* s ago'" "$ST"
expect "and the bytes" sh -c "echo \"\$0\" | grep -Eq 'bytes         in [1-9][0-9]*, out [1-9]'" "$ST"
SI=$(hx a -c "show interface" 2>&1)
expect_in "show interface names its kind" "tun0: tunnel, wireguard" "$SI"
RC=$(hx a -c "show running-config" 2>&1)
echo "$RC" | sed -n '/^interface tun0/,/exit/p' | sed 's/^/  /'
CONF=$(hx a -c configure -c "show configuration" -c "interface tun0" -c "show this" \
          -c exit -c exit 2>&1)
CMP=$(hx a -c configure -c "interface tun0" -c "tunnel wireguard private-key generate" \
         -c exit -c "show configuration compare" -c "rollback 0" -c exit 2>&1)
echo "$CMP" | grep -i "private-key" | sed 's/^/  compare: /'
expect_in "compare shows the key changing, masked" "+ tunnel wireguard private-key <set, not shown>" "$CMP"
# The API's two readings, through the functions the server calls: GetConfig's
# lines and fields (typedcfg) and ListTunnels' (Shell.tunnels_data).
API=$(ip netns exec a env $(boxenv a) python3 - <<'EOF' 2>&1
import json, sys
sys.path.insert(0, "/src/src/prismash")
sys.argv = ["prismash"]
import prismash, typedcfg
sh = prismash.Shell()
cfg = sh.running_config()
print("LINES", json.dumps(typedcfg.shown_lines(cfg.text().splitlines())))
print("TYPED", json.dumps(typedcfg.tunnels_typed(cfg)))
rows = [{k: v for k, v in r.items() if not k.startswith("_")}
        for r in sh.tunnels_data()]
print("LIST", json.dumps(rows))
EOF
)
echo "$API" | sed -n 's/^LIST /  ListTunnels: /p' | cut -c1-400
expect_in "the API's tunnel says private_key_set" '"private_key_set": true' "$API"
expect "and ListTunnels a handshake age" sh -c "echo \"\$0\" | grep -Eq '\"handshake_age_seconds\": [0-9]+'" "$API"
expect "and bytes" sh -c "echo \"\$0\" | grep -Eq '\"rx_bytes\": [1-9]'" "$API"
SAVE=$(hx a -c save 2>&1)
# Box a's keys, from the one place they are written whole: the saved file.
KA0=$(sed -n '/^interface tun0/,/exit/s/^ tunnel wireguard private-key //p' /etc/prisma-routing/a/prisma-routing.conf)
KA1=$(sed -n '/^interface tun1/,/exit/s/^ tunnel wireguard private-key //p' /etc/prisma-routing/a/prisma-routing.conf)
expect "the saved file holds box a's keys, so the box can reload them" \
  test "${#KA0}" = 44 -a "${#KA1}" = 44
expect "and it is not world-readable ($(stat -c %a /etc/prisma-routing/a/prisma-routing.conf))" \
  sh -c "stat -c %a /etc/prisma-routing/a/prisma-routing.conf | grep -q '0\$'"
AGENT=$(ip netns exec a env PRISMA_VPPCTL=/usr/local/bin/vppctl-a \
  VPPCTL=/usr/local/bin/vppctl-a PRISMA_STATS_SOCKET=/run/vpp/a/stats.sock \
  python3 - <<'EOF' 2>&1
import importlib.machinery, importlib.util
loader = importlib.machinery.SourceFileLoader("agent", "/src/appliance/prisma-routing-snmp-agent")
spec = importlib.util.spec_from_loader("agent", loader)
agent = importlib.util.module_from_spec(spec)
loader.exec_module(agent)
for o, t, v in agent.more_rows("P", {"wg": agent.parse_bpa_wireguard(
        agent.vppctl("show bpa wireguard") or "")}):
    print(o, t, v)
EOF
)
echo "$AGENT" | sed 's/^/  prWgPeerTable: /'
expect_in "SNMP: prWgPeerInterface names tun0" "P.23.1.1.2.1 string tun0" "$AGENT"
expect_in "SNMP: established" "P.23.1.1.3.1 integer 1" "$AGENT"
expect "SNMP: a handshake age in seconds" sh -c "echo \"\$0\" | grep -Eq 'P.23.1.1.5.1 integer [0-9]+$'" "$AGENT"
expect "SNMP: bytes in" sh -c "echo \"\$0\" | grep -Eq 'P.23.1.1.7.1 counter64 [1-9]'" "$AGENT"
# EVERY SCREEN, every key. The secrets are box a's two private keys, box b's
# and the preshared key; the logs are both dataplanes' and the commits'.
SCREENS="$CFG_A$CFG_B$ST$SI$RC$CONF$CMP$API$SAVE$AGENT$(hx b -c 'show running-config' 2>&1)$(hx b -c 'show tunnel' 2>&1)$(cat /tmp/vpp-a.log /tmp/vpp-b.log)"
for k in "$KA0" "$KA1" "$KB"; do
  expect_not_in "no screen, API reading, agent row or log shows a private key ($(echo "$k" | cut -c1-6)...)" "$k" "$SCREENS"
done
# The preshared key was printed ONCE, by generate - in CFG_A - and nowhere else.
expect_not_in "nor the preshared key, after the prompt that made it" "$PSK" \
  "$CFG_B$ST$SI$RC$CONF$CMP$API$SAVE$AGENT$(hx b -c 'show running-config' 2>&1)"
expect_in "show running-config says the key is set" "tunnel wireguard private-key <set, not shown>" "$RC"
expect_in "show this inside the block does too" "tunnel wireguard preshared-key <set, not shown>" "$CONF"

# ------------------------------------------------------------ refusals
echo
echo "=========== what commit check refuses ==========="
REF=$(hx a -c configure -c "interface tun0" -c "tunnel underlay vrf 10" -c exit \
        -c "interface tun1" -c "ipv4 address 10.255.2.1/24" -c exit \
        -c "commit check" -c "rollback 0" -c exit 2>&1)
echo "$REF" | grep -E "error|warning" | sed 's/^/  /'
expect_in "an underlay vrf on WireGuard is refused, saying why" \
  "tunnel underlay vrf on a WireGuard tunnel" "$REF"
expect_in "an address with no far end is refused" "10.255.2.1/24 has no far end" "$REF"

# ------------------------------------------------------------ save, and a reboot
echo
echo "=========== saved, both boxes stopped, and the saved files loaded ==========="
hx b -c save 2>&1 | tail -1 | sed 's/^/  b: /'
for x in a b; do stop_frr_box "$x"; stop_vpp "$x"; done
for x in a b; do start_vpp "$x"; start_frr_box "$x"; done
expect "the restarted dataplane has no tunnel until the file is loaded" \
  sh -c "! vppctl -s /run/vpp/a/cli.sock show interface | grep -q '^tun0'"
for x in a b; do
  LOAD=$(hx "$x" --load "/etc/prisma-routing/$x/prisma-routing.conf" 2>&1)
  echo "$LOAD" | tail -2 | sed "s/^/  $x load: /"
done
assert_up "after save, restart and load"
ST2=$(hx a -c "show tunnel tun0" 2>&1)
expect_in "the reloaded tun0 has the same public key" "public key    $PA0" "$ST2"
expect_in "and its peer is established again" "peer state    established" "$ST2"

# ------------------------------------------------------------ the NAT, idle
echo
echo "=========== the NAT left idle for 45 s, its timeout 20 s ==========="
# BGP to the Linux peer shut on both sides first: its keepalives every 3 s
# would hold the NAT's mapping by themselves, and the question is what the
# WireGuard keepalive does.
hx a -c configure -c "router bgp 4200000001" -c "neighbor 10.255.1.2 shutdown" \
  -c exit -c commit >/dev/null 2>&1
ip netns exec c vtysh -N c -c "conf t" -c "router bgp 4200000003" \
  -c "neighbor 10.255.1.1 shutdown" -c end >/dev/null 2>&1
sleep 45
IDLE=$(pings a 10.255.1.2 tun1)
expect "after 45 s idle box a still reaches the peer behind NAT (${IDLE:-0}/5; keepalive $KEEP s)" \
  test "${IDLE:-0}" = 5

echo
for x in a b; do stop_frr_box "$x"; stop_vpp "$x"; done
stop_frr_box c
verdict
