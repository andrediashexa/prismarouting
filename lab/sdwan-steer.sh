#!/bin/sh
# OFF-RED-AT-LEAST: 33
# (the off run of 2026-12-04: the `traffic-steering` block left out and
# everything else typed the same - 33 red, 27 green: the streams the routing
# table alone puts on tun0, the box's own addresses, tun1 down and up, the
# demotion and BFD themselves, rollback's commit)
# SD-WAN (#642): traffic steered over a tunnel by prefix and DSCP.
#
#   sh tools/lab.sh sdwan-steer       -> LAB PASSED
#   sh tools/lab.sh sdwan-steer off   -> LAB FAILED: no `traffic-steering`
#
#   netns b: the Prisma box, a VPP and an FRR (zebra mgmtd staticd bfdd)
#     pg0     10.1.0.1/24, fd00:1::1/64   the LAN: the packet generator's
#                                         frames into ethernet-input
#     host-b-u1 100.64.1.1/24 ---- veth ---- p1 100.64.1.2  (WAN1)
#     host-b-u2 100.64.2.1/24 ---- veth ---- p2 100.64.2.2  (WAN2)
#     tun0 gre over WAN1  10.255.0.1/30  fd00:ff::1/126   the routing
#                                        table's default goes over it
#     tun1 gre over WAN2  10.255.1.1/30  fd00:ff:1::1/126 measured by ICMP
#                                        (latency 60 ms, hold 3 s), BFD to p2
#   netns p1, p2: Linux GRE back to the box; p2 also runs bfdd
#
#   R1  destination 203.0.113.0/24, any DSCP        -> tun1
#   R2  DSCP EF, any destination                    -> tun1
#   R3  destination 198.51.100.128/25 and DSCP EF   -> tun0 (beats R2)
#
# Every statement is typed at the box's VTY, and its prober (`prismash
# --watch-quality`) runs as the host's watcher runs it. Which tunnel a
# packet left by is read off each tunnel's tx counter for 1000-packet
# streams, as lab/sdwan-steer-study.sh measured the design.
#
# Asserted: R1-R3 overlapping on the right tunnels; ECN ignored; the box's
# own addresses and a connected subnet stay local; IPv6; tunnel down ->
# fallback; demotion (tc netem on WAN2) -> the steered paths off within the
# hold and back after recovery, timed; BFD down -> off, timed; a commit
# while demoted keeps it; show traffic-steering, show log kind steering,
# SNMP and the API; save, both daemons stopped, --load; rollback.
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
HOLD=3

# ------------------------------------------------------------ the box
startup_for() {
  mkdir -p "/run/vpp/$1"
  sed -e "s#cli-listen /run/vpp/cli.sock#runtime-dir /run/vpp/$1\n  cli-listen /run/vpp/$1/cli.sock#" \
      -e "s#^api-segment {#api-segment {\n  prefix hx$1#" \
      "$(startup_conf lcp)" > "/tmp/startup-$1.conf"
  printf 'socksvr { socket-name /run/vpp/%s/api.sock }\n' "$1" >> "/tmp/startup-$1.conf"
  printf 'statseg { socket-name /run/vpp/%s/stats.sock }\n' "$1" >> "/tmp/startup-$1.conf"
  echo "/tmp/startup-$1.conf"
}
vb() { vppctl -s /run/vpp/b/cli.sock "$@" | tr -d '\r'; }
start_vpp() {
  _conf=$(startup_for b)
  ip netns exec b vpp -c "$_conf" > /tmp/vpp-b.log 2>&1 &
  echo $! > /run/vpp/b/vpp.pid
  _n=0
  until vppctl -s /run/vpp/b/cli.sock show version >/dev/null 2>&1 \
        || [ "$_n" -ge 30 ]; do sleep 1; _n=$((_n + 1)); done
  vppctl -s /run/vpp/b/cli.sock show version >/dev/null 2>&1 || {
    echo "VPP did not start"; tail -20 /tmp/vpp-b.log; exit 1; }
  for _w in 1 2; do
    vb create host-interface name "b-u$_w" hw-addr "02:00:00:0$_w:0b:01" >/dev/null
    vb set interface state "host-b-u$_w" up
  done
  vb create packet-generator interface pg0 >/dev/null
  vb set interface mac address pg0 02:fe:00:00:0b:10
  vb set interface state pg0 up
  # The packet generator makes pg-1 at its first stream, and the running
  # configuration then holds it: made before the VTY is, so a saved file
  # and the box it is loaded on agree.
  vb packet-generator new "{ name warm limit 1 size 100-100 node ethernet-input interface pg0 data { IP4: 00:00:5e:00:53:01 -> 02:fe:00:00:0b:10 UDP: 10.1.0.10 -> 10.1.0.1 UDP: 1000 -> 2000 incrementing 30 } }" >/dev/null
  vb packet-generator delete warm >/dev/null 2>&1
}
stop_vpp() {
  _p=$(cat /run/vpp/b/vpp.pid 2>/dev/null)
  [ -n "$_p" ] && kill "$_p" 2>/dev/null
  _n=0
  while [ -n "$_p" ] && kill -0 "$_p" 2>/dev/null && [ "$_n" -lt 20 ]; do
    sleep 1; _n=$((_n + 1))
  done
  [ -n "$_p" ] && kill -0 "$_p" 2>/dev/null && { kill -9 "$_p"; sleep 1; }
  rm -f /run/vpp/b/cli.sock /run/vpp/b/api.sock /run/vpp/b/vpp.pid /dev/shm/hxb-*
}
FRR_DAEMONS="zebra mgmtd staticd bfdd"
start_frr_box() {  # <namespace> [daemons]
  _ns=$1; _ds=${2:-$FRR_DAEMONS}
  mkdir -p "/etc/frr/$_ns" "/var/run/frr/$_ns"
  : > "/etc/frr/$_ns/vtysh.conf"
  for _d in $_ds; do
    [ -f "/etc/frr/$_ns/$_d.conf" ] || printf 'hostname %s\n' "$_ns" > "/etc/frr/$_ns/$_d.conf"
  done
  chown -R frr:frr "/etc/frr/$_ns" "/var/run/frr/$_ns"
  for _d in $_ds; do
    # mgmtd and staticd take no -f (lab/lib.sh start_frr says why).
    case $_d in
      mgmtd|staticd) ip netns exec "$_ns" "/usr/lib/frr/$_d" -d -N "$_ns" \
                       -A 127.0.0.1 2>/dev/null ;;
      *) ip netns exec "$_ns" "/usr/lib/frr/$_d" -d -N "$_ns" -A 127.0.0.1 \
           -f "/etc/frr/$_ns/$_d.conf" 2>/dev/null ;;
    esac
  done
  _n=0
  until [ -S "/var/run/frr/$_ns/zebra.vty" ] || [ "$_n" -ge 10 ]; do
    sleep 1; _n=$((_n + 1))
  done
  case " $_ds " in *" mgmtd "*)
    _n=0
    until [ -S "/var/run/frr/$_ns/mgmtd_fe.sock" ] || [ "$_n" -ge 10 ]; do
      sleep 1; _n=$((_n + 1))
    done ;;
  esac
}
stop_frr_box() {  # <namespace> [daemons]
  for _d in ${2:-$FRR_DAEMONS}; do
    [ -f "/var/run/frr/$1/$_d.pid" ] && kill "$(cat "/var/run/frr/$1/$_d.pid")" 2>/dev/null
  done
  sleep 2
  for _d in ${2:-$FRR_DAEMONS}; do rm -f "/var/run/frr/$1/$_d.pid"; done
}
cat > /usr/local/bin/vppctl-b <<'EOF'
#!/bin/sh
exec vppctl -s /run/vpp/b/cli.sock "$@"
EOF
cat > /usr/local/bin/vat2-b <<'EOF'
#!/bin/sh
exec vat2 -s hxb "$@"
EOF
cat > /usr/local/bin/vtysh-b <<'EOF'
#!/bin/sh
exec vtysh -N b "$@"
EOF
cat > /usr/local/bin/frr-reload-b.py <<'EOF'
import runpy, sys
sys.argv = ["/usr/lib/frr/frr-reload.py", "--pathspace", "b"] + sys.argv[1:]
runpy.run_path("/usr/lib/frr/frr-reload.py", run_name="__main__")
EOF
chmod +x /usr/local/bin/vppctl-b /usr/local/bin/vat2-b /usr/local/bin/vtysh-b
E=/etc/prisma-routing/b
R=/run/prisma-routing/b
mkdir -p "$E/rollback" "$R" /var/log/prisma-routing/b
BOXENV="VPPCTL=/usr/local/bin/vppctl-b VAT2=/usr/local/bin/vat2-b
 PRISMA_API_SEGMENT=/dev/shm/hxb-global_vm PRISMA_API_SOCKET=/run/vpp/b/api.sock
 VTYSH=/usr/local/bin/vtysh-b FRR_RELOAD=/usr/local/bin/frr-reload-b.py
 PRISMA_CONFIG=$E/prisma-routing.conf PRISMA_ROLLBACK=$E/rollback
 PRISMA_CONFIRM=$E/confirm-pending PRISMA_CONFIG_STATE=$E/config-state
 PRISMA_STATIC_DESC=$E/static-route-descriptions
 PRISMA_LIST_DESC=$E/prefix-list-descriptions
 PRISMA_PEER_CONFIG=$E/peer.conf PRISMA_POLICY_PATH=$E/policy-options
 PRISMA_CONFIG_PENDING=$R/config-pending.json
 PRISMA_QUALITY_CONF=$E/quality.json PRISMA_QUALITY_STATE=$R/quality.json
 PRISMA_STEERING_CONF=$E/steering.json PRISMA_STEERING_STATE=$R/steering.json
 PRISMA_EVENTS_DIR=/var/log/prisma-routing/b
 PRISMA_EVENTS=/var/log/prisma-routing/b/events.log
 PRISMA_DOORS=$R/no-doors.sock"
# shellcheck disable=SC2086
hx() { ip netns exec b env $BOXENV python3 /src/src/prismash/prismash.py "$@"; }
now_ms() { python3 -c 'import time; print(int(time.time() * 1000))'; }
start_prober() {
  # shellcheck disable=SC2086
  ip netns exec b env $BOXENV python3 /src/src/prismash/prismash.py \
    --watch-quality >> /tmp/prober-b.log 2>&1 &
  echo $! > "$R/prober.pid"
}
stop_prober() {
  _p=$(cat "$R/prober.pid" 2>/dev/null)
  [ -n "$_p" ] && kill "$_p" 2>/dev/null
  rm -f "$R/prober.pid"
}

# ------------------------------------------------------------ the wires
for x in b p1 p2; do ip netns add "$x"; ip netns exec "$x" ip link set lo up; done
for n in 1 2; do
  ip link add "b-u$n" type veth peer name "p-u$n"
  ip link set "b-u$n" netns b; ip link set "p-u$n" netns "p$n"
  ip netns exec b ip link set "b-u$n" up
  ip netns exec "p$n" ip link set "p-u$n" up
  ip netns exec "p$n" ip addr add "100.64.$n.2/24" dev "p-u$n"
  _t=$((n - 1))
  ip netns exec "p$n" ip link add gre-x type gre local "100.64.$n.2" remote "100.64.$n.1" ttl 64
  ip netns exec "p$n" ip addr add "10.255.$_t.2/30" dev gre-x
  # fd00:ff:0::2 is fd00:ff::2, tun0's far end.
  ip netns exec "p$n" ip -6 addr add "fd00:ff:$_t::2/126" dev gre-x
  ip netns exec "p$n" ip link set gre-x mtu 1400 up
done
# The inner checksums a veth leaves to an offload that never runs
# (lab/sdwan-hubs.sh measured it): VPP drops a UDP datagram for itself with
# a bad one, and BFD never came up. Off, as a router's NIC computes them.
for n in 1 2; do
  ip netns exec "p$n" python3 - gre-x "p-u$n" <<'PY'
import array, fcntl, socket, struct, sys
for name in sys.argv[1:]:
    ev = array.array("I", [0x17, 0])
    fcntl.ioctl(socket.socket(), 0x8946,
                struct.pack("16sP", name.encode(), ev.buffer_info()[0]))
PY
done
start_vpp
start_frr_box b
printf 'hostname p2\nbfd\n peer 10.255.1.1 interface gre-x\n  receive-interval 100\n  transmit-interval 100\n exit\nexit\n' \
  > /tmp/p2-bfdd.conf
mkdir -p /etc/frr/p2; cp /tmp/p2-bfdd.conf /etc/frr/p2/bfdd.conf
start_frr_box p2 "zebra bfdd"
echo "  VPP $(dpkg-query -W -f='${Version}' vpp), FRR $(dpkg-query -W -f='${Version}' frr)"
PGMAC=$(vb show hardware-interfaces pg0 | awk '/Ethernet address/ {print $3; exit}')

# ------------------------------------------------------------ the VTY
box_lines() {
  cat <<EOF
interface host-b-u1
ipv4 address 100.64.1.1/24
exit
interface host-b-u2
ipv4 address 100.64.2.1/24
exit
interface pg0
ipv4 address 10.1.0.1/24
ipv6 address fd00:1::1/64
exit
interface tun0
tunnel mode gre
tunnel source 100.64.1.1
tunnel destination 100.64.1.2
ipv4 address 10.255.0.1/30
ipv6 address fd00:ff::1/126
mtu 1400
exit
interface tun1
tunnel mode gre
tunnel source 100.64.2.1
tunnel destination 100.64.2.2
ipv4 address 10.255.1.1/30
ipv6 address fd00:ff:1::1/126
mtu 1400
quality probe icmp
quality threshold latency 60
quality hold $HOLD
exit
router static
0.0.0.0/0 next-hop 10.255.0.2
::/0 next-hop fd00:ff::2
exit
bfd
peer 10.255.1.2 interface tun1
receive-interval 100
transmit-interval 100
exit
exit
EOF
  [ "$MODE" = off ] && return 0
  cat <<EOF
traffic-steering
interface pg0
rule R1
match destination 203.0.113.0/24
via tun1
exit
rule R2
match dscp ef
via tun1
exit
rule R3
match destination 198.51.100.128/25
match dscp ef
via tun0
exit
exit
EOF
}
type_at() {  # <file of lines>: typed at the VTY, then commit check, commit
  _args=$(mktemp)
  { echo configure; cat "$1"; echo "commit check"; echo commit; } > "$_args"
  python3 - "$_args" <<'PY' > "$_args.sh"
import shlex, sys
lines = [l.rstrip("\n") for l in open(sys.argv[1]) if l.strip()]
print("hx " + " ".join("-c " + shlex.quote(l) for l in lines))
PY
  . "$_args.sh" 2>&1
  rm -f "$_args" "$_args.sh"
}
typed() {  # <lines...>: configure, the lines, commit
  _f=$(mktemp); printf '%s\n' "$@" > "$_f"; type_at "$_f"; rm -f "$_f"
}

echo
echo "=========== the configuration, typed at the VTY ($MODE) ==========="
box_lines > /tmp/cfg-b
CFG=$(type_at /tmp/cfg-b)
printf '%s\n' "$CFG" | tail -6 | sed 's/^/  b: /'
expect_in "the box commits it" "commit complete" "$CFG"
start_prober

# ------------------------------------------------------------ helpers
E4="IP4: 00:00:5e:00:53:01 -> $PGMAC"
E6="IP6: 00:00:5e:00:53:01 -> $PGMAC"
txof() { vb show interface "$1" | awk '/tx packets/ {print $NF; exit}'; }
# send <pg data>: 1000 packets into pg0; which tunnel carried them, "a b"
send() {
  vb packet-generator delete s >/dev/null 2>&1
  vb clear interfaces
  vb packet-generator new "{ name s limit 1000 size 100-100 node ethernet-input interface pg0 data { $1 } }" >/dev/null
  vb packet-generator enable-stream s
  sleep 1
  _a=$(txof tun0); _b=$(txof tun1)
  echo "${_a:-0} ${_b:-0}"
}
# on <tun0|tun1|none> <label> <pg data>: the stream left by that tunnel
# only. "Only" is under 100 of 1000: tun1 carries the prober's ICMP and BFD
# besides, measured 20-23 packets in the second a stream takes.
on() {
  _got=$(send "$3")
  _a=${_got% *}; _b=${_got#* }
  case $1 in
    tun0) _ok=$([ "$_a" -ge 1000 ] && [ "$_b" -lt 100 ] && echo y) ;;
    tun1) _ok=$([ "$_b" -ge 1000 ] && [ "$_a" -lt 100 ] && echo y) ;;
    none) _ok=$([ "$_a" -lt 100 ] && [ "$_b" -lt 100 ] && echo y) ;;
  esac
  expect "$2: on $1 (tun0 $_a, tun1 $_b)" test "${_ok:-n}" = y
}
S_PLAIN="$E4 UDP: 10.1.0.10 -> 198.51.100.10 UDP: 1000 -> 2000 incrementing 30"
S_R1="$E4 UDP: 10.1.0.10 -> 203.0.113.10 UDP: 1000 -> 2000 incrementing 30"
S_EF="$E4 UDP: 10.1.0.10 -> 198.51.100.10 tos 184 UDP: 1000 -> 2000 incrementing 30"
S_R3="$E4 UDP: 10.1.0.10 -> 198.51.100.200 tos 184 UDP: 1000 -> 2000 incrementing 30"
S_ECN="$E4 UDP: 10.1.0.10 -> 198.51.100.10 tos 185 UDP: 1000 -> 2000 incrementing 30"
S_AF41="$E4 UDP: 10.1.0.10 -> 203.0.113.10 tos 136 UDP: 1000 -> 2000 incrementing 30"
S_OWN="$E4 UDP: 10.1.0.10 -> 10.1.0.1 tos 184 UDP: 1000 -> 2000 incrementing 30"
S_WAN="$E4 UDP: 10.1.0.10 -> 100.64.2.2 tos 184 UDP: 1000 -> 2000 incrementing 30"
S6_EF="$E6 UDP: fd00:1::10 -> 2001:db8:9::10 traffic-class 184 UDP: 1000 -> 2000 incrementing 30"
S6_ECN="$E6 UDP: fd00:1::10 -> 2001:db8:9::10 traffic-class 185 UDP: 1000 -> 2000 incrementing 30"
S6_PLAIN="$E6 UDP: fd00:1::10 -> 2001:db8:9::10 UDP: 1000 -> 2000 incrementing 30"
S6_OWN="$E6 UDP: fd00:1::10 -> fd00:1::1 traffic-class 184 UDP: 1000 -> 2000 incrementing 30"
EFT=2147483046
steered() { vb show ip fib table "$EFT" 0.0.0.0/0 2>/dev/null | grep -q 'tun1'; }
not_steered() { ! steered; }
sstate() {  # <rule> <key>
  python3 - "$R/steering.json" "$1" "$2" <<'PY'
import json, sys
try:
    print(json.load(open(sys.argv[1]))["rules"][sys.argv[2]].get(sys.argv[3], "-"))
except Exception:
    print("-")
PY
}
qstate() {
  python3 - "$R/quality.json" "$1" <<'PY'
import json, sys
try:
    print(json.load(open(sys.argv[1]))["paths"]["tun1"].get(sys.argv[2], "-"))
except Exception:
    print("-")
PY
}
timed() {  # <seconds> <cmd...> -> TOOK_MS, -1 when it never held
  _lim=$1; shift
  _t0=$(now_ms)
  while ! "$@"; do
    if [ $(( $(now_ms) - _t0 )) -gt $((_lim * 1000)) ]; then TOOK_MS=-1; return 1; fi
    sleep 0.2
  done
  TOOK_MS=$(( $(now_ms) - _t0 ))
}
wait_for() {  # <seconds> <cmd...>
  _s=$1; shift; _n=0
  until "$@" || [ "$_n" -ge "$_s" ]; do sleep 1; _n=$((_n + 1)); done
  "$@"
}
default_in_fib() { vb show ip fib 0.0.0.0/0 | grep -q tun0; }
wait_for 30 default_in_fib
wait_for 30 sh -c "[ \"\$(python3 -c 'import json;print(json.load(open(\"$R/quality.json\"))[\"paths\"][\"tun1\"][\"status\"])' 2>/dev/null)\" = good ]"
bfd_up() { vtysh -N b -c "show bfd peers json" 2>/dev/null | grep -Eq '"status": ?"up"'; }
wait_for 30 bfd_up

echo
echo "=========== three overlapping rules, IPv4 ==========="
on tun0 "no rule: plain to 198.51.100.10, the routing table's tun0" "$S_PLAIN"
on tun1 "R1: plain to 203.0.113.10" "$S_R1"
on tun1 "R2: EF to 198.51.100.10" "$S_EF"
on tun0 "R3: EF to 198.51.100.200, more specific than R2" "$S_R3"
on tun1 "R2: EF with ECT(1), TOS 185 - ECN not read" "$S_ECN"
on tun1 "R1: AF41 to 203.0.113.10" "$S_AF41"
on none "EF to the box's own LAN address stays local" "$S_OWN"
on none "EF to WAN2's connected subnet goes out WAN2, not a tunnel" "$S_WAN"

echo
echo "=========== IPv6 ==========="
on tun1 "R2's IPv6 half: EF to 2001:db8:9::10" "$S6_EF"
on tun1 "EF with ECT(1), traffic-class 185" "$S6_ECN"
on tun0 "plain, the routing table's" "$S6_PLAIN"
on none "EF to the box's own IPv6 address stays local" "$S6_OWN"

echo
echo "=========== what the box says ==========="
SH=$(hx -c "show traffic-steering" 2>&1); echo "$SH" | sed 's/^/  b: /'
expect_in "show traffic-steering lists the interface" "interfaces  pg0" "$SH"
expect_said "and R2 steering" "rule R2 any destination, DSCP ef, via tun1 steering for" "$SH"
expect "and the packets R2 matched" sh -c "echo \"\$0\" | grep -Eq '[1-9][0-9]* packets matched'" "$SH"
RC=$(hx -c "show running-config" 2>&1)
# The block's rows joined with `|`: a needle across rows that does not
# depend on where a screen folds (the VTY writes these rows whole).
expect_in "the running configuration holds the block" \
  "|rule R3| match destination 198.51.100.128/25| match dscp ef| via tun0|" \
  "$(printf '%s\n' "$RC" | sed 's/^ //' | tr '\n' '|')"
REF=$(typed "traffic-steering" "rule R9" "match dscp cs6" "via tun9" "exit" "exit")
expect_said "commit check refuses a rule via a tunnel this box has not got" \
  "traffic-steering: no such tunnel" "$REF"
hx -c configure -c "no traffic-steering rule R9" -c commit >/dev/null 2>&1

# What the prober costs with steering to keep: each second a dump of the
# interfaces and a BFD question to FRR, every 5 s the policy tables read
# back - besides probing tun1 ten times a second. Printed, not asserted.
P=$(cat "$R/prober.pid")
C0=$(awk '{print $14 + $15}' "/proc/$P/stat"); sleep 20; C1=$(awk '{print $14 + $15}' "/proc/$P/stat")
CPU=$(python3 -c "import os; print('%.1f' % ((${C1} - ${C0}) / os.sysconf('SC_CLK_TCK') / 20 * 100))")
echo "  the prober: ${CPU}% of a core over 20 s, one path probed and three rules kept"

echo
echo "=========== tun1 down: the dataplane falls back by preference ==========="
SHUT=$(typed "interface tun1" "shutdown" "exit")
expect_in "tun1 shut down" "commit complete" "$SHUT"
on tun0 "R2's EF falls back to the routing table's tun0" "$S_EF"
on tun0 "R1's prefix too" "$S_R1"
on tun0 "and IPv6's EF" "$S6_EF"
wait_for 5 sh -c "[ \"\$(python3 -c 'import json;print(json.load(open(\"$R/steering.json\"))[\"rules\"][\"R2\"][\"reason\"])' 2>/dev/null)\" = 'tun1 is down' ]"
expect "the prober says why: $(sstate R2 reason)" test "$(sstate R2 reason)" = "tun1 is down"
LOG=$(hx -c "show log kind steering" 2>&1)
expect_said "show log kind steering: fell back" "rule R2 fell back to the routing table: tun1 is down" "$LOG"
UP=$(typed "interface tun1" "no shutdown" "exit")
expect_in "tun1 up again" "commit complete" "$UP"
# Its BFD session went down with it, and the steered paths stay off until
# it is up again.
timed 30 steered; UPBACK_MS=$TOOK_MS
echo "  tun1 up: its steered paths back after ${UPBACK_MS} ms, BFD's"
on tun1 "R2 steers over tun1 again" "$S_EF"
wait_for 5 sh -c "[ \"\$(python3 -c 'import json;print(json.load(open(\"$R/steering.json\"))[\"rules\"][\"R2\"][\"status\"])' 2>/dev/null)\" = steering ]"
expect_said "show log: steers again" "rule R2 steers over tun1 again" "$(hx -c 'show log kind steering' 2>&1)"
wait_for 30 bfd_up
wait_for 30 sh -c "[ \"\$(python3 -c 'import json;print(json.load(open(\"$R/quality.json\"))[\"paths\"][\"tun1\"][\"status\"])' 2>/dev/null)\" = good ]"

echo
echo "=========== tun1 demoted by its latency: the steered paths off ==========="
T0=$(now_ms)
ip netns exec p2 tc qdisc add dev p-u2 root netem delay 100ms
timed 40 not_steered; DEMOTE_MS=$TOOK_MS
echo "  +100 ms on WAN2: tun1's steered paths removed after ${DEMOTE_MS} ms ($(qstate reason))"
expect "removed within the 5 s window, the hold and 3 s (${DEMOTE_MS} ms)" \
  test "$DEMOTE_MS" -ge 0 -a "$DEMOTE_MS" -lt $(( (5 + HOLD + 3) * 1000 ))
on tun0 "a demoted tun1: R2's EF on the routing table's tun0" "$S_EF"
on tun0 "and R1's prefix" "$S_R1"
on tun0 "and IPv6's EF" "$S6_EF"
on tun0 "R3 over tun0 is untouched" "$S_R3"
SD=$(hx -c "show traffic-steering" 2>&1); echo "$SD" | sed 's/^/  b: /'
expect_said "the screen says why" "FALLEN BACK" "$SD"
expect "with the figure: $(sstate R2 reason)" sh -c "echo \"\$0\" | grep -Eq 'tun1 demoted: latency [0-9.]+ ms over 60 ms'" "$(sstate R2 reason)"
expect_said "show log kind steering: fell back, demoted" "rule R1 fell back to the routing table: tun1 demoted: latency" "$(hx -c 'show log kind steering' 2>&1)"
API=$(ip netns exec b env $BOXENV python3 - <<'EOF' 2>&1
import json, sys
sys.path.insert(0, "/src/src/prismash")
sys.argv = ["prismash"]
import prismash, apiserver
print("LIST", json.dumps(apiserver.steering_of(prismash.Shell())))
EOF
)
echo "$API" | cut -c1-240 | sed 's/^/  api: /'
expect_in "ListSteeringRules: R2 fallen back" '"name": "R2", "destination": "", "dscp": "ef", "via": "tun1", "state": "fallen back"' "$API"
AGENT=$(PRISMA_STEERING_STATE=$R/steering.json python3 - <<'EOF' 2>&1
import importlib.machinery, importlib.util, time
loader = importlib.machinery.SourceFileLoader("agent", "/src/appliance/prisma-routing-snmp-agent")
spec = importlib.util.spec_from_loader("agent", loader)
agent = importlib.util.module_from_spec(spec)
loader.exec_module(agent)
for o, t, v in agent.more_rows("P", {"steering": agent.steering_rows(
        agent.read_ike_state(agent.STEERING_STATE), time.time())}):
    print(o, t, v)
EOF
)
echo "$AGENT" | sed 's/^/  prSteeringRuleTable: /'
expect_in "SNMP: prSteeringRuleName names R2" "P.23.4.1.2.2 string R2" "$AGENT"
expect_in "SNMP: fallen back" "P.23.4.1.6.2 integer 2" "$AGENT"
# A commit while demoted, one that rebuilds the block: the new rule's path
# over tun1 is not put in, and R2's stays out.
C4=$(typed "traffic-steering" "rule R4" "match dscp cs1" "via tun1" "exit" "exit")
expect_in "a commit that rebuilds while tun1 is demoted" "commit complete" "$C4"
expect "and tun1's paths stay off" not_steered
expect "the new rule's too" sh -c "! vppctl -s /run/vpp/b/cli.sock show ip fib table 2147483008 0.0.0.0/0 | grep -q tun1"
T0=$(now_ms)
ip netns exec p2 tc qdisc del dev p-u2 root
timed 40 steered; BACK_MS=$TOOK_MS
echo "  WAN2 recovered: tun1's steered paths back after ${BACK_MS} ms"
expect "back after recovery and the hold (${BACK_MS} ms)" \
  test "$BACK_MS" -ge $(( HOLD * 1000 )) -a "$BACK_MS" -lt $(( (5 + HOLD + 3) * 1000 ))
on tun1 "R2 over tun1 again" "$S_EF"
expect "R4's path is put in too" sh -c "vppctl -s /run/vpp/b/cli.sock show ip fib table 2147483008 0.0.0.0/0 | grep -q tun1"
hx -c configure -c "no traffic-steering rule R4" -c commit >/dev/null 2>&1

echo
echo "=========== tun1's BFD session down: the steered paths off ==========="
wait_for 30 bfd_up
# bfdd killed and nothing else: the session goes silent, as a far end
# that stopped forwarding with its link up does, and the box's own bfdd
# says so after 3 x 100 ms.
kill "$(cat /var/run/frr/p2/bfdd.pid)"
timed 20 not_steered; BFD_MS=$TOOK_MS
rm -f /var/run/frr/p2/bfdd.pid
echo "  p2's bfdd stopped: tun1's steered paths removed after ${BFD_MS} ms"
expect "removed within 3 s of the peer going silent (${BFD_MS} ms)" \
  test "$BFD_MS" -ge 0 -a "$BFD_MS" -lt 3000
on tun0 "R2's EF on tun0" "$S_EF"
expect_in "the prober says BFD" "BFD session to 10.255.1.2 is down" "$(sstate R2 reason)"
ip netns exec p2 /usr/lib/frr/bfdd -d -N p2 -A 127.0.0.1 -f /etc/frr/p2/bfdd.conf 2>/dev/null
timed 30 steered; BFDBACK_MS=$TOOK_MS
echo "  p2's bfdd back: tun1's steered paths back after ${BFDBACK_MS} ms"
expect "back once BFD is up, within 5 s (${BFDBACK_MS} ms)" \
  test "$BFDBACK_MS" -ge 0 -a "$BFDBACK_MS" -lt 5000
on tun1 "R2 over tun1 again" "$S_EF"

echo
echo "=========== save, both daemons stopped, --load ==========="
SAVE=$(hx -c save 2>&1)
expect "the saved file holds the block" grep -q '^traffic-steering' "$E/prisma-routing.conf"
stop_prober
stop_frr_box b
stop_vpp
start_vpp
start_frr_box b
LOAD=$(hx --load "$E/prisma-routing.conf" 2>&1)
printf '%s\n' "$LOAD" | grep -A3 -E '^(error|warning)' | sed 's/^/  load: /'
start_prober
wait_for 30 default_in_fib
wait_for 30 steered
on tun1 "after the load, R2's EF over tun1" "$S_EF"
on tun0 "and R3's over tun0" "$S_R3"
on tun1 "and IPv6" "$S6_EF"
RC2=$(hx -c "show running-config" 2>&1)
expect_in "the running configuration reads the block back" \
  "|rule R2| match dscp ef| via tun1|" \
  "$(printf '%s\n' "$RC2" | sed 's/^ //' | tr '\n' '|')"

echo
echo "=========== no traffic-steering, then rollback ==========="
NO=$(hx -c configure -c "no traffic-steering" -c commit 2>&1)
expect_in "no traffic-steering commits" "commit complete" "$NO"
on tun0 "EF follows the routing table" "$S_EF"
# #745: VPP refuses the delete of a table sent without a mask, and says so only
# in an answer. Counted, because the forwarding is right either way.
TABLES=$(vppctl -s /run/vpp/b/cli.sock show classify tables 2>&1 | tr -d '\r' | grep -cE "^ +[0-9]+ +[0-9]+ ")
expect "no classifier table is left behind ($TABLES held)" test "$TABLES" -eq 0
expect "nothing of it in the dataplane" sh -c "! vppctl -s /run/vpp/b/cli.sock show ip fib table $EFT 2>/dev/null | grep -q tun1"
RB=$(hx -c configure -c "rollback 1" -c commit 2>&1)
expect_in "rollback 1 commits" "commit complete" "$RB"
on tun1 "EF steered again" "$S_EF"

PLOG=$(cat /tmp/prober-b.log)
echo "$PLOG" | tail -3 | sed 's/^/  prober: /'
expect_not_in "the prober printed no traceback" "Traceback" "$PLOG"
echo
echo "  measured: demotion removed tun1's steered paths in ${DEMOTE_MS} ms and"
echo "  put them back ${BACK_MS} ms after recovery (hold ${HOLD} s); BFD down"
echo "  removed them in ${BFD_MS} ms, back in ${BFDBACK_MS} ms; the prober ${CPU}% of a core"
stop_prober
stop_frr_box b
stop_frr_box p2 "zebra bfdd"
stop_vpp
verdict
