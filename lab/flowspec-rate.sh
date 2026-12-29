#!/bin/sh
# OFF-RED-AT-LEAST: 2
# A FlowSpec rate is one rate for every worker (#759).
#
#   sh tools/lab.sh flowspec-rate        -> LAB PASSED, about five minutes
#   sh tools/lab.sh flowspec-rate off    -> LAB FAILED: VPP's own classifier
#
# 1, 2 and 4 workers, a packet generator on each, all of them on one rule. The
# policer and the chain are what flowspec.py and flowclass.py make on a box
# (police_config, build, swap); only the traffic is made here. OFF attaches the
# same chain to VPP's ip4-policer-classify, which meters without a lock: exact
# with one worker, and up to nine times the rate with more.
MODE=${1:-on}
set -u
. /src/lab/lib.sh
. /src/lab/verdict.sh
mkdir -p /run/vpp /vpp_plugins
(cd /src/.build-vpp && ninja >/dev/null 2>&1) || {
  mkdir -p /src/.build-vpp && cd /src/.build-vpp && cmake -G Ninja /src >/dev/null && ninja >/dev/null
}
cd /src
v() { vppctl "$@" | tr -d '\r'; }
cat > /tmp/rate.py <<'PY'
"""rate.py <workers> <on|off>: a line `<name> <offered> <passed>` in Mb/s each."""
import ipaddress, re, subprocess, sys, time
sys.path.insert(0, "/src/src/prismash")
import flowclass, flowspec, vppapi
N, OFF, SIZE = int(sys.argv[1]), sys.argv[2] == "off", 256
api = vppapi.client()


def v(*a):
    return subprocess.run(["vppctl", *a], capture_output=True, text=True).stdout.replace("\r", "")


def packets(name, way):
    m = re.search(way + r" packets\s+(\d+)", v("show", "interface", name))
    return int(m[1]) if m else 0


mac = [re.search(r"((?:[0-9a-f]{2}:){5}[0-9a-f]{2})", v("show", "hardware-interfaces", f"pg{i}"))[1]
       for i in range(N)]
RATES, items = (10, 1000), []
for k, mbit in enumerate(RATES):
    r = api.call("policer_add", {"name": f"fs1-{k}",
                                 "infos": flowspec.police_config("rate", mbit * 125000)})
    m, w = bytearray(48), bytearray(48)
    m[30:34], w[30:34] = b"\xff" * 4, ipaddress.ip_address(f"10.20.0.{k + 1}").packed
    items.append(flowclass.item(m.hex(), w.hex(), r.fields["policer_index"]))
head, _, why = flowclass.build(api, items)
sws = [api.interface_index(f"pg{i}") for i in range(N)]
if OFF:
    # VPP's own, by its CLI: the product no longer has its message.
    why = "".join(v("set", "policer", "classify", "interface", f"pg{i}", "ip4-table", str(head))
                  for i in range(N)).strip()
    ok = not why
else:
    ok, why = flowclass.swap(api, head, sws, None, [], flowclass.POLICER)
    ok = ok and all(flowclass.attached(api, sw, flowclass.POLICER) == head for sw in sws)
print("attached", int(ok), why)
L3 = SIZE - 14
# (name, destination, offered): each rate under three times itself, below
# itself, and a destination no rule names.
for name, dst, mbit in (("10", 1, 30), ("1000", 2, 3000), ("under", 2, 500), ("other", 9, 300)):
    for i in range(N):
        v("packet-generator", "new", f"name s{i} limit 0 rate {int(mbit * 1e6 / 8 / L3 / N)} size {SIZE}-{SIZE} "
          f"worker {i} interface pg{i} node ethernet-input data {{ IP4: 02:00:00:00:00:99 -> {mac[i]} "
          f"UDP: 10.{50 + i}.0.2 -> 10.20.0.{dst} UDP: 1000 -> 2000 incrementing 8 }}")
    v("packet-generator", "enable-stream")
    time.sleep(1.5)                      # past the burst
    a, oa, ta = packets("pg9", "tx"), sum(packets(f"pg{i}", "rx") for i in range(N)), time.time()
    time.sleep(4)
    b, ob, tb = packets("pg9", "tx"), sum(packets(f"pg{i}", "rx") for i in range(N)), time.time()
    v("packet-generator", "disable-stream")
    f = L3 * 8 / (tb - ta) / 1e6
    print(name, round((ob - oa) * f, 1), round((b - a) * f, 1))
    for i in range(N):
        v("packet-generator", "delete", f"s{i}")
if not OFF:
    v("delete", "packet-generator", "interface", f"pg{N - 1}")
    print("gone", flowclass.attached(api, sws[-1], flowclass.POLICER))
PY
within() {  # <what> <passed> <wanted>: within 5 per cent
  expect "$1 (passed $2 Mb/s of $3)" awk "BEGIN { exit !($2 >= $3 * 0.95 && $2 <= $3 * 1.05) }"
}
for W in 1 2 4; do
  echo "=========== $W worker(s) ==========="
  # The number of workers is this lab's subject, not the caller's request.
  vpp -c "$(LAB_WORKER_COUNT=$W startup_conf lcp workers)" > /tmp/vpp.log 2>&1 & VPPPID=$!
  wait_vpp /tmp/vpp.log || exit 1
  use_binary_api
  v create packet-generator interface pg9 >/dev/null; v set interface state pg9 up
  v set interface ip address pg9 10.9.0.1/24; v set ip neighbor pg9 10.9.0.2 02:00:00:00:09:02
  v ip route add 10.20.0.0/16 via 10.9.0.2 pg9
  i=0; while [ $i -lt "$W" ]; do
    v create packet-generator interface pg$i >/dev/null; v set interface state pg$i up
    v set interface ip address pg$i 10.$((50 + i)).0.1/24; i=$((i + 1))
  done
  expect "the dataplane has $W worker(s)" test "$(v show threads | grep -c vpp_wk)" = "$W"
  OUT=$(python3 /tmp/rate.py "$W" "$MODE" 2>&1); echo "$OUT" | sed 's/^/  /'
  got() { _p=$(echo "$OUT" | awk -v n="$1" -v f="$2" '$1 == n { print $f }'); echo "${_p:-0}"; }
  expect "the chain is on every interface" test "$(got attached 2)" = 1
  within "10 Mb/s, three times it offered" "$(got 10 3)" 10
  within "1 Gb/s, three times it offered" "$(got 1000 3)" 1000
  within "under its rate, all of it passes" "$(got under 3)" "$(got under 2)"
  within "a destination no rule names is not metered" "$(got other 3)" "$(got other 2)"
  [ "$MODE" = off ] || expect "an interface that goes takes its table with it" test "$(got gone 2)" = None
  kill $VPPPID; wait $VPPPID 2>/dev/null; sleep 1
done
verdict
