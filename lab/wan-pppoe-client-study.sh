#!/bin/sh
# A PPPoE client on a dataplane WAN, the data path (#643): a measurement, not
# in the suite.
#
#   sh tools/lab.sh wan-pppoe-client-study
#
# docs/sdwan.md 2.3 refused a PPPoE client because the server's `pppoe` plugin
# owns both PPPoE ethertypes for the whole box, and the one arrangement that
# dialled gave Linux a link the dataplane could not route through. #643 asks
# again. A PPPoE session is symmetric on the wire - the peer's MAC, a session
# id, then PPP - so the plugin's own session object may carry the CLIENT side
# too, keyed by the concentrator's MAC instead of a subscriber's. That is the
# question here, before anything is built:
#
#   1. pppd dials the concentrator on the Linux device the dataplane's WAN
#      sits on (af_packet shares it), with the dataplane's WAN MAC, so the
#      session the concentrator holds is the dataplane's;
#   2. the dataplane is given that session by the plugin's own CLI, `create
#      pppoe session` with the concentrator's MAC and the session id;
#   3. does the dataplane send and receive IP through it - a ping sent BY VPP
#      to the concentrator's address, the frames counted at the concentrator;
#   4. and what the product's PPPoE guard (`set bpa pppoe-access`) does to it
#      today, with the WAN not an access interface.
#
#   netns i: the concentrator, rp-pppoe's pppoe-server, PAP, 100.64.0.1
#   i-p ---- veth ---- w (root ns): VPP's host-w (af_packet) and pppd, one MAC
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
echo "  VPP $(dpkg-query -W -f='${Version}' vpp), ppp $(dpkg-query -W -f='${Version}' ppp), rp-pppoe $(dpkg-query -W -f='${Version}' pppoe)"
vc() { vppctl "$@" | tr -d '\r'; }

ip netns add i; ip netns exec i ip link set lo up
ip link add w type veth peer name i-p
ip link set i-p netns i; ip netns exec i ip link set i-p up; ip link set w up
mkdir -p /etc/ppp
printf 'lab * labsecret *\n' > /etc/ppp/pap-secrets
chmod 600 /etc/ppp/pap-secrets
printf 'require-pap\nlcp-echo-interval 5\nlcp-echo-failure 3\nnoipdefault\n' \
  > /etc/ppp/pppoe-server-options
ip netns exec i pppoe-server -I i-p -L 100.64.0.1 -R 100.64.0.10 -N 10 -F \
  > /tmp/pp/server.log 2>&1 &
SERVER=$!
ACMAC=$(ip netns exec i cat /sys/class/net/i-p/address)
WMAC=$(cat /sys/class/net/w/address)
echo "  concentrator MAC $ACMAC, WAN MAC $WMAC"

vpp -c "$(startup_conf lcp)" > /tmp/pp/vpp.log 2>&1 &
wait_vpp
vc create host-interface name w hw-addr "$WMAC" > /dev/null
vc set interface state host-w up
vc show plugins | grep -iE "pppoe|bpa" | sed 's/^/  /'

echo
echo "=========== 1. pppd dials on w, with the dataplane's MAC ==========="
( timeout 300 pppd plugin "$PLUGIN" nic-w user lab password labsecret \
    noauth nodefaultroute noipdefault nodetach debug maxfail 1 \
    > /tmp/pp/pppd.log 2>&1 & )
n=0; until grep -q "local  IP address" /tmp/pp/pppd.log || [ $n -ge 30 ]; do sleep 1; n=$((n + 1)); done
SID=$(sed -n 's/.*PPP session is \([0-9]*\).*/\1/p' /tmp/pp/pppd.log | head -1)
MYIP=$(sed -n 's/.*local  IP address \([0-9.]*\).*/\1/p' /tmp/pp/pppd.log | head -1)
PEER=$(sed -n 's/.*remote IP address \([0-9.]*\).*/\1/p' /tmp/pp/pppd.log | head -1)
echo "  session $SID, local $MYIP, remote $PEER, after ${n} s"
grep -E "Connected to|PPP session|local  IP|remote IP" /tmp/pp/pppd.log | sed 's/^/  pppd: /'
[ -n "$SID" ] && [ -n "$MYIP" ] || { echo "no session; nothing further measured"; tail -20 /tmp/pp/pppd.log; exit 0; }
# pppd's own ppp0 would answer the same address from Linux: taken off it, so
# that what answers is the dataplane. The session itself stays pppd's (LCP).
ip addr flush dev ppp0 2>/dev/null

echo
echo "=========== 2. the dataplane given the session by the plugin ==========="
vc create pppoe session client-ip "$PEER" session-id "$SID" client-mac "$ACMAC" | sed 's/^/  create: /'
vc show pppoe session | sed 's/^/  /'
SIF=$(vc show interface | awk '/pppoe_session/ {print $1; exit}')
echo "  session interface: ${SIF:-none}"
vc set interface state "$SIF" up 2>&1 | sed 's/^/  state: /'
vc set interface ip address "$SIF" "$MYIP/32" 2>&1 | sed 's/^/  address: /'
vc show ip fib "$PEER/32" | sed -n '1,8p' | sed 's/^/  fib: /'

echo
echo "=========== 3. IP through it, sent and received by VPP ==========="
ip netns exec i timeout 20 tcpdump -lni i-p -e 'ether proto 0x8864' \
  > /tmp/pp/at-ac.txt 2>/dev/null &
TD=$!
sleep 1
vc clear errors > /dev/null
vc clear interfaces > /dev/null
vc trace add af-packet-input 5
vc ping "$PEER" source "$SIF" repeat 5 interval 0.2 | sed 's/^/  vpp ping: /'
sleep 1
kill $TD 2>/dev/null; wait $TD 2>/dev/null
echo "  session frames at the concentrator from $WMAC: $(grep -ci "$WMAC > " /tmp/pp/at-ac.txt)"
echo "  session frames at the concentrator to $WMAC:   $(grep -ci "> $WMAC" /tmp/pp/at-ac.txt)"
grep -m2 "$WMAC" /tmp/pp/at-ac.txt | sed 's/^/  frame: /'
vc show interface "$SIF" | sed 's/^/  /'
vc show errors | awk 'NR>1 && $1+0>0' | sed 's/^/  vpp errors: /'
vc show trace | grep -E "^[0-9:]+: |PPPoE|pppoe|session" | head -16 | sed 's/^/  trace: /'
vc clear trace

echo
echo "=========== 4. the product's PPPoE guard, the WAN not access ==========="
vc create loopback interface > /dev/null
vc set bpa pppoe-access loop0 | sed 's/^/  /'
vc clear errors > /dev/null
vc ping "$PEER" source "$SIF" repeat 5 interval 0.2 | tail -2 | sed 's/^/  vpp ping: /'
vc show errors | awk 'NR>1 && $1+0>0' | sed 's/^/  vpp errors: /'
echo "  pppd still up: $(pgrep -x pppd >/dev/null && echo yes || echo no)"

echo
echo "=========== 5. the session held: LCP is pppd's, 30 s ==========="
vc set bpa pppoe-access del loop0 2>/dev/null || vc set bpa pppoe-access none 2>/dev/null
sleep 30
echo "  pppd still up after 30 s: $(pgrep -x pppd >/dev/null && echo yes || echo no)"
vc ping "$PEER" source "$SIF" repeat 5 interval 0.2 | tail -1 | sed 's/^/  vpp ping: /'
grep -cE "rcvd \[LCP EchoReq|sent \[LCP EchoRep|rcvd \[LCP EchoRep" /tmp/pp/pppd.log | sed 's/^/  LCP echo lines in pppd log: /'
pkill -x pppd 2>/dev/null
sleep 2
pkill -x vpp_main 2>/dev/null; pkill -x vpp 2>/dev/null
sleep 2
rm -f /run/vpp/cli.sock

echo
echo "=========== 6. the product's way: pppd on the WAN's Linux pair, the guard dispatching ==========="
# A fresh dataplane; the WAN paired into Linux as the VTY pairs it (a TAP
# named for the interface), pppd on that TAP - on a DPDK card the only way
# to Linux there is - and `set bpa pppoe-client` (bpa_pppoe_client.c).
vpp -c "$(startup_conf lcp)" > /tmp/pp/vpp2.log 2>&1 &
wait_vpp
vc create host-interface name w hw-addr "$WMAC" > /dev/null
vc set interface state host-w up
vc lcp create host-w host-if host-w > /dev/null
ip link set host-w up
TAP=$(vc show lcp | awk '/itf-pair/ && $3 == "host-w" {print $4}')
echo "  pair: host-w <-> $TAP"
CIF=$(vc set bpa pppoe-client host-w tap "$TAP")
echo "  client interface: $CIF"
vc set interface state "$CIF" up
vc show bpa pppoe-client | sed 's/^/  /'
mkdir -p /etc/ppp/ip-up.d
cat > /etc/ppp/ip-up.d/zz-lab <<'UP'
#!/bin/sh
env | grep -E '^(PPPOE|PPP_|IPLOCAL|IPREMOTE|DNS|IFNAME|DEVICE|LINKNAME|PEERNAME|MACREMOTE)' | sort > /tmp/pp/ip-up.env
UP
chmod 755 /etc/ppp/ip-up.d/zz-lab
: > /tmp/pp/pppd2.log
t0=$(date +%s)
( timeout 200 pppd plugin "$PLUGIN" nic-host-w user lab password labsecret \
    noauth nodefaultroute noipdefault nodetach debug maxfail 1 \
    > /tmp/pp/pppd2.log 2>&1 & )
n=0; until grep -q "local  IP address" /tmp/pp/pppd2.log || [ $n -ge 30 ]; do sleep 1; n=$((n + 1)); done
SID=$(sed -n 's/.*PPP session is \([0-9]*\).*/\1/p' /tmp/pp/pppd2.log | head -1)
MYIP=$(sed -n 's/.*local  IP address \([0-9.]*\).*/\1/p' /tmp/pp/pppd2.log | head -1)
PEER=$(sed -n 's/.*remote IP address \([0-9.]*\).*/\1/p' /tmp/pp/pppd2.log | head -1)
AC=$(sed -n 's/.*Connected to \([0-9a-f:]*\) via.*/\1/p' /tmp/pp/pppd2.log | head -1)
echo "  pppd on the pair: session ${SID:-none}, local ${MYIP:-none}, remote ${PEER:-none}, concentrator ${AC:-none}, in ${n} s"
sleep 1
echo "  what pppd gives ip-up:"; sed 's/^/    /' /tmp/pp/ip-up.env 2>/dev/null
vc show errors | awk 'NR>1 && $1+0>0' | grep -i pppoe | sed 's/^/  vpp errors: /'
if [ -n "$SID" ] && [ -n "$MYIP" ]; then
  ip addr flush dev ppp0 2>/dev/null
  vc set bpa pppoe-client host-w session "$SID" peer "$AC"
  vc set interface ip address "$CIF" "$MYIP/32"
  vc ip route add "$PEER/32" via "$CIF"
  vc show bpa pppoe-client | sed 's/^/  /'
  vc show interface "$CIF" | head -2 | sed 's/^/  /'
  ip netns exec i timeout 10 tcpdump -lni i-p -e 'ether proto 0x8864' > /tmp/pp/at-ac2.txt 2>/dev/null &
  TD=$!; sleep 1
  vc trace add af-packet-input 4
  vc ping "$PEER" source "$CIF" repeat 5 interval 0.2 | tail -1 | sed 's/^/  vpp ping over pppoe-client: /'
  sleep 1; kill $TD 2>/dev/null; wait $TD 2>/dev/null
  head -6 /tmp/pp/at-ac2.txt | cut -c1-200 | sed 's/^/  at the concentrator: /'
  vc show trace | grep -E "^[0-9:]+: |guard|error|drop|ip4-" | head -24 | sed 's/^/  trace: /'
  vc clear trace
  vc clear errors >/dev/null; vc clear interfaces >/dev/null
  vc ping "$PEER" source "$CIF" repeat 3 interval 0.2 >/dev/null
  vc show errors | awk 'NR>1 && $1+0>0' | sed 's/^/  errors after 3 pings: /'
  vc show interface host-w | grep -E "tx|drops" | sed 's/^/  host-w: /'
  vc show adj | grep -A4 pppoe-client | head -12 | sed 's/^/  adj: /'
  vc create packet-generator interface pg0 >/dev/null
  vc set interface state pg0 up
  vc set interface ip address pg0 10.9.0.1/24
  vc packet-generator new "{ name s limit 2 size 100-100 node ip4-input interface pg0 data { UDP: 10.9.0.10 -> $PEER UDP: 1000 -> 2000 incrementing 30 } }" >/dev/null
  vc trace add pg-input 2
  vc packet-generator enable-stream s
  sleep 1
  vc show trace | grep -vE "^\s*$" | head -40 | sed 's/^/  pgtrace: /'
  vc clear trace
  ip netns exec i ip -s link show | grep -A3 ppp | head -8 | sed 's/^/  concentrator: /'
  vc show interface "$CIF" | grep -E "rx packets|tx packets" | sed 's/^/  /'
  echo "  - with the BNG's guard naming another interface as access:"
  vc create loopback interface > /dev/null
  vc set bpa pppoe-access loop0 > /dev/null
  vc ping "$PEER" source "$CIF" repeat 5 interval 0.2 | tail -1 | sed 's/^/    vpp ping: /'
  echo "  - LCP through the guard for 40 s:"
  sleep 40
  echo "    pppd still up: $(pgrep -x pppd >/dev/null && echo yes || echo no)"
  vc ping "$PEER" source "$CIF" repeat 5 interval 0.2 | tail -1 | sed 's/^/    vpp ping: /'
  vc show errors | awk 'NR>1 && $1+0>0' | grep -i "pppoe client" | sed 's/^/    /'
  echo "  - the concentrator ends the session (pppoe-server killed):"
  kill $SERVER 2>/dev/null
  n=0; while pgrep -x pppd >/dev/null && [ $n -lt 30 ]; do sleep 1; n=$((n + 1)); done
  echo "    pppd gone after ${n} s: $(pgrep -x pppd >/dev/null && echo no || echo yes)"
  vc set bpa pppoe-client host-w session down
  vc show interface "$CIF" | head -2 | tail -1 | sed 's/^/    /'
  vc show ip fib "$PEER/32" | grep -E "unresolved|drop|via" | head -2 | sed 's/^/    fib: /'
fi
pkill -x pppd 2>/dev/null
kill $SERVER 2>/dev/null

echo "--- vpp2.log tail"; tail -40 /tmp/pp/vpp2.log
