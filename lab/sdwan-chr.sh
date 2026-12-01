#!/bin/sh
# SD-WAN 1: VPP's ikev2 plugin and WireGuard against MikroTik RouterOS 7 (#625).
#
# A MEASUREMENT, NOT A PASS OR FAIL. Its table is in docs/sdwan.md section 4
# and it is listed in tools/run-all-labs.sh as not a suite lab.
#
#   sh tools/lab.sh sdwan-chr          every section, ~25 minutes
#   sh tools/lab.sh sdwan-chr wg       one of: ipsec rekey wg
#
# RouterOS is MikroTik's Cloud Hosted Router image, downloaded from
# download.mikrotik.com with the SHA-256 it publishes beside it, and kept in
# /var/cache/prisma/sdwan/chr. It runs unlicensed ("level: free"), which caps
# every interface at 1 Mbit/s: enough for interoperability, not for a number.
#
#   netns a                     netns nat                        CHR (qemu/KVM)
#   VPP box a                   Linux router, NAT when asked     RouterOS 7
#   host-a-u 172.16.0.2 ------- 172.16.0.1 | br-out 203.0.113.1 -- ether1 203.0.113.4
#   loop0 10.1.0.1/24                                             lan 10.20.0.1/24
#
# IPsec rows: VPP is route-based (ipip0, protected by the IKE SA, a route to
# 10.20.0.0/24 through it); RouterOS is policy-based (10.20.0.0/24 <->
# 10.1.0.0/24), which is how a RouterOS is usually set up and so the case a
# branch will meet. The traffic selectors are those two prefixes on both ends.
# WireGuard rows: wg0 on VPP, wg1 on RouterOS.
set -u
CHR_VER=${CHR_VER:-7.25.2}
mkdir -p /run/vpp /vpp_plugins /tmp/chr /tmp/sw
. /src/lab/sdwan-boxes.inc
apt-get install -y -qq vpp-crypto-engines=26.06-release >/dev/null 2>&1
apt-get install -y -qq --no-install-recommends unzip python3-pexpect wireguard-tools >/dev/null 2>&1
dpkg -s vpp-crypto-engines >/dev/null 2>&1 || { echo "vpp-crypto-engines did not install"; exit 1; }

echo "=== the image ==="
Z=/cache/chr/chr-$CHR_VER.img.zip
if [ ! -f "$Z" ]; then
  mkdir -p /cache/chr
  curl -4 -fsS -m 300 -o "$Z.part" "https://download.mikrotik.com/routeros/$CHR_VER/chr-$CHR_VER.img.zip" \
    && mv "$Z.part" "$Z"
fi
[ -f "$Z" ] || { echo "  CHR $CHR_VER could not be downloaded from download.mikrotik.com"; echo "MEASURE DONE"; exit 0; }
want=$(curl -4 -fsS -m 30 "https://download.mikrotik.com/routeros/$CHR_VER/chr-$CHR_VER.img.zip.sha256" | awk '{print $1}')
have=$(sha256sum "$Z" | awk '{print $1}')
echo "  chr-$CHR_VER.img.zip sha256 $have (published: ${want:-unreachable})"
[ -n "$want" ] && [ "$want" != "$have" ] && { echo "  checksum mismatch: not booting it"; exit 1; }
(cd /tmp/chr && unzip -o -q "$Z" && mv -f "chr-$CHR_VER.img" chr.img)

PSK=sdwan-lab-preshared-key-625
PLUGINS="plugin bpa_plugin.so { disable }"
SOCK=/tmp/chr/console.sock
chr() { python3 /src/lab/sdwan_chr.py "$SOCK" run "$@" 2>&1 | sed 's/^/    /'; }
chr_q() { python3 /src/lab/sdwan_chr.py "$SOCK" run "$@" >/dev/null 2>&1; }
result() { printf '  ROW %-40s %-8s %s\n' "$1" "$2" "$3"; }

# ------------------------------------------------------------ the network, once
ip netns add nat
ip netns exec nat sh -c '
  ip link set lo up
  ip link add br-out type bridge; ip link set br-out up
  ip addr add 203.0.113.1/24 dev br-out
  sysctl -qw net.ipv4.ip_forward=1'
ip netns exec nat qemu-system-x86_64 -enable-kvm -cpu host -m 256 -smp 1 -display none -no-reboot \
  -drive file=/tmp/chr/chr.img,format=raw,if=virtio \
  -serial unix:$SOCK,server=on,wait=off \
  -netdev tap,id=n0,ifname=tchr,script=no,downscript=no \
  -device virtio-net-pci,netdev=n0,mac=52:54:00:62:50:04 > /tmp/chr/qemu.log 2>&1 &
sleep 2
ip netns exec nat sh -c 'ip link set tchr master br-out; ip link set tchr up'
python3 /src/lab/sdwan_chr.py "$SOCK" login || { echo "  CHR did not boot to a login"; cat /tmp/chr/qemu.log; exit 1; }
chr '/system resource print' | grep -E "version|board-name|cpu:"
chr '/system license print'
chr_q '/ip address add address=203.0.113.4/24 interface=ether1' \
      '/ip route add dst-address=0.0.0.0/0 gateway=203.0.113.1' \
      '/interface bridge add name=lan' \
      '/ip address add address=10.20.0.1/24 interface=lan'
ip netns exec nat ping -c 2 -W 2 203.0.113.4 >/dev/null 2>&1 \
  && echo "  CHR answers on 203.0.113.4" || echo "  CHR does not answer on 203.0.113.4"

# box: VPP a afresh, with its uplink into nat; NAT off unless asked.
box() {
  for _p in $(pgrep -x vpp_main); do kill "$_p"; done
  _n=0; while pgrep -x vpp_main >/dev/null && [ "$_n" -lt 10 ]; do sleep 1; _n=$((_n + 1)); done
  ip netns del a 2>/dev/null
  ip netns exec nat iptables -t nat -F
  ip netns exec nat ip link del n-a 2>/dev/null
  sd_box a 2 "$PLUGINS"
  ip link add a-u type veth peer name n-a
  ip link set a-u netns a; ip link set n-a netns nat
  ip netns exec a ip link set a-u up
  ip netns exec nat sh -c 'ip addr add 172.16.0.1/24 dev n-a; ip link set n-a up'
  vb a create host-interface name a-u >/dev/null
  vb a set interface state host-a-u up
  vb a set interface ip address host-a-u 172.16.0.2/24
  vb a ip route add 0.0.0.0/0 via 172.16.0.1 host-a-u
  vb a create loopback interface >/dev/null
  vb a set interface state loop0 up
  vb a set interface ip address loop0 10.1.0.1/24
  vb a set logging class ikev2 level debug
  if [ "${1:-}" = nat ]; then
    ip netns exec nat iptables -t nat -A POSTROUTING -o br-out -j MASQUERADE
    chr_q '/ip route remove [find dst-address=172.16.0.0/24]'
  else
    chr_q '/ip route remove [find dst-address=172.16.0.0/24]' \
          '/ip route add dst-address=172.16.0.0/24 gateway=203.0.113.1'
  fi
}

# ------------------------------------------------------------ IPsec
chr_ipsec_clear() {
  # Everything by what this lab named it. "remove [find dynamic=no]" also
  # names the default template policy, RouterOS answers "cannot remove default
  # template!" and removes NOTHING (measured), and "[find dynamic=no
  # template=no]" removed nothing either. The full run of 2026-12-01 then
  # showed the same for proposals or profiles: its rekey rows, which add a
  # proposal with a 1 min lifetime, kept the same SPIs for 240 s, while the
  # same rows run on their own rekeyed. The lifetimes in force are printed by
  # ipsec_row so that a row says which ones it ran with.
  chr_q '/ip ipsec policy remove [find src-address=10.20.0.0/24]' \
        '/ip ipsec identity remove [find peer=vpp]' \
        '/ip ipsec peer remove [find name=vpp]' \
        '/ip ipsec proposal remove [find name=vpp]' \
        '/ip ipsec profile remove [find name=vpp]' \
        '/ip ipsec active-peers kill-connections'
}
# chr_ipsec <passive yes|no> <peer address> <child lifetime> [cert] [IKE lifetime]
chr_ipsec() {
  chr_ipsec_clear
  if [ "${4:-}" = cert ]; then
    AUTH='auth-method=digital-signature certificate=mt-cert.pem_0 remote-certificate=vpp-cert.pem_0'
  else
    AUTH="auth-method=pre-shared-key secret=$PSK"
  fi
  chr_q "/ip ipsec profile add name=vpp hash-algorithm=sha256 enc-algorithm=aes-256 dh-group=modp2048 lifetime=${5:-1d} dpd-interval=8s dpd-maximum-failures=4" \
        "/ip ipsec proposal add name=vpp auth-algorithms=sha256 enc-algorithms=aes-256-cbc pfs-group=none lifetime=$3" \
        "/ip ipsec peer add name=vpp address=$2 exchange-mode=ike2 profile=vpp passive=$1" \
        "/ip ipsec identity add peer=vpp $AUTH my-id=fqdn:mt.example remote-id=fqdn:vpp.example" \
        "/ip ipsec policy add src-address=10.20.0.0/24 dst-address=10.1.0.0/24 tunnel=yes peer=vpp proposal=vpp action=encrypt level=require"
}
# vpp_ipsec <initiator|responder> [cert]
vpp_ipsec() {
  vb a create ipip tunnel src 172.16.0.2 dst 203.0.113.4 >/dev/null
  vb a set interface state ipip0 up
  vb a set interface unnumbered ipip0 use loop0
  vb a ip route add 10.20.0.0/24 via ipip0
  vb a ikev2 profile add pr
  if [ "${2:-}" = cert ]; then
    vb a set ikev2 local key /tmp/sw/vpp-key.pem
    vb a ikev2 profile set pr auth rsa-sig cert-file /tmp/sw/mt-cert.pem
  else
    vb a ikev2 profile set pr auth shared-key-mic string "$PSK"
  fi
  vb a ikev2 profile set pr id local fqdn vpp.example
  vb a ikev2 profile set pr id remote fqdn mt.example
  vb a ikev2 profile set pr traffic-selector local ip-range 10.1.0.0 - 10.1.0.255 port-range 0 - 65535 protocol 0
  vb a ikev2 profile set pr traffic-selector remote ip-range 10.20.0.0 - 10.20.0.255 port-range 0 - 65535 protocol 0
  vb a ikev2 profile set pr ike-crypto-alg aes-cbc 256 ike-integ-alg hmac-sha2-256-128 ike-dh modp-2048
  vb a ikev2 profile set pr esp-crypto-alg aes-cbc 256 esp-integ-alg hmac-sha2-256-128
  vb a ikev2 profile set pr tunnel ipip0
  if [ "$1" = initiator ]; then
    vb a ikev2 profile set pr responder host-a-u 203.0.113.4
    vb a ikev2 initiate sa-init pr
  fi
}
vpp_child() { vb a show ikev2 sa details | grep -c "child sa"; }
# traffic: "a->mt x/5 mt->a y/5", VPP's ping from loop0 and RouterOS's from lan.
traffic() {
  _a=$(vb a ping 10.20.0.1 source loop0 repeat 5 interval 0.3 | sed -n 's/.*Statistics: [0-9]* sent, \([0-9]*\) received.*/\1/p')
  _m=$(chr '/ping 10.1.0.1 src-address=10.20.0.1 count=5 interval=300ms' | sed -n 's/.*received=\([0-9]*\).*/\1/p' | tail -1)
  echo "a->mt ${_a:-0}/5 mt->a ${_m:-0}/5"
}
wait_child() {
  _n=0; until [ "$(vpp_child)" -gt 0 ] || [ "$_n" -ge 25 ]; do sleep 1; _n=$((_n + 1)); done
  [ "$(vpp_child)" -gt 0 ]
}
evidence() {
  chr '/ip ipsec active-peers print' '/ip ipsec installed-sa print count-only' '/log print where topics~"ipsec"' | tail -25
  vb a show ikev2 sa | sed 's/^/    vpp: /'
  vb a show logging | grep " ikev2 " | tail -8 | sed 's/^/    vpp: /'
  vb a show errors | awk 'NR>1 && $1+0>0' | grep -iE "ikev2|esp|ipsec" | sed 's/^/    vpp: /'
}
ipsec_row() {  # <row> <initiator vpp|mt> <nat|plain> <child lifetime> [cert|psk] [IKE lifetime]
  box "$3"
  chr_q '/log print' '/system logging remove [find topics~"ipsec"]' '/system logging add topics=ipsec,!packet'
  if [ "$2" = vpp ]; then chr_ipsec yes 0.0.0.0/0 "$4" "${5:-}" "${6:-}"; vpp_ipsec initiator "${5:-}"
  else chr_ipsec no 172.16.0.2/32 "$4" "${5:-}" "${6:-}"; vpp_ipsec responder "${5:-}"
       chr_q '/ping 10.1.0.1 src-address=10.20.0.1 count=2'; fi
  chr '/ip ipsec proposal print where name=vpp' '/ip ipsec profile print where name=vpp' \
    | grep -oE "lifetime=[0-9a-z]+" | tr '\n' ' ' | sed 's/^/    RouterOS child, IKE: /; s/$/\n/'
  if wait_child; then
    t=$(traffic)
    if [ "$t" = "a->mt 5/5 mt->a 5/5" ]; then result "$1" yes "$t"
    else result "$1" partial "child SA up, $t"; evidence; fi
  else
    result "$1" no "no child SA in 25 s"; evidence
  fi
}

echo
echo "=========== certificates for the cert row (openssl, a lab CA) ==========="
(
  cd /tmp/sw
  openssl req -x509 -newkey rsa:2048 -nodes -keyout ca-key.pem -out ca-cert.pem \
    -days 30 -subj "/CN=SD-WAN lab CA" >/dev/null 2>&1
  for n in vpp mt; do
    openssl req -newkey rsa:2048 -nodes -keyout $n-key.pem -out $n.csr \
      -subj "/CN=$n.example" >/dev/null 2>&1
    printf 'subjectAltName=DNS:%s.example\n' $n > $n.ext
    openssl x509 -req -in $n.csr -CA ca-cert.pem -CAkey ca-key.pem -CAcreateserial \
      -out $n-cert.pem -days 30 -extfile $n.ext >/dev/null 2>&1
  done
)
# RouterOS fetches its files over HTTP from the router namespace.
ip netns exec nat python3 -m http.server 8000 --bind 203.0.113.1 --directory /tmp/sw >/dev/null 2>&1 &
sleep 1
for f in ca-cert.pem mt-cert.pem mt-key.pem vpp-cert.pem; do
  chr_q "/tool fetch url=http://203.0.113.1:8000/$f dst-path=$f"
done
chr_q '/certificate import file-name=ca-cert.pem passphrase=""' \
      '/certificate import file-name=mt-cert.pem passphrase=""' \
      '/certificate import file-name=mt-key.pem passphrase=""' \
      '/certificate import file-name=vpp-cert.pem passphrase=""'
chr '/certificate print'

sec_ipsec() {
ipsec_row "psk, VPP initiates" vpp plain 30m
ipsec_row "psk, RouterOS initiates" mt plain 30m
# DPD: RouterOS asks every 8 s (dpd-interval) on the SA just made.
sleep 40
t=$(traffic)
if [ "$t" = "a->mt 5/5 mt->a 5/5" ]; then result "RouterOS dpd 8s, VPP answers" yes "after 40 s: $t"
else result "RouterOS dpd 8s, VPP answers" no "after 40 s: $t"; evidence; fi
ipsec_row "cert, VPP initiates" vpp plain 30m cert
ipsec_row "cert, RouterOS initiates" mt plain 30m cert
ipsec_row "psk, VPP behind NAT (NAT-T)" vpp nat 30m
}

spis() { chr '/ip ipsec installed-sa print detail' | grep -oE "spi=0x[0-9A-Fa-f]+" | sort | tr '\n' ' '; }
# RouterOS's child lifetime 1 min and its IKE lifetime 3 min, then 240 s of
# pings. The first version set only the child lifetime and watched 150 s: the
# installed SAs' SPIs were the same before and after, so nothing had rekeyed
# and those rows measured nothing about rekeying.
rekey_row() {  # <row> <initiator>
  ipsec_row "$1 (setup)" "$2" plain 1m psk 3m
  sp0=$(spis)
  lost=$(vb a ping 10.20.0.1 source loop0 repeat 240 interval 1 | sed -n 's/.*Statistics: \(.*\)/\1/p')
  t=$(traffic)
  sp1=$(spis)
  if [ "$sp0" = "$sp1" ]; then v="no-rekey"
  elif [ "$t" = "a->mt 5/5 mt->a 5/5" ]; then v=yes; else v=no; fi
  result "$1" "$v" "240 s of 1 s pings, child lifetime 1 min, IKE 3 min: $lost; after: $t"
  echo "    RouterOS SPIs before: $sp0"
  echo "    RouterOS SPIs after:  $sp1"
  echo "    VPP child SAs: $(vb a show ikev2 sa details | grep -c 'child sa'), ipsec SAs: $(vb a show ipsec sa | grep -c spi)"
  chr '/log print where topics~"ipsec" and message~"rekey|CREATE_CHILD|expire|delete|kill|timeout|retransmit|established|new"' \
    | grep -vE "^ *chr>" | tail -14
  vb a show logging | grep " ikev2 " | grep -vE "SA_INIT|IKE_INIT|integrity" | tail -8 | sed 's/^/    vpp: /'
}
sec_rekey() {
rekey_row "rekey by RouterOS, VPP initiator" vpp
rekey_row "rekey by RouterOS, RouterOS initiator" mt
}

wg_row() {  # <row> <nat|plain>
  box "$2"
  # The IPsec rows' policy (10.20.0.0/24 <-> 10.1.0.0/24, level=require) is
  # removed first: left in place it caught the WireGuard traffic too, RouterOS
  # sent it as ESP to a VPP with no SA ("ip4-local unknown ip protocol"), and
  # two runs reported WireGuard as failing against RouterOS. Run alone, with
  # no policy on the CHR, it passed.
  chr_ipsec_clear
  chr_q '/interface wireguard remove [find]' '/ip address remove [find interface=wg1]' \
        '/ip route remove [find dst-address=10.1.0.0/24]'
  KV=$(wg genkey); PV=$(echo "$KV" | wg pubkey)
  KM=$(wg genkey); PM=$(echo "$KM" | wg pubkey)
  chr_q "/interface wireguard add name=wg1 listen-port=51820 private-key=\"$KM\"" \
        "/interface wireguard peers add interface=wg1 public-key=\"$PV\" allowed-address=0.0.0.0/0" \
        '/ip address add address=10.255.3.2/30 interface=wg1' \
        '/ip route add dst-address=10.1.0.0/24 gateway=10.255.3.1'
  vb a wireguard create listen-port 51820 private-key "$KV" src 172.16.0.2 >/dev/null
  vb a set interface state wg0 up
  vb a set interface ip address wg0 10.255.3.1/30
  vb a wireguard peer add wg0 public-key "$PM" endpoint 203.0.113.4 allowed-ip 0.0.0.0/0 dst-port 51820 persistent-keepalive 10 >/dev/null
  vb a ip route add 10.255.3.2/32 via 10.255.3.2 wg0
  vb a ip route add 10.20.0.0/24 via 10.255.3.2 wg0
  sleep 3
  vb a clear trace; vb a trace add af-packet-input 30
  t=$(traffic)
  if [ "$t" = "a->mt 5/5 mt->a 5/5" ]; then result "$1" yes "$t"
  else result "$1" no "$t"
    chr '/interface wireguard peers print detail' '/ip ipsec policy print'
    vb a show wireguard peer | sed 's/^/    vpp: /'
    vb a show errors | awk 'NR>1 && $1+0>0' | sed 's/^/    vpp: /'
    vb a show trace | grep -E "^Packet|wg4-input|ip4-local|IP4:|ICMP|UDP:|error-drop|ip4-input" | head -60 | sed 's/^/    vpp: /'
  fi
  if [ "$2" = nat ]; then
    # RouterOS speaks first after 40 s of nothing: only VPP's keepalive (10 s)
    # holds the NAT mapping open with the default 30 s UDP timeout.
    ip netns exec nat sysctl -qw net.netfilter.nf_conntrack_udp_timeout=30
    sleep 40
    m=$(chr '/ping 10.1.0.1 src-address=10.20.0.1 count=5 interval=300ms' | sed -n 's/.*received=\([0-9]*\).*/\1/p' | tail -1)
    result "$1, after 40 s idle" "$([ "${m:-0}" -gt 0 ] && echo yes || echo no)" "mt->a ${m:-0}/5"
  fi
}
sec_wg() {
wg_row "WireGuard, VPP and RouterOS" plain
wg_row "WireGuard, VPP behind NAT" nat
}

for sec in ${*:-ipsec rekey wg}; do
  echo
  echo "=========== $sec ==========="
  case "$sec" in
    ipsec) sec_ipsec ;; rekey) sec_rekey ;; wg) sec_wg ;;
    *) echo "no section '$sec'" ;;
  esac
done

echo
echo "  load average at end: $(cat /proc/loadavg)"
for p in $(pgrep -x qemu-system-x86) $(pgrep -x vpp_main); do kill "$p"; done
for p in $(ip netns exec nat sh -c 'pgrep -x python3'); do kill "$p" 2>/dev/null; done
sleep 1
sd_down
echo "MEASURE DONE"
