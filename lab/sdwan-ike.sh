#!/bin/sh
# SD-WAN 1: VPP's ikev2 plugin against strongSwan, row by row (#625).
#
# A MEASUREMENT, NOT A PASS OR FAIL. Its table is in docs/sdwan.md section 4
# and it is listed in tools/run-all-labs.sh as not a suite lab.
#
#   sh tools/lab.sh sdwan-ike          every section, ~15 minutes
#   sh tools/lab.sh sdwan-ike rekey    one of: basic proposals rekey dpd nat dynamic
#
#   netns a                     netns nat                    netns sw
#   VPP box a                   Linux router, and a          strongSwan 5.9.8
#   host-a-u 172.16.0.2 ------- NAT when a row asks ------- s-o 203.0.113.2
#   ipip0 10.255.2.1/30          172.16.0.1 | 203.0.113.1    xfrm0 10.255.2.2/30
#   (protected by IKE)                                       (if_id 42)
#
# Both ends are route-based: VPP's SAs protect ipip0, strongSwan's an XFRM
# interface, with 0.0.0.0/0 traffic selectors on both, which is the shape
# docs/sdwan.md section 4 asks for. Every row pings across the tunnel BOTH
# ways; an SA that is "established" and carries nothing is not a pass.
#
# vpp-crypto-engines=26.06-release is installed here (container only): lab
# sdwan-engines measured that neither ESP nor WireGuard forwards without it.
set -u
mkdir -p /run/vpp /vpp_plugins
. /src/lab/sdwan-boxes.inc
apt-get install -y -qq vpp-crypto-engines=26.06-release >/dev/null 2>&1
apt-get install -y -qq --no-install-recommends strongswan-charon strongswan-swanctl \
  strongswan-pki libstrongswan-standard-plugins libcharon-extra-plugins libstrongswan-extra-plugins conntrack >/dev/null 2>&1
dpkg -s vpp-crypto-engines >/dev/null 2>&1 || { echo "vpp-crypto-engines did not install"; exit 1; }
command -v swanctl >/dev/null || { echo "strongSwan did not install"; exit 1; }
echo "=== conditions ==="
echo "  VPP $(dpkg-query -W -f='${Version}' vpp), strongSwan $(dpkg-query -W -f='${Version}' strongswan-charon)"
echo "  load average at start: $(cat /proc/loadavg)"

PSK=sdwan-lab-preshared-key-625
PLUGINS="plugin bpa_plugin.so { disable }"
W=/tmp/sw
mkdir -p $W

# ---------------------------------------------------------------- the network
net_up() {
  sd_down
  sw_stop
  ip netns add nat; ip netns add sw
  ip netns exec nat ip link set lo up; ip netns exec sw ip link set lo up
  sd_box a 2 "$PLUGINS"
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
  vb a set interface ip address host-a-u 172.16.0.2/24
  vb a ip route add 0.0.0.0/0 via 172.16.0.1 host-a-u
  # A fixed tunnel destination: the peer's public address. Rows where that
  # address changes say so. With no tunnel in the profile the plugin makes its
  # own, and an ipip0 with the same endpoints makes that fail ("installing
  # ipip tunnel failed!", measured) - so those rows get only a loopback with
  # the overlay address, for adopt_auto_tunnel to lend.
  if [ "${VPP_TUNNEL:-ipip0}" = none ]; then
    vb a create loopback interface >/dev/null
    vb a set interface state loop0 up
    vb a set interface ip address loop0 10.255.2.1/32
  else
    vb a create ipip tunnel src 172.16.0.2 dst "${SW_ADDR:-203.0.113.2}" >/dev/null
    vb a set interface state ipip0 up
    vb a set interface ip address ipip0 10.255.2.1/30
  fi
}

nat_on() {  # masquerade toward strongSwan, with a short UDP timeout
  ip netns exec nat sh -c '
    iptables -t nat -A POSTROUTING -o n-o -j MASQUERADE
    sysctl -qw net.netfilter.nf_conntrack_udp_timeout=${1:-30}
    sysctl -qw net.netfilter.nf_conntrack_udp_timeout_stream=${1:-30}'
  ip netns exec sw ip route del 172.16.0.0/24 via 203.0.113.1
}

# ---------------------------------------------------------------- strongSwan
# sw_conf: swanctl.conf from the row's variables.
#   SW_AUTH psk|cert   SW_INIT yes|no   SW_CHILD_REKEY/SW_IKE_REKEY seconds or 0
#   SW_DPD seconds or 0   SW_REMOTE remote_addrs   SW_PROPOSAL   SW_ESP
sw_conf() {
  if [ "${SW_AUTH:-psk}" = cert ]; then
    LAUTH="auth = pubkey
        certs = sw-cert.pem
        id = sw.example"
    RAUTH="auth = pubkey
        id = vpp.example"
  else
    LAUTH="auth = psk
        id = sw.example"
    RAUTH="auth = psk
        id = vpp.example"
  fi
  cat > /etc/swanctl/conf.d/vpp.conf <<CONF
connections {
  vpp {
    version = 2
    local_addrs = ${SW_LOCAL:-203.0.113.2}
    remote_addrs = ${SW_REMOTE:-%any}
    proposals = ${SW_PROPOSAL:-aes256gcm16-prfsha256-modp2048}
    rekey_time = ${SW_IKE_REKEY:-0}s
    reauth_time = 0s
    dpd_delay = ${SW_DPD:-0}s
    encap = ${SW_ENCAP:-no}
    local { $LAUTH }
    remote { $RAUTH }
    children {
      net {
        local_ts = 0.0.0.0/0
        remote_ts = 0.0.0.0/0
        esp_proposals = ${SW_ESP:-aes256gcm16}
        if_id_in = 42
        if_id_out = 42
        rekey_time = ${SW_CHILD_REKEY:-0}s
        life_time = ${SW_CHILD_LIFE:-3600}s
        rand_time = 0s
        dpd_action = ${SW_DPD_ACTION:-clear}
        start_action = none
      }
    }
  }
}
secrets {
  ike-vpp {
    id-1 = sw.example
    id-2 = vpp.example
    secret = "$PSK"
  }
}
CONF
}

sw_stop() {
  for _p in $(pgrep -x charon); do kill "$_p"; done
  _n=0; while pgrep -x charon >/dev/null && [ "$_n" -lt 10 ]; do sleep 1; _n=$((_n + 1)); done
}
sw_start() {
  sw_conf
  # flush_line: without it charon's file log is buffered, and the first run
  # of the rekey rows read a log that ended at "CHILD_SA established" while
  # VPP's own log showed strongSwan retransmitting a CREATE_CHILD_SA.
  cat > /etc/strongswan.d/zz-lab.conf <<CONF
charon {
  signature_authentication = ${SW_RFC7427:-yes}
  install_routes = no
  retransmit_tries = 3
  retransmit_timeout = 2
  filelog {
    lab { path = /tmp/sw/charon.log
          flush_line = yes
          default = 1
          ike = 2
          knl = 1
          time_format = %H:%M:%S }
  }
}
CONF
  # A charon from the previous row is gone before the log is replaced, and
  # the log is a new file rather than a truncated one: the first version
  # truncated it under a charon that was still writing, and the rekey rows
  # then counted 0 CREATE_CHILD_SA messages that the daemon had sent.
  sw_stop
  rm -f $W/charon.log
  ip netns exec sw /usr/lib/ipsec/charon > /dev/null 2>&1 &
  _n=0
  until ip netns exec sw swanctl --stats >/dev/null 2>&1 || [ "$_n" -ge 15 ]; do
    sleep 1; _n=$((_n + 1)); done
  ip netns exec sw swanctl --load-all >/dev/null 2>&1 \
    || ip netns exec sw swanctl --load-all 2>&1 | tail -3 | sed 's/^/    sw: /'
}
sw() { ip netns exec sw swanctl "$@" 2>&1; }
# Initiating needs a concrete remote address: with remote_addrs = %any
# strongSwan initiated nothing and logged nothing (measured, first run), so
# the initiating rows load the connection again with VPP's address in it.
sw_initiate() {
  SW_REMOTE=${SW_REMOTE_INIT:-172.16.0.2} sw_conf
  sw --load-conns >/dev/null
  sw --initiate --child net --timeout 15 >/dev/null 2>&1 &
}

# ---------------------------------------------------------------- VPP's end
# vpp_profile <initiator|responder> [psk|cert]
vpp_profile() {
  vb a set logging class ikev2 level debug
  vb a ikev2 profile add pr
  if [ "${2:-psk}" = cert ]; then
    vb a set ikev2 local key /tmp/sw/vpp-key.pem
    vb a ikev2 profile set pr auth rsa-sig cert-file /tmp/sw/sw-cert.pem
  else
    vb a ikev2 profile set pr auth shared-key-mic string "$PSK"
  fi
  vb a ikev2 profile set pr id local fqdn vpp.example
  vb a ikev2 profile set pr id remote fqdn sw.example
  vb a ikev2 profile set pr traffic-selector local ip-range 0.0.0.0 - 255.255.255.255 port-range 0 - 65535 protocol 0
  vb a ikev2 profile set pr traffic-selector remote ip-range 0.0.0.0 - 255.255.255.255 port-range 0 - 65535 protocol 0
  vb a ikev2 profile set pr ike-crypto-alg ${VPP_IKE:-aes-gcm-16 256 ike-dh modp-2048}
  vb a ikev2 profile set pr esp-crypto-alg ${VPP_ESP:-aes-gcm-16 256}
  [ "${VPP_TUNNEL:-ipip0}" != none ] && vb a ikev2 profile set pr tunnel "${VPP_TUNNEL:-ipip0}"
  [ -n "${VPP_LIFE:-}" ] && vb a ikev2 profile set pr sa-lifetime $VPP_LIFE
  [ "$1" = initiator ] && vb a ikev2 profile set pr responder host-a-u "${SW_ADDR:-203.0.113.2}"
  return 0
}

# ---------------------------------------------------------------- checks
# up_both: initiate from whichever side the row says and wait for a child.
established() {
  sw --list-sas | grep -q "net:.*INSTALLED"
}
wait_sa() {  # <seconds>
  _n=0
  until established || [ "$_n" -ge "${1:-20}" ]; do sleep 1; _n=$((_n + 1)); done
  established
}
# traffic: a ping each way across the tunnel, as "a->sw x/5 sw->a y/5".
traffic() {
  _a=$(vb a ping 10.255.2.2 repeat 5 interval 0.2 | sed -n 's/.*Statistics: [0-9]* sent, \([0-9]*\) received.*/\1/p')
  _s=$(ip netns exec sw ping -c 5 -i 0.2 -W 1 10.255.2.1 2>/dev/null | sed -n 's/.* \([0-9]*\) received.*/\1/p')
  echo "a->sw ${_a:-0}/5 sw->a ${_s:-0}/5"
}
traffic_ok() { [ "$(traffic)" = "a->sw 5/5 sw->a 5/5" ]; }

result() {  # <row> <yes|no|partial> <detail>
  printf '  ROW %-34s %-8s %s\n' "$1" "$2" "$3"
}
evidence() {
  echo "    -- VPP:"; vb a show ikev2 sa 2>&1 | head -12 | sed 's/^/      /'
  vb a show errors | awk 'NR>1 && $1+0>0' | grep -iE "ikev2|esp|ipsec|ipip" | sed 's/^/      /'
  echo "    -- strongSwan:"; sw --list-sas | head -8 | sed 's/^/      /'
  grep -aE "received|sending|failed|error|no proposal|NO_PROPOSAL|AUTH|DPD|rekey|deleting|establish" \
    $W/charon.log | tail -12 | sed 's/^/      /'
}

# ---------------------------------------------------------------- the rows
row_basic() {  # <row> <initiator: vpp|sw> [auth]
  net_up; sw_start
  if [ "$2" = vpp ]; then
    vpp_profile initiator "${3:-psk}"
    vb a ikev2 initiate sa-init pr
  else
    vpp_profile responder "${3:-psk}"
    sw_initiate
  fi
  if wait_sa 20; then
    t=$(traffic)
    if [ "$t" = "a->sw 5/5 sw->a 5/5" ]; then result "$1" yes "$t"
    else result "$1" partial "SA up, $t"; evidence; fi
  else
    result "$1" no "no child SA in 20 s"; evidence
  fi
}

echo
echo "=========== certificates (openssl, a lab CA) ==========="
(
  cd $W
  openssl req -x509 -newkey rsa:2048 -nodes -keyout ca-key.pem -out ca-cert.pem \
    -days 30 -subj "/CN=SD-WAN lab CA" >/dev/null 2>&1
  for n in vpp sw; do
    openssl req -newkey rsa:2048 -nodes -keyout $n-key.pem -out $n.csr \
      -subj "/CN=$n.example" >/dev/null 2>&1
    printf 'subjectAltName=DNS:%s.example\n' $n > $n.ext
    openssl x509 -req -in $n.csr -CA ca-cert.pem -CAkey ca-key.pem -CAcreateserial \
      -out $n-cert.pem -days 30 -extfile $n.ext >/dev/null 2>&1
  done
)
cp $W/ca-cert.pem /etc/swanctl/x509ca/
cp $W/sw-cert.pem /etc/swanctl/x509/
cp $W/vpp-cert.pem /etc/swanctl/x509/
cp $W/sw-key.pem /etc/swanctl/private/
ls $W/*.pem | sed 's/^/  /'

sec_basic() {
  row_basic "psk, VPP initiates" vpp psk
  row_basic "psk, strongSwan initiates" sw psk
  SW_AUTH=cert row_basic "cert, VPP initiates" vpp cert
  SW_AUTH=cert row_basic "cert, strongSwan initiates" sw cert
  # VPP as initiator logged "authentication failed, no matching profile
  # found!" against strongSwan's default RFC 7427 signatures; with them off
  # strongSwan signs with auth method 1, RSA PKCS#1 v1.5 over SHA-1.
  SW_AUTH=cert SW_RFC7427=no row_basic "cert, VPP initiates, RFC 7427 off" vpp cert
}

# Each row offers strongSwan exactly what VPP is told to propose, so a failure
# is the algorithm and not a mismatch. VPP has no PRF setting: strongSwan's log
# shows it proposing PRF_HMAC_SHA2_256 every time, so every row names that.
# Curve25519 (group 31) is not a row: VPP's CLI refuses "ike-dh curve25519"
# (parse error, measured), and its list of groups has none of 31, 32.
sec_proposals() {
for p in "aes256gcm16-prfsha256-modp2048|aes-gcm-16 256 ike-dh modp-2048|aes256gcm16|aes-gcm-16 256" \
         "aes256gcm16-prfsha256-modp3072|aes-gcm-16 256 ike-dh modp-3072|aes256gcm16|aes-gcm-16 256" \
         "aes256gcm16-prfsha256-ecp256|aes-gcm-16 256 ike-dh ecp-256|aes256gcm16|aes-gcm-16 256" \
         "aes256gcm16-prfsha256-ecp384|aes-gcm-16 256 ike-dh ecp-384|aes256gcm16|aes-gcm-16 256" \
         "aes256-sha256-modp2048|aes-cbc 256 ike-integ-alg hmac-sha2-256-128 ike-dh modp-2048|aes256-sha256|aes-cbc 256 esp-integ-alg hmac-sha2-256-128" \
         "aes256-sha256-ecp256|aes-cbc 256 ike-integ-alg hmac-sha2-256-128 ike-dh ecp-256|aes256-sha256|aes-cbc 256 esp-integ-alg hmac-sha2-256-128" \
         "aes128gcm16-prfsha256-modp2048|aes-gcm-16 128 ike-dh modp-2048|aes128gcm16|aes-gcm-16 128"; do
  SW_PROPOSAL=$(echo "$p" | cut -d'|' -f1) VPP_IKE=$(echo "$p" | cut -d'|' -f2) \
  SW_ESP=$(echo "$p" | cut -d'|' -f3) VPP_ESP=$(echo "$p" | cut -d'|' -f4) \
    row_basic "proposal $(echo "$p" | cut -d'|' -f1)" vpp psk
  grep -a -m1 -oE "selected proposal: IKE:[^ ]+|received proposals: [^ ]+.*" $W/charon.log | sed 's/^/    /'
done
# And strongSwan initiating with an ECP group: is the failure VPP's in both roles?
SW_PROPOSAL=aes256gcm16-prfsha256-ecp256 VPP_IKE="aes-gcm-16 256 ike-dh ecp-256" \
  row_basic "proposal ecp256, strongSwan initiates" sw psk
}

# One side rekeys the CHILD SA every 15 s (strongSwan: rekey_time; VPP:
# sa-lifetime 20 s, jitter 2, handover 5) while VPP pings across the tunnel ten
# times a second for 60 s. The SPIs both ends hold afterwards are printed: an
# end still sending on an SPI the other end deleted is the failure to look for.
rekey_row() {  # <row> <initiator> <who rekeys: sw-child|sw-ike|vpp>
  case "$3" in
    none)     export SW_CHILD_REKEY=0 SW_IKE_REKEY=0 ;;
    sw-child) export SW_CHILD_REKEY=15 SW_IKE_REKEY=0 ;;
    sw-ike)   export SW_CHILD_REKEY=0 SW_IKE_REKEY=15 ;;
    vpp)      export SW_CHILD_REKEY=0 SW_IKE_REKEY=0 VPP_LIFE="20 2 5 0" ;;
  esac
  row_basic "$1 (setup)" "$2" psk
  lost=$(vb a ping 10.255.2.2 repeat 600 interval 0.1 | sed -n 's/.*Statistics: \(.*\)/\1/p')
  t=$(traffic)
  ck=$(grep -ac "CREATE_CHILD_SA" $W/charon.log)
  if [ "$t" = "a->sw 5/5 sw->a 5/5" ]; then v=yes; else v=no; fi
  result "$1" "$v" "60 s of 0.1 s pings: $lost; CREATE_CHILD_SA messages $ck; after: $t"
  grep -aE "CREATE_CHILD_SA|rekey|deleting|closing|INFORMATIONAL|established|NO_PROPOSAL|failed|invalid|unacceptable" \
    $W/charon.log | grep -v "loaded plugins" | tail -14 | sed 's/^/      sw: /'
  sw --list-sas | grep -E "INSTALLED|REKEYED|in |out " | sed 's/^/      sw: /'
  vb a show ikev2 sa details | grep -iE "spi|child|rekey" | head -10 | sed 's/^/      vpp: /'
  vb a show ipsec sa | sed 's/^/      vpp: /'
  vb a show errors | awk 'NR>1 && $1+0>0' | grep -iE "ikev2|esp|ipsec" | sed 's/^/      vpp: /'
  vb a show logging | grep -E " ikev2 " | grep -vE "SA_INIT|IKE_INIT|AUTH" | tail -6 | sed 's/^/      vpp: /'
  unset SW_CHILD_REKEY SW_IKE_REKEY VPP_LIFE
}
sec_rekey() {
  rekey_row "no rekey at all (the control), VPP initiator" vpp none
  rekey_row "CHILD rekey by strongSwan, VPP initiator" vpp sw-child
  rekey_row "CHILD rekey by strongSwan, VPP responder" sw sw-child
  rekey_row "IKE rekey by strongSwan, VPP initiator" vpp sw-ike
  rekey_row "IKE rekey by strongSwan, VPP responder" sw sw-ike
  rekey_row "CHILD rekey by VPP (sa-lifetime 20)" vpp vpp
}

sec_dpd() {
  # (1) strongSwan asks VPP every 5 s: does VPP answer, so the SA survives?
  SW_DPD=5 row_basic "dpd 5s by strongSwan (setup)" vpp psk
  sleep 25
  if established && traffic_ok; then result "strongSwan dpd 5s, VPP answers" yes "SA up after 25 s, $(traffic)"
  else result "strongSwan dpd 5s, VPP answers" no "$(traffic)"; evidence; fi
  # (2) the path dies: strongSwan must notice VPP is gone.
  ip netns exec nat iptables -A FORWARD -j DROP
  _n=0; while established && [ "$_n" -lt 40 ]; do sleep 1; _n=$((_n + 1)); done
  if established; then result "strongSwan dpd notices dead VPP" no "still up after 40 s"
  else result "strongSwan dpd notices dead VPP" yes "SA gone after ~${_n}s"; fi
  ip netns exec nat iptables -D FORWARD -j DROP
  # (3) VPP's liveness: VPP must notice strongSwan is gone. strongSwan has no
  # DPD here, so whatever happens next is VPP's doing.
  row_basic "vpp liveness (setup)" vpp psk
  vb a ikev2 set liveness 5 2
  ip netns exec nat iptables -A FORWARD -j DROP
  _n=0
  while vb a show ikev2 sa | grep -q "iip" && [ "$_n" -lt 60 ]; do sleep 1; _n=$((_n + 1)); done
  if vb a show ikev2 sa | grep -q "iip"; then result "VPP liveness notices dead peer" no "SA still listed after 60 s"
  else result "VPP liveness notices dead peer" yes "SA removed after ~${_n}s"; fi
  sa_before=$(sw --list-sas | grep -c "ESTABLISHED")
  l0=$(wc -l < $W/charon.log)
  ip netns exec nat iptables -D FORWARD -j DROP
  # (4) the path returns. VPP was the initiator: does it bring the SA back by
  # itself? Read for 60 s: VPP's SA list, and an IKE_SA_INIT reaching strongSwan.
  _n=0
  until vb a show ikev2 sa | grep -q "iip" || [ "$_n" -ge 60 ]; do sleep 1; _n=$((_n + 1)); done
  sleep 3
  if vb a show ikev2 sa | grep -q "iip"; then
    result "VPP re-initiates after liveness" "$(traffic_ok && echo yes || echo partial)" \
      "IKE SA back in VPP after ~${_n}s; $(traffic)"
  else
    result "VPP re-initiates after liveness" no "no IKE SA in VPP 60 s after the path returned; $(traffic)"
  fi
  echo "      strongSwan held $sa_before IKE SA(s) when the path returned (it has no DPD in this row);"
  echo "      IKE_SA_INIT received by strongSwan since: $(tail -n +$((l0 + 1)) $W/charon.log | grep -ac 'IKE_SA_INIT request')"
}

nat_row() {  # <row> <udp timeout> <idle seconds>
  net_up; nat_on "$2"; sw_start
  vpp_profile initiator psk
  vb a ikev2 initiate sa-init pr
  if ! wait_sa 20; then result "$1" no "no child SA"; evidence; return; fi
  enc=$(sw --list-sas | grep -oE "203.0.113.2\[[0-9]+\]|172.16.0.2\[[0-9]+\]|203.0.113.1\[[0-9]+\]|UDP_ENCAP|ENCAP" | tr '\n' ' ')
  t=$(traffic)
  [ "$3" -gt 0 ] && sleep "$3"
  # After the idle time, strongSwan's side speaks first: only a NAT mapping
  # kept alive by VPP lets this in.
  s=$(ip netns exec sw ping -c 5 -i 0.2 -W 1 10.255.2.1 2>/dev/null | sed -n 's/.* \([0-9]*\) received.*/\1/p')
  if [ "$t" = "a->sw 5/5 sw->a 5/5" ] && [ "${s:-0}" -gt 0 ]; then v=yes; else v=no; fi
  result "$1" "$v" "$t; after ${3}s idle sw->a ${s:-0}/5; strongSwan sees: $enc"
  [ $v = no ] && evidence
  ip netns exec nat conntrack -L -p udp 2>/dev/null | head -3 | sed 's/^/      /'
}
sec_nat() {
  nat_row "NAT-T, VPP behind NAT" 30 0
  nat_row "NAT-T, idle 50 s, udp timeout 20 s" 20 50
}

# strongSwan initiates from 203.0.113.2, then its address changes to
# 203.0.113.3 and it initiates again. VPP is the responder; first with the
# profile bound to ipip0 (whose destination is the OLD address), then with no
# tunnel in the profile, letting the plugin make its own.
# adopt_auto_tunnel: with no tunnel in the profile the plugin makes its own
# ipip interface per SA. Nothing routes to it, so the overlay address is routed
# there by hand - the product would have to do this on every (re)negotiation.
adopt_auto_tunnel() {  # <peer address>
  vb a show ipip tunnel | awk -v d="$1" '$0 ~ "dst "d" " {print $3}' | while read -r inst; do
    i=ipip$inst
    vb a set interface state "$i" up
    vb a set interface unnumbered "$i" use loop0
    vb a ip route del 10.255.2.2/32 >/dev/null 2>&1
    vb a ip route add 10.255.2.2/32 via "$i"
    echo "      routed 10.255.2.2/32 via $i, which ikev2 created for $1"
  done
}
dyn_try() {  # <row> <address>
  if wait_sa 20; then
    [ "${VPP_TUNNEL:-ipip0}" = none ] && adopt_auto_tunnel "$2"
    t=$(traffic)
    if [ "$t" = "a->sw 5/5 sw->a 5/5" ]; then result "$1" yes "from $2, $t"
    else result "$1" partial "SA up from $2, $t"; evidence; fi
  else result "$1" no "no child SA from $2"; evidence; fi
}
# strongSwan initiates from 203.0.113.2, then its address changes to
# 203.0.113.3 and it initiates again. VPP is the responder and does not know
# the address: its profile names no responder.
dyn_row() {  # <row> <tunnel: ipip0|none>
  export VPP_TUNNEL=$2
  net_up; sw_start
  vpp_profile responder psk
  sw_initiate
  dyn_try "$1 (first address)" 203.0.113.2
  sw --terminate --ike vpp >/dev/null 2>&1
  sw_stop
  ip netns exec sw sh -c 'ip addr del 203.0.113.2/24 dev s-o; ip addr add 203.0.113.3/24 dev s-o
                          ip route add 172.16.0.0/24 via 203.0.113.1 2>/dev/null'
  export SW_LOCAL=203.0.113.3
  sw_start
  sw_initiate
  dyn_try "$1 (new address)" 203.0.113.3
  unset SW_LOCAL VPP_TUNNEL
  vb a show ipip tunnel | sed 's/^/      /'
}
sec_dynamic() {
  dyn_row "dynamic peer, profile tunnel ipip0" ipip0
  dyn_row "dynamic peer, no tunnel in profile" none
}


# Sourced with SDWAN_IKE_SOURCE=1 by a person debugging one row: definitions
# and certificates only.
[ -n "${SDWAN_IKE_SOURCE:-}" ] && return 0
for sec in ${*:-basic proposals rekey dpd nat dynamic}; do
  echo
  echo "=========== $sec ==========="
  case "$sec" in
    basic) sec_basic ;; proposals) sec_proposals ;; rekey) sec_rekey ;;
    dpd) sec_dpd ;; nat) sec_nat ;; dynamic) sec_dynamic ;;
    *) echo "no section '$sec'" ;;
  esac
done
echo
echo "  load average at end: $(cat /proc/loadavg)"
sw_stop
sd_down
echo "MEASURE DONE"
