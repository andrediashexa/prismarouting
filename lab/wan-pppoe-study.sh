#!/bin/sh
# A PPPoE client on a dataplane WAN (#631): a measurement, not in the suite.
#
#   sh tools/lab.sh wan-pppoe-study
#
# docs/sdwan.md 2.3 asks whether the box can dial its WAN by PPPoE the way it
# takes one by DHCP, without breaking the PPPoE SERVER of #597. VPP ships no
# PPPoE client: its `pppoe` plugin is the server's data path, and it takes
# both PPPoE ethertypes for the whole box at init (docs/bng.md 1.5). The one
# client there is is pppd with rp-pppoe on the Linux end of the WAN's
# linux_cp pair. This asks what happens to it, against rp-pppoe's
# pppoe-server on the far side, in three arrangements of the box:
#
#   1. as every box ships: the plugin loaded, no control-plane interface
#      (a box with no `pppoe` block);
#   2. the plugin's control-plane interface laid on the WAN's own pair, as
#      prisma-bng-entrypoint lays it on the access card's - the only way the
#      plugin hands a discovery frame to Linux at all;
#   3. the plugin's PPPoE guard on, as the BNG lays it (`set bpa
#      pppoe-access` naming the access interfaces): the WAN is not one.
#
# and in each counts what crosses: the client's PADIs at the server, the
# server's PADOs at the client, whether pppd gets a session and an address,
# and - where it does - whether the DATAPLANE can route through it.
set -u
. /src/lab/lib.sh
mkdir -p /run/vpp /vpp_plugins /tmp/pp
(cd /src/.build-vpp && ninja >/dev/null 2>&1) || {
  mkdir -p /src/.build-vpp && cd /src/.build-vpp && cmake -G Ninja /src >/dev/null && ninja >/dev/null
}
cd /src
apt-get -o Dir::Cache::archives=/cache/apt install -y -qq --no-install-recommends \
  ppp pppoe >/dev/null 2>&1
for p in ppp pppoe; do
  dpkg -s "$p" >/dev/null 2>&1 || { echo "$p did not install"; exit 1; }
done
PLUGIN=$(ls /usr/lib/pppd/*/rp-pppoe.so /usr/lib/pppd/*/pppoe.so 2>/dev/null | head -1)
echo "  VPP $(dpkg-query -W -f='${Version}' vpp), ppp $(dpkg-query -W -f='${Version}' ppp), rp-pppoe $(dpkg-query -W -f='${Version}' pppoe), plugin $PLUGIN"
vc() { vppctl "$@" | tr -d '\r'; }

# The ISP: pppoe-server on i-p, PAP, handing out 100.64.0.10 and up.
ip netns add i; ip netns exec i ip link set lo up
ip link add w type veth peer name i-p
ip link set i-p netns i; ip netns exec i ip link set i-p up; ip link set w up
ip link set w arp off
mkdir -p /etc/ppp
printf 'lab * labsecret *\n' > /etc/ppp/pap-secrets
chmod 600 /etc/ppp/pap-secrets
printf 'require-pap\nlcp-echo-interval 5\nlcp-echo-failure 3\nms-dns 100.64.0.53\nnoipdefault\n' \
  > /etc/ppp/pppoe-server-options
ip netns exec i pppoe-server -I i-p -L 100.64.0.1 -R 100.64.0.10 -N 10 -F \
  > /tmp/pp/server.log 2>&1 &
SERVER=$!

start_box() {  # <startup conf>
  vpp -c "$1" > /tmp/pp/vpp.log 2>&1 &
  echo $! > /tmp/pp/vpp.pid
  wait_vpp
  vc create host-interface name w hw-addr 02:00:00:00:0e:01 > /dev/null
  vc set interface state host-w up
  # The pair the VTY makes for a port with a block: the Linux end under the
  # interface's own name, a TAP.
  vc lcp create host-w host-if host-w > /dev/null
  ip link set host-w up
}
stop_box() {
  _p=$(cat /tmp/pp/vpp.pid 2>/dev/null); [ -n "$_p" ] && kill "$_p" 2>/dev/null
  _n=0; while [ -n "$_p" ] && kill -0 "$_p" 2>/dev/null && [ $_n -lt 20 ]; do sleep 1; _n=$((_n + 1)); done
  rm -f /run/vpp/cli.sock /run/vpp/api.sock
}
dial() {  # <label>: pppd on the Linux end for 20 s; what crossed, where
  echo
  echo "=========== $1 ==========="
  vc clear errors > /dev/null
  ip netns exec i timeout 25 tcpdump -lni i-p -e 'ether proto 0x8863 or ether proto 0x8864' \
    > /tmp/pp/at-server.txt 2>/dev/null &
  T1=$!
  timeout 25 tcpdump -lni host-w -e 'ether proto 0x8863 or ether proto 0x8864' \
    > /tmp/pp/at-client.txt 2>/dev/null &
  T2=$!
  sleep 1
  timeout 20 pppd plugin "$PLUGIN" nic-host-w user lab password labsecret \
    noauth nodefaultroute noipdefault nodetach debug maxfail 1 \
    > /tmp/pp/pppd.log 2>&1
  wait $T1 $T2 2>/dev/null
  PADI=$(grep -c 'PADI' /tmp/pp/at-server.txt)
  PADO=$(grep -c 'PADO' /tmp/pp/at-client.txt)
  SESS=$(grep -c 'PPPoE-S\|0x8864\|ethertype PPPoE S' /tmp/pp/at-client.txt)
  ADDR=$(sed -n 's/.*local  IP address \([0-9.]*\).*/\1/p' /tmp/pp/pppd.log | head -1)
  echo "  PADIs the server received:        $PADI"
  echo "  PADOs the client's Linux end saw: $PADO"
  echo "  session frames at the client:     $SESS"
  echo "  pppd's address:                   ${ADDR:-none}"
  grep -E 'PADO|Timeout|PPP session|local  IP|Connect|LCP|terminated' /tmp/pp/pppd.log \
    | head -6 | sed 's/^/  pppd: /'
  vc show errors | awk 'NR>1 && $1+0>0' | sed 's/^/  vpp errors: /'
}

echo
echo "=========== 1. as every box ships: the pppoe plugin, no cp ==========="
start_box "$(startup_conf lcp)"
vc show plugins | grep -i pppoe | sed 's/^/  /'
dial "1. pppd on the WAN's pair, plugin loaded, no control-plane interface"
R1="$PADI $PADO ${ADDR:-none}"
stop_box

echo
echo "=========== 2. the plugin's control plane laid on the WAN's own pair ==========="
start_box "$(startup_conf lcp)"
TAPIDX=$(vc show lcp | awk '/itf-pair/ && $3 == "host-w" {print $4}')
IDX=$(vc show interface "$TAPIDX" | awk -v t="$TAPIDX" '$1 == t {print $2}')
vc create pppoe cp cp-if-index "$IDX" | sed 's/^/  /'
dial "2. pppd on the WAN's pair, which is the plugin's control-plane interface"
R2="$PADI $PADO ${ADDR:-none}"
if [ -n "$ADDR" ]; then
  # A session in Linux: can the DATAPLANE route through it? linux_nl brings
  # a Linux route into the FIB only through an interface that has a pair,
  # and ppp0 has none.
  ip route add 198.18.0.0/24 dev ppp0 2>/dev/null
  sleep 2
  echo "  linux: $(ip route show 198.18.0.0/24)"
  vc show ip fib 198.18.0.0/24 | sed -n '1,6p' | sed 's/^/  fib: /'
  vc show interface | grep -c ppp | sed 's/^/  dataplane interfaces named ppp*: /'
fi
pkill -x pppd 2>/dev/null
stop_box

echo
echo "=========== 3. as (2), and the BNG's PPPoE guard on, the WAN not access ==========="
start_box "$(startup_conf lcp)"
TAPIDX=$(vc show lcp | awk '/itf-pair/ && $3 == "host-w" {print $4}')
IDX=$(vc show interface "$TAPIDX" | awk -v t="$TAPIDX" '$1 == t {print $2}')
vc create pppoe cp cp-if-index "$IDX" > /dev/null
vc create loopback interface > /dev/null
vc set bpa pppoe-access loop0 | sed 's/^/  /'
dial "3. pppd on the WAN's pair, the guard naming another interface as access"
R3="$PADI $PADO ${ADDR:-none}"
stop_box

echo
echo "=========== 4. the pppoe plugin disabled: the box with no PPPoE server ==========="
sed 's#^plugins {#plugins {\n  plugin pppoe_plugin.so { disable }#' "$(startup_conf lcp)" \
  > /tmp/pp/startup-nopppoe.conf
start_box /tmp/pp/startup-nopppoe.conf
vc show plugins | grep -ci pppoe | sed 's/^/  pppoe plugins loaded: /'
dial "4. pppd on the WAN's pair, no pppoe plugin in the dataplane"
R4="$PADI $PADO ${ADDR:-none}"
if [ -n "$ADDR" ]; then
  # A session in Linux: can the DATAPLANE route through it? linux_nl brings
  # a Linux route into the FIB only through an interface that has a pair,
  # and ppp0 is not one.
  ( timeout 30 pppd plugin "$PLUGIN" nic-host-w user lab password labsecret \
      noauth nodefaultroute noipdefault nodetach maxfail 1 \
      > /tmp/pp/pppd2.log 2>&1 & )
  _n=0; until ip link show ppp0 >/dev/null 2>&1 || [ $_n -ge 20 ]; do sleep 1; _n=$((_n + 1)); done
  sleep 3
  ip route add 198.18.0.0/24 dev ppp0 2>&1 | sed 's/^/  linux: /'
  sleep 2
  echo "  linux: $(ip route show 198.18.0.0/24)"
  vc show ip fib 198.18.0.0/24 | sed -n '2,6p' | sed 's/^/  fib: /'
  echo "  dataplane interfaces named ppp*: $(vc show interface | grep -c '^ppp')"
  ping -c 3 -W 1 -I ppp0 100.64.0.1 2>&1 | tail -2 | sed 's/^/  linux ping over ppp0: /'
  pkill -x pppd 2>/dev/null
fi
stop_box

echo
echo "=========== 5. linux_cp asked to cross-connect PPPoE, the plugin loaded ==========="
start_box "$(startup_conf lcp)"
for e in 0x8863 0x8864; do vc lcp ethertype enable "$e" 2>&1 | sed "s/^/  lcp ethertype enable $e: /"; done
dial "5. pppd on the WAN's pair, linux_cp asked for both ethertypes, plugin loaded"
R5="$PADI $PADO ${ADDR:-none}"
stop_box

echo
echo "=========== 6. linux_cp cross-connecting PPPoE, no pppoe plugin ==========="
start_box /tmp/pp/startup-nopppoe.conf
for e in 0x8863 0x8864; do vc lcp ethertype enable "$e" 2>&1 | sed "s/^/  lcp ethertype enable $e: /"; done
dial "6. pppd on the WAN's pair, linux_cp cross-connecting both ethertypes"
R6="$PADI $PADO ${ADDR:-none}"
# A session in Linux, held for the questions: does the dataplane route
# through it, and does Linux?
( timeout 40 pppd plugin "$PLUGIN" nic-host-w user lab password labsecret \
    noauth nodefaultroute noipdefault nodetach maxfail 1 \
    > /tmp/pp/pppd6.log 2>&1 & )
_n=0; until ip -4 addr show ppp0 2>/dev/null | grep -q inet || [ $_n -ge 25 ]; do sleep 1; _n=$((_n + 1)); done
echo "  ppp0: $(ip -4 -br addr show ppp0 2>/dev/null)"
ip route add 198.18.0.0/24 dev ppp0 2>&1 | sed 's/^/  linux: /'
sleep 2
echo "  linux: $(ip route show 198.18.0.0/24)"
vc show ip fib 198.18.0.0/24 | sed -n '2,4p' | sed 's/^/  fib: /'
echo "  dataplane interfaces named ppp*: $(vc show interface | grep -c '^ppp')"
ping -c 3 -W 1 -I ppp0 100.64.0.1 2>&1 | tail -2 | head -1 | sed 's/^/  linux ping over ppp0: /'
pkill -x pppd 2>/dev/null
stop_box

kill $SERVER 2>/dev/null
echo
echo "=========== summary (PADIs at the server, PADOs at the client, address) ==========="
echo "  1. shipped:               $R1"
echo "  2. cp on the WAN's pair:  $R2"
echo "  3. and the BNG's guard:   $R3"
echo "  4. no pppoe plugin:       $R4"
echo "  5. lcp xc, plugin loaded: $R5"
echo "  6. lcp xc, no plugin:     $R6"
echo "STUDY DONE"
