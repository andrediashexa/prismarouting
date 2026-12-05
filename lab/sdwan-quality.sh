#!/bin/sh
# OFF-RED-AT-LEAST: 2
# (the off run of 2026-12-02: `quality hold 0` and `quality hysteresis 0`,
# so a path held right at its latency threshold moves every time its figure
# crosses it - the route changed path 7 times in 90 s, and the two
# no-flapping checks went red)
# SD-WAN (#630): paths chosen by measured link quality.
#
#   sh tools/lab.sh sdwan-quality       -> LAB PASSED
#   sh tools/lab.sh sdwan-quality off   -> LAB FAILED: no hold, no hysteresis
#
#   netns w: two bridges, the two WANs - br1 192.0.2.0/24 and
#            br2 198.51.100.0/24 - and tc netem on the branch's ports
#   ha  hub, Prisma, AS 4200000001, WAN1 192.0.2.1 and WAN2 198.51.100.1,
#       loop0 10.1.0.1/24, branches from `bgp listen range 10.255.0.0/16`
#         tun0 gre over WAN1 -> b1  10.255.1.1/30   quality probe stamp
#         tun1 gre over WAN2 -> b1  10.255.2.1/30   quality probe stamp
#         tun2 gre over WAN1 -> t   10.255.3.1/30   quality probe icmp
#   b1  branch, Prisma, AS 4200000011, WAN1 192.0.2.11, WAN2 198.51.100.11,
#       loop0 10.11.0.1/24; tun0 and tun1 to the hub, one per WAN, both
#       measured by STAMP; names the hub on both
#   t   NOT a Prisma: Linux GRE and a plain FRR, AS 4200000021, 192.0.2.21,
#       LAN 10.21.0.0/24 - measured by ICMP, and asked STAMP by hand
#
# Every Prisma box is configured AT ITS VTY, and each runs its prober
# (`prismash --watch-quality`, which the host's watcher runs on a box).
#
# What is asserted: STAMP between the Prismas (each direction's figures) and
# ICMP toward the third party (round trip only), said on the screen; the
# figures against VPP's own ping over the same tunnel; latency and loss on
# WAN1 moving the traffic to WAN2 within the hold time, the reason on the
# screen, in `show bgp`, at the hub (prepend and graceful-shutdown), in show
# log, SNMP and the API; the return after recovery plus hysteresis; no
# flapping with the latency held at the threshold; with both paths bad the
# traffic on the better one, and moving when they swap; a commit and a
# restarted prober keep a demotion; nothing of it in the running
# configuration or the saved file.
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

PRISMAS="ha b1"
HOLD=5
if [ "$MODE" = off ]; then HOLD=0; fi

# ------------------------------------------------------------ the boxes
# lab/sdwan-hubs.sh's arrangement: a VPP and an FRR per namespace.
startup_for() {
  mkdir -p "/run/vpp/$1"
  sed -e "s#cli-listen /run/vpp/cli.sock#runtime-dir /run/vpp/$1\n  cli-listen /run/vpp/$1/cli.sock#" \
      -e "s#^api-segment {#api-segment {\n  prefix hx$1#" \
      "$(startup_conf lcp)" > "/tmp/startup-$1.conf"
  printf 'socksvr { socket-name /run/vpp/%s/api.sock }\n' "$1" >> "/tmp/startup-$1.conf"
  printf 'statseg { socket-name /run/vpp/%s/stats.sock }\n' "$1" >> "/tmp/startup-$1.conf"
  echo "/tmp/startup-$1.conf"
}
vb() { _b=$1; shift; vppctl -s "/run/vpp/$_b/cli.sock" "$@" | tr -d '\r'; }
mac_of() { case $1 in ha) echo 01;; b1) echo 11;; esac; }
start_vpp() {
  _conf=$(startup_for "$1")
  ip netns exec "$1" vpp -c "$_conf" > "/tmp/vpp-$1.log" 2>&1 &
  echo $! > "/run/vpp/$1/vpp.pid"
  _n=0
  until vppctl -s "/run/vpp/$1/cli.sock" show version >/dev/null 2>&1 \
        || [ "$_n" -ge 30 ]; do sleep 1; _n=$((_n + 1)); done
  vppctl -s "/run/vpp/$1/cli.sock" show version >/dev/null 2>&1 || {
    echo "VPP did not start"; tail -20 "/tmp/vpp-$1.log"; exit 1; }
  for _w in 1 2; do
    vb "$1" create host-interface name "$1-u$_w" hw-addr "02:00:00:0$_w:0a:$(mac_of "$1")" >/dev/null
    vb "$1" set interface state "host-$1-u$_w" up
  done
}
stop_vpp() {
  _p=$(cat "/run/vpp/$1/vpp.pid" 2>/dev/null)
  [ -n "$_p" ] && kill "$_p" 2>/dev/null
  _n=0
  while [ -n "$_p" ] && kill -0 "$_p" 2>/dev/null && [ "$_n" -lt 20 ]; do
    sleep 1; _n=$((_n + 1))
  done
  [ -n "$_p" ] && kill -0 "$_p" 2>/dev/null && { kill -9 "$_p"; sleep 1; }
  rm -f "/run/vpp/$1/cli.sock" "/run/vpp/$1/api.sock" "/run/vpp/$1/vpp.pid" "/dev/shm/hx$1-"*
}
FRR_DAEMONS="zebra mgmtd staticd bgpd bfdd"
start_frr_box() {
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
stop_frr_box() {
  for _d in $FRR_DAEMONS; do
    [ -f "/var/run/frr/$1/$_d.pid" ] && kill "$(cat "/var/run/frr/$1/$_d.pid")" 2>/dev/null
  done
  sleep 2
  rm -f /var/run/frr/"$1"/*.pid
}
seams() {
  cat > "/usr/local/bin/vppctl-$1" <<EOF
#!/bin/sh
exec vppctl -s /run/vpp/$1/cli.sock "\$@"
EOF
  cat > "/usr/local/bin/vat2-$1" <<EOF
#!/bin/sh
exec vat2 -s hx$1 "\$@"
EOF
  cat > "/usr/local/bin/vtysh-$1" <<EOF
#!/bin/sh
exec vtysh -N $1 "\$@"
EOF
  cat > "/usr/local/bin/frr-reload-$1.py" <<EOF
import runpy, sys
sys.argv = ["/usr/lib/frr/frr-reload.py", "--pathspace", "$1"] + sys.argv[1:]
runpy.run_path("/usr/lib/frr/frr-reload.py", run_name="__main__")
EOF
  chmod +x "/usr/local/bin/vppctl-$1" "/usr/local/bin/vat2-$1" "/usr/local/bin/vtysh-$1"
  mkdir -p "/etc/prisma-routing/$1/rollback" "/run/prisma-routing/$1" \
           "/var/log/prisma-routing/$1"
}
boxenv() {  # <box>: the environment a box's prismash, prober and agent read
  _e=/etc/prisma-routing/$1
  echo "VPPCTL=/usr/local/bin/vppctl-$1 VAT2=/usr/local/bin/vat2-$1" \
       "PRISMA_API_SEGMENT=/dev/shm/hx$1-global_vm" \
       "PRISMA_API_SOCKET=/run/vpp/$1/api.sock" \
       "VTYSH=/usr/local/bin/vtysh-$1 FRR_RELOAD=/usr/local/bin/frr-reload-$1.py" \
       "PRISMA_CONFIG=$_e/prisma-routing.conf PRISMA_ROLLBACK=$_e/rollback" \
       "PRISMA_CONFIRM=$_e/confirm-pending PRISMA_CONFIG_STATE=$_e/config-state" \
       "PRISMA_STATIC_DESC=$_e/static-route-descriptions" \
       "PRISMA_LIST_DESC=$_e/prefix-list-descriptions" \
       "PRISMA_PEER_CONFIG=$_e/peer.conf PRISMA_POLICY_PATH=$_e/policy-options" \
       "PRISMA_CONFIG_PENDING=/run/prisma-routing/$1/config-pending.json" \
       "PRISMA_QUALITY_CONF=$_e/quality.json" \
       "PRISMA_QUALITY_STATE=/run/prisma-routing/$1/quality.json" \
       "PRISMA_EVENTS_DIR=/var/log/prisma-routing/$1" \
       "PRISMA_EVENTS=/var/log/prisma-routing/$1/events.log" \
       "PRISMA_DOORS=/run/prisma-routing/$1/no-doors.sock"
}
hx() {  # <box> <prismash arguments...>
  _b=$1; shift
  # shellcheck disable=SC2046
  ip netns exec "$_b" env $(boxenv "$_b") python3 /src/src/prismash/prismash.py "$@"
}
vt() { _b=$1; shift; ip netns exec "$_b" vtysh -N "$_b" -c "$*" 2>/dev/null; }
now_ms() { python3 -c 'import time; print(int(time.time() * 1000))'; }

# ------------------------------------------------------------ the WAN
ip netns add w; ip netns exec w ip link set lo up
for br in br1 br2; do
  ip netns exec w ip link add "$br" type bridge
  ip netns exec w ip link set "$br" up
done
for x in ha b1 t; do
  ip netns add "$x"; ip netns exec "$x" ip link set lo up
done
for x in ha b1; do
  for n in 1 2; do
    ip link add "$x-u$n" type veth peer name "w-$x$n"
    ip link set "$x-u$n" netns "$x"; ip link set "w-$x$n" netns w
    ip netns exec w ip link set "w-$x$n" master "br$n"
    ip netns exec w ip link set "w-$x$n" up
    ip netns exec "$x" ip link set "$x-u$n" up
  done
done
ip link add t-u1 type veth peer name w-t1
ip link set t-u1 netns t; ip link set w-t1 netns w
ip netns exec w ip link set w-t1 master br1
ip netns exec w ip link set w-t1 up
ip netns exec t ip link set t-u1 up
for x in $PRISMAS; do seams "$x"; start_vpp "$x"; start_frr_box "$x"; done
start_frr_box t
echo "  VPP $(dpkg-query -W -f='${Version}' vpp), FRR $(dpkg-query -W -f='${Version}' frr)"

# ------------------------------------------------------------ t: not a Prisma
ip netns exec t ip addr add 192.0.2.21/24 dev t-u1
ip netns exec t ip link add gre-a type gre local 192.0.2.21 remote 192.0.2.1 ttl 64
ip netns exec t ip addr add 10.255.3.2/30 dev gre-a
ip netns exec t ip link set gre-a mtu 1400 up
ip netns exec t ip link add lan0 type dummy
ip netns exec t ip addr add 10.21.0.1/24 dev lan0
ip netns exec t ip link set lan0 up
# The inner checksums a veth leaves to an offload that never runs
# (lab/sdwan-hubs.sh measured it): turned off, as a router's NIC computes them.
ip netns exec t python3 - gre-a t-u1 <<'PY'
import array, fcntl, socket, struct, sys
for name in sys.argv[1:]:
    ev = array.array("I", [0x17, 0])
    fcntl.ioctl(socket.socket(), 0x8946,
                struct.pack("16sP", name.encode(), ev.buffer_info()[0]))
PY
vt t "configure terminal
router bgp 4200000021
 bgp router-id 10.21.0.1
 no bgp ebgp-requires-policy
 neighbor 10.255.3.1 remote-as external
 neighbor 10.255.3.1 timers 3 9
 neighbor 10.255.3.1 timers connect 5
 address-family ipv4 unicast
  network 10.21.0.0/24
 exit-address-family
exit" >/dev/null

# ------------------------------------------------------------ the Prisma boxes
policy() {  # <box>
  _own=""; _asp=""
  [ "$1" = b1 ] && { _own="from as-path LOCAL"; _asp="as-path LOCAL ^\$"; }
  cat <<EOF
policy-options
${_asp}
policy-statement OVERLAY-IN
term tunnels
from route-filter 10.255.0.0/16 orlonger
then reject
exit
term lans
from route-filter 10.0.0.0/8 upto /24
then accept
exit
default-action reject
exit
policy-statement OVERLAY-OUT
term tunnels
from route-filter 10.255.0.0/16 orlonger
then reject
exit
term lans
from route-filter 10.0.0.0/8 upto /24
${_own}
then accept
exit
default-action reject
exit
exit
EOF
}
quality() {  # <probe> [threshold words]
  echo "quality probe $1"
  shift
  [ $# -gt 0 ] && echo "quality threshold $*"
  echo "quality hold $HOLD"
  [ "$MODE" = off ] && echo "quality hysteresis 0"
  return 0
}
hub_lines() {
  cat <<EOF
interface host-ha-u1
ipv4 address 192.0.2.1/24
exit
interface host-ha-u2
ipv4 address 198.51.100.1/24
exit
interface loop0
ipv4 address 10.1.0.1/24
no shutdown
exit
interface tun0
tunnel mode gre
tunnel source 192.0.2.1
tunnel destination 192.0.2.11
ipv4 address 10.255.1.1/30
mtu 1400
$(quality stamp loss 5 latency 60 jitter 30)
exit
interface tun1
tunnel mode gre
tunnel source 198.51.100.1
tunnel destination 198.51.100.11
ipv4 address 10.255.2.1/30
mtu 1400
$(quality stamp loss 5 latency 60 jitter 30)
exit
interface tun2
tunnel mode gre
tunnel source 192.0.2.1
tunnel destination 192.0.2.21
ipv4 address 10.255.3.1/30
mtu 1400
$(quality icmp latency 200)
exit
EOF
  policy ha
  cat <<EOF
router bgp 4200000001
bgp router-id 10.1.0.1
neighbor SPOKES peer-group
neighbor SPOKES remote-as external
neighbor SPOKES timers 3 9
bgp listen range 10.255.0.0/16 peer-group SPOKES
address-family ipv4 unicast
network 10.1.0.0/24
neighbor SPOKES maximum-prefix 100
neighbor SPOKES import OVERLAY-IN
neighbor SPOKES export OVERLAY-OUT
exit
exit
EOF
}
branch_lines() {
  cat <<EOF
interface host-b1-u1
ipv4 address 192.0.2.11/24
exit
interface host-b1-u2
ipv4 address 198.51.100.11/24
exit
interface loop0
ipv4 address 10.11.0.1/24
no shutdown
exit
interface tun0
tunnel mode gre
tunnel source 192.0.2.11
tunnel destination 192.0.2.1
ipv4 address 10.255.1.2/30
mtu 1400
$(quality stamp loss 5 latency 60 jitter 30)
exit
interface tun1
tunnel mode gre
tunnel source 198.51.100.11
tunnel destination 198.51.100.1
ipv4 address 10.255.2.2/30
mtu 1400
$(quality stamp loss 5 latency 60 jitter 30)
exit
EOF
  policy b1
  cat <<EOF
router bgp 4200000011
bgp router-id 10.11.0.1
neighbor HUBS peer-group
neighbor HUBS remote-as external
neighbor HUBS timers 3 9
neighbor HUBS timers connect 5
neighbor 10.255.1.1 peer-group HUBS
neighbor 10.255.2.1 peer-group HUBS
address-family ipv4 unicast
network 10.11.0.0/24
neighbor HUBS maximum-prefix 100
neighbor HUBS import OVERLAY-IN
neighbor HUBS export OVERLAY-OUT
exit
exit
EOF
}
type_at() {  # <box> <file of lines>: typed at the VTY, then commit
  _args=$(mktemp)
  { echo configure; cat "$2"; echo "commit check"; echo commit; echo exit; } > "$_args"
  python3 - "$_args" "$1" <<'PY' > "$_args.sh"
import shlex, sys
lines = [l.rstrip("\n") for l in open(sys.argv[1]) if l.strip()]
print("hx " + sys.argv[2] + " " + " ".join("-c " + shlex.quote(l) for l in lines))
PY
  . "$_args.sh" 2>&1
  rm -f "$_args" "$_args.sh"
}
start_prober() {  # <box>
  # shellcheck disable=SC2046
  ip netns exec "$1" env $(boxenv "$1") python3 /src/src/prismash/prismash.py \
    --watch-quality > "/tmp/prober-$1.log" 2>&1 &
  echo $! > "/run/prisma-routing/$1/prober.pid"
}
stop_prober() {
  _p=$(cat "/run/prisma-routing/$1/prober.pid" 2>/dev/null)
  [ -n "$_p" ] && kill "$_p" 2>/dev/null
  rm -f "/run/prisma-routing/$1/prober.pid"
}

echo
echo "=========== the configuration, typed at each Prisma's VTY ($MODE) ==========="
hub_lines > /tmp/cfg-ha; branch_lines > /tmp/cfg-b1
CFG_HA=$(type_at ha /tmp/cfg-ha); CFG_B1=$(type_at b1 /tmp/cfg-b1)
printf '%s\n' "$CFG_HA" | grep -v '^ \{4\}' | tail -4 | sed 's/^/  ha: /'
printf '%s\n' "$CFG_B1" | grep -v '^ \{4\}' | tail -4 | sed 's/^/  b1: /'
expect_in "the hub commits it" "commit complete" "$CFG_HA"
expect_in "the branch commits it" "commit complete" "$CFG_B1"
# #648: the commit put FRR's statements in effect, and frr-reload merged them
# into the blocks FRR had; `exit` called that "discarded" every time.
expect_not_in "and exit after it finds nothing outstanding (#648)" \
  "uncommitted changes were discarded" "$CFG_HA$CFG_B1"
for x in $PRISMAS; do start_prober "$x"; done

# ------------------------------------------------------------ helpers
bgp_state() {
  vt "$1" "show bgp neighbors $2 json" | python3 -c '
import json, sys
try: print(json.load(sys.stdin)[sys.argv[1]]["bgpState"])
except Exception: print("none")' "$2"; }
est() { [ "$(bgp_state "$1" "$2")" = Established ]; }
wait_for() {  # <seconds> <cmd...>
  _s=$1; shift; _n=0
  until "$@" || [ "$_n" -ge "$_s" ]; do sleep 1; _n=$((_n + 1)); done
  "$@"
}
fib() { vb b1 show ip fib 10.1.0.0/24; }
on_tun() {  # <box> <prefix> <tun>: the dataplane's route uses it
  vppctl -s "/run/vpp/$1/cli.sock" show ip fib "$2" | grep -q "$3"; }
off_tun() { ! on_tun "$@"; }
only_on() {  # <box> <prefix> <tun> <other tun>
  on_tun "$1" "$2" "$3" && off_tun "$1" "$2" "$4"; }
qstate() {  # <box> <tun> <key> -> from the prober's state file
  python3 - "/run/prisma-routing/$1/quality.json" "$2" "$3" <<'PY'
import json, sys
try:
    p = json.load(open(sys.argv[1]))["paths"][sys.argv[2]]
except Exception:
    print("-"); sys.exit()
k = sys.argv[3]
v = p.get(k) if k in p else (p.get("figures") or {}).get(k)
print("-" if v is None else v)
PY
}
status_is() { [ "$(qstate "$1" "$2" status)" = "$3" ]; }
timed() {  # <seconds> <cmd...> -> sets TOOK_MS (or -1)
  _lim=$1; shift
  _t0=$(now_ms)
  while ! "$@"; do
    if [ $(( $(now_ms) - _t0 )) -gt $((_lim * 1000)) ]; then TOOK_MS=-1; return 1; fi
    sleep 0.2
  done
  TOOK_MS=$(( $(now_ms) - _t0 ))
}
netem() {  # <wan 1|2> <netem arguments...|off>: on the branch's port, toward it
  _d=w-b1$1; shift
  ip netns exec w tc qdisc del dev "$_d" root 2>/dev/null
  [ "$1" = off ] || ip netns exec w tc qdisc add dev "$_d" root netem "$@"
}
quality_events() {  # <box> -> how many quality events its record holds
  grep -c '"kind":"quality"' "/var/log/prisma-routing/$1/events.log" 2>/dev/null || echo 0
}
event_ms() {  # <box> <text> -> the time of the last event saying it, ms
  python3 - "/var/log/prisma-routing/$1/events.log" "$2" <<'PY'
import json, sys
t = 0
for line in open(sys.argv[1]):
    e = json.loads(line)
    if sys.argv[2] in e.get("text", ""):
        t = e["t"]
print(int(t * 1000))
PY
}
breakdown() {  # <label> <impairment start ms> <event text> <moved ms after start>
  _ev=$(event_ms b1 "$3")
  _det=$(( _ev - HOLD * 1000 - $2 ))
  _frr=$(( $2 + $4 - _ev ))
  echo "  $1: the figure past its level ${_det} ms after the change, the hold ${HOLD} s, then FRR and the FIB ${_frr} ms"
  echo "$1 $_det $_frr" >> /tmp/breakdown
  AFTER_CROSS=$(( HOLD * 1000 + _frr ))
}

echo
echo "=========== the overlay up ==========="
wait_for 90 est b1 10.255.1.1; wait_for 60 est b1 10.255.2.1; wait_for 60 est t 10.255.3.1
expect "the branch is Established with the hub over WAN1 ($(bgp_state b1 10.255.1.1))" est b1 10.255.1.1
expect "and over WAN2 ($(bgp_state b1 10.255.2.1))" est b1 10.255.2.1
expect "the third party is Established with the hub" est t 10.255.3.1
wait_for 30 on_tun b1 10.1.0.0/24 tun0
expect "the branch's dataplane reaches the hub's LAN over tun0 (WAN1)" on_tun b1 10.1.0.0/24 tun0
wait_for 30 status_is b1 tun0 good; wait_for 10 status_is ha tun0 good
wait_for 10 status_is ha tun2 good

# ------------------------------------------------------------ what is measured, and by what
echo
echo "=========== STAMP between the Prismas, ICMP toward the third party ==========="
SB=$(hx b1 -c "show tunnel tun0" 2>&1); echo "$SB" | sed -n '/quality/,$p' | sed 's/^/  b1: /'
expect_in "the branch's screen says STAMP produced the figures" \
  "STAMP (RFC 8762), round trip and each direction" "$SB"
expect "with a latency figure ($(qstate b1 tun0 latency) ms)" \
  sh -c "[ '$(qstate b1 tun0 latency)' != - ]"
expect_in "and each direction's" "each way      out: loss" "$SB"
expect_in "and the path is good" "path          good for" "$SB"
SH2=$(hx ha -c "show tunnel tun2" 2>&1); echo "$SH2" | sed -n '/quality/,$p' | sed 's/^/  ha: /'
expect_in "the hub's screen says ICMP produced the third party's figures" \
  "ICMP echo, round trip only: no one-way figure" "$SH2"
expect "and it has a round trip ($(qstate ha tun2 latency) ms) and no one-way figure" \
  sh -c "[ '$(qstate ha tun2 latency)' != - ] && ! echo \"\$0\" | grep -q 'each way'" "$SH2"
expect "the hub measures its tunnels to the branch by STAMP too ($(qstate ha tun0 latency) ms)" \
  sh -c "[ '$(qstate ha tun0 latency)' != - ] && [ '$(qstate ha tun0 oneway)' = True ]"
REFL=$(python3 -c 'import json; print(json.load(open("/run/prisma-routing/b1/quality.json"))["reflected"])')
echo "  b1 answered: $REFL"
expect "the branch answers the hub's STAMP on both tunnels ($REFL)" \
  sh -c "echo \"\$0\" | grep -q \"'tun0': [1-9]\" && echo \"\$0\" | grep -q \"'tun1': [1-9]\"" "$REFL"
# A third party asking STAMP (TWAMP Light's 44-byte packet) is answered.
TP=$(ip netns exec t python3 - <<'PY'
import socket, struct, time
s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
s.settimeout(2)
s.bind(("10.255.3.2", 0))
t = time.time()
s.sendto(struct.pack("!IQH30x", 5, (int(t) + 2208988800) << 32, 1),
         ("10.255.3.1", 862))
try:
    d, a = s.recvfrom(256)
    print("reply", len(d), "bytes, sender seq", struct.unpack("!I", d[24:28])[0])
except OSError as e:
    print("no reply", e)
PY
)
echo "  t: $TP"
expect_in "a third party's STAMP / TWAMP Light probe is answered by the hub" \
  "reply 44 bytes, sender seq 5" "$TP"
SQ=$(hx b1 -c "show quality" 2>&1); echo "$SQ" | sed 's/^/  b1: /'
expect_in "show quality lists both paths" "tun1    stamp" "$SQ"

# ------------------------------------------------------------ how accurate, and what it costs
echo
echo "=========== the figures against the dataplane's own ping ==========="
vpp_rtt() {  # <box> <far> <tun> -> mean of 40 pings' times, ms
  vb "$1" ping "$2" source "$3" repeat 40 interval 0.05 | python3 -c '
import re, sys
t = [float(m) for m in re.findall(r"time=([0-9.]+) ms", sys.stdin.read())]
print("%.3f" % (sum(t) / len(t)) if t else "-")'; }
acc() {  # <label>
  sleep 7
  V=$(vpp_rtt b1 10.255.1.1 tun0); S=$(qstate b1 tun0 latency)
  echo "  $1: VPP's ping ${V} ms, the prober's STAMP ${S} ms"
  echo "$1 $V $S" >> /tmp/accuracy
}
: > /tmp/accuracy
acc "no impairment"
netem 1 delay 20ms; acc "20 ms added"; netem 1 off
ACC=$(python3 - <<'PY'
rows = [l.split() for l in open("/tmp/accuracy")]
d = [float(r[-1]) - float(r[-2]) for r in rows if "-" not in r[-2:]]
print("%.3f" % max(abs(x) for x in d) if d else "-")
PY
)
# What the pair costs: the probe crosses VPP's punt into Linux and back at
# both ends, which VPP's own ping does not. Under 3 ms on this shared host,
# against thresholds of tens of milliseconds.
expect "the prober's round trip is within 3 ms of the dataplane's ($ACC ms apart)" \
  python3 -c "import sys; sys.exit(0 if '$ACC' != '-' and float('$ACC') < 3.0 else 1)"
P=$(cat /run/prisma-routing/ha/prober.pid)
C0=$(awk '{print $14 + $15}' "/proc/$P/stat"); sleep 30; C1=$(awk '{print $14 + $15}' "/proc/$P/stat")
CPU=$(python3 -c "import os; print('%.1f' % ((${C1} - ${C0}) / os.sysconf('SC_CLK_TCK') / 30 * 100))")
echo "  the hub's prober: ${CPU}% of a core over 30 s, three paths probed 10 a second each and two answered"
echo "$CPU" > /tmp/cpu

# ------------------------------------------------------------ latency on WAN1
echo
echo "=========== latency on WAN1: the traffic moves to WAN2 ==========="
Q0=$(quality_events b1)
: > /tmp/breakdown
T_IMP=$(now_ms)
netem 1 delay 80ms
timed 40 only_on b1 10.1.0.0/24 tun1 tun0; LAT_MOVE=$TOOK_MS
echo "  80 ms added on WAN1: the branch's route left tun0 after ${LAT_MOVE} ms"
breakdown "latency, the move" "$T_IMP" "path tun0 demoted" "$LAT_MOVE"
expect "from the figure crossing its threshold, the move took the hold and at most 3 s more (${AFTER_CROSS} ms)" \
  test "$AFTER_CROSS" -le $(( HOLD * 1000 + 3000 ))
expect "the branch's traffic moved to tun1 (WAN2) within the window, the hold and 3 s (${LAT_MOVE} ms)" \
  test "$LAT_MOVE" -ge 0 -a "$LAT_MOVE" -lt $(( (HOLD + 9) * 1000 ))
wait_for 20 only_on ha 10.11.0.0/24 tun1 tun0
expect "and the hub's toward the branch too" only_on ha 10.11.0.0/24 tun1 tun0
ST0=$(hx b1 -c "show tunnel tun0" 2>&1); echo "$ST0" | sed -n '/quality/,$p' | sed 's/^/  b1: /'
expect_in "the screen says the path is demoted" "path          DEMOTED" "$ST0"
expect "and why: latency over 60 ms" sh -c "echo \"\$0\" | grep -Eq 'DEMOTED .*latency [0-9.]+ ms over 60 ms'" "$ST0"
expect_in "and what it did to the routes" "learned over it: local-preference 99" "$ST0"
BGPB=$(hx b1 -c "show bgp ipv4 unicast 10.1.0.0/24" 2>&1)
echo "$BGPB" | sed 's/^/  b1 bgp: /' | head -16
expect_in "show bgp on the branch: the route over tun0 at local preference 99" "localpref 99" "$BGPB"
RMAP=$(vt b1 "show route-map PQ-IN")
expect_in "FRR's route-map says it: match peer 10.255.1.1" "peer 10.255.1.1" "$RMAP"
HUBV=$(vt ha "show bgp ipv4 unicast 10.11.0.0/24 json" | python3 -c '
import json, sys
for p in json.load(sys.stdin).get("paths", []):
    print(p.get("peer", {}).get("peerId"), p.get("aspath", {}).get("string"),
          p.get("community", {}).get("string", ""), p.get("locPrf"))')
echo "$HUBV" | sed 's/^/  ha sees: /'
expect "the hub received the branch's route over tun0 prepended, with graceful-shutdown" \
  sh -c "echo \"\$0\" | grep -q '^10.255.1.2 4200000011 4200000011 graceful-shutdown'" "$HUBV"
LOG=$(hx b1 -c "show log kind quality" 2>&1); echo "$LOG" | tail -3 | sed 's/^/  b1 log: /'
LOG1=$(echo "$LOG" | tr '\n' ' ' | tr -s ' ')
expect "show log says the demotion and why" sh -c "echo \"\$0\" | grep -Eq 'path tun0 demoted: latency [0-9.]+ ms over 60 ms'" "$LOG1"
API=$(ip netns exec b1 env $(boxenv b1) python3 - <<'EOF' 2>&1
import json, sys
sys.path.insert(0, "/src/src/prismash")
sys.argv = ["prismash"]
import prismash, typedcfg
sh = prismash.Shell()
print("TYPED", json.dumps(typedcfg.tunnels_typed(sh.running_config())))
print("LIST", json.dumps([{k: v for k, v in r.items() if k.startswith("quality")}
                          for r in sh.tunnels_data()]))
EOF
)
echo "$API" | cut -c1-300 | sed 's/^/  api: /'
expect_in "ListTunnels: tun0 demoted" '"quality_state": "demoted"' "$API"
expect_in "with its reason" '"quality_reason": "latency' "$API"
expect_in "and its local preference" '"quality_local_preference": 99' "$API"
expect_in "TunnelConfig: the probe and threshold read as fields" '"quality_latency": 60' "$API"
AGENT=$(ip netns exec b1 env PRISMA_QUALITY_STATE=/run/prisma-routing/b1/quality.json python3 - <<'EOF' 2>&1
import importlib.machinery, importlib.util, time
loader = importlib.machinery.SourceFileLoader("agent", "/src/appliance/prisma-routing-snmp-agent")
spec = importlib.util.spec_from_loader("agent", loader)
agent = importlib.util.module_from_spec(spec)
loader.exec_module(agent)
for o, t, v in agent.more_rows("P", {"quality": agent.quality_rows(
        agent.read_ike_state(agent.QUALITY_STATE), time.time())}):
    print(o, t, v)
EOF
)
echo "$AGENT" | sed 's/^/  prPathQualityTable: /'
expect_in "SNMP: prPathQualityInterface names tun0" "P.23.3.1.2.1 string tun0" "$AGENT"
expect_in "SNMP: demoted" "P.23.3.1.4.1 integer 2" "$AGENT"
expect_in "SNMP: the local preference" "P.23.3.1.11.1 gauge 99" "$AGENT"

echo
echo "=========== a commit, and a prober restarted, keep the demotion ==========="
MOVES=0
COMMIT=$(hx b1 -c configure -c "interface loop0" -c "description branch LAN" -c exit -c commit 2>&1)
expect_in "a commit while tun0 is demoted" "commit complete" "$COMMIT"
for i in 1 2 3 4 5 6 7 8 9 10; do only_on b1 10.1.0.0/24 tun1 tun0 || MOVES=$((MOVES + 1)); sleep 0.5; done
expect "the traffic stayed on tun1 through it ($MOVES of 10 readings on tun0)" test "$MOVES" = 0
expect_in "and FRR still holds the demotion" "peer 10.255.1.1" "$(vt b1 'show route-map PQ-IN')"
RC=$(hx b1 -c "show running-config" 2>&1)
expect_not_in "the running configuration holds no PQ- object" "PQ-" "$RC"
expect_in "and holds the quality statements" " quality threshold loss 5 latency 60 jitter 30" "$RC"
SAVE=$(hx b1 -c save 2>&1)
expect "the saved file holds them, and no demotion" \
  sh -c "grep -q 'quality probe stamp' /etc/prisma-routing/b1/prisma-routing.conf && ! grep -q 'PQ-' /etc/prisma-routing/b1/prisma-routing.conf"
stop_prober b1; sleep 1; start_prober b1; sleep 3
expect "a restarted prober keeps tun0 demoted ($(qstate b1 tun0 status))" status_is b1 tun0 demoted
expect "and the traffic on tun1" only_on b1 10.1.0.0/24 tun1 tun0

echo
echo "=========== WAN1 recovers: the traffic comes back after the hold ==========="
T_IMP=$(now_ms)
netem 1 off
timed 60 on_tun b1 10.1.0.0/24 tun0; LAT_BACK=$TOOK_MS
echo "  WAN1 recovered: the branch's route was back on tun0 after ${LAT_BACK} ms"
breakdown "latency, the return" "$T_IMP" "path tun0 restored" "$LAT_BACK"
expect "back on tun0 after recovery plus the hold (${LAT_BACK} ms)" \
  test "$LAT_BACK" -ge $(( HOLD * 1000 )) -a "$LAT_BACK" -lt $(( (HOLD + 9) * 1000 ))
LOG=$(hx b1 -c "show log kind quality" 2>&1)
expect_in "show log says it was restored" "path tun0 restored" "$LOG"
expect "PQ-IN has no entry left" sh -c "! vtysh -N b1 -c 'show route-map PQ-IN' | grep -q 'match peer\\|peer 10'"

# ------------------------------------------------------------ loss on WAN1
echo
echo "=========== 10% loss on WAN1 ==========="
T_IMP=$(now_ms)
netem 1 loss 10%
timed 60 only_on b1 10.1.0.0/24 tun1 tun0; LOSS_MOVE=$TOOK_MS
echo "  10% loss on WAN1: moved after ${LOSS_MOVE} ms ($(qstate b1 tun0 reason))"
expect "loss moved the traffic too, no sooner than the hold (${LOSS_MOVE} ms)" \
  test "$LOSS_MOVE" -ge $(( HOLD * 1000 ))
expect "and STAMP put the loss on the way back to the branch (back $(qstate b1 tun0 bwd_loss)%, out $(qstate b1 tun0 fwd_loss)%)" \
  python3 -c "import sys; sys.exit(0 if float('$(qstate b1 tun0 bwd_loss)') > float('$(qstate b1 tun0 fwd_loss)') else 1)"
breakdown "loss, the move" "$T_IMP" "path tun0 demoted" "$LOSS_MOVE"
T_IMP=$(now_ms)
netem 1 off
timed 60 on_tun b1 10.1.0.0/24 tun0; LOSS_BACK=$TOOK_MS
echo "  recovered: back after ${LOSS_BACK} ms"
breakdown "loss, the return" "$T_IMP" "path tun0 restored" "$LOSS_BACK"
expect "and came back, no sooner than the hold (${LOSS_BACK} ms)" \
  test "$LOSS_BACK" -ge $(( HOLD * 1000 ))

# ------------------------------------------------------------ at the threshold
echo
echo "=========== latency held right at the threshold: no flapping ==========="
sleep 6
BASE=$(qstate b1 tun0 latency)
D=$(python3 -c "print(max(1, round(60 - float('$BASE'))))")
# The base round trip of this shared host drifts by a few ms, so the delay
# that puts the figure at the threshold is found by reading it: three
# corrections, 8 s apart, toward a mean of 60 ms.
for _k in 1 2 3; do
  netem 1 delay "${D}ms" 4ms
  sleep 8
  F=$(qstate b1 tun0 latency)
  D=$(python3 -c "print(max(1, round($D + 60.3 - float('$F'))))")
  echo "  calibrating: ${F} ms read; WAN1 given ${D} ms"
done
echo "  base round trip ${BASE} ms: WAN1 held at ${D} ms +-4 ms, the mean at the 60 ms threshold"
Q1=$(quality_events b1)
netem 1 delay "${D}ms" 4ms
FLIPS=0; LAST=tun0; i=0; OVER=0; UNDER=0
while [ "$i" -lt 180 ]; do
  if only_on b1 10.1.0.0/24 tun1 tun0; then NOW=tun1; else NOW=tun0; fi
  [ "$NOW" != "$LAST" ] && FLIPS=$((FLIPS + 1))
  if python3 -c "import sys; sys.exit(0 if float('$(qstate b1 tun0 latency)') > 60 else 1)" 2>/dev/null; then
    OVER=$((OVER + 1)); else UNDER=$((UNDER + 1)); fi
  LAST=$NOW; i=$((i + 1)); sleep 0.5
done
echo "  the latency figure read over 60 ms $OVER times and at or under it $UNDER times"
expect "the figure did sit at the threshold: over it $OVER times, under it $UNDER times" \
  test "$OVER" -ge 5 -a "$UNDER" -ge 5
Q2=$(quality_events b1)
echo "  90 s at the threshold: the route changed path ${FLIPS} times, $((Q2 - Q1)) quality events"
expect "the route changed path at most once in 90 s at the threshold (${FLIPS})" test "$FLIPS" -le 1
expect "and the record says so: at most one demotion, no restore ($((Q2 - Q1)) events)" test $((Q2 - Q1)) -le 2
netem 1 off
wait_for 60 on_tun b1 10.1.0.0/24 tun0

# ------------------------------------------------------------ every path bad
echo
echo "=========== both paths bad: the traffic stays on the better one ==========="
Q3=$(quality_events b1)
netem 1 delay 150ms; netem 2 delay 90ms
wait_for 40 sh -c "[ \"\$(python3 -c 'import json; print(json.load(open(\"/run/prisma-routing/b1/quality.json\"))[\"order\"])')\" = \"['tun1', 'tun0']\" ]"
ORDER=$(python3 -c 'import json; print(json.load(open("/run/prisma-routing/b1/quality.json"))["order"])')
echo "  WAN1 +150 ms, WAN2 +90 ms: both demoted, in the order $ORDER"
expect "both demoted, tun1 (the better) first ($ORDER)" test "$ORDER" = "['tun1', 'tun0']"
wait_for 10 only_on b1 10.1.0.0/24 tun1 tun0
expect "the traffic is on tun1" only_on b1 10.1.0.0/24 tun1 tun0
PO=$(vb b1 ping 10.1.0.1 source loop0 repeat 5 interval 1)
PB=$(echo "$PO" | sed -n 's/.*Statistics: [0-9]* sent, \([0-9]*\) received.*/\1/p')
expect "and it flows: the branch's LAN reaches the hub's (${PB:-0}/5)" test "${PB:-0}" -ge 4
[ "${PB:-0}" -ge 4 ] || { echo "$PO" | sed 's/^/      b1 ping: /'; vb ha show ip fib 10.11.0.0/24 | sed 's/^/      ha: /' | head -12; }
LOG=$(hx b1 -c "show log kind quality" 2>&1)
expect_said "show log: every path bad, the traffic on the best" \
  "every measured path is bad; traffic stays on the best of them, tun1" "$LOG"
ST1=$(hx b1 -c "show tunnel tun1" 2>&1)
expect_in "the screen says tun1 is the best of the demoted paths" "the best of 2 demoted paths" "$ST1"
T_IMP=$(now_ms)
netem 1 delay 80ms; netem 2 delay 200ms
timed 60 only_on b1 10.1.0.0/24 tun0 tun1; SWAP=$TOOK_MS
breakdown "two bad paths swap" "$T_IMP" "tun0: now the best" "$SWAP"
echo "  then WAN1 +80 ms, WAN2 +200 ms: the traffic went to tun0 after ${SWAP} ms"
expect "when they swap, the traffic follows the better one after the hold (${SWAP} ms)" \
  test "$SWAP" -ge $(( HOLD * 1000 ))
LOG=$(hx b1 -c "show log kind quality" 2>&1); echo "$LOG" | tail -4 | sed 's/^/  b1 log: /'
expect_said "and show log says so" "tun0: now the best of the demoted paths" "$LOG"
netem 1 off; netem 2 off
wait_for 60 status_is b1 tun0 good; wait_for 30 status_is b1 tun1 good

PLOG=$(cat /tmp/prober-ha.log /tmp/prober-b1.log)
echo "$PLOG" | tail -5 | sed 's/^/  prober: /'
expect_not_in "neither prober printed a traceback" "Traceback" "$PLOG"
echo
echo "  measured: latency moved the traffic in ${LAT_MOVE} ms and back in ${LAT_BACK} ms;"
echo "  loss moved it in ${LOSS_MOVE} ms and back in ${LOSS_BACK} ms; a swap of two bad paths ${SWAP} ms;"
echo "  ${FLIPS} path changes in 90 s at the threshold; the prober $ACC ms from VPP's ping, ${CPU}% of a core"
cat /tmp/breakdown | sed 's/^/  breakdown (label, to the level ms, FRR ms): /'
for x in $PRISMAS; do stop_prober "$x"; done
for x in $PRISMAS; do stop_frr_box "$x"; stop_vpp "$x"; done
stop_frr_box t
verdict
