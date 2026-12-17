#!/bin/sh
# A blackhole the kernel already holds when the dataplane starts is in VPP's FIB as drop (#667).
# NO-OFF-RUN: it asserts what the product does with the daemon running; there is no switch to turn the fix off.
#
# On the first production box a `next-hop blackhole` loaded at boot was `absent`
# from VPP while three added later, live, were `drop`; after the dataplane
# restarted on 2026-12-17 all four were absent while the kernel still held
# them. A packet for a pool address that is not a session then follows the
# default route instead of being dropped.
#
# With the daemon appliance/prisma-routing-leaks running, as the box has it.
# Three moments, each compared against `ip route` and `vppctl show ip fib`:
#   1. the route is in the kernel BEFORE VPP starts, then the first pair exists
#   2. a route is added live, after the pair
#   3. VPP is killed and started again with the kernel's routes untouched
set -u
. /src/lab/lib.sh   # startup_conf, use_binary_api, wait_vpp
mkdir -p /run/vpp /vpp_plugins /etc/prisma-routing
(cd /src/.build-vpp && ninja >/dev/null 2>&1) || {
  mkdir -p /src/.build-vpp && cd /src/.build-vpp && cmake -G Ninja /src >/dev/null && ninja
}
cd /src
use_binary_api
. /src/lab/verdict.sh

BOOT=192.0.2.0/28
LIVE=192.0.2.64/28
AGAIN=192.0.2.128/28

ip link add veth-out type veth peer name veth-vpp 2>/dev/null
ip link set veth-out up; ip link set veth-vpp up
ip addr add 10.0.0.2/24 dev veth-out 2>/dev/null

# The daemon that closes the gap (#667). It is started after the first look
# below, so the log says what linux-nl alone did and then what the product does.
export PRISMA_LEAKS_STATE=/tmp/leaks-state PRISMA_LEAKS_TICK=1
rm -f $PRISMA_LEAKS_STATE

# 1. in the kernel before the dataplane exists, as the saved file's route is
# after a reboot and as zebra leaves it after a dataplane restart.
ip route add blackhole $BOOT proto static metric 20

start_vpp() {
  vpp -c "$(startup_conf lcp)" > /tmp/vpp.log 2>&1 &
  VPP_PID=$!
  wait_vpp
  vppctl create host-interface name veth-vpp >/dev/null
  vppctl set interface state host-veth-vpp up
  vppctl set interface ip address host-veth-vpp 10.0.0.1/24
  vppctl lcp create host-veth-vpp host-if vppctl0 >/dev/null
  sleep 4
}

# fib <prefix>: what VPP holds for exactly this prefix, one word. `show ip fib
# <prefix>` answers with the covering entry when there is none of its own - the
# default route, which is a drop in an empty table - so "drop" is only a line
# that names THE PREFIX and ends in dpo-drop. The first version of this lab
# looked for "drop" anywhere and called an absent route a drop.
fib() {
  _o=$(vppctl show ip fib $1 2>&1)
  if printf '%s\n' "$_o" | grep -q "^$1 fib:"; then
    if printf '%s\n' "$_o" | grep -q "dpo-drop"; then echo drop; else echo other; fi
  else
    echo absent
  fi
}

start_vpp
echo "=========== 1. in the kernel before VPP started ==========="
ip route show $BOOT | sed 's/^/  kernel: /'
echo "  linux-nl alone, before the daemon: $(fib $BOOT)   (information, not a check)"
python3 /src/appliance/prisma-routing-leaks > /tmp/leaks.log 2>&1 &
LEAKS_PID=$!
wait_fib() {  # prefix: up to 15 s for the daemon's tick
  _n=0
  until [ "$(fib $1)" = drop ] || [ "$_n" -ge 15 ]; do sleep 1; _n=$((_n+1)); done
}
wait_fib $BOOT
vppctl show ip fib $BOOT | head -6 | sed 's/^/  vpp: /'
F1=$(fib $BOOT)

echo "=========== 2. added live, after the pair ==========="
ip route add blackhole $LIVE proto static metric 20
wait_fib $LIVE
vppctl show ip fib $LIVE | head -6 | sed 's/^/  vpp: /'
F2=$(fib $LIVE)

echo "=========== 3. the dataplane restarts, the kernel keeps its routes ==========="
ip route add blackhole $AGAIN proto static metric 20
kill -9 "$VPP_PID"; wait "$VPP_PID" 2>/dev/null; rm -f /run/vpp/*.sock; sleep 3
ip link set veth-vpp up 2>/dev/null
start_vpp
for p in $BOOT $LIVE $AGAIN; do wait_fib $p; done
for p in $BOOT $LIVE $AGAIN; do
  ip route show $p | sed 's/^/  kernel: /'
  vppctl show ip fib $p | head -4 | sed 's/^/  vpp: /'
done
F3B=$(fib $BOOT); F3L=$(fib $LIVE); F3A=$(fib $AGAIN)

echo
echo "=========== VERDICT ==========="
expect_in "a blackhole held by the kernel before VPP started is drop in VPP" "drop" "$F1"
expect_in "a blackhole added live after the pair is drop in VPP" "drop" "$F2"
expect_in "after a dataplane restart the boot-time blackhole is drop again" "drop" "$F3B"
expect_in "and the one that was added live" "drop" "$F3L"
expect_in "and the one added just before the restart" "drop" "$F3A"
echo "  the daemon said:"; sed 's/^/    /' /tmp/leaks.log | head -8
kill "$LEAKS_PID" 2>/dev/null
verdict
