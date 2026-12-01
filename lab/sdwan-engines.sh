#!/bin/sh
# SD-WAN 1: do WireGuard and IPsec forward, and at what cost per engine (#625).
#
# A MEASUREMENT, NOT A PASS OR FAIL. Its numbers are in docs/sdwan.md section 2
# and it is listed in tools/run-all-labs.sh as not a suite lab.
#
#   sh tools/lab.sh sdwan-engines             the whole table, ~7 minutes
#   sh tools/lab.sh sdwan-engines 5           5 s per row instead of 10
#
#   box a (main core 2)                         box b (main core 4)
#   pg0 --> ip4-lookup --> tunnel --> memif ====== memif --> tunnel --> drop
#            198.51.100.0/24 via the tunnel        198.51.100.0/24 via drop
#
# Two VPP 26.06 dataplanes in one container, joined by memif, each one main
# thread and no workers, so every figure is one core's. Box a's packet
# generator is the source: it shares box a's core with the encryption, which is
# why box b's decryption and box a's total are both printed. The rate is the
# packets box b's tunnel interface RECEIVED, decrypted, over the window, times
# the inner IP packet size.
#
# Phase 1 is the shipped image's engines: no vpp-crypto-engines package, only
# sw_scheduler. Phase 2 installs vpp-crypto-engines=26.06-release IN THIS
# CONTAINER ONLY (cached in /var/cache/prisma/sdwan) and sweeps every engine
# that offers each cipher.
set -u
SECS=${1:-10}
mkdir -p /run/vpp /vpp_plugins
. /src/lab/sdwan-boxes.inc

# The plugins every row needs; bpa is off so the figure is the tunnel's alone.
PLUGINS="plugin memif_plugin.so { enable }
  plugin bpa_plugin.so { disable }"
K=0123456789abcdef0123456789abcdef0123456789abcdef0123456789abcdef

up_boxes() {
  sd_down
  sd_box a 2 "$PLUGINS"
  sd_box b 4 "$PLUGINS"
  vb a create memif socket id 1 filename /run/vpp/sd-memif.sock
  vb b create memif socket id 1 filename /run/vpp/sd-memif.sock
  vb a create interface memif id 0 socket-id 1 master >/dev/null
  vb b create interface memif id 0 socket-id 1 slave >/dev/null
  for x in a b; do vb $x set interface state memif1/0 up; done
  vb a set interface ip address memif1/0 192.0.2.1/30
  vb b set interface ip address memif1/0 192.0.2.2/30
  vb a create packet-generator interface pg0 >/dev/null
  vb a set interface ip address pg0 10.10.0.1/24
  vb a set interface state pg0 up
  vb b ip route add 198.51.100.0/24 via drop
  _n=0
  until vb a ping 192.0.2.2 repeat 1 | grep -q "1 received" || [ "$_n" -ge 10 ]; do
    sleep 1; _n=$((_n + 1))
  done
}

# tun_wg: a WireGuard tunnel wg0, 10.255.0.1 - .2.
#
# Measured on the way: an address on wg0 is not enough for a packet to reach
# the peer. The /30's connected route sends to a glean on a point-to-point
# interface that has none, and the ping is "blackholed" by null-node. Only a
# route "via <peer> wg0" gets the peer's midchain adjacency.
tun_wg() {
  KA=$(wg genkey); KB=$(wg genkey)
  PA=$(echo "$KA" | wg pubkey); PB=$(echo "$KB" | wg pubkey)
  vb a wireguard create listen-port 51820 private-key "$KA" src 192.0.2.1 >/dev/null
  vb b wireguard create listen-port 51820 private-key "$KB" src 192.0.2.2 >/dev/null
  for x in a b; do vb $x set interface state wg0 up; done
  vb a set interface ip address wg0 10.255.0.1/30
  vb b set interface ip address wg0 10.255.0.2/30
  vb a wireguard peer add wg0 public-key "$PB" endpoint 192.0.2.2 allowed-ip 0.0.0.0/0 dst-port 51820 persistent-keepalive 5 >/dev/null
  vb b wireguard peer add wg0 public-key "$PA" endpoint 192.0.2.1 allowed-ip 0.0.0.0/0 dst-port 51820 persistent-keepalive 5 >/dev/null
  vb a ip route add 10.255.0.2/32 via 10.255.0.2 wg0
  vb b ip route add 10.255.0.1/32 via 10.255.0.1 wg0
  vb a ip route add 198.51.100.0/24 via 10.255.0.2 wg0
  TUN=wg0; PEER=10.255.0.2
}

# tun_esp <alg>: an IPIP tunnel protected by two static ESP SAs, the
# route-based shape docs/sdwan.md section 4 asks for (IKE comes later).
tun_esp() {
  case "$1" in
    gcm) A="crypto-alg aes-gcm-256 crypto-key $K" ;;
    cbc) A="crypto-alg aes-cbc-256 crypto-key $K integ-alg sha-256-128 integ-key $K" ;;
  esac
  for x in a b; do
    if [ $x = a ]; then S=192.0.2.1; D=192.0.2.2; O=10; I=20; IP=10.255.1.1
    else S=192.0.2.2; D=192.0.2.1; O=20; I=10; IP=10.255.1.2; fi
    vb $x create ipip tunnel src $S dst $D >/dev/null
    vb $x ipsec sa add 10 spi 1010 esp $A salt 0x11223344
    vb $x ipsec sa add 20 spi 1020 esp $A salt 0x55667788
    vb $x ipsec tunnel protect ipip0 sa-out $O sa-in $I
    vb $x set interface state ipip0 up
    vb $x set interface ip address ipip0 $IP/30
  done
  vb a ip route add 198.51.100.0/24 via 10.255.1.2 ipip0
  TUN=ipip0; PEER=10.255.1.2
}

# forwards: does a ping cross the tunnel - the yes/no before any number.
forwards() {
  _r=$(vb a ping "$PEER" repeat 5 interval 0.2 | sed -n 's/.*Statistics: //p')
  echo "  ping across $TUN: $_r"
  echo "$_r" | grep -q " 0 received" && return 1
  return 0
}

rx_of() {  # <box> <interface> <packets|bytes>
  vb "$1" show interface "$2" | awk -v w="$3" '$0 ~ "rx "w {for (i=1;i<=NF;i++) if ($i==w) {print $(i+1); exit}}'
}

# clocks_of <box> <node>: VPP's Packet-Clocks for one node.
clocks_of() {
  vb "$1" show runtime | awk -v n="$2" '$1==n && $2=="active" {print $(NF-1); exit}'
}
# box_clocks <box> <packets>: every active node's clocks times its vectors,
# summed, over the packets delivered - the whole core's cost per packet.
# Plausible on every row of the two runs of 2026-12-01 (times the rate, 2.4 to
# 2.9 GHz) except openssl CBC at 1400 B, where it came to about 5 GHz on one
# core; why is not known, and docs/sdwan.md uses the per-node clocks instead.
box_clocks() {
  vb "$1" show runtime | awk -v p="$2" '
    $2=="active" || $2=="polling" || $2=="interrupt" {
      v=$(NF-3); c=$(NF-1); if (v+0 > 0) s += v*c }
    END { if (p > 0) printf "%.0f", s/p; else print "-" }'
}

# row <label> <size> <encrypt node> <decrypt node>
row() {
  vb a packet-generator delete s0 >/dev/null 2>&1
  vb a packet-generator new "{ name s0 limit -1 size $2-$2 node ip4-input interface pg0 data { UDP: 10.10.0.2 -> 198.51.100.1 UDP: 1234 -> 5678 incrementing 100 } }"
  vb a packet-generator enable-stream s0
  sleep 2
  for x in a b; do vb $x clear runtime; done
  p0=$(rx_of b "$TUN" packets); b0=$(rx_of b "$TUN" bytes)
  l0=$(cut -d' ' -f1 /proc/loadavg)
  sleep "$SECS"
  p1=$(rx_of b "$TUN" packets); b1=$(rx_of b "$TUN" bytes)
  ra=$(vb a show runtime); rb=$(vb b show runtime)
  vb a packet-generator disable-stream s0
  l1=$(cut -d' ' -f1 /proc/loadavg)
  dp=$(( ${p1:-0} - ${p0:-0} )); db=$(( ${b1:-0} - ${b0:-0} ))
  enc=$(clocks_of a "$3"); dec=$(clocks_of b "$4")
  ta=$(box_clocks a "$dp"); tb=$(box_clocks b "$dp")
  python3 - "$1" "$2" "$dp" "$db" "$SECS" "$enc" "$dec" "$ta" "$tb" "$l0" "$l1" <<'PY'
import sys
lab, size, dp, db, secs, enc, dec, ta, tb, l0, l1 = sys.argv[1:]
dp, db, secs = int(dp), int(db), float(secs)
# Gbit/s of INNER packets (count x size): the tunnel interface's own byte
# counter is not that - measured, ipip0 counted about 100 bytes for each
# 64-byte packet, the ESP overhead included, while wg0 counted 64.
print("  ROW %-26s %5sB %7.3f Mpps %6.2f Gbit/s  enc %6s dec %6s  box a %5s box b %5s clk/pkt  load %s-%s"
      % (lab, size, dp / secs / 1e6, dp * int(size) * 8 / secs / 1e9, enc or "-", dec or "-", ta, tb, l0, l1))
PY
  echo "$ra" > "/tmp/runtime-a-$1-$2.txt"; echo "$rb" > "/tmp/runtime-b-$1-$2.txt"
}

# set_engine <engine>: the ciphers the three tunnels use, simple and chained,
# on boxes just started (up_boxes runs first, every row).
#
# Measured on 26.06: "set crypto handler all <engine>" changed nothing and said
# nothing; "... all openssl simple" answered "failed to set crypto engine!";
# and on a box whose handler had already been moved once, a second move was
# accepted silently and not applied. Naming the cipher on a fresh box, with
# "simple" and then "chained", is what the read-back below shows taking. The
# GCM variants (-icv16-aad8 and so on) follow their cipher.
set_engine() {
  for x in a b; do
    for c in aes-256-gcm chacha20-poly1305 aes-256-cbc-sha2-256-icv16; do
      vb $x set crypto handler $c "$1" simple >/dev/null 2>&1
      vb $x set crypto handler $c "$1" chained >/dev/null 2>&1
    done
  done
}

handlers() {  # the handler each box really used, read back
  for x in a b; do
    vb $x show crypto handlers | grep -E "^(aes-256-gcm|aes-256-cbc-sha2-256-icv16|chacha20-poly1305) " \
      | sed "s/^/    $x: /"
  done
}

echo "=== conditions ==="
echo "  host: $(grep -m1 'model name' /proc/cpuinfo | cut -d: -f2-), $(nproc) cpus"
echo "  cpu flags: $(for f in aes avx2 avx512f vaes vpclmulqdq sha_ni; do grep -qw $f /proc/cpuinfo && printf '%s ' $f; done)"
echo "  load average at start: $(cat /proc/loadavg)"
echo "  window per row: ${SECS}s after 2s of warm-up; inner packet = IP+UDP of the stated size"

apt-get install -y -qq --no-install-recommends wireguard-tools >/dev/null 2>&1
command -v wg >/dev/null || { echo "wireguard-tools did not install; no keys"; exit 1; }

echo
echo "=========== phase 1: the shipped engines (no vpp-crypto-engines) ==========="
dpkg -s vpp-crypto-engines >/dev/null 2>&1 && echo "  !! vpp-crypto-engines is installed; phase 1 is not the shipped image"
for t in wg gcm cbc; do
  for mode in sync async; do
    up_boxes
    if [ $t = wg ]; then
      tun_wg; ENC=wg4-output-tun; DEC=wg4-input
      [ $mode = async ] && for x in a b; do vb $x set wireguard async mode on; done
    else
      tun_esp $t; ENC=esp4-encrypt-tun; DEC=esp4-decrypt-tun
      [ $mode = async ] && for x in a b; do vb $x set ipsec async mode on; done
    fi
    [ $mode = sync ] && { echo "  engines listed:"; vb a show crypto engines | sed 's/^/    /'; }
    sleep 3
    echo "  -- $t, $mode mode"
    if forwards; then row "$t-$mode-sw_scheduler" 64 $ENC $DEC
    else
      echo "  ROW $t-$mode-sw_scheduler: DOES NOT FORWARD"
      for x in a b; do vb $x show errors | awk 'NR>1 && $1+0>0' | grep -viE "arp|udp-lookup|echo|icmp" | sed "s/^/    $x: /"; done
    fi
  done
done

echo
echo "=========== phase 2: vpp-crypto-engines=26.06-release, this container only ==========="
sd_down
apt-get install -y -qq vpp-crypto-engines=26.06-release 2>&1 | tail -1
dpkg -s vpp-crypto-engines | grep -E "^(Version|Installed-Size)" | sed 's/^/  /'

for t in wg gcm cbc; do
  case $t in
    wg)  ENGINES="ipsecmb openssl"; ENC=wg4-output-tun; DEC=wg4-input ;;
    gcm) ENGINES="native ipsecmb openssl"; ENC=esp4-encrypt-tun; DEC=esp4-decrypt-tun ;;
    cbc) ENGINES="ipsecmb openssl"; ENC=esp4-encrypt-tun; DEC=esp4-decrypt-tun ;;
  esac
  for e in $ENGINES; do
    up_boxes
    set_engine "$e"
    if [ $t = wg ]; then tun_wg; else tun_esp $t; fi
    sleep 3
    echo "  -- $t with $e"
    handlers
    if forwards; then
      for sz in 64 1400; do row "$t-$e" "$sz" $ENC $DEC; done
    else
      echo "  ROW $t-$e: DOES NOT FORWARD"
    fi
  done
done
echo "  the engines no cipher was offered by: native has no chacha20-poly1305 and"
echo "  no HMAC, so WireGuard and AES-CBC+SHA-256 have no native row."
echo
echo "  load average at end: $(cat /proc/loadavg)"
sd_down
echo "MEASURE DONE"
