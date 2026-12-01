#!/bin/sh
# SD-WAN 4: strongSwan driving a route-based tunnel in VPP, two ways (#628).
#
# A MEASUREMENT, NOT A PASS OR FAIL. Its table is in docs/sdwan.md section
# 2.1 and it is listed in tools/run-all-labs.sh as not a suite lab.
#
#   sh tools/lab.sh sdwan-sswan                 both candidates, every section
#   sh tools/lab.sh sdwan-sswan glue rekey      one candidate, some sections
#
# Candidates:
#   adapter  VPP's own extras/strongswan/vpp_sswan (the kernel-vpp plugin),
#            built here from VPP 26.06's tree against Debian 12's strongSwan
#            5.9.8 source. It installs the SAs; what binds them to the
#            tunnel interface is lab/sdwan_sswan_bind.py, since the
#            adapter has no notion of one.
#   glue     strongSwan's own kernel-netlink (SAs into Linux XFRM, nothing
#            uses them there) and src/ike/ikesync.py mirroring them into
#            VPP and protecting the interface of their if_id.
# Sections: basic proposals rekey dpd nat dynamic
#
#   netns a                     netns nat                     netns sw
#   VPP box a + charon          Linux router, NAT when asked  strongSwan 5.9.8
#   host-a-u 172.16.0.2 ------- 172.16.0.1 | 203.0.113.1 ---- s-o 203.0.113.2
#   (paired as a-wan, IKE       ...                           xfrm0 10.255.2.2/30
#    through linux_cp)                                        (if_id 42)
#   tun0 (an ipsec itf) 10.255.2.1/30, protected by the SAs charon agreed
#
# IKE reaches charon through linux_cp: VPP punts UDP 500 (unknown port) and
# the SPI-0 packets of 4500 (lcp_interface.c registers for that punt
# reason) to a-wan. ESP never reaches Linux while VPP protects tun0.
set -u
mkdir -p /run/vpp/a /vpp_plugins /tmp/sw
. /src/lab/sdwan-boxes.inc
apt-get install -y -qq vpp-crypto-engines=26.06-release >/dev/null 2>&1
apt-get install -y -qq --no-install-recommends strongswan-charon strongswan-swanctl \
  strongswan-pki libstrongswan-standard-plugins libstrongswan-extra-plugins \
  libcharon-extra-plugins conntrack iptables libssl-dev quilt bzip2 xz-utils >/dev/null 2>&1
command -v swanctl >/dev/null || { echo "strongSwan did not install"; exit 1; }

CANDS=adapter
case "${1:-}" in adapter|glue) CANDS=$1; shift ;; *) CANDS="adapter glue" ;; esac
SECTIONS=${*:-basic proposals rekey dpd nat dynamic}
PSK=sdwan-lab-preshared-key-628
W=/tmp/sw

echo "=== conditions ==="
echo "  VPP $(dpkg-query -W -f='${Version}' vpp), strongSwan $(dpkg-query -W -f='${Version}' strongswan-charon)"
echo "  load average at start: $(cat /proc/loadavg)"

# ---------------------------------------------------------------- the adapter
# Built once into /cache/sswan-build. The ONE change to it is measured:
# vac_create() calls clib_mem_init_thread_safe(), which VPP 26.06's
# libvppinfra no longer exports - built as it is, the plugin links with
# that symbol undefined and charon cannot load it. clib_mem_init() has the
# same arguments.
build_adapter() {
  B=/cache/sswan-build
  if [ ! -f $B/strongswan-5.9.8/config.h ]; then
    rm -rf $B; mkdir -p $B
    tar -xjf /cache/strongswan-src/strongswan_5.9.8.orig.tar.bz2 -C $B
    (cd $B/strongswan-5.9.8 &&
     tar -xJf /cache/strongswan-src/strongswan_5.9.8-5+deb12u6.debian.tar.xz &&
     QUILT_PATCHES=debian/patches quilt push -a -q >/dev/null &&
     ./configure --prefix=/usr --sysconfdir=/etc --libdir=/usr/lib \
       --libexecdir=/usr/lib --enable-mediation --disable-gmp \
       --enable-openssl --enable-swanctl >/dev/null 2>&1)
  fi
  rm -rf $B/vpp_sswan
  cp -r /cache/vpp-src/vpp-26.06/extras/strongswan/vpp_sswan $B/vpp_sswan
  echo "  as shipped: $(cd $B/vpp_sswan && make -s SWANDIR=$B/strongswan-5.9.8 \
      libstrongswan-kernel-vpp.so 2>&1 | grep -c warning) warnings;" \
      "undefined: $(nm -D --undefined-only $B/vpp_sswan/libstrongswan-kernel-vpp.so \
      | grep -c clib_mem_init_thread_safe) x clib_mem_init_thread_safe"
  sed -i 's/clib_mem_init_thread_safe (0, 256 << 20)/clib_mem_init (0, 256 << 20)/' \
    $B/vpp_sswan/kernel_vpp_shared.c
  (cd $B/vpp_sswan && rm -f ./*.o ./*.so &&
   make -s SWANDIR=$B/strongswan-5.9.8 libstrongswan-kernel-vpp.so >/dev/null 2>&1)
  cp $B/vpp_sswan/libstrongswan-kernel-vpp.so /usr/lib/ipsec/plugins/
  echo "  patched: $(nm -D --undefined-only /usr/lib/ipsec/plugins/libstrongswan-kernel-vpp.so \
      | grep -c clib_mem_init_thread_safe) undefined; installed"
}
echo "=== building vpp_sswan ==="
build_adapter

# ---------------------------------------------------------------- box a
# No api-segment prefix: the adapter maps "/vpe-api" and nothing else, and
# reads its counters from /run/vpp/stats.sock (both hard-coded).
start_a() {
  cat > /tmp/startup-a.conf <<CONF
unix { nodaemon cli-listen /run/vpp/a/cli.sock log /tmp/vpp-a.unix.log }
socksvr { socket-name /run/vpp/a/api.sock }
cpu { main-core 2 }
memory { main-heap-size 1G main-heap-page-size 4k }
buffers { buffers-per-numa 65536 page-size 4k }
statseg { socket-name /run/vpp/stats.sock }
linux-cp { lcp-sync }
plugins {
  path /vpp_plugins:/usr/lib/x86_64-linux-gnu/vpp_plugins
  plugin dpdk_plugin.so { disable }
  plugin bpa_plugin.so { disable }
  plugin linux_cp_plugin.so { enable }
}
CONF
  ip netns add a; ip netns exec a ip link set lo up
  ip netns exec a vpp -c /tmp/startup-a.conf > /tmp/vpp-a.log 2>&1 &
  _n=0
  until vppctl -s /run/vpp/a/cli.sock show version >/dev/null 2>&1 || [ $_n -ge 30 ]; do
    sleep 1; _n=$((_n + 1)); done
  vppctl -s /run/vpp/a/cli.sock show version >/dev/null 2>&1 || {
    echo "VPP did not start"; tail -20 /tmp/vpp-a.log; exit 1; }
}

net_up() {
  all_down
  ip netns add nat; ip netns add sw
  ip netns exec nat ip link set lo up; ip netns exec sw ip link set lo up
  start_a
  ip link add a-u type veth peer name n-a
  ip link set a-u netns a; ip link set n-a netns nat
  ip netns exec a ip link set a-u up
  ip link add s-o type veth peer name n-o
  ip link set s-o netns sw; ip link set n-o netns nat
  ip netns exec nat sh -c '
    ip addr add 172.16.0.1/24 dev n-a; ip link set n-a up
    ip addr add 203.0.113.1/24 dev n-o; ip link set n-o up
    sysctl -qw net.ipv4.ip_forward=1'
  ip netns exec sw sh -c '
    ip addr add 203.0.113.2/24 dev s-o; ip link set s-o up
    ip route add 172.16.0.0/24 via 203.0.113.1
    ip link add xfrm0 type xfrm dev s-o if_id 42
    ip addr add 10.255.2.2/30 dev xfrm0; ip link set xfrm0 up'
  vb a create host-interface name a-u >/dev/null
  vb a set interface state host-a-u up
  vb a lcp create host-a-u host-if a-wan >/dev/null
  vb a set interface ip address host-a-u 172.16.0.2/24
  vb a ip route add 0.0.0.0/0 via 172.16.0.1 host-a-u
  ip netns exec a ip route add default via 172.16.0.1 dev a-wan 2>/dev/null
  # The route-based end: an IPsec interface, whose SAs carry the outer
  # addresses - so the far end's address is the SA's, not the interface's.
  # Renamed tun0 as the product names it: the glue finds a tunnel by the
  # name its if_id says (if_id 1 is tun0).
  vb a ipsec itf create instance 0 >/dev/null
  vb a set interface name ipsec0 tun0
  vb a set interface state tun0 up
  vb a set interface ip address tun0 10.255.2.1/30
}

all_down() {
  ours_stop; sw_stop; glue_stop; bind_stop
  for _p in $(pgrep -x vpp_main); do kill "$_p"; done
  _n=0; while pgrep -x vpp_main >/dev/null && [ $_n -lt 10 ]; do sleep 1; _n=$((_n + 1)); done
  for _x in $(ip netns list | awk '{print $1}'); do ip netns del "$_x"; done
  rm -f /dev/shm/vpe-api /dev/shm/global_vm /run/vpp/stats.sock
}

nat_a() {  # box a behind a masquerading NAT (a branch)
  ip netns exec nat sh -c "
    iptables -t nat -A POSTROUTING -o n-o -j MASQUERADE --random
    sysctl -qw net.netfilter.nf_conntrack_udp_timeout=${1:-30}
    sysctl -qw net.netfilter.nf_conntrack_udp_timeout_stream=${1:-30}"
  ip netns exec sw ip route del 172.16.0.0/24 via 203.0.113.1
}
# THE PEER'S PORTS ARE A RANGE, and a change of mapping is a change of
# range. Measured on the first run: after `conntrack -F` the hub's own
# packets to the old port reached the NAT first and became a conntrack
# entry of the NAT host's (a packet to its own address), whose tuple the
# peer's new mapping then collided with - both ways 0/5, and the port the
# same - which is Linux's conntrack, not anything about IKE. With the new
# mapping in another range nothing collides, which is what a NAT that
# rebooted or timed the flow out does.
nat_sw() {  # the peer behind a masquerading NAT (box a is the hub)
  ip netns exec nat sh -c "
    iptables -t nat -A POSTROUTING -o n-a -p udp -j SNAT --to-source 172.16.0.1:40000-40999 --random
    iptables -t nat -A POSTROUTING -o n-a -j MASQUERADE
    sysctl -qw net.netfilter.nf_conntrack_udp_timeout=${1:-30}
    sysctl -qw net.netfilter.nf_conntrack_udp_timeout_stream=${1:-30}"
}

# ---------------------------------------------------------------- certificates
mkcerts() {
  ( cd $W
    openssl req -x509 -newkey rsa:2048 -nodes -keyout ca-key.pem -out ca-cert.pem \
      -days 30 -subj "/CN=SD-WAN lab CA 628" >/dev/null 2>&1
    for n in a sw; do
      openssl req -newkey rsa:2048 -nodes -keyout $n-key.pem -out $n.csr \
        -subj "/CN=$n.example" >/dev/null 2>&1
      printf 'subjectAltName=DNS:%s.example\n' $n > $n.ext
      openssl x509 -req -in $n.csr -CA ca-cert.pem -CAkey ca-key.pem -CAcreateserial \
        -out $n-cert.pem -days 30 -extfile $n.ext >/dev/null 2>&1
    done )
}

# ---------------------------------------------------------------- the two charons
# Each in its namespace with its own /etc (ip netns exec binds
# /etc/netns/<ns>/* over /etc/*). The peer's also gets a private /run, so
# that two charons do not share one pid file and one vici socket.
#
# conf_peer / conf_ours: swanctl.conf from the row's variables.
#   AUTH psk|cert  CHILD_REKEY/IKE_REKEY (each side's own: P_ or O_)
#   DPD seconds  P_REMOTE O_REMOTE  P_PROPOSAL P_ESP  O_PROPOSAL O_ESP
auth_lines() {  # <me> <them>
  if [ "${AUTH:-psk}" = cert ]; then
    printf 'local { auth = pubkey\n certs = %s-cert.pem\n id = %s.example }\nremote { auth = pubkey\n id = %s.example }\n' "$1" "$1" "$2"
  else
    printf 'local { auth = psk\n id = %s.example }\nremote { auth = psk\n id = %s.example }\n' "$1" "$2"
  fi
}
# Ours as the product generates it (src/prismash/ipsec.py): no policies,
# and mobike = no. MOBIKE stops charon's implicit update of a peer's address
# (task_manager_v2.c: "only do implicit updates without MOBIKE"), and the
# kernel's own trigger for one - an XFRM_MSG_MAPPING when ESP arrives from a
# new port - never fires here, since ESP never reaches the kernel: measured,
# with MOBIKE on, a peer behind NAT whose mapping changed was answered at its
# new port and its SA still sent to the old one, 0/5 both ways.
conf_files() {  # <ns> <me> <them> <local addrs> <remote addrs> <if_id> <prefix P|O>
  d=/etc/netns/$1
  mkdir -p $d/swanctl/conf.d $d/swanctl/x509 $d/swanctl/x509ca $d/swanctl/private $d/strongswan.d
  cp /etc/strongswan.conf $d/strongswan.conf
  cp -r /etc/strongswan.d/. $d/strongswan.d/
  cp $W/ca-cert.pem $d/swanctl/x509ca/
  cp $W/$2-cert.pem $d/swanctl/x509/; cp $W/$2-key.pem $d/swanctl/private/
  eval "rk=\${${7}_CHILD_REKEY:-0} ik=\${${7}_IKE_REKEY:-0} pr=\${${7}_PROPOSAL:-aes256gcm16-prfsha384-ecp384} es=\${${7}_ESP:-aes256gcm16}"
  eval "dpd=\${${7}_DPD:-0} act=\${${7}_DPD_ACTION:-clear} start=\${${7}_START:-none}"
  cat > $d/swanctl/swanctl.conf <<CONF
connections {
  t {
    version = 2
    local_addrs = $4
    remote_addrs = $5
    proposals = $pr
    rekey_time = ${ik}s
    reauth_time = 0s
    dpd_delay = ${dpd}s
    unique = replace
    $( [ "$7" = O ] && echo "mobike = no" )
    $(auth_lines "$2" "$3")
    children {
      net {
        local_ts = 0.0.0.0/0
        remote_ts = 0.0.0.0/0
        esp_proposals = $es
        if_id_in = $6
        if_id_out = $6
        $( [ "$7" = O ] && echo "policies = no" )
        rekey_time = ${rk}s
        life_time = $(( ${rk} > 0 ? ${rk} * 2 : 3600 ))s
        rand_time = 0s
        dpd_action = $act
        start_action = $start
        close_action = $act
      }
    }
  }
}
secrets {
  ike-t { id-1 = $2.example
          id-2 = $3.example
          secret = "$PSK" }
}
CONF
  cat > $d/strongswan.d/zz-lab.conf <<CONF
charon {
  install_routes = no
  install_virtual_ip = no
  retransmit_tries = 3
  retransmit_timeout = 2
  $( [ "$1" = a ] && echo "keep_alive = 10s" )
  $( [ "$1" = a ] && [ "$CAND" = adapter ] && echo "plugins { kernel-netlink { load = no } kernel-vpp { load = yes } }" )
  filelog {
    lab { path = $W/charon-$1.log
          flush_line = yes
          default = 1
          ike = 2
          knl = 2
          time_format = %H:%M:%S }
  }
}
CONF
}
sw_stop() {
  [ -f $W/sw.pid ] && kill "$(cat $W/sw.pid)" 2>/dev/null
  rm -f $W/sw.pid; sleep 1
}
sw_start() {  # <remote addrs>
  sw_stop
  conf_files sw sw a "${SW_LOCAL:-203.0.113.2}" "${1:-%any}" 42 P
  rm -f $W/charon-sw.log
  ip netns exec sw unshare -m sh -c 'mount -t tmpfs tmpfs /run; exec /usr/lib/ipsec/charon' \
    > /dev/null 2>&1 &
  _n=0
  until [ -n "$(sw_pid)" ] && sw --stats >/dev/null 2>&1 || [ $_n -ge 15 ]; do sleep 1; _n=$((_n + 1)); done
  sw_pid > $W/sw.pid
  sw --load-all >/dev/null 2>&1 || sw --load-all 2>&1 | tail -3 | sed 's/^/    sw: /'
}
sw_pid() { ip netns pids sw 2>/dev/null | while read -r p; do
  [ "$(cat /proc/$p/comm 2>/dev/null)" = charon ] && echo "$p"; done | head -1; }
sw() { nsenter -t "$(sw_pid)" -m -n swanctl "$@" 2>&1; }

ours_stop() {
  for _p in $(ip netns pids a 2>/dev/null); do
    [ "$(cat /proc/$_p/comm 2>/dev/null)" = charon ] && kill "$_p"; done
  sleep 1; rm -f /run/charon.pid /run/charon.vici
}
ours_start() {  # <remote addrs>
  ours_stop
  conf_files a a sw "172.16.0.2" "${1:-%any}" 1 O
  rm -f $W/charon-a.log
  ip netns exec a /usr/lib/ipsec/charon > /dev/null 2>&1 &
  _n=0
  until ours --stats >/dev/null 2>&1 || [ $_n -ge 15 ]; do sleep 1; _n=$((_n + 1)); done
  ours --load-all >/dev/null 2>&1 || ours --load-all 2>&1 | tail -3 | sed 's/^/    a: /'
  [ "$CAND" = adapter ] && grep -aE "kernel-vpp|failed to load|vac " $W/charon-a.log | head -3 | sed 's/^/    a: /'
  if [ "$CAND" = glue ]; then glue_start; else bind_start; fi
}
ours() { ip netns exec a swanctl "$@" 2>&1; }

# The glue: src/ike/ikesync.py in namespace a, as the product runs it.
glue_stop() { [ -f $W/glue.pid ] && kill "$(cat $W/glue.pid)" 2>/dev/null; rm -f $W/glue.pid; }
glue_start() {
  glue_stop
  ip netns exec a python3 /src/src/ike/ikesync.py --api-socket /run/vpp/a/api.sock \
    --state $W/sas.json --period 2 >> $W/glue.log 2>&1 &
  echo $! > $W/glue.pid
}
# The adapter's missing half: lab/sdwan_sswan_bind.py protects tun0 with
# the SAs the dataplane holds, by the rule ikesync.py applies to the
# kernel's. (A first version of this was a shell loop over vppctl; it
# missed rebinds and its rekey rows measured the loop, not the adapter.)
bind_stop() { [ -f $W/bind.pid ] && kill "$(cat $W/bind.pid)" 2>/dev/null; rm -f $W/bind.pid; }
bind_start() {
  bind_stop
  python3 /src/lab/sdwan_sswan_bind.py /run/vpp/a/api.sock tun0 >> $W/bind.log 2>&1 &
  echo $! > $W/bind.pid
}

# ---------------------------------------------------------------- checks
established() { ours --list-sas | grep -q "net:.*INSTALLED"; }
wait_sa() { _n=0; until established || [ $_n -ge "${1:-20}" ]; do sleep 1; _n=$((_n + 1)); done; established; }
traffic() {
  _a=$(vb a ping 10.255.2.2 repeat 5 interval 0.2 | sed -n 's/.*Statistics: [0-9]* sent, \([0-9]*\) received.*/\1/p')
  _s=$(ip netns exec sw ping -c 5 -i 0.2 -W 1 10.255.2.1 2>/dev/null | sed -n 's/.* \([0-9]*\) received.*/\1/p')
  echo "a->sw ${_a:-0}/5 sw->a ${_s:-0}/5"
}
traffic_ok() { [ "$(traffic)" = "a->sw 5/5 sw->a 5/5" ]; }
# wait_traffic <seconds>: how long until both ways answer, or "never"
wait_traffic() {
  _t0=$(date +%s)
  while [ $(( $(date +%s) - _t0 )) -lt "$1" ]; do
    _a=$(vb a ping 10.255.2.2 repeat 2 interval 0.2 | sed -n 's/.*Statistics: [0-9]* sent, \([0-9]*\) received.*/\1/p')
    [ "${_a:-0}" -ge 1 ] && { echo "$(( $(date +%s) - _t0 ))"; return; }
    sleep 1
  done
  echo never
}
result() { printf '  ROW %-9s %-44s %-8s %s\n' "$CAND" "$1" "$2" "$3"; }
evidence() {
  echo "    -- VPP:"; vb a show ipsec sa 2>&1 | head -8 | sed 's/^/      /'
  vb a show ipsec protect 2>&1 | head -6 | sed 's/^/      /'
  vb a show errors | awk 'NR>1 && $1+0>0' | grep -iE "esp|ipsec|punt|udp" | sed 's/^/      /'
  echo "    -- ours:"; ours --list-sas | head -8 | sed 's/^/      /'
  grep -aE "failed|error|not supported|NOT_SUPPORTED|refused|retransmit|giving up|vac" $W/charon-a.log | tail -8 | sed 's/^/      /'
  [ "$CAND" = glue ] && tail -5 $W/glue.log | sed 's/^/      glue: /'
  [ "$CAND" = adapter ] && tail -3 $W/bind.log | sed 's/^/      bind: /'
  echo "    -- peer:"; sw --list-sas | head -6 | sed 's/^/      /'
}

# row_basic <row> <who initiates: ours|sw>
row_basic() {
  net_up
  if [ "$2" = ours ]; then
    sw_start "%any"; ours_start 203.0.113.2
    ours --initiate --child net --timeout 15 >/dev/null 2>&1 &
  else
    sw_start 172.16.0.2; ours_start "%any"
    sw --initiate --child net --timeout 15 >/dev/null 2>&1 &
  fi
  if wait_sa 20; then
    sleep 2
    t=$(traffic)
    if [ "$t" = "a->sw 5/5 sw->a 5/5" ]; then result "$1" yes "$t"
    else result "$1" no "SA up, $t"; evidence; fi
  else result "$1" no "no CHILD SA in 20 s"; evidence; fi
}

sec_basic() {
  row_basic "psk, ours initiates" ours
  row_basic "psk, the peer initiates" sw
  AUTH=cert row_basic "cert (RFC 7427, a CA), ours initiates" ours
  AUTH=cert row_basic "cert (RFC 7427, a CA), the peer initiates" sw
}

sec_proposals() {
  for p in "aes256gcm16-prfsha384-ecp384|aes256gcm16" \
           "aes256gcm16-prfsha256-ecp256|aes256gcm16-ecp256" \
           "aes256gcm16-prfsha256-curve25519|aes256gcm16" \
           "aes256-sha256-modp2048|aes256-sha256" \
           "aes128gcm16-prfsha256-modp3072|aes128gcm16" \
           "aes256-sha384-ecp384|aes256-sha384" \
           "aes256-sha512-ecp521|aes256-sha512-modp4096"; do
    P_PROPOSAL=${p%|*} O_PROPOSAL=${p%|*} P_ESP=${p#*|} O_ESP=${p#*|} \
      row_basic "proposal ${p%|*} / esp ${p#*|}" ours
  done
}

# rekey_row <row> <who rekeys: peer-child|ours-child|peer-ike|ours-ike> <initiator>
# 60 s of pings from VPP, ten a second, while that end rekeys every 15 s.
rekey_row() {
  case "$2" in
    peer-child) export P_CHILD_REKEY=15 ;; ours-child) export O_CHILD_REKEY=15 ;;
    peer-ike) export P_IKE_REKEY=15 ;; ours-ike) export O_IKE_REKEY=15 ;;
  esac
  row_basic "$1 (setup)" "$3"
  lost=$(vb a ping 10.255.2.2 repeat 600 interval 0.1 | sed -n 's/.*Statistics: \(.*\)/\1/p')
  t=$(traffic)
  n=$(grep -ac "CREATE_CHILD_SA" $W/charon-a.log)
  v=no; [ "$t" = "a->sw 5/5 sw->a 5/5" ] && v=yes
  result "$1" "$v" "60 s: $lost; CREATE_CHILD_SA $n; after: $t"
  echo "      VPP SAs now: $(vb a show ipsec sa | grep -c '^\[')"
  [ $v = no ] && evidence
  unset P_CHILD_REKEY O_CHILD_REKEY P_IKE_REKEY O_IKE_REKEY
}
sec_rekey() {
  rekey_row "CHILD rekeyed by the peer, ours initiator" peer-child ours
  rekey_row "CHILD rekeyed by ours, ours initiator" ours-child ours
  rekey_row "CHILD rekeyed by the peer, ours responder" peer-child sw
  rekey_row "IKE rekeyed by the peer, ours initiator" peer-ike ours
  rekey_row "IKE rekeyed by ours, ours initiator" ours-ike ours
}

sec_dpd() {
  # The peer asks every 5 s: answered, so its SA survives 30 s.
  P_DPD=5 row_basic "peer DPD 5 s (setup)" ours
  sleep 30
  if established && traffic_ok; then result "the peer's DPD answered" yes "30 s, $(traffic)"
  else result "the peer's DPD answered" no "$(traffic)"; evidence; fi
  # Ours with DPD 5 s and restart: the path dies 30 s and comes back.
  O_DPD=5 O_DPD_ACTION=restart row_basic "ours DPD restart (setup)" ours
  ip netns exec nat iptables -A FORWARD -j DROP
  _n=0; while established && [ $_n -lt 60 ]; do sleep 1; _n=$((_n + 1)); done
  established && d=no || d="${_n} s"
  sleep 10
  ip netns exec nat iptables -D FORWARD -j DROP
  w=$(wait_traffic 90)
  v=no; [ "$d" != no ] && [ "$w" != never ] && v=yes
  result "ours DPD: dead path seen, back after" $v "SA gone after $d; traffic again ${w} s after the path returned"
  [ $v = no ] && evidence
  # The peer restarts (charon killed and started, its SAs gone): ours with
  # DPD restart must bring the tunnel back by itself.
  O_DPD=5 O_DPD_ACTION=restart row_basic "peer restart (setup)" ours
  sw_stop; ip netns exec sw ip xfrm state flush; sw_start "%any"
  w=$(wait_traffic 90)
  v=no; [ "$w" != never ] && v=yes
  result "peer restart, ours initiator, DPD restart" $v "traffic again after ${w} s"
  [ $v = no ] && evidence
  # The peer restarts and initiates again (ours the responder): the new IKE
  # SA replaces the old one (unique = replace) and the tunnel carries.
  P_START=start row_basic "peer restart, ours responder (setup)" sw
  sw_stop; ip netns exec sw ip xfrm state flush; P_START=start sw_start 172.16.0.2
  w=$(wait_traffic 60)
  v=no; [ "$w" != never ] && v=yes
  result "peer restart, ours responder" $v "traffic again after ${w} s; VPP SAs $(vb a show ipsec sa | grep -c '^\[')"
  [ $v = no ] && evidence
}

sec_nat() {
  # Ours behind NAT (a branch), initiating; idle 50 s under a 20 s UDP
  # timeout with ours' keepalive (charon's default, 20 s).
  net_up; nat_a 20; sw_start "%any"; ours_start 203.0.113.2
  ours --initiate --child net --timeout 15 >/dev/null 2>&1 &
  if wait_sa 20; then
    sleep 2; t=$(traffic); sleep 50
    s=$(ip netns exec sw ping -c 5 -i 0.2 -W 1 10.255.2.1 2>/dev/null | sed -n 's/.* \([0-9]*\) received.*/\1/p')
    v=no; [ "$t" = "a->sw 5/5 sw->a 5/5" ] && [ "${s:-0}" -gt 0 ] && v=yes
    result "NAT-T, ours behind NAT" $v "$t; after 50 s idle sw->a ${s:-0}/5"
  else result "NAT-T, ours behind NAT" no "no CHILD SA"; fi
  [ "${v:-no}" = no ] && evidence
  # The peer behind NAT, ours the hub: the peer comes from 172.16.0.1 and a
  # random port; then the NAT forgets it (conntrack flushed) and the next
  # packets come from another port - ours must follow.
  net_up; nat_sw 30; ours_start "%any"; P_DPD=5 sw_start 172.16.0.2
  sw --initiate --child net --timeout 15 >/dev/null 2>&1 &
  if wait_sa 20; then
    sleep 2; t=$(traffic)
    p1=$(ours --list-sas | grep -oE "172.16.0.1\[[0-9]+\]" | head -1)
    result "NAT-T, the peer behind NAT, ours the hub" "$([ "$t" = "a->sw 5/5 sw->a 5/5" ] && echo yes || echo no)" "$t; peer at $p1"
    ip netns exec nat timeout 14 tcpdump -ni n-a -c 30 udp > $W/nat-td.txt 2>/dev/null &
    ip netns exec nat sh -c "
      iptables -t nat -R POSTROUTING 1 -o n-a -p udp -j SNAT --to-source 172.16.0.1:50000-50999 --random
      conntrack -F" >/dev/null 2>&1
    ip netns exec sw ping -c 3 -i 0.5 -W 1 10.255.2.1 >/dev/null 2>&1
    sleep 12
    p2=$(ours --list-sas | grep -oE "172.16.0.1\[[0-9]+\]" | head -1)
    t=$(traffic)
    v=no; [ "$t" = "a->sw 5/5 sw->a 5/5" ] && v=yes
    result "the peer's NAT mapping changes" $v "$p1 -> $p2; $t"
    grep -aE "update_sa|not supported|NOT_SUPPORTED|changed|updat" $W/charon-a.log | tail -4 | sed 's/^/      a: /'
    [ -f $W/glue.log ] && grep "moved" $W/glue.log | tail -2 | sed 's/^/      glue: /'
    [ $v = no ] && { evidence; echo "    -- on the NAT's inside, after the change:"
                     sed 's/^/      /' $W/nat-td.txt; }
  else result "NAT-T, the peer behind NAT, ours the hub" no "no CHILD SA"; evidence; fi
}

sec_dynamic() {
  # The peer initiates from 203.0.113.2, then from 203.0.113.3; ours is the
  # responder with remote_addrs %any and an interface whose far end is
  # whatever the SAs say.
  row_basic "dynamic peer (first address)" sw
  sw_stop
  ip netns exec sw sh -c 'ip addr del 203.0.113.2/24 dev s-o; ip addr add 203.0.113.3/24 dev s-o
                          ip route add 172.16.0.0/24 via 203.0.113.1 2>/dev/null'
  SW_LOCAL=203.0.113.3 sw_start 172.16.0.2
  sw --initiate --child net --timeout 15 >/dev/null 2>&1 &
  sleep 3; w=$(wait_traffic 30)
  v=no; [ "$w" != never ] && traffic_ok && v=yes
  result "dynamic peer (new address)" $v "from 203.0.113.3 after ${w} s; $(traffic)"
  [ $v = no ] && evidence
}

mkcerts
for CAND in $CANDS; do
  echo
  echo "################ candidate: $CAND ################"
  for sec in $SECTIONS; do
    echo; echo "=========== $sec ==========="
    case "$sec" in
      basic) sec_basic ;; proposals) sec_proposals ;; rekey) sec_rekey ;;
      dpd) sec_dpd ;; nat) sec_nat ;; dynamic) sec_dynamic ;;
      *) echo "no section '$sec'" ;;
    esac
  done
  all_down
done
echo
echo "  load average at end: $(cat /proc/loadavg)"
echo "MEASURE DONE"
