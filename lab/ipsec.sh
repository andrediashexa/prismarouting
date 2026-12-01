#!/bin/sh
# OFF-RED-AT-LEAST: 10
# (the off run: box a's IKE daemon is never started - its tunnels are made
# and nothing negotiates them, so no BGP session, route or ping crosses one,
# and commit check says no IKE daemon answers)
# IPsec tunnels (#628): two Prisma boxes and strongSwan behind NAT, eBGP over all.
#
#   sh tools/lab.sh ipsec       -> LAB PASSED
#   sh tools/lab.sh ipsec off   -> LAB FAILED: box a's IKE daemon not started
#
#   netns a: Prisma a (hub)        netns b: Prisma b              netns s: strongSwan 5.9.8
#   loop0 10.1.0.1/24              loop0 10.2.0.1/24              dummy0 10.3.0.1/24, FRR bgpd
#   tun0 10.255.0.1/30 ==IPsec, PSK== tun0 10.255.0.2/30
#   tun2 10.255.2.1/30 ==GRE over IPsec== tun2 10.255.2.2/30
#   tun1 10.255.1.1/30 ======IPsec, certificates, no destination====== xfrm0 10.255.1.2/30
#   host-a-u 192.0.2.1/24          host-b-u 192.0.2.2/24          s-i 172.16.0.2/24
#        \______________ bridge wan ______________/                   |
#                            \__ n-o 192.0.2.3/24 [netns n: masquerade, random ports] n-i
#
# EVERYTHING ON THE TWO BOXES IS TYPED AT THE VTY, certificates included
# (`ipsec pki import`, the PEM on its standard input). Each box's IKE daemon
# is the prisma-ike container's own entrypoint (appliance/prisma-ike-
# entrypoint: charon and src/ike/ikesync.py), run in that box's namespace
# with its own /run, /etc/prisma-routing/ike and log - what the container
# mounts. Box a does not know where the strongSwan peer is: tun1 has no
# destination, and the peer comes through a NAT that picks a random port,
# then another port, then another address.
#
# Asked: BGP Established over the three tunnels, the routes in the
# DATAPLANE's table, pings sent by VPP; the screens, the API, the SNMP rows
# and `show log`, and that no key is on any of them; the weak suites refused
# with their reason; rekeys every 30 s each way with the loss counted; the
# peer restarted, box b's IKE daemon restarted, the path cut and back; the
# NAT's mapping and then its address changed; save, restart, load.
MODE=${1:-on}
set -u
. /src/lab/lib.sh
. /src/lab/verdict.sh
mkdir -p /run/vpp /vpp_plugins /etc/prisma-routing /tmp/ipsec
(cd /src/.build-vpp && ninja >/dev/null 2>&1) || {
  mkdir -p /src/.build-vpp && cd /src/.build-vpp && cmake -G Ninja /src >/dev/null && ninja >/dev/null
}
cd /src
use_binary_api
# The crypto engines (in the dataplane image since #627) and what the
# prisma-ike image installs (build/Dockerfile.ike), from Debian 12 and the
# VPP pin, kept in /var/cache/prisma/sdwan (/cache).
VPP_PIN=$(dpkg-query -W -f='${Version}' vpp)
apt-get -o Dir::Cache::archives=/cache/apt install -y -qq \
  "vpp-crypto-engines=$VPP_PIN" >/dev/null 2>&1
apt-get -o Dir::Cache::archives=/cache/apt install -y -qq --no-install-recommends \
  strongswan-charon strongswan-swanctl libstrongswan-standard-plugins \
  iptables conntrack >/dev/null 2>&1
for p in vpp-crypto-engines strongswan-charon strongswan-swanctl iptables conntrack; do
  dpkg -s "$p" >/dev/null 2>&1 || { echo "$p did not install"; exit 1; }
done
# The peer's strongSwan configuration is Debian's own; the boxes' gets the
# product's file on top, as the image has it.
mkdir -p /etc/netns/s
cp /etc/strongswan.conf /etc/netns/s/strongswan.conf
cp -r /etc/strongswan.d /etc/netns/s/strongswan.d
cp /src/appliance/strongswan-prisma.conf /etc/strongswan.d/zz-prisma.conf
mkdir -p /usr/lib/prisma-ike && cp /src/src/ike/*.py /usr/lib/prisma-ike/

# ------------------------------------------------------------ the boxes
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
  _m=1; [ "$1" = b ] && _m=2
  vb "$1" create host-interface name "$1-u" hw-addr "02:00:00:00:0c:0$_m" >/dev/null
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
  # mgmtd and staticd take no -f (lab/lib.sh's start_frr): given one they
  # print their usage and exit - lab/wireguard.sh, which this was copied
  # from, never had them running.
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
           "/etc/prisma-routing/$1/ike" "/var/log/prisma-routing/$1/ike"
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
       "PRISMA_IKE_DIR=$_e/ike PRISMA_IPSEC_RECORD=$_e/ike/tunnels.json" \
       "PRISMA_IKE_STATE=/run/prisma-routing/$1/ike/sas.json" \
       "PRISMA_PEER_CONFIG=$_e/peer.conf" \
       "PRISMA_CONFIG_PENDING=/run/prisma-routing/$1/config-pending.json"
}
hx() {  # <box> <prismash arguments...>
  _b=$1; shift
  # shellcheck disable=SC2046
  ip netns exec "$_b" env $(boxenv "$_b") python3 /src/src/prismash/prismash.py "$@"
}
vt() { _b=$1; shift; ip netns exec "$_b" vtysh -N "$_b" -c "$*" 2>/dev/null; }

# ike_start <box>: the prisma-ike container's entrypoint in the box's
# namespace, with what compose.yaml mounts: /run/prisma-routing/ike,
# /etc/prisma-routing/ike and /var/log/prisma-routing/ike - the box's own -
# and /run/vpp; a private /run otherwise, so that the boxes' charons do not
# share a pid file.
ike_start() {
  [ "$MODE" = off ] && [ "$1" = a ] && { echo "  OFF: box a's IKE daemon not started"; return; }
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
  " >> "/tmp/ipsec/ike-$1.log" 2>&1 &
  echo $! > "/tmp/ipsec/ike-$1.pid"
  _n=0
  until [ -S "/run/prisma-routing/$1/ike/charon.vici" ] || [ "$_n" -ge 20 ]; do
    sleep 1; _n=$((_n + 1)); done
}
ike_stop() {  # <box>: SIGTERM, as docker stop sends it
  _p=$(cat "/tmp/ipsec/ike-$1.pid" 2>/dev/null)
  [ -n "$_p" ] && kill "$_p" 2>/dev/null
  _n=0
  while [ -n "$_p" ] && kill -0 "$_p" 2>/dev/null && [ "$_n" -lt 20 ]; do
    sleep 1; _n=$((_n + 1)); done
  rm -f "/tmp/ipsec/ike-$1.pid" "/run/prisma-routing/$1/ike/charon.vici"
}

# ------------------------------------------------------------ the peer
# strongSwan as a third party runs it: an XFRM interface (if_id 42), its own
# certificate from the lab CA, initiating to the hub and keeping it up.
S_REKEY=0
s_conf() {
  d=/etc/netns/s/swanctl
  mkdir -p $d/x509 $d/x509ca $d/private
  cp /tmp/ipsec/ca.pem $d/x509ca/; cp /tmp/ipsec/s.pem $d/x509/
  cp /tmp/ipsec/s.key $d/private/
  cat > $d/swanctl.conf <<CONF
connections {
  hub {
    version = 2
    local_addrs = 172.16.0.2
    remote_addrs = ${S_HUB:-192.0.2.1}
    proposals = aes256gcm16-prfsha384-ecp384
    rekey_time = ${S_IKE_REKEY:-0}s
    reauth_time = 0s
    dpd_delay = 10s
    keyingtries = 0
    local { auth = pubkey
            certs = s.pem
            id = s.example }
    remote { auth = pubkey
             id = hub.example }
    children {
      net {
        local_ts = 0.0.0.0/0
        remote_ts = 0.0.0.0/0
        esp_proposals = aes256gcm16
        if_id_in = 42
        if_id_out = 42
        rekey_time = ${S_REKEY}s
        life_time = $(( S_REKEY > 0 ? S_REKEY * 2 : 3600 ))s
        rand_time = 0s
        start_action = start
        dpd_action = restart
        close_action = start
      }
    }
  }
}
CONF
  cat > /etc/netns/s/strongswan.d/zz-lab.conf <<CONF
charon {
  install_routes = no
  retransmit_tries = 3
  retransmit_timeout = 2
  filelog { lab { path = /tmp/ipsec/charon-s.log
                  flush_line = yes
                  default = 1
                  time_format = %H:%M:%S } }
}
CONF
}
s_pid() { ip netns pids s 2>/dev/null | while read -r p; do
  [ "$(cat /proc/$p/comm 2>/dev/null)" = charon ] && echo "$p"; done | head -1; }
sw() { nsenter -t "$(s_pid)" -m -n swanctl "$@" 2>&1; }
s_stop() {  # <signal>: TERM, or KILL for a peer that dies
  _p=$(s_pid); [ -n "$_p" ] && kill "-${1:-TERM}" "$_p"
  _n=0; while [ -n "$(s_pid)" ] && [ $_n -lt 10 ]; do sleep 1; _n=$((_n + 1)); done
  ip netns exec s ip xfrm state flush
}
s_start() {
  s_conf
  ip netns exec s unshare -m sh -c 'mount -t tmpfs tmpfs /run; exec /usr/lib/ipsec/charon' \
    > /dev/null 2>&1 &
  _n=0
  until [ -n "$(s_pid)" ] && sw --stats >/dev/null 2>&1 || [ $_n -ge 15 ]; do
    sleep 1; _n=$((_n + 1)); done
  sw --load-all > /dev/null 2>&1 || sw --load-all 2>&1 | tail -3 | sed 's/^/  s: /'
}

# ------------------------------------------------------------ the wire
for x in a b s n; do ip netns add "$x"; ip netns exec "$x" ip link set lo up; done
for x in a b; do seams "$x"; done
ip link add wan type bridge; ip link set wan up
for x in a b n; do
  e=$x-u; [ $x = n ] && e=n-o
  ip link add "$e" type veth peer name "$x-br"
  ip link set "$x-br" master wan; ip link set "$x-br" up
  ip link set "$e" netns "$x"; ip netns exec "$x" ip link set "$e" up
done
# THE VETH UNDER A BOX'S WAN MUST NOT ANSWER ARP. The VTY pairs host-<box>-u
# into Linux with the box's address, in the same namespace as the veth the
# dataplane reads with af_packet, and Linux answers an ARP for any address it
# holds on any interface: measured, box a learned 192.0.2.2 at the veth's MAC
# about half the time, box b's dataplane dropped every frame as "l3 mac
# mismatch", and the two tunnels between the boxes carried nothing.
for x in a b; do ip netns exec "$x" ip link set "$x-u" arp off; done
ip netns exec n ip addr add 192.0.2.3/24 dev n-o
ip link add n-i type veth peer name s-i
ip link set n-i netns n; ip link set s-i netns s
ip netns exec n ip addr add 172.16.0.1/24 dev n-i; ip netns exec n ip link set n-i up
ip netns exec s sh -c 'ip addr add 172.16.0.2/24 dev s-i; ip link set s-i up
  ip route add default via 172.16.0.1
  ip link add xfrm0 type xfrm dev s-i if_id 42
  ip addr add 10.255.1.2/30 dev xfrm0; ip link set xfrm0 up
  ip link add dummy0 type dummy; ip addr add 10.3.0.1/24 dev dummy0; ip link set dummy0 up'
ip netns exec n sysctl -qw net.ipv4.ip_forward=1
# A port of the NAT's choosing at every new mapping (--random): the hub must
# follow whatever port a branch comes from.
ip netns exec n iptables -t nat -A POSTROUTING -o n-o -j MASQUERADE --random
ip netns exec n sysctl -qw net.netfilter.nf_conntrack_udp_timeout=30
ip netns exec n sysctl -qw net.netfilter.nf_conntrack_udp_timeout_stream=30
for x in a b; do start_vpp "$x"; start_frr_box "$x"; done
start_frr_box s
echo "  VPP $VPP_PIN, strongSwan $(dpkg-query -W -f='${Version}' strongswan-charon), $(vb a show crypto engines | awk 'NR>1{printf "%s ", $1}')"

# ------------------------------------------------------------ the certificates
# A lab CA, the hub's certificate and the peer's, made here and now with
# openssl; they exist only in this container.
( cd /tmp/ipsec
  openssl req -x509 -newkey rsa:2048 -nodes -keyout ca.key -out ca.pem -days 2 \
    -subj "/CN=IPsec lab CA 628" >/dev/null 2>&1
  for n in hub s; do
    openssl req -newkey rsa:2048 -nodes -keyout $n.key -out $n.csr \
      -subj "/CN=$n.example" >/dev/null 2>&1
    printf 'subjectAltName=DNS:%s.example\n' $n > $n.ext
    openssl x509 -req -in $n.csr -CA ca.pem -CAkey ca.key -CAcreateserial \
      -out $n.pem -days 2 -extfile $n.ext >/dev/null 2>&1
  done )
HUBKEY=$(sed -n 2p /tmp/ipsec/hub.key)   # a line of the hub's key, to look for

for x in a b; do ike_start "$x"; done

echo
echo "=========== box a: the PKI, imported at the VTY ==========="
PKI1=$(cat /tmp/ipsec/ca.pem | hx a -c "ipsec pki import ca lab-ca" 2>&1)
PKI2=$(cat /tmp/ipsec/hub.pem /tmp/ipsec/hub.key | hx a -c "ipsec pki import certificate hub" 2>&1)
PKI3=$(hx a -c "show ipsec pki" 2>&1)
echo "$PKI3" | sed 's/^/  /'
expect_in "the CA is imported" "lab-ca  ca" "$PKI3"
expect_in "the hub's certificate, its key held and not shown" \
  "hub  certificate, private key held, not shown" "$PKI3"
expect_in "show ipsec pki gives the subject" "CN=hub.example" "$PKI3"
expect_not_in "and never the key" "$HUBKEY" "$PKI1$PKI2$PKI3"

echo
echo "=========== box a, typed at its VTY: the hub ==========="
CFG_A=$(hx a -c configure \
  -c "interface host-a-u" -c "ipv4 address 192.0.2.1/24" -c exit \
  -c "interface loop0" -c "ipv4 address 10.1.0.1/24" -c "no shutdown" -c exit \
  -c "interface tun0" -c "tunnel mode ipsec" -c "tunnel source 192.0.2.1" \
  -c "tunnel destination 192.0.2.2" -c "tunnel ipsec preshared-key generate" \
  -c "ipv4 address 10.255.0.1/30" -c "mtu 1400" -c "tcp-mss 1300" -c exit \
  -c "interface tun1" -c "tunnel mode ipsec" -c "tunnel source 192.0.2.1" \
  -c "tunnel ipsec certificate hub" -c "tunnel ipsec ca lab-ca" \
  -c "tunnel ipsec local-id hub.example" -c "tunnel ipsec remote-id s.example" \
  -c "ipv4 address 10.255.1.1/30" -c "mtu 1400" -c exit \
  -c "interface tun2" -c "tunnel mode gre" -c "tunnel source 192.0.2.1" \
  -c "tunnel destination 192.0.2.2" -c "tunnel protection ipsec" \
  -c "tunnel ipsec preshared-key generate" -c "tunnel ipsec local-id hub-gre" \
  -c "tunnel ipsec remote-id branch-gre" \
  -c "ipv4 address 10.255.2.1/30" -c "mtu 1400" -c exit \
  -c "router bgp 4200000001" -c "bgp router-id 10.1.0.1" -c "no bgp ebgp-requires-policy" \
  -c "neighbor 10.255.0.2 remote-as external" -c "neighbor 10.255.0.2 timers 3 9" \
  -c "neighbor 10.255.0.2 timers connect 5" \
  -c "neighbor 10.255.1.2 remote-as external" -c "neighbor 10.255.1.2 timers 3 9" \
  -c "neighbor 10.255.1.2 timers connect 5" \
  -c "address-family ipv4 unicast" -c "network 10.1.0.0/24" -c exit -c exit \
  -c "commit check" -c commit 2>&1)
echo "$CFG_A" | sed 's/^/  a: /'
expect_in "box a commits three IPsec-protected tunnels" "commit complete" "$CFG_A"
if [ "$MODE" = off ]; then
  expect_in "commit check says no IKE daemon answers" "no IKE daemon answers" "$CFG_A"
else
  expect_not_in "and commit check finds the IKE daemon" "no IKE daemon answers" "$CFG_A"
fi
PSK0=$(echo "$CFG_A" | grep -A2 "tun0: a preshared key was generated" | tail -1 | tr -d ' ')
PSK2=$(echo "$CFG_A" | grep -A2 "tun2: a preshared key was generated" | tail -1 | tr -d ' ')
expect "generate printed tun0's preshared key, once (${#PSK0} characters)" test "${#PSK0}" = 43
expect "and tun2's" test "${#PSK2}" = 43

echo
echo "=========== box b, typed at its VTY: a branch, the keys box a made ==========="
CFG_B=$(hx b -c configure \
  -c "interface host-b-u" -c "ipv4 address 192.0.2.2/24" -c exit \
  -c "interface loop0" -c "ipv4 address 10.2.0.1/24" -c "no shutdown" -c exit \
  -c "interface tun0" -c "tunnel mode ipsec" -c "tunnel source 192.0.2.2" \
  -c "tunnel destination 192.0.2.1" -c "tunnel ipsec preshared-key $PSK0" \
  -c "ipv4 address 10.255.0.2/30" -c "mtu 1400" -c exit \
  -c "interface tun2" -c "tunnel mode gre" -c "tunnel source 192.0.2.2" \
  -c "tunnel destination 192.0.2.1" -c "tunnel protection ipsec" \
  -c "tunnel ipsec preshared-key $PSK2" -c "tunnel ipsec local-id branch-gre" \
  -c "tunnel ipsec remote-id hub-gre" \
  -c "ipv4 address 10.255.2.2/30" -c "mtu 1400" -c exit \
  -c "router bgp 4200000002" -c "bgp router-id 10.2.0.1" -c "no bgp ebgp-requires-policy" \
  -c "neighbor 10.255.0.1 remote-as external" -c "neighbor 10.255.0.1 timers 3 9" \
  -c "neighbor 10.255.0.1 timers connect 5" \
  -c "address-family ipv4 unicast" -c "network 10.2.0.0/24" -c exit -c exit \
  -c commit 2>&1)
echo "$CFG_B" | tail -3 | sed 's/^/  b: /'
expect_in "box b commits" "commit complete" "$CFG_B"
expect_not_in "and its typed key is not echoed back" "$PSK0" "$CFG_B"

# Each box's IKE daemon has loaded what was committed (sas.json lists it)
# before the peer starts: a strongSwan answered NO_PROPOSAL_CHOSEN does not
# try again by itself.
_n=0
until grep -q '"tun1"' /run/prisma-routing/a/ike/sas.json 2>/dev/null || [ $_n -ge 20 ]; do
  sleep 1; _n=$((_n + 1)); done
echo
echo "=========== the strongSwan peer, behind the NAT, with its certificate ==========="
s_start
ip netns exec s vtysh -N s -c "conf t" -c "router bgp 4200000003" \
  -c "bgp router-id 10.3.0.1" -c "no bgp ebgp-requires-policy" \
  -c "neighbor 10.255.1.1 remote-as external" -c "neighbor 10.255.1.1 timers 3 9" \
  -c "neighbor 10.255.1.1 timers connect 5" \
  -c "address-family ipv4 unicast" -c "network 10.3.0.0/24" -c end >/dev/null 2>&1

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
# back_after <seconds>: how long until box a reaches 10.2.0.1 and 10.3.0.1
# again (pings sent by VPP from loop0), or "never"
back_after() {
  _t0=$(date +%s)
  while [ $(( $(date +%s) - _t0 )) -lt "$1" ]; do
    _x=$(vb a ping "${2:-10.2.0.1}" source loop0 repeat 2 interval 0.2 \
      | sed -n 's/.*Statistics: [0-9]* sent, \([0-9]*\) received.*/\1/p')
    [ "${_x:-0}" -ge 1 ] && { echo $(( $(date +%s) - _t0 )); return; }
    sleep 1
  done
  echo never
}
evidence() {
  echo "    -- as it stands:"
  hx a -c "show ipsec" 2>&1 | sed 's/^/      a: /'
  vb a show ipsec sa | sed 's/^/      a: /'
  vb a show ipsec protect | sed 's/^/      a: /'
  vb a show errors | awk 'NR>1 && $1+0>0' | grep -iE "esp|ipsec|punt|udp" | sed 's/^/      a: /'
  tail -6 /tmp/ipsec/ike-a.log | sed 's/^/      a ike: /'
  sw --list-sas | head -6 | sed 's/^/      s: /'
}

assert_up() {  # <label>
  echo
  echo "=========== over the tunnels: $1 ==========="
  wait_for 90 est a 10.255.0.2; wait_for 90 est a 10.255.1.2
  wait_for 30 in_fib_via a 10.2.0.0/24 tun0; wait_for 30 in_fib_via a 10.3.0.0/24 tun1
  expect "$1: BGP Established box to box over IPsec ($(bgp_state a 10.255.0.2))" est a 10.255.0.2
  expect "$1: BGP Established to strongSwan behind NAT ($(bgp_state a 10.255.1.2))" \
    est a 10.255.1.2
  expect "$1: box b's route in box a's dataplane, via tun0" in_fib_via a 10.2.0.0/24 tun0
  expect "$1: the peer's route in box a's dataplane, via tun1" in_fib_via a 10.3.0.0/24 tun1
  PB_=$(pings a 10.2.0.1 loop0); PS_=$(pings a 10.3.0.1 loop0)
  expect "$1: loopback to loopback, box to box (${PB_:-0}/5)" test "${PB_:-0}" = 5
  expect "$1: and to the peer's network (${PS_:-0}/5)" test "${PS_:-0}" = 5
  LX=$(ip netns exec s ping -c 3 -i 0.2 -I 10.3.0.1 10.1.0.1 2>&1 | sed -n 's/.* \([0-9]*\) received.*/\1/p')
  expect "$1: and the peer reaches box a's loopback (${LX:-0}/3)" test "${LX:-0}" = 3
  PG_=$(pings a 10.255.2.2 tun2)
  expect "$1: across GRE over IPsec (${PG_:-0}/5)" test "${PG_:-0}" = 5
  if [ "${PB_:-0}" != 5 ] || [ "${PS_:-0}" != 5 ] || [ "${PG_:-0}" != 5 ]; then evidence; fi
}
assert_up "after the commit"

# ------------------------------------------------------------ the screens
echo
echo "=========== what box a says, and what it never says ==========="
hx a --watch-events once > /dev/null 2>&1
ST=$(hx a -c "show tunnel" 2>&1); echo "$ST" | sed 's/^/  /'
expect_in "show tunnel: tun0 is IPsec" "tun0  ipsec" "$ST"
expect_in "tun2 is GRE protected by IPsec, not called unencrypted" "tun2  gre, protected by IPsec" "$ST"
expect_not_in "no IPsec tunnel is said to be in clear" "NOT ENCRYPTED" "$ST"
expect_in "the preshared key is set and not shown" "preshared key set, not shown" "$ST"
expect_in "tun1 authenticates by certificate" "certificate hub, CA lab-ca" "$ST"
expect_in "its IKE SA is established" "ike sa        ESTABLISHED" "$ST"
expect_in "box a sees the peer at the NAT's address, behind NAT" "peer now      192.0.2.3:" "$ST"
expect_said "the hub's tun1 waits for any peer" "destination   -: any peer that authenticates" "$ST"
expect "a CHILD SA with its SPIs and age" sh -c "echo \"\$0\" | grep -q 'child sa      in [0-9a-f]* out [0-9a-f]*, INSTALLED'" "$ST"
expect "and the dataplane's bytes on it" sh -c "echo \"\$0\" | grep -Eq 'bytes         in [1-9][0-9]*, out [1-9]'" "$ST"
expect_in "the suite agreed: AES-256-GCM, as offered first" "IPsec ESP, AES_GCM_16-256" "$ST"
SIP=$(hx a -c "show ipsec" 2>&1); echo "$SIP" | sed 's/^/  /'
expect_in "show ipsec: the IKE daemon" "IKE daemon: strongSwan up" "$SIP"
expect "show ipsec: a row per tunnel, established" sh -c "echo \"\$0\" | grep -q '^  tun1 *ESTABLISHED'" "$SIP"
SI=$(hx a -c "show interface" 2>&1)
expect_in "show interface names its kind" "tun0: tunnel, ipsec" "$SI"
RC=$(hx a -c "show running-config" 2>&1)
echo "$RC" | sed -n '/^interface tun0/,/exit/p' | sed 's/^/  /'
expect_in "show running-config masks the key" "tunnel ipsec preshared-key <set, not shown>" "$RC"
CONF=$(hx a -c configure -c "show configuration" -c "interface tun0" -c "show this" \
          -c exit -c exit 2>&1)
expect_in "show this inside the block masks it too" "tunnel ipsec preshared-key <set, not shown>" "$CONF"
CMP=$(hx a -c configure -c "interface tun0" -c "tunnel ipsec preshared-key generate" \
         -c exit -c "show configuration compare" -c "rollback 0" -c exit 2>&1)
NEWPSK=$(echo "$CMP" | grep -A2 "preshared key was generated" | tail -1 | tr -d ' ')
echo "$CMP" | grep -i "preshared-key" | sed 's/^/  compare: /'
expect_in "compare shows the key changing, masked" "+ tunnel ipsec preshared-key <set, not shown>" "$CMP"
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
import apiserver
print("PKI", json.dumps(apiserver.ipsec_pki_items()))
EOF
)
echo "$API" | sed -n 's/^LIST /  ListTunnels: /p' | cut -c1-300
expect_in "the API's tunnel says ike_preshared_key_set" '"ike_preshared_key_set": true' "$API"
expect_in "and names the certificate" '"ike_certificate": "hub"' "$API"
expect_in "ListTunnels: the IKE SA established" '"ike_state": "ESTABLISHED"' "$API"
expect "and a CHILD SA with bytes" sh -c "echo \"\$0\" | grep -Eq '\"bytes_in\": [1-9]'" "$API"
expect_in "ListIpsecPki: the key held, not given" '"key_held": true' "$API"
SAVE=$(hx a -c save 2>&1)
expect "the saved file holds the preshared key, so the box can reload it" \
  grep -q "tunnel ipsec preshared-key $PSK0" /etc/prisma-routing/a/prisma-routing.conf
expect "and it is not world-readable ($(stat -c %a /etc/prisma-routing/a/prisma-routing.conf))" \
  sh -c "stat -c %a /etc/prisma-routing/a/prisma-routing.conf | grep -q '0\$'"
expect "the private key is in the store, not world-readable ($(stat -c %a /etc/prisma-routing/a/ike/private/hub.pem))" \
  sh -c "stat -c %a /etc/prisma-routing/a/ike/private/hub.pem | grep -q '0\$'"
expect_not_in "and not in the configuration" "$HUBKEY" "$(cat /etc/prisma-routing/a/prisma-routing.conf)"
AGENT=$(PRISMA_IKE_STATE=/run/prisma-routing/a/ike/sas.json python3 - <<'EOF' 2>&1
import importlib.machinery, importlib.util, time
loader = importlib.machinery.SourceFileLoader("agent", "/src/appliance/prisma-routing-snmp-agent")
spec = importlib.util.spec_from_loader("agent", loader)
agent = importlib.util.module_from_spec(spec)
loader.exec_module(agent)
for o, t, v in agent.more_rows("P", {"ipsec": agent.ipsec_rows(
        agent.read_ike_state(), time.time())}):
    print(o, t, v)
EOF
)
echo "$AGENT" | sed 's/^/  prIpsecTunnelTable: /'
expect_in "SNMP: prIpsecInterface names tun0" "P.23.2.1.2.1 string tun0" "$AGENT"
expect_in "SNMP: tun1 established" "P.23.2.1.3.2 integer 1" "$AGENT"
expect_in "SNMP: tun1's peer behind the NAT" "P.23.2.1.4.2 string 192.0.2.3:" "$AGENT"
expect "SNMP: bytes in" sh -c "echo \"\$0\" | grep -Eq 'P.23.2.1.7.1 counter64 [1-9]'" "$AGENT"
LOG=$(hx a -c "show log kind ipsec" 2>&1)

# ------------------------------------------------------------ refusals
echo
echo "=========== what commit check refuses, with the reason ==========="
REF=$(hx a -c configure -c "interface tun0" \
        -c "tunnel ipsec ike-proposal 3des-sha1-modp1024" -c exit \
        -c "interface tun1" -c "tunnel ipsec esp-proposal aes256-md5" -c exit \
        -c "commit check" -c "rollback 0" -c exit 2>&1)
REF2=$(hx a -c configure -c "interface tun0" -c "tunnel ipsec ike-version 1" -c exit \
        -c "interface tun1" -c "tunnel ipsec ike-proposal aes256gcm16-prfsha256-modp1024" \
        -c exit -c "commit check" -c "rollback 0" -c exit 2>&1)
REF3=$(hx a -c configure -c "interface tun1" -c "tunnel ipsec esp-proposal des-sha256" \
        -c exit -c "interface tun0" -c "tunnel ipsec ca nosuch" -c exit \
        -c "commit check" -c "rollback 0" -c exit 2>&1)
echo "$REF$REF2$REF3" | grep -E -A2 "^error" | sed 's/^/  /'
expect_said "3DES is refused, with why" "3des is refused in an ike-proposal 3des-sha1-modp1024: 3DES is a 64-bit block cipher" "$REF"
expect_said "MD5 is refused, with why" "md5 is refused in an esp-proposal aes256-md5: MD5 is broken" "$REF"
expect_said "IKEv1 is refused, with why" "IKEv1 is refused IKEv1 is deprecated (RFC 9395)" "$REF2"
expect_said "DH group 2 is refused, with why" "modp1024 is refused in an ike-proposal aes256gcm16-prfsha256-modp1024: DH group 2 is 1024 bits" "$REF2"
expect_said "DES is refused" "des is refused in an esp-proposal des-sha256: DES is a 56-bit key" "$REF3"
expect_said "a CA the box does not hold is refused" "tun0: a ca this box does not hold nosuch:" "$REF3"
expect "every refusal fits 79 columns" sh -c "! echo \"\$0\" | awk 'length > 79' | grep -q ." "$REF$REF2$REF3"

# ------------------------------------------------------------ rekeys
# Each end rekeys its CHILD SA every 30 s and its IKE SA every 60 s, then the
# peer every 20 s: 60 s of pings sent by VPP, ten a second, counted.
rekey_loss() {  # <destination> -> "sent received loss"
  vb a ping "$1" source loop0 repeat 600 interval 0.1 \
    | sed -n 's/.*Statistics: \([0-9]*\) sent, \([0-9]*\) received.*/\1 \2/p'
}
spis() { hx a -c "show tunnel $1" 2>&1 | grep -o "in [0-9a-f]* out [0-9a-f]*" | head -1; }
echo
echo "=========== rekeys: box b's every 30 s, box a's every 30 s, the peer's every 20 s ==========="
hx b -c configure -c "interface tun0" -c "tunnel ipsec sa-lifetime 30" \
  -c "tunnel ipsec ike-lifetime 60" -c exit -c commit > /dev/null 2>&1
wait_for 60 est a 10.255.0.2 > /dev/null
S0=$(spis tun0)
L=$(rekey_loss 10.2.0.1); S1=$(spis tun0)
set -- $L
expect "box b rekeys (initiator), box a answers: ${2:-0} of ${1:-600} back, SPIs $S0 -> $S1" \
  test "${2:-0}" -ge $(( ${1:-600} - 3 )) -a "$S0" != "$S1"
hx a -c configure -c "interface tun0" -c "tunnel ipsec sa-lifetime 30" -c exit \
  -c commit > /dev/null 2>&1
hx b -c configure -c "interface tun0" -c "no tunnel ipsec sa-lifetime" \
  -c "no tunnel ipsec ike-lifetime" -c exit -c commit > /dev/null 2>&1
wait_for 60 est a 10.255.0.2 > /dev/null
S0=$(spis tun0)
L=$(rekey_loss 10.2.0.1); S1=$(spis tun0)
set -- $L
expect "box a rekeys toward box b: ${2:-0} of ${1:-600} back, SPIs $S0 -> $S1" \
  test "${2:-0}" -ge $(( ${1:-600} - 3 )) -a "$S0" != "$S1"
hx a -c configure -c "interface tun0" -c "no tunnel ipsec sa-lifetime" -c exit \
  -c commit > /dev/null 2>&1
# A changed connection does not change an SA made before it: the peer's IKE
# SA is ended and made again on the new one.
S_REKEY=20 s_conf; sw --load-conns > /dev/null
sw --terminate --ike hub > /dev/null; sw --initiate --child net --timeout 20 > /dev/null
wait_for 60 est a 10.255.1.2 > /dev/null
S0=$(spis tun1)
L=$(rekey_loss 10.3.0.1); S1=$(spis tun1)
set -- $L
expect "strongSwan rekeys every 20 s, box a answers: ${2:-0} of ${1:-600} back, SPIs $S0 -> $S1" \
  test "${2:-0}" -ge $(( ${1:-600} - 3 )) -a "$S0" != "$S1"
S_REKEY=0 s_conf; sw --load-conns > /dev/null
sw --terminate --ike hub > /dev/null; sw --initiate --child net --timeout 20 > /dev/null
wait_for 60 est a 10.255.1.2 > /dev/null
echo "  box a's dataplane holds $(vb a show ipsec sa | grep -c '^\[') SAs after the rekeys"

# ------------------------------------------------------------ the peer restarts
echo
echo "=========== the strongSwan peer dies and comes back ==========="
s_stop KILL
sleep 2
s_start
W=$(back_after 90 10.3.0.1)
expect "box a takes the restarted peer's new IKE SA: traffic again after ${W} s" \
  test "$W" != never
# The dataplane holds what the kernel holds, no more: every negotiated SA
# (ids 0x5...) is one charon has in XFRM (its if_id), the restarted peer's
# old ones gone with it.
K_SAS=$(ip netns exec a ip xfrm state | grep -c "if_id")
V_SAS=$(vb a show ipsec sa | grep -c "(0x5")
expect "and the dataplane holds the kernel's SAs, the dead peer's gone ($V_SAS in VPP, $K_SAS in XFRM)" \
  test "$V_SAS" = "$K_SAS"

echo
echo "=========== box b's IKE daemon restarted (its container) ==========="
ike_stop b; ike_start b
W=$(back_after 90 10.2.0.1)
expect "box b's tunnels back after its IKE daemon restarted: ${W} s" test "$W" != never
wait_for 60 est a 10.255.0.2 > /dev/null

echo
echo "=========== the path between a and b cut for 60 s, then back ==========="
hx a --watch-events once > /dev/null 2>&1
ip link set b-br down
_n=0
while hx a -c "show ipsec" 2>/dev/null | grep -q '^  tun0 *ESTABLISHED' && [ $_n -lt 60 ]; do
  sleep 1; _n=$((_n + 1)); done
GONE=$_n
sleep $(( 60 - GONE > 0 ? 60 - GONE : 1 ))
hx a --watch-events once > /dev/null 2>&1
ip link set b-br up
W=$(back_after 120 10.2.0.1)
expect "box a's DPD saw box b gone (${GONE} s after the cut; dpd 10 s, 3 retransmits)" \
  test "$GONE" -lt 60
expect "and the tunnel came back by itself: ${W} s after the path did" test "$W" != never
wait_for 60 est a 10.255.0.2 > /dev/null
hx a --watch-events once > /dev/null 2>&1
LOG=$(hx a -c "show log kind ipsec" 2>&1); echo "$LOG" | tail -6 | sed 's/^/  /'
expect_in "show log: tun0's IKE SA gone" "IPsec tun0: IKE SA gone" "$LOG"
expect_said "show log: and established again" "IPsec tun0: IKE SA established with 192.0.2.2" "$LOG"

# ------------------------------------------------------------ the NAT changes
echo
echo "=========== the NAT forgets the peer: a new port ==========="
P1=$(hx a -c "show tunnel tun1" 2>&1 | sed -n 's/.*peer now      \(192.0.2.3:[0-9]*\).*/\1/p')
ip netns exec n conntrack -F > /dev/null 2>&1
W=$(back_after 60 10.3.0.1)
P2=$(hx a -c "show tunnel tun1" 2>&1 | sed -n 's/.*peer now      \([0-9.]*:[0-9]*\).*/\1/p')
expect "box a follows the peer to its new port ($P1 -> $P2) in ${W} s" \
  test "$W" != never -a "$P1" != "$P2"
expect "the dataplane's SA moved with it" grep -q "moved to 192.0.2.1 -> 192.0.2.3" /tmp/ipsec/ike-a.log

echo
echo "=========== and then a new address: the branch's line got another one ==========="
ip netns exec n sh -c 'ip addr del 192.0.2.3/24 dev n-o; ip addr add 192.0.2.4/24 dev n-o
  conntrack -F >/dev/null 2>&1'
W=$(back_after 60 10.3.0.1)
P3=$(hx a -c "show tunnel tun1" 2>&1 | sed -n 's/.*peer now      \([0-9.]*:[0-9]*\).*/\1/p')
expect "box a follows the peer to its new address ($P3) in ${W} s" \
  sh -c "[ '$W' != never ] && echo '$P3' | grep -q '^192.0.2.4:'"

# ------------------------------------------------------------ no key anywhere
echo
echo "=========== no key on any screen, reading, row or log ==========="
LOGS=$(cat /tmp/vpp-a.log /tmp/vpp-b.log /tmp/ipsec/ike-a.log /tmp/ipsec/ike-b.log \
         /var/log/prisma-routing/a/ike/charon.log /var/log/prisma-routing/b/ike/charon.log \
         /run/prisma-routing/a/ike/sas.json /run/prisma-routing/b/ike/sas.json \
         /var/log/prisma-routing/events.log 2>/dev/null)
SCREENS="$PKI1$PKI2$PKI3$CFG_B$ST$SIP$SI$RC$CONF$API$SAVE$AGENT$LOG$REF$REF2$REF3$(hx b -c 'show running-config' 2>&1)$(hx b -c 'show tunnel' 2>&1)$(hx b -c 'show ipsec' 2>&1)"
for k in "$PSK0" "$PSK2" "$NEWPSK" "$HUBKEY"; do
  [ -n "$k" ] || continue
  expect_not_in "no screen or API reading shows a key ($(echo "$k" | cut -c1-6)...)" "$k" "$SCREENS"
  expect_not_in "nor any log, the IKE daemon's state or the record of events ($(echo "$k" | cut -c1-6)...)" "$k" "$LOGS"
done

# ------------------------------------------------------------ save, and a reboot
echo
echo "=========== saved, both boxes stopped, and the saved files loaded ==========="
hx b -c save 2>&1 | tail -1 | sed 's/^/  b: /'
for x in a b; do ike_stop "$x"; stop_frr_box "$x"; stop_vpp "$x"; done
for x in a b; do start_vpp "$x"; start_frr_box "$x"; ike_start "$x"; done
expect "the restarted dataplane has no tunnel until the file is loaded" \
  sh -c "! vppctl -s /run/vpp/a/cli.sock show interface | grep -q '^tun0'"
for x in a b; do
  LOAD=$(hx "$x" --load "/etc/prisma-routing/$x/prisma-routing.conf" 2>&1)
  echo "$LOAD" | tail -2 | sed "s/^/  $x load: /"
done
assert_up "after save, restart and load"
ST2=$(hx a -c "show running-config" 2>&1)
expect_in "the reloaded tun1 names its certificate again" "tunnel ipsec certificate hub" "$ST2"

echo
for x in a b; do ike_stop "$x"; stop_frr_box "$x"; stop_vpp "$x"; done
s_stop TERM
stop_frr_box s
verdict
