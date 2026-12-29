#!/bin/sh
# OFF-RED-AT-LEAST: 7
# A pair changes hands in the middle of an attack (#730, docs/ha.md).
#
#   sh tools/lab.sh flowspec-ha        -> LAB PASSED
#   sh tools/lab.sh flowspec-ha off    -> LAB FAILED: no `flowspec` statement
#
#   ns src 10.10.0.2 --- br-lan --- a (priority 200) --- br-up --- ns dst 10.20.0.2
#      attack + a customer    \---- b (priority 100) ---/           the victim
#      gateway 10.10.0.1, the virtual router's
#   ns peer 10.0.0.2 (exabgp) --- br-ctl --- a 10.0.0.1, b 10.0.0.4: two sessions
#
# Three attack streams and a customer's, 200 datagrams a second each, without a
# stop from the first commit to the last check: a drop by port (the ACL's), a
# drop by length (the policer classifier's), a rate of 20 kB/s, and a port no
# rule names. What the victim gets is recorded datagram by datagram, so what is
# asserted is the whole of the takeover and not a sample after it.
#
# TWICE: box a dies whole, dataplane, routing and watcher; and it COMES BACK,
# with a higher priority, so the virtual router takes the address again
# (preempt is on) while its rules are still on their way from BGP.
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
python3 -m pip install --break-system-packages -q exabgp >/dev/null 2>&1
which exabgp >/dev/null || { echo "exabgp is not installable here"; exit 1; }
nocs() { ip netns exec "$1" python3 - "$2" <<'PY'
import array, fcntl, socket, struct, sys
ev = array.array("I", [0x17, 0])
fcntl.ioctl(socket.socket(), 0x8946, struct.pack("16sP8x", sys.argv[1].encode(), ev.buffer_info()[0]))
PY
}
vb() { _v=$1; shift; vppctl -s "/run/vpp/$_v/cli.sock" "$@" | tr -d '\r'; }
start_vpp() {  # <box>
  mkdir -p "/run/vpp/$1"
  sed -e "s#cli-listen /run/vpp/cli.sock#runtime-dir /run/vpp/$1\n  cli-listen /run/vpp/$1/cli.sock#" \
      -e "s#^api-segment {#api-segment {\n  prefix hx$1#" "$(startup_conf lcp)" > "/tmp/startup-$1.conf"
  printf 'socksvr { socket-name /run/vpp/%s/api.sock }\nstatseg { socket-name /run/vpp/%s/stats.sock }\n' \
    "$1" "$1" >> "/tmp/startup-$1.conf"
  ip netns exec "$1" vpp -c "/tmp/startup-$1.conf" > "/tmp/vpp-$1.log" 2>&1 &
  echo $! > "/run/vpp/$1/vpp.pid"
  _n=0
  until vppctl -s "/run/vpp/$1/cli.sock" show version >/dev/null 2>&1 || [ "$_n" -ge 60 ]; do
    sleep 0.5; _n=$((_n + 1)); done
  vppctl -s "/run/vpp/$1/cli.sock" show version >/dev/null 2>&1 || {
    echo "VPP did not start"; tail -20 "/tmp/vpp-$1.log"; exit 1; }
  for _i in lan up; do
    vb "$1" create host-interface v2 name "$1-$_i" >/dev/null; vb "$1" set interface state "host-$1-$_i" up
  done
}
FRR_DAEMONS="zebra mgmtd staticd bgpd"
start_frr_box() {  # <box>
  _ns=$1
  mkdir -p "/etc/frr/$_ns" "/var/run/frr/$_ns"
  : > "/etc/frr/$_ns/vtysh.conf"
  for _d in $FRR_DAEMONS; do
    [ -f "/etc/frr/$_ns/$_d.conf" ] || printf 'hostname %s\n' "$_ns" > "/etc/frr/$_ns/$_d.conf"
  done
  chown -R frr:frr "/etc/frr/$_ns" "/var/run/frr/$_ns"
  for _d in $FRR_DAEMONS; do
    case $_d in
      mgmtd|staticd) ip netns exec "$_ns" "/usr/lib/frr/$_d" -d -N "$_ns" -A 127.0.0.1 2>/dev/null ;;
      *) ip netns exec "$_ns" "/usr/lib/frr/$_d" -d -N "$_ns" -A 127.0.0.1 \
           -f "/etc/frr/$_ns/$_d.conf" 2>/dev/null ;;
    esac
  done
  _n=0
  until [ -S "/var/run/frr/$_ns/zebra.vty" ] || [ "$_n" -ge 10 ]; do sleep 1; _n=$((_n + 1)); done
  _n=0
  until [ -S "/var/run/frr/$_ns/mgmtd_fe.sock" ] || [ "$_n" -ge 10 ]; do sleep 1; _n=$((_n + 1)); done
}

hx() {  # <box> <prismash arguments>
  _h=$1; shift; _e=/etc/prisma-routing/$_h; _r=/run/prisma-routing/$_h
  ip netns exec "$_h" env VPPCTL=/usr/local/bin/vppctl-$_h VAT2=/usr/local/bin/vat2-$_h \
    PRISMA_API_SEGMENT=/dev/shm/hx$_h-global_vm PRISMA_API_SOCKET=/run/vpp/$_h/api.sock \
    PRISMA_STATS_SOCKET=/run/vpp/$_h/stats.sock VTYSH=/usr/local/bin/vtysh-$_h \
    FRR_RELOAD=/usr/local/bin/frr-reload-$_h.py PRISMA_CONFIG=$_e/prisma-routing.conf \
    PRISMA_ROLLBACK=$_e/rollback PRISMA_CONFIRM=$_e/confirm-pending PRISMA_CONFIG_STATE=$_e/config-state \
    PRISMA_STATIC_DESC=$_e/static-desc PRISMA_LIST_DESC=$_e/list-desc PRISMA_PEER_CONFIG=$_e/peer.conf \
    PRISMA_POLICY_PATH=$_e/policy-options PRISMA_CONFIG_PENDING=$_r/config-pending.json \
    PRISMA_FLOWSPEC_CONFIG=$_e/flowspec.json PRISMA_FLOWSPEC_STATE=$_r/flowspec.json \
    PRISMA_EVENTS_DIR=/var/log/prisma-routing/$_h PRISMA_EVENTS=/var/log/prisma-routing/$_h/events.log \
    PRISMA_DOORS=$_r/no-doors.sock python3 /src/src/prismash/prismash.py "$@" 2>&1
}
watch() { hx "$1" --watch-events > "/tmp/watch-$1.log" 2>&1 & }

# ------------------------------------------------------------ the wires
for n in a b src dst peer; do ip netns add $n; ip netns exec $n ip link set lo up; done
for l in br-lan br-up br-ctl; do ip link add $l type bridge; ip link set $l type bridge mcast_snooping 0; ip link set $l up; done
wire() {  # <namespace> <its interface> <bridge> [address]
  ip link add "$2-x" type veth peer name "$2"; ip link set "$2" netns "$1"
  ip link set "$2-x" master "$3" up; ip netns exec "$1" ip link set "$2" up
  [ -z "${4:-}" ] || ip netns exec "$1" ip addr add "$4" dev "$2"
  nocs "$1" "$2"
}
wire src s0 br-lan 10.10.0.2/24; wire dst d0 br-up 10.20.0.2/24; wire peer c0 br-ctl 10.0.0.2/24
ip netns exec src ip route add default via 10.10.0.1
for x in a b; do
  wire $x $x-lan br-lan; wire $x $x-up br-up
  mkdir -p /etc/prisma-routing/$x/rollback /run/prisma-routing/$x /var/log/prisma-routing/$x
  printf '#!/bin/sh\nexec vppctl -s /run/vpp/%s/cli.sock "$@"\n' $x > /usr/local/bin/vppctl-$x
  printf '#!/bin/sh\nexec vat2 -s hx%s "$@"\n' $x > /usr/local/bin/vat2-$x
  printf '#!/bin/sh\nexec vtysh -N %s "$@"\n' $x > /usr/local/bin/vtysh-$x
  printf 'import runpy, sys\nsys.argv = ["/usr/lib/frr/frr-reload.py", "--pathspace", "%s"] + sys.argv[1:]\nrunpy.run_path("/usr/lib/frr/frr-reload.py", run_name="__main__")\n' $x \
    > /usr/local/bin/frr-reload-$x.py
  chmod +x /usr/local/bin/*-$x
done
wire a a-ctl br-ctl 10.0.0.1/24; wire b b-ctl br-ctl 10.0.0.4/24
start_vpp a; start_vpp b; start_frr_box a; start_frr_box b

echo "=========== the peer: three rules, to each box in a session of its own ==========="
for n in 1 4; do cat <<XEOF
neighbor 10.0.0.$n {
    router-id 10.0.0.2; local-address 10.0.0.2; local-as 65002; peer-as 65001;
    family { ipv4 unicast; ipv4 flow; }
    static { route 10.20.0.0/24 next-hop 10.0.0.2; }
    flow {
        route A { match { destination 10.20.0.0/24; protocol udp; destination-port =5300; } then { discard; } }
        route L { match { destination 10.20.0.0/24; protocol udp; packet-length >=1000; } then { discard; } }
        route F { match { destination 10.20.0.0/24; protocol udp; destination-port =5500; } then { rate-limit 20000; } }
    }
}
XEOF
done > /tmp/exa.conf
ip netns exec peer env exabgp.daemon.daemonize=false exabgp.log.destination=/tmp/exabgp.log exabgp /tmp/exa.conf > /tmp/exa.out 2>&1 &

configure() {  # <box> <host part> <priority> <router-id>
  set -- "$@" "interface host-$1-lan" "ipv4 address 10.10.0.$2/24" "vrrp 1 address 10.10.0.1" \
    "vrrp 1 priority $3" "no shutdown" exit "interface host-$1-up" "ipv4 address 10.20.0.$2/24" "no shutdown" exit \
    "router bgp 65001" "bgp router-id $4" "no bgp ebgp-requires-policy" "no bgp default ipv4-unicast" \
    "neighbor 10.0.0.2 remote-as 65002" "neighbor 10.0.0.2 timers connect 5" \
    "address-family ipv4 unicast" "neighbor 10.0.0.2 activate" exit \
    "address-family ipv4 flowspec" "neighbor 10.0.0.2 activate" exit exit
  [ "$MODE" = off ] || set -- "$@" "flowspec interface host-$1-lan" "flowspec peer 10.0.0.2"
  _x=$1; shift 4; _a=""
  for _s in configure "$@" commit exit save; do _a="$_a -c '$_s'"; done
  eval "hx $_x $_a"
}
for x in "a 252 200 10.0.0.1" "b 251 100 10.0.0.4"; do
  # shellcheck disable=SC2086
  OUT=$(configure $x); echo "$OUT" | tail -3 | sed "s/^/  ${x%% *}: /"
  expect_in "box ${x%% *} commits" "commit complete" "$OUT"
  watch "${x%% *}"
done
enforced() { hx "$1" -c "show flowspec" | grep -c '^10.* enforced '; }
until_enforced() {  # <box> <seconds>
  _n=0; until [ "$(enforced "$1")" -ge 3 ] || [ "$_n" -ge "$2" ]; do sleep 1; _n=$((_n + 1)); done; }
if [ "$MODE" != off ]; then until_enforced a 90; until_enforced b 90; fi
hx b -c "show flowspec" | head -12 | sed 's/^/  b: /'
expect "the standby enforces the three rules before anything happens" test "$(enforced b)" -ge 3
expect "and so does the active" test "$(enforced a)" -ge 3

# ------------------------------------------------------------ the attack
cat > /tmp/send.py <<'PY'
import socket, time
s = [socket.socket(socket.AF_INET, socket.SOCK_DGRAM) for _ in range(4)]
what = ((5300, 100), (5400, 1200), (5500, 372), (7000, 100))   # 5500: 400 bytes of IP
t = time.time()
while True:
    for k, (port, size) in enumerate(what):
        try:
            s[k].sendto(b"x" * size, ("10.20.0.2", port))
        except OSError:
            pass
    t += 0.005
    time.sleep(max(0, t - time.time()))
PY
cat > /tmp/recv.py <<'PY'
import select, socket, time
socks = {}
for port in (5300, 5400, 5500, 7000):
    s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    s.setsockopt(socket.SOL_SOCKET, socket.SO_RCVBUF, 1 << 22); s.bind(("10.20.0.2", port)); socks[s] = port
with open("/tmp/got", "w", buffering=1) as f:
    while True:
        for s in select.select(list(socks), [], [])[0]:
            s.recv(2000); f.write(f"{time.time():.3f} {socks[s]}\n")
PY
ip netns exec dst python3 /tmp/recv.py & ip netns exec src python3 /tmp/send.py &
got() {  # <port> <from> <to>: datagrams that reached the victim
  awk -v p="$1" -v a="$2" -v b="$3" '$2 == p && $1 >= a && $1 < b { n++ } END { print n + 0 }' /tmp/got; }
gap() {  # <from> <to>: the customer's longest silence, in ms
  awk -v a="$1" -v b="$2" '$2 == 7000 && $1 >= a && $1 < b { if (l && $1 - l > m) m = $1 - l; l = $1 } END { printf "%d", m * 1000 }' /tmp/got; }
when() {  # <port> <from>: the first and the last datagram, seconds after <from>
  awk -v p="$1" -v a="$2" '$2 == p && $1 >= a { if (!n++) f = $1; l = $1 } END { if (n) printf "%d, from %.1f s to %.1f s", n, f - a, l - a; else print 0 }' /tmp/got; }
before() { awk "BEGIN { printf \"%.3f\", $1 - $2 }"; }
now() { date +%s.%N | cut -c1-14; }
rated() {  # <what> <from> <to>: 20 kB/s of 400-byte packets is 50 a second; a bucket is 3000 bytes
  _s=$(awk "BEGIN { printf \"%d\", ($3 - $2) * 50 }"); _g=$(got 5500 "$2" "$3")
  expect "$1: the rate holds ($_g of at most $_s and a bucket a box)" test "$_g" -le $((_s + _s / 20 + 20)) -a "$_g" -gt 0
}
sleep 3; T0=$(now); sleep 10; T1=$(now)
echo "=========== before: box a carries it ==========="
echo "  in 10 s: port $(got 5300 "$T0" "$T1"), length $(got 5400 "$T0" "$T1"), rate $(got 5500 "$T0" "$T1"), customer $(got 7000 "$T0" "$T1")"
expect "the customer's traffic passes" test "$(got 7000 "$T0" "$T1")" -ge 1800
expect "neither of the two drops lets one through" test "$(got 5300 "$T0" "$T1")" = 0 -a "$(got 5400 "$T0" "$T1")" = 0
rated "before" "$T0" "$T1"

echo "=========== box a dies whole, in the middle of it ==========="
die() {  # box a whole: the dataplane, the routing daemons and the watcher
T1=$(now)
for p in $(ps -eo pid,args | awk '/pathspace|-N a / && !/awk/ {print $1}') $(ip netns pids a) $(cat /run/vpp/a/vpp.pid); do kill -9 "$p" 2>/dev/null; done
}
die; sleep 20; T2=$(now); G=$(gap "$T1" "$T2")
echo "  the customer's traffic was silent for $G ms; the attack: port $(when 5300 "$T1"), length $(when 5400 "$T1")"
expect "the standby carries the customer's traffic" test "$(got 7000 "$(before "$T2" 5)" "$T2")" -ge 900
expect "within ten seconds ($G ms)" test "$G" -gt 100 -a "$G" -lt 10000
expect "not one datagram of the drops passed in the takeover" test "$(got 5300 "$T1" "$T2")" = 0 -a "$(got 5400 "$T1" "$T2")" = 0
rated "in the takeover" "$T1" "$T2"

echo "=========== box a comes back, and takes the address again ==========="
T3=$(now)
start_vpp a; start_frr_box a
hx a --load /etc/prisma-routing/a/prisma-routing.conf | tail -3 | sed 's/^/  a: /'
TL=$(now); watch a
master() { hx a -c "show cgnat ha" | grep -q "vrrp 1 .*master"; }
_n=0; until master || [ $_n -ge 60 ]; do sleep 0.5; _n=$((_n + 1)); done
TM=$(now)
[ "$MODE" = off ] || until_enforced a 90
TE=$(now); sleep 8; T4=$(now)
echo "  loaded $(awk "BEGIN{printf \"%.1f\", $TL-$T3}") s after it started, master at $(awk "BEGIN{printf \"%.1f\", $TM-$T3}") s, its rules enforced at $(awk "BEGIN{printf \"%.1f\", $TE-$T3}") s"
echo "  the attack: port $(when 5300 "$T3"), length $(when 5400 "$T3")"
expect "box a is master again" master
expect "and the customer's traffic passes" test "$(got 7000 "$(before "$T4" 5)" "$T4")" -ge 900
expect "not one datagram of the drops passed while it came back" test "$(got 5300 "$T3" "$T4")" = 0 -a "$(got 5400 "$T3" "$T4")" = 0
rated "while it came back" "$T3" "$T4"

if [ "$MODE" != off ]; then
  echo "=========== and once more, with its BGP session ten seconds late ==========="
  # NOT ASSERTED, PRINTED: the box takes the address as soon as its dataplane is
  # up, and until the session is there it has no rule to enforce. docs/ha.md
  # says so with this figure.
  die; sleep 8
  ip netns exec a ip link set a-ctl down
  T5=$(now); start_vpp a; start_frr_box a
  hx a --load /etc/prisma-routing/a/prisma-routing.conf >/dev/null; watch a
  _n=0; until master || [ $_n -ge 60 ]; do sleep 0.5; _n=$((_n + 1)); done
  TM=$(now); sleep 10; ip netns exec a ip link set a-ctl up; TU=$(now)
  until_enforced a 90; TE=$(now); sleep 6; T6=$(now)
  echo "  master at $(awk "BEGIN{printf \"%.1f\", $TM-$T5}") s, session possible at $(awk "BEGIN{printf \"%.1f\", $TU-$T5}") s, enforced at $(awk "BEGIN{printf \"%.1f\", $TE-$T5}") s"
  echo "  the attack that passed: port $(when 5300 "$T5"), length $(when 5400 "$T5")"
  expect "once its rules are there, not one more passes" test "$(got 5300 "$TE" "$T6")" = 0 -a "$(got 5400 "$TE" "$T6")" = 0
fi
verdict
