#!/bin/sh
# SD-WAN 4: the product's IPsec against MikroTik RouterOS 7 (#628).
#
# A MEASUREMENT, NOT A PASS OR FAIL - the interop table in docs/sdwan.md 2.2.
# Listed in tools/run-all-labs.sh as not a suite lab: it boots RouterOS's
# CHR image, which is downloaded from download.mikrotik.com (SHA-256 checked)
# into /var/cache/prisma/sdwan, unlicensed and so capped at 1 Mbit/s.
#
#   sh tools/lab.sh ipsec-chr          every row, ~25 minutes
#   sh tools/lab.sh ipsec-chr gcm      one or more of: rows gcm rekey dpd
#
#   netns a                     netns nat                        CHR (qemu/KVM)
#   Prisma box a, its IKE       Linux router, NAT when asked     RouterOS 7
#   daemon (prisma-ike's        172.16.0.1 | br-out 203.0.113.1 -- ether1 203.0.113.4
#   entrypoint)                                                   lan 10.20.0.1/24
#   host-a-u 172.16.0.2, loop0 10.1.0.1/24, tun0 (tunnel mode ipsec)
#
# Box a is configured only at its VTY, the way lab/ipsec.sh configures it:
# route-based, 10.20.0.0/24 routed into tun0. RouterOS is policy-based
# (10.20.0.0/24 <-> 10.1.0.0/24), which is how a RouterOS is usually set up
# and the case a hub will meet; box a proposes 0.0.0.0/0 and narrows to what
# RouterOS proposes. "yes" is a ping each way between the two LANs.
set -u
CHR_VER=${CHR_VER:-7.25.2}
mkdir -p /run/vpp /vpp_plugins /tmp/chr /tmp/ipsec /etc/prisma-routing
. /src/lab/lib.sh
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
  iptables unzip python3-pexpect >/dev/null 2>&1
cp /src/appliance/strongswan-prisma.conf /etc/strongswan.d/zz-prisma.conf
mkdir -p /usr/lib/prisma-ike && cp /src/src/ike/*.py /usr/lib/prisma-ike/

echo "=== the image ==="
Z=/cache/chr/chr-$CHR_VER.img.zip
if [ ! -f "$Z" ]; then
  mkdir -p /cache/chr
  curl -4 -fsS -m 300 -o "$Z.part" "https://download.mikrotik.com/routeros/$CHR_VER/chr-$CHR_VER.img.zip" \
    && mv "$Z.part" "$Z"
fi
[ -f "$Z" ] || { echo "  CHR $CHR_VER could not be downloaded"; echo "MEASURE DONE"; exit 0; }
want=$(curl -4 -fsS -m 30 "https://download.mikrotik.com/routeros/$CHR_VER/chr-$CHR_VER.img.zip.sha256" | awk '{print $1}')
have=$(sha256sum "$Z" | awk '{print $1}')
echo "  chr-$CHR_VER.img.zip sha256 $have (published: ${want:-unreachable})"
[ -n "$want" ] && [ "$want" != "$have" ] && { echo "  checksum mismatch: not booting it"; exit 1; }
(cd /tmp/chr && unzip -o -q "$Z" && mv -f "chr-$CHR_VER.img" chr.img)

PSK=ipsec-chr-lab-preshared-key-628
SOCK=/tmp/chr/console.sock
chr() { python3 /src/lab/sdwan_chr.py "$SOCK" run "$@" 2>&1 | sed 's/^/    /'; }
chr_q() { python3 /src/lab/sdwan_chr.py "$SOCK" run "$@" >/dev/null 2>&1; }
result() { printf '  ROW %-44s %-8s %s\n' "$1" "$2" "$3"; }

# ------------------------------------------------------------ the network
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
python3 /src/lab/sdwan_chr.py "$SOCK" login || { echo "  CHR did not boot to a login"; exit 1; }
chr '/system resource print' | grep -E "version|board-name"
chr_q '/ip address add address=203.0.113.4/24 interface=ether1' \
      '/ip route add dst-address=0.0.0.0/0 gateway=203.0.113.1' \
      '/interface bridge add name=lan' \
      '/ip address add address=10.20.0.1/24 interface=lan' \
      '/ip route add dst-address=172.16.0.0/24 gateway=203.0.113.1' \
      '/system logging add topics=ipsec,!packet'

# Box a: the product's dataplane, its FRR, its VTY and its IKE daemon.
ip netns add a; ip netns exec a ip link set lo up
mkdir -p /run/vpp/a
sed -e "s#cli-listen /run/vpp/cli.sock#runtime-dir /run/vpp/a\n  cli-listen /run/vpp/a/cli.sock#" \
    -e "s#^api-segment {#api-segment {\n  prefix hxa#" "$(startup_conf lcp)" > /tmp/startup-a.conf
printf 'socksvr { socket-name /run/vpp/a/api.sock }\nstatseg { socket-name /run/vpp/a/stats.sock }\n' >> /tmp/startup-a.conf
ip netns exec a vpp -c /tmp/startup-a.conf > /tmp/vpp-a.log 2>&1 &
_n=0; until vppctl -s /run/vpp/a/cli.sock show version >/dev/null 2>&1 || [ $_n -ge 30 ]; do sleep 1; _n=$((_n + 1)); done
vppctl -s /run/vpp/a/cli.sock show version >/dev/null 2>&1 || { echo "VPP did not start"; tail -20 /tmp/vpp-a.log; exit 1; }
vb() { vppctl -s /run/vpp/a/cli.sock "$@" | tr -d '\r'; }
ip link add a-u type veth peer name n-a
ip link set a-u netns a; ip link set n-a netns nat
ip netns exec a sh -c 'ip link set a-u up; ip link set a-u arp off'
ip netns exec nat sh -c 'ip addr add 172.16.0.1/24 dev n-a; ip link set n-a up'
vb create host-interface name a-u hw-addr 02:00:00:00:0d:01 >/dev/null
vb set interface state host-a-u up
mkdir -p /etc/frr/a /var/run/frr/a /etc/prisma-routing/a/rollback
: > /etc/frr/a/vtysh.conf
for d in zebra mgmtd staticd; do printf 'hostname a\n' > /etc/frr/a/$d.conf; done
chown -R frr:frr /etc/frr/a /var/run/frr/a
# mgmtd and staticd take no -f (lab/lib.sh's start_frr says so): given one
# they print their usage and exit, and every static route is then refused
# at commit as needing a daemon that is not running.
ip netns exec a /usr/lib/frr/zebra -d -N a -A 127.0.0.1 -f /etc/frr/a/zebra.conf 2>/dev/null
for d in mgmtd staticd; do
  ip netns exec a /usr/lib/frr/$d -d -N a -A 127.0.0.1 2>/dev/null
done
_n=0; until [ -S /var/run/frr/a/mgmtd_fe.sock ] || [ $_n -ge 10 ]; do sleep 1; _n=$((_n + 1)); done
printf '#!/bin/sh\nexec vppctl -s /run/vpp/a/cli.sock "$@"\n' > /usr/local/bin/vppctl-a
printf '#!/bin/sh\nexec vtysh -N a "$@"\n' > /usr/local/bin/vtysh-a
cat > /usr/local/bin/frr-reload-a.py <<'EOF'
import runpy, sys
sys.argv = ["/usr/lib/frr/frr-reload.py", "--pathspace", "a"] + sys.argv[1:]
runpy.run_path("/usr/lib/frr/frr-reload.py", run_name="__main__")
EOF
chmod +x /usr/local/bin/vppctl-a /usr/local/bin/vtysh-a
E=/etc/prisma-routing/a
hx() {
  ip netns exec a env VPPCTL=/usr/local/bin/vppctl-a PRISMA_API_SOCKET=/run/vpp/a/api.sock \
    PRISMA_API_SEGMENT=/dev/shm/hxa-global_vm VTYSH=/usr/local/bin/vtysh-a \
    FRR_RELOAD=/usr/local/bin/frr-reload-a.py PRISMA_CONFIG=$E/prisma-routing.conf \
    PRISMA_ROLLBACK=$E/rollback PRISMA_CONFIRM=$E/confirm-pending \
    PRISMA_CONFIG_STATE=$E/config-state PRISMA_STATIC_DESC=$E/static-route-descriptions \
    PRISMA_LIST_DESC=$E/prefix-list-descriptions PRISMA_WG_ENDPOINTS=$E/wireguard-endpoints \
    PRISMA_PEER_CONFIG=$E/peer.conf PRISMA_CONFIG_PENDING=/run/prisma-routing/a-pending.json \
    python3 /src/src/prismash/prismash.py "$@"
}
# The IKE daemon: the container's entrypoint, in box a's namespace, with the
# product's paths (one box here, so nothing to keep apart).
ip netns exec a env PRISMA_API_SOCKET=/run/vpp/a/api.sock PRISMA_STATS_SOCKET=/run/vpp/a/stats.sock \
  sh /src/appliance/prisma-ike-entrypoint > /tmp/ipsec/ike-a.log 2>&1 &
_n=0; until [ -S /run/prisma-routing/ike/charon.vici ] || [ $_n -ge 20 ]; do sleep 1; _n=$((_n + 1)); done

hx -c configure -c "interface host-a-u" -c "ipv4 address 172.16.0.2/24" -c exit \
  -c "interface loop0" -c "ipv4 address 10.1.0.1/24" -c "no shutdown" -c exit \
  -c "router static" -c "0.0.0.0/0 next-hop 172.16.0.1" -c exit -c commit 2>&1 \
  | tail -1 | sed 's/^/  a: /'
ip netns exec nat ping -c 1 -W 2 172.16.0.2 >/dev/null 2>&1 && echo "  box a answers on 172.16.0.2"

# ------------------------------------------------------------ certificates
( cd /tmp/ipsec
  openssl req -x509 -newkey rsa:2048 -nodes -keyout ca.key -out ca.pem -days 2 \
    -subj "/CN=IPsec CHR lab CA 628" >/dev/null 2>&1
  for n in prisma mt; do
    openssl req -newkey rsa:2048 -nodes -keyout $n.key -out $n.csr -subj "/CN=$n.example" >/dev/null 2>&1
    printf 'subjectAltName=DNS:%s.example\n' $n > $n.ext
    openssl x509 -req -in $n.csr -CA ca.pem -CAkey ca.key -CAcreateserial \
      -out $n.pem -days 2 -extfile $n.ext >/dev/null 2>&1
  done )
cat /tmp/ipsec/ca.pem | hx -c "ipsec pki import ca lab-ca" >/dev/null 2>&1
cat /tmp/ipsec/prisma.pem /tmp/ipsec/prisma.key | hx -c "ipsec pki import certificate prisma" >/dev/null 2>&1
hx -c "show ipsec pki" | grep -E "^  [a-z]" | sed 's/^/  a: /'
ip netns exec nat python3 -m http.server 8000 --bind 203.0.113.1 --directory /tmp/ipsec >/dev/null 2>&1 &
sleep 1
for f in ca.pem mt.pem mt.key; do chr_q "/tool fetch url=http://203.0.113.1:8000/$f dst-path=$f"; done
chr_q '/certificate import file-name=ca.pem passphrase=""' \
      '/certificate import file-name=mt.pem passphrase=""' \
      '/certificate import file-name=mt.key passphrase=""'

# ------------------------------------------------------------ the rows
# chr_ipsec <passive yes|no> <peer address> <child lifetime> <psk|cert> [IKE lifetime] [esp enc]
chr_ipsec() {
  chr_q '/ip ipsec policy remove [find src-address=10.20.0.0/24]' \
        '/ip ipsec identity remove [find peer=prisma]' \
        '/ip ipsec peer remove [find name=prisma]' \
        '/ip ipsec proposal remove [find name=prisma]' \
        '/ip ipsec profile remove [find name=prisma]' \
        '/ip ipsec active-peers kill-connections'
  if [ "$4" = cert ]; then AUTH='auth-method=digital-signature certificate=mt.pem_0'
  else AUTH="auth-method=pre-shared-key secret=$PSK"; fi
  # An AEAD cipher carries its own integrity: measured, aes-256-gcm with
  # RouterOS's auth-algorithms=sha256 beside it matched no proposal of ours
  # ("no policy found/generated", TS_UNACCEPTABLE to charon).
  AALG=sha256; case "${6:-}" in *gcm*) AALG=null ;; esac
  chr_q "/ip ipsec profile add name=prisma hash-algorithm=sha256 enc-algorithm=aes-256 dh-group=modp2048 lifetime=${5:-1d} dpd-interval=8s dpd-maximum-failures=4" \
        "/ip ipsec proposal add name=prisma auth-algorithms=$AALG enc-algorithms=${6:-aes-256-cbc} pfs-group=none lifetime=$3" \
        "/ip ipsec peer add name=prisma address=$2 exchange-mode=ike2 profile=prisma passive=$1" \
        "/ip ipsec identity add peer=prisma $AUTH my-id=fqdn:mt.example remote-id=fqdn:prisma.example" \
        "/ip ipsec policy add src-address=10.20.0.0/24 dst-address=10.1.0.0/24 tunnel=yes peer=prisma proposal=prisma action=encrypt level=require"
}
# box_ipsec <initiator|responder> <psk|cert> [sa-lifetime]: box a's tun0, at the VTY.
box_ipsec() {
  hx -c configure -c "no interface tun0" -c commit > /dev/null 2>&1
  if [ "$2" = cert ]; then
    AUTHL="-c|tunnel ipsec certificate prisma|-c|tunnel ipsec ca lab-ca"
  else
    AUTHL="-c|tunnel ipsec preshared-key $PSK"
  fi
  DEST=""; [ "$1" = initiator ] && DEST="-c|tunnel destination 203.0.113.4"
  LIFE=""; [ -n "${3:-}" ] && LIFE="-c|tunnel ipsec sa-lifetime $3"
  # A policy-based peer refuses everything (TS_UNACCEPTABLE) when this end
  # initiates: SEL=1 narrows the selectors to what its policy says.
  SELS=""; [ "${SEL:-0}" = 1 ] && \
    SELS="-c|tunnel ipsec local-selector 10.1.0.0/24|-c|tunnel ipsec remote-selector 10.20.0.0/24"
  OLDIFS=$IFS; IFS='|'
  # shellcheck disable=SC2086
  set -- -c configure -c "interface tun0" -c "tunnel mode ipsec" -c "tunnel source 172.16.0.2" \
    $DEST $AUTHL $LIFE $SELS \
    -c "tunnel ipsec local-id prisma.example" -c "tunnel ipsec remote-id mt.example" \
    -c "tunnel ipsec ike-proposal aes256-sha256-modp2048" \
    -c "tunnel ipsec esp-proposal aes256gcm16" -c "tunnel ipsec esp-proposal aes256-sha256" \
    -c "ipv4 address 10.255.9.1/30" -c "mtu 1400" -c exit \
    -c "router static" -c "10.20.0.0/24 next-hop 10.255.9.2" -c exit -c commit
  IFS=$OLDIFS
  hx "$@" 2>&1 | grep -E "error|commit complete" | sed 's/^/    a: /'
}
traffic() {
  _a=$(vb ping 10.20.0.1 source loop0 repeat 5 interval 0.3 | sed -n 's/.*Statistics: [0-9]* sent, \([0-9]*\) received.*/\1/p')
  _m=$(chr '/ping 10.1.0.1 src-address=10.20.0.1 count=5 interval=300ms' | sed -n 's/.*received=\([0-9]*\).*/\1/p' | tail -1)
  echo "a->mt ${_a:-0}/5 mt->a ${_m:-0}/5"
}
established() { hx -c "show ipsec" 2>/dev/null | grep -q '^  tun0 *ESTABLISHED'; }
wait_up() { _n=0; until established || [ $_n -ge "${1:-30}" ]; do sleep 1; _n=$((_n + 1)); done; established; }
evidence() {
  hx -c "show tunnel tun0" 2>&1 | grep -E "ike sa|peer now|child sa|bytes|last failure|encryption" | sed 's/^/    a: /'
  tail -5 /tmp/ipsec/ike-a.log | sed 's/^/    a ike: /'
  grep -aE "failed|NO_PROP|TS_UN|AUTH|no matching|unacceptable" /var/log/prisma-routing/ike/charon.log | tail -5 | sed 's/^/    a charon: /'
  chr '/ip ipsec active-peers print' '/log print where topics~"ipsec" and topics~"error"' | tail -8
}
nat() {  # on|off: box a behind a masquerading NAT
  ip netns exec nat iptables -t nat -F
  chr_q '/ip route remove [find dst-address=172.16.0.0/24]'
  if [ "$1" = on ]; then
    ip netns exec nat iptables -t nat -A POSTROUTING -o br-out -j MASQUERADE
  else
    chr_q '/ip route add dst-address=172.16.0.0/24 gateway=203.0.113.1'
  fi
}
row() {  # <row> <who initiates: prisma|mt> <psk|cert> [nat] [esp]
  nat "${4:-off}"
  if [ "$2" = prisma ]; then
    chr_ipsec yes 0.0.0.0/0 30m "$3" 1d "${5:-aes-256-cbc}"; box_ipsec initiator "$3"
  else
    box_ipsec responder "$3"; chr_ipsec no 172.16.0.2/32 30m "$3" 1d "${5:-aes-256-cbc}"
    [ "${4:-off}" = on ] && chr_q '/ip ipsec peer set [find name=prisma] address=203.0.113.1/32'
    chr_q '/ping 10.1.0.1 src-address=10.20.0.1 count=2'
  fi
  if wait_up 40; then
    sleep 2; t=$(traffic)
    if [ "$t" = "a->mt 5/5 mt->a 5/5" ]; then result "$1" yes "$t"
    else result "$1" no "IKE SA up, $t"; evidence; fi
  else result "$1" no "no IKE SA in 40 s"; evidence; fi
}

# 10.20.0.0/24 is routed via 10.255.9.2, the far end of tun0's /30, which
# RouterOS does not have: measured on the first run, a route into the tunnel
# by its name alone was a glean in the dataplane and dropped everything, and
# commit check now refuses it.
sec_rows() {
row "psk, Prisma initiates, selectors any" prisma psk
export SEL=1
row "psk, Prisma initiates, selectors narrowed" prisma psk
unset SEL
row "psk, RouterOS initiates (Prisma: no destination)" mt psk
export SEL=1
row "cert (a lab CA), Prisma initiates" prisma cert
row "cert, RouterOS initiates" mt cert
# RouterOS asks every 8 s on the SA just made: answered for 40 s?
sleep 40
t=$(traffic); result "RouterOS's DPD (8 s) answered" "$([ "$t" = "a->mt 5/5 mt->a 5/5" ] && echo yes || echo no)" "after 40 s: $t"
row "psk, Prisma behind NAT (NAT-T)" prisma psk on
}
sec_gcm() { SEL=1 row "psk, ESP AES-256-GCM" prisma psk off aes-256-gcm; }

sec_rekey() {
# Rekeys: RouterOS's child SA every 1 min and IKE SA every 3 min, then box
# a's child SA every 60 s; 240 s of 1 s pings each.
spis() { chr '/ip ipsec installed-sa print detail' | grep -oE "spi=0x[0-9A-Fa-f]+" | sort | tr '\n' ' '; }
nat off
chr_ipsec yes 0.0.0.0/0 1m psk 3m; box_ipsec initiator psk
wait_up 40 >/dev/null
s0=$(spis); lost=$(vb ping 10.20.0.1 source loop0 repeat 240 interval 1 | sed -n 's/.*Statistics: \(.*\)/\1/p'); s1=$(spis)
result "rekey by RouterOS (child 1 min, IKE 3 min)" "$([ "$s0" != "$s1" ] && traffic | grep -q 'a->mt 5/5 mt->a 5/5' && echo yes || echo no)" "240 s: $lost"
chr_ipsec yes 0.0.0.0/0 30m psk 1d; box_ipsec initiator psk 60
wait_up 40 >/dev/null
s0=$(hx -c "show tunnel tun0" | grep -o "in [0-9a-f]* out" | head -1)
lost=$(vb ping 10.20.0.1 source loop0 repeat 240 interval 1 | sed -n 's/.*Statistics: \(.*\)/\1/p')
s1=$(hx -c "show tunnel tun0" | grep -o "in [0-9a-f]* out" | head -1)
result "rekey by Prisma (sa-lifetime 60)" "$([ "$s0" != "$s1" ] && traffic | grep -q 'a->mt 5/5 mt->a 5/5' && echo yes || echo no)" "240 s: $lost; $s0 -> $s1"

}
sec_dpd() {
# Prisma's DPD (10 s): the path cut for 60 s, then back.
ip netns exec nat iptables -A FORWARD -j DROP
_n=0; while established && [ $_n -lt 70 ]; do sleep 1; _n=$((_n + 1)); done
gone=$_n; sleep $(( 60 - gone > 0 ? 60 - gone : 1 ))
ip netns exec nat iptables -D FORWARD -j DROP
_n=0; until traffic | grep -q "a->mt 5/5" || [ $_n -ge 90 ]; do sleep 2; _n=$((_n + 2)); done
result "Prisma's DPD: path cut 60 s, then back" "$([ $_n -lt 90 ] && echo yes || echo no)" "gone after ${gone} s; traffic ${_n} s after the path"
}
for sec in ${*:-rows gcm rekey dpd}; do
  echo; echo "=========== $sec ==========="
  case "$sec" in
    rows) sec_rows ;; gcm) sec_gcm ;; rekey) export SEL=1; sec_rekey ;;
    dpd) export SEL=1; sec_dpd ;; *) echo "no section '$sec'" ;;
  esac
done

echo
echo "  load average at end: $(cat /proc/loadavg)"
for p in $(pgrep -x qemu-system-x86) $(pgrep -x vpp_main); do kill "$p"; done
for p in $(ip netns pids a); do kill "$p" 2>/dev/null; done
echo "MEASURE DONE"
