#!/bin/sh
# NO-OFF-RUN: this lab measures a ceiling and takes no switch; there is no "off" to run it against.
# The forwarding ceiling of one worker and of all of them, on the bench (#660).
#
#   sh tools/lab.sh ceiling                   one worker (no handoff)
#   LAB_WORKER_COUNT=7 sh tools/lab.sh ceiling   seven, the first production box's count
#
# The worker count is LAB_WORKER_COUNT, one of the few variables tools/lab.sh
# carries into the container. A first version read `W`, which it does not: three runs said
# "workers: 1" under a heading that asked for seven.
#
# WHAT IT MEASURES. `show system load` cannot say how much more a worker
# carries while the traffic is far below its limit: at one packet a call a
# packet costs 1,000 to 5,000 clocks, under load about 100-600, so packets a
# second over the busy ratio is a FLOOR, never the ceiling (#659). This runs
# the CGNAT's own graph - ip4-input, bpa-in2out or bpa-out2in, ip4-lookup,
# ip4-rewrite, the output - with the packet generator in place of the card,
# unthrottled, so every worker runs flat out at vectors of 256, and reads the
# packets a second and the clocks a packet off `show runtime`. In both
# directions, at 64, 512 and 1500 bytes, with sessions that already exist (the
# path almost every packet takes), over W workers so the handoff is in it.
#
# WHAT IT DOES NOT MEASURE, said where the number is: the card (DMA, the ring,
# the PCIe link), the hypervisor, the siblings of a hyperthread, the NUMA node.
# This is the graph's ceiling on this build machine's CPU, shared with whatever
# else runs here. A card in a VM with fewer physical cores than workers carries
# LESS than this; it never carries more. The number is a reference, not a
# promise (#660, "Not asked").
set -u
. /src/lab/lib.sh   # startup_conf, use_binary_api, wait_vpp
. /src/lab/verdict.sh
mkdir -p /run/vpp /vpp_plugins /etc/prisma-routing
(cd /src/.build-vpp && ninja >/dev/null 2>&1) || {
  mkdir -p /src/.build-vpp && cd /src/.build-vpp && cmake -G Ninja /src >/dev/null && ninja >/dev/null; }
cd /src
use_binary_api

T=5
SIZES="64 512 1500"
SUBS=64
CONF=$(LAB_WORKER_COUNT=${LAB_WORKER_COUNT:-1} startup_conf test workers)
vpp -c "$CONF" > /tmp/vpp.log 2>&1 &
wait_vpp /tmp/vpp.log || exit 1
# The count is the box's, not the request's: every figure below is per worker.
W=$(box_workers)
[ "$W" -ge 1 ] || { echo "the dataplane came up with no worker"; exit 1; }
echo "cpu: $(grep -m1 'model name' /proc/cpuinfo | cut -d: -f2 | sed 's/^ //')  ($(nproc) threads, shared)"
echo "workers: $W   subscribers: $SUBS   $T s a cell"

v() { vppctl "$@" | tr -d '\r'; }
v create packet-generator interface pg0 >/dev/null
v create packet-generator interface pg1 >/dev/null
v set interface state pg0 up; v set interface state pg1 up
v set interface ip address pg0 100.64.3.254/22
v set interface ip address pg1 200.150.0.1/24
v set ip neighbor pg1 200.150.0.2 02:00:00:00:00:02
v set ip neighbor pg0 100.64.3.253 02:00:00:00:00:01
v ip route add 8.8.8.8/32 via 200.150.0.2 pg1
v ip route add 100.64.0.0/22 via 100.64.3.253 pg0
# The shape of the first production box: BPA, interleaved, 256-port blocks.
v bpa pool bench inside 100.64.0.0/22 outside 200.150.0.16/28 block 256 mode bpa >/dev/null
v set interface bpa in2out pg0; v set interface bpa out2in pg1

# Open every subscriber's session once and learn its public address:port from
# the trace, which is where the box says it (frag-tcp.sh does the same).
PUB=/tmp/ceil-pub; : > $PUB
for s in $(seq 1 $SUBS); do
  v clear trace >/dev/null; v trace add pg-input 1 >/dev/null
  v packet-generator new "name o$s limit 1 node ip4-input interface pg0 worker 0 size 64-64 data { UDP: 100.64.0.$s -> 8.8.8.8 UDP: 40000 -> 53 incrementing 8 }" >/dev/null
  v packet-generator enable >/dev/null; sleep 0.2
  l=$(v show trace | sed -n 's/.*BPA in2out 100.64.0.[0-9]*:40000 -> \([0-9.]*\):\([0-9]*\) proto udp.*/\1 \2/p' | head -1)
  v packet-generator delete o$s >/dev/null 2>&1
  [ -n "$l" ] && echo "$s $l" >> $PUB
done
OPEN=$(wc -l < $PUB)
echo "sessions opened and learned: $OPEN of $SUBS"

# cell <direction> <size>: run flat out for $T s, print one row.
cell() {
  _dir=$1; _sz=$2
  while read -r s ip port; do
    wk=$(( (s - 1) % W ))
    if [ "$_dir" = in2out ]; then
      v packet-generator new "name c$s limit 0 node ip4-input interface pg0 worker $wk size $_sz-$_sz data { UDP: 100.64.0.$s -> 8.8.8.8 UDP: 40000 -> 53 incrementing 8 }" >/dev/null
    else
      v packet-generator new "name c$s limit 0 node ip4-input interface pg1 worker $wk size $_sz-$_sz data { UDP: 8.8.8.8 -> $ip UDP: 53 -> $port incrementing 8 }" >/dev/null
    fi
  done < $PUB
  v packet-generator enable >/dev/null
  sleep 1; v clear runtime >/dev/null; v clear errors >/dev/null
  sleep "$T"
  RT=$(v show runtime); ER=$(v show errors)
  v packet-generator disable >/dev/null
  while read -r s ip port; do v packet-generator delete c$s >/dev/null 2>&1; done < $PUB
  node=bpa-$_dir
  # per worker thread: packets a second (the generator's vectors / T), the
  # clocks a packet of the whole graph without the generator, the CGNAT node's
  # own, and its vectors per call.
  echo "$RT" | awk -v T="$T" -v node="$node" -v dir="$_dir" -v sz="$_sz" '
    function num(x) { return x + 0 }
    /^Thread [0-9]+ vpp_wk/ { t = $2; w[t] = 1; next }
    /^Thread [0-9]+/ { t = -1; next }
    t >= 0 && NF >= 7 {
      n = $1; st = $2; vec = num($4); clk = num($6); vpc = num($7)
      if (n == "pg-input") { pgv[t] += vec; next }
      if (st == "active" && vec > 0) {
        graph[t] += clk * vec; if (vec > gmax[t]) gmax[t] = vec
        if (n == node) { cg[t] = clk; vp[t] = vpc }
      }
    }
    END {
      for (t in w) { nw++; p = pgv[t] / T; tp += p
        if (pgv[t] > 0) { c += graph[t] / pgv[t]; cc += cg[t]; vv += vp[t] } }
      if (nw == 0) { print "no worker"; exit }
      printf "%-8s %5d B %9.0f kpps total %8.0f kpps/worker %6.0f clk/pkt %6.0f in %-8s %6.1f vec/call\n",
             dir, sz, tp / 1000, tp / nw / 1000, c / nw, cc / nw, node, vv / nw }'
  # What the card cannot show: the packets the handoff queues dropped.
  _cong=$(echo "$ER" | awk '/congestion/ { s += $1 } END { print s + 0 }')
  _nos=$(echo "$ER" | awk '/no session for destination/ { s += $1 } END { print s + 0 }')
  echo "         dropped: $_cong by handoff congestion, $_nos with no session"
  CONG_TOTAL=$((CONG_TOTAL + _cong)); NOSESS_TOTAL=$((NOSESS_TOTAL + _nos))
}
CONG_TOTAL=0; NOSESS_TOTAL=0
echo
echo "=========== the ceiling, flat out ==========="
for d in in2out out2in; do for sz in $SIZES; do cell $d $sz; done; done

echo
echo "=========== VERDICT ==========="
expect "every subscriber's session was opened" test "$OPEN" = "$SUBS"
expect "the replies found their sessions (out2in)" test "$NOSESS_TOTAL" = 0
verdict
