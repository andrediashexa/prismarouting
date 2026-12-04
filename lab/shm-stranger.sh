#!/bin/sh
# A VTY in another PID namespace than the dataplane's starts no shared-memory
# client (#640).
#
#   sh tools/lab.sh shm-stranger       -> LAB PASSED
#
# On an installed box VPP runs with the host's PID namespace and the VTY in
# the mgmt container, with one of its own and the host's /dev/shm. vat2 is a
# shared-memory client, and from there it is a stranger to VPP: VPP checks a
# client's pid with kill(pid, 0) in ITS namespace, where that number is
# somebody else or nobody. Measured on a production CGNAT box on 0.157.1: VPP
# reaped a live vat2 as a "ghost", aborted out of memory in its API heap
# less than two hours later, and after the restart blocked its main thread for
# good on the API region's mutex, whose owner was a TID only the mgmt
# container had. Forwarding went on; the CLI, the API and the counters did not
# answer, and a manager's GetVersion took 3 to 14 s before it stopped.
#
# 1. THE PREMISE, with vat2 alone: a vat2 started in a fresh PID namespace and
#    kept connected (its output into a pipe nobody reads) is reaped by VPP
#    while it is alive - 78 s in, measured on the first passing run, with
#    the two lines the production box logged: "REAPER: binary API client
#    'vat2' died" and "/vpe-api: cleanup ghost pid". This is not the product;
#    it is why the product must not do it.
# 2. The VTY in that namespace, with the socket there: it reads and commits
#    over the socket, and no vat2 is started.
# 3. The same with the socket gone: a commit is refused, saying why, at once,
#    and still no vat2 - where before #640 the VTY fell back to vat2.
# 4. The control: the VTY in the dataplane's own namespace with the socket
#    gone still falls back to vat2, which is safe there, and commits.
#
# NO-OFF-RUN: the product's switch is the namespace itself, which step 1
# exercises without the product and step 4 exercises with it.
set -u
. /src/lab/verdict.sh
mkdir -p /run/vpp /vpp_plugins /etc/prisma-routing /var/run/frr /etc/frr
(cd /src/.build-vpp && ninja >/dev/null 2>&1) || {
  mkdir -p /src/.build-vpp && cd /src/.build-vpp && cmake -G Ninja /src >/dev/null && ninja
}
cd /src
. /src/lab/lib.sh
use_binary_api
export PRISMA_ROLLBACK=/tmp/rollback PRISMA_CONFIG=/tmp/prisma-routing.conf
rm -rf /tmp/rollback
vpp -c "$(startup_conf test)" > /tmp/vpp.log 2>&1 &
wait_vpp /tmp/vpp.log || exit 1
vppctl create packet-generator interface pg0 >/dev/null
vppctl set interface state pg0 up

# Every vat2 the VTY starts goes through this, and is counted.
cat > /tmp/vat2-spy <<'EOF'
#!/bin/sh
echo "$*" >> /tmp/vat2-calls
exec vat2 "$@"
EOF
chmod 755 /tmp/vat2-spy
: > /tmp/vat2-calls
HX="python3 /src/src/prismash/prismash.py"

# A fresh PID namespace with its own /proc, its numbers moved far from any
# this container has, as the mgmt container's are from the host's.
stranger() {
  unshare --pid --fork --mount-proc sh -c \
    'echo 299999 > /proc/sys/kernel/ns_last_pid; "$@"' stranger "$@"
}
reaped() { grep -cE "REAPER|ghost" /tmp/vpp.log; }

echo "=========== 1. a vat2 kept connected from another namespace ==========="
# Enough interfaces that one dump is more than a pipe holds, so vat2 blocks
# writing it, connected, with nothing reading.
for i in $(seq 1 300); do vppctl create loopback interface >/dev/null; done
stranger sh -c 'vat2 sw_interface_dump \
  "{\"sw_if_index\": 4294967295, \"name_filter_valid\": false, \"name_filter\": \"\"}" \
  | sleep 200' &
STRANGER=$!
sleep 2
CLIENTS=$(vppctl show api clients 2>&1 | tr -d '\r')
printf '%s\n' "$CLIENTS" | sed 's/^/  /' | head -6
n=0
until [ "$(reaped)" -gt 0 ] || [ "$n" -ge 150 ]; do sleep 1; n=$((n + 1)); done
grep -E "REAPER|ghost" /tmp/vpp.log | sed 's/^/  vpp: /' | head -4
ALIVE_AT_REAP=no
pgrep -x vat2 >/dev/null && ALIVE_AT_REAP=yes
echo "  vat2 still running when VPP reaped it: $ALIVE_AT_REAP"
echo "  reaped after ${n} s"
kill "$STRANGER" 2>/dev/null; pkill -x vat2; wait "$STRANGER" 2>/dev/null
sleep 25
REAPED_BEFORE=$(reaped)
for i in $(seq 1 300); do vppctl delete loopback interface intfc "loop$((i - 1))" >/dev/null 2>&1; done

echo
echo "=========== 2. the VTY there, with the socket ==========="
: > /tmp/vat2-calls
OUT2=$(stranger env VAT2=/tmp/vat2-spy $HX -c configure -c "interface pg0" \
  -c "description over-the-socket" -c exit -c commit 2>&1)
printf '%s\n' "$OUT2" | sed 's/^/  /' | tail -4
DESC2=$(vppctl show interface tag pg0 2>/dev/null | tr -d '\r'; vppctl show interface pg0 2>&1 | tr -d '\r')
CALLS2=$(wc -l < /tmp/vat2-calls)
echo "  vat2 started: $CALLS2"

echo
echo "=========== 3. the VTY there, with the socket gone ==========="
: > /tmp/vat2-calls
T0=$(date +%s%N)
OUT3=$(stranger env VAT2=/tmp/vat2-spy PRISMA_API_SOCKET=/run/vpp/absent.sock \
  $HX -c configure -c "interface pg0" -c "description no-socket" -c exit \
  -c commit 2>&1)
MS3=$(( ($(date +%s%N) - T0) / 1000000 ))
printf '%s\n' "$OUT3" | sed 's/^/  /' | tail -6
CALLS3=$(wc -l < /tmp/vat2-calls)
echo "  vat2 started: $CALLS3, in ${MS3} ms"

echo
echo "=========== 4. the control: the VTY here, with the socket gone ==========="
: > /tmp/vat2-calls
OUT4=$(env VAT2=/tmp/vat2-spy PRISMA_API_SOCKET=/run/vpp/absent.sock \
  $HX -c configure -c "interface pg0" -c "description by-vat2" -c exit \
  -c commit 2>&1)
printf '%s\n' "$OUT4" | sed 's/^/  /' | tail -4
CALLS4=$(wc -l < /tmp/vat2-calls)
echo "  vat2 started: $CALLS4"
T0=$(date +%s%N); vppctl show version >/dev/null 2>&1; VMS=$(( ($(date +%s%N) - T0) / 1000000 ))

echo; echo "=========== VERDICT ==========="
expect "1. VPP reaped a vat2 from another PID namespace as dead" \
  test "$REAPED_BEFORE" -gt 0
expect "   while it was alive" test "$ALIVE_AT_REAP" = yes
expect "2. the VTY there committed over the socket" \
  sh -c "printf '%s' \"\$1\" | grep -q over-the-socket" _ "$DESC2"
expect "   and started no vat2 (started $CALLS2)" test "$CALLS2" -eq 0
expect "3. with the socket gone the commit is refused, saying why" \
  sh -c "printf '%s' \"\$1\" | tr -s ' \n' '  ' | grep -q 'another PID namespace'" _ "$OUT3"
expect "   and started no vat2 (started $CALLS3)" test "$CALLS3" -eq 0
expect "   within a few seconds (${MS3} ms)" test "$MS3" -lt 15000
expect "4. here, with the socket gone, vat2 still answers (started $CALLS4)" \
  test "$CALLS4" -gt 0
expect "   and the commit went through it" \
  sh -c "! printf '%s' \"\$1\" | grep -qi 'not sent\|failed\|refused'" _ "$OUT4"
expect "no client reaped after step 1 ($(reaped) against $REAPED_BEFORE)" \
  test "$(reaped)" -eq "$REAPED_BEFORE"
expect "and the dataplane answers its CLI at once (${VMS} ms)" test "$VMS" -lt 2000
verdict
