#!/bin/sh
# OFF-RED-AT-LEAST: 12
# BGP FlowSpec for IPv6 (RFC 8956) enforced in the dataplane (#730): a peer
# announces rules over an IPv6 session, and the box drops, limits and marks the
# packets they describe and only those.
#
#   sh tools/lab.sh flowspec-v6        -> LAB PASSED
#   sh tools/lab.sh flowspec-v6 off    -> LAB FAILED: no `flowspec peer`
#
#   netns b     the Prisma box, as in lab/flowspec.sh
#     host-b-s  2001:db8:10::1/64 <-> ns src, the attacker
#     host-b-d  2001:db8:20::1/64 <-> ns dst 2001:db8:20::2, the victim
#     b-c       2001:db8:0::1/64, a kernel veth to ns peer, where ExaBGP is
#
# EVERY PACKET IS BUILT BY HAND and put on the wire with the field a rule reads
# set to what it names or to the value beside it: a traffic class, a flow label,
# a fragment header. Five are sent and the victim's card counts what arrives.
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
  vb create host-interface name b-s hw-addr 02:00:00:00:0b:01 >/dev/null
  vb create host-interface name b-d hw-addr 02:00:00:00:0b:02 >/dev/null
  vb set interface state host-b-s up
  vb set interface state host-b-d up
}
FRR_DAEMONS="zebra mgmtd staticd bgpd"
start_frr_box() {
  _ns=b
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
cat > /usr/local/bin/vppctl-b <<'XEOF'
#!/bin/sh
exec vppctl -s /run/vpp/b/cli.sock "$@"
XEOF
cat > /usr/local/bin/vat2-b <<'XEOF'
#!/bin/sh
exec vat2 -s hxb "$@"
XEOF
cat > /usr/local/bin/vtysh-b <<'XEOF'
#!/bin/sh
exec vtysh -N b "$@"
XEOF
cat > /usr/local/bin/frr-reload-b.py <<'XEOF'
import runpy, sys
sys.argv = ["/usr/lib/frr/frr-reload.py", "--pathspace", "b"] + sys.argv[1:]
runpy.run_path("/usr/lib/frr/frr-reload.py", run_name="__main__")
XEOF
chmod +x /usr/local/bin/vppctl-b /usr/local/bin/vat2-b /usr/local/bin/vtysh-b
E=/etc/prisma-routing/b
R=/run/prisma-routing/b
mkdir -p "$E/rollback" "$R" /var/log/prisma-routing/b
BOXENV="VPPCTL=/usr/local/bin/vppctl-b VAT2=/usr/local/bin/vat2-b
 PRISMA_API_SEGMENT=/dev/shm/hxb-global_vm PRISMA_API_SOCKET=/run/vpp/b/api.sock
 PRISMA_STATS_SOCKET=/run/vpp/b/stats.sock
 VTYSH=/usr/local/bin/vtysh-b FRR_RELOAD=/usr/local/bin/frr-reload-b.py
 PRISMA_CONFIG=$E/prisma-routing.conf PRISMA_ROLLBACK=$E/rollback
 PRISMA_CONFIRM=$E/confirm-pending PRISMA_CONFIG_STATE=$E/config-state
 PRISMA_STATIC_DESC=$E/static-route-descriptions
 PRISMA_LIST_DESC=$E/prefix-list-descriptions
 PRISMA_PEER_CONFIG=$E/peer.conf PRISMA_POLICY_PATH=$E/policy-options
 PRISMA_CONFIG_PENDING=$R/config-pending.json
 PRISMA_FLOWSPEC_CONFIG=$E/flowspec.json PRISMA_FLOWSPEC_STATE=$R/flowspec.json
 PRISMA_EVENTS_DIR=/var/log/prisma-routing/b
 PRISMA_EVENTS=/var/log/prisma-routing/b/events.log
 PRISMA_DOORS=$R/no-doors.sock"
# shellcheck disable=SC2086
hx() { ip netns exec b env $BOXENV python3 /src/src/prismash/prismash.py "$@"; }
type_at() {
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
typed() { _f=$(mktemp); printf '%s\n' "$@" > "$_f"; type_at "$_f"; rm -f "$_f"; }

# ------------------------------------------------------------ the wires
for x in b src dst peer; do ip netns add "$x"; ip netns exec "$x" ip link set lo up; done
mkveth() {  # <box side> <other ns> <other side>
  ip link add "$1" type veth peer name "$3"
  ip link set "$1" netns b; ip link set "$3" netns "$2"
  ip netns exec b ip link set "$1" up
  ip netns exec "$2" ip link set "$3" up
}
mkveth b-s src s-b
mkveth b-d dst d-b
mkveth b-c peer c-b
ip netns exec dst ip -6 addr add 2001:db8:20::2/64 dev d-b nodad
ip netns exec b ip -6 addr add 2001:db8::1/64 dev b-c nodad
ip netns exec peer ip -6 addr add 2001:db8::2/64 dev c-b nodad
start_vpp
start_frr_box
echo "  VPP $(dpkg-query -W -f='${Version}' vpp), FRR $(dpkg-query -W -f='${Version}' frr)"

# ------------------------------------------------------------ the probe
cat > /tmp/v6.py <<'PY'
"""v6.py send|count <mark> [proto=] [dport=] [dscp=] [flow=] [size=] [frag=off,more] [dst=]"""
import ipaddress, socket, struct, sys, time
MARK = b"PROBE" + sys.argv[2].encode().ljust(11, b".")
if sys.argv[1] == "count":
    s = socket.socket(socket.AF_PACKET, socket.SOCK_RAW, socket.htons(0x86DD))
    s.bind(("d-b", 0)); s.settimeout(0.3)
    n, dscp, end = 0, set(), time.time() + 2.2
    while time.time() < end:
        try:
            p, who = s.recvfrom(4000)
        except OSError:
            continue
        if who[2] != socket.PACKET_OUTGOING and MARK in p:
            n += 1
            dscp.add((int.from_bytes(p[14:16], "big") >> 6) & 63)
    print(n, ",".join(map(str, sorted(dscp))) or "-")
    sys.exit()
a = dict(x.split("=") for x in sys.argv[3:])
proto = int(a.get("proto", 17))
l4 = struct.pack("!HHHH", 4000, int(a.get("dport", 7000)), 0, 0) + bytes(12)
ext, nxt = b"", proto
if "frag" in a:
    off, more = map(int, a["frag"].split(","))
    ext, nxt = struct.pack("!BBHI", proto, 0, off << 3 | more, 7), 44
body = (ext + l4 + MARK).ljust(int(a.get("size", 0)) - 40, b"x")
head = struct.pack("!IHBB", 6 << 28 | int(a.get("dscp", 0)) << 22 | int(a.get("flow", 0)),
                   len(body), nxt, 64)
frame = bytes.fromhex("020000000b01020000000a02") + b"\x86\xdd" + head \
    + ipaddress.ip_address("2001:db8:10::2").packed \
    + ipaddress.ip_address(a.get("dst", "2001:db8:20::2")).packed + body
s = socket.socket(socket.AF_PACKET, socket.SOCK_RAW)
s.bind(("s-b", 0))
for _ in range(5):
    s.send(frame); time.sleep(0.05)
PY
got() {  # <mark> <what>...: how many of 5 arrived, and with what DSCP
  ip netns exec dst python3 /tmp/v6.py count "$1" > /tmp/v6.out 2>&1 & _r=$!
  sleep 0.5; ip netns exec src python3 /tmp/v6.py send "$@"; wait $_r; cat /tmp/v6.out
}
N=0
passes() {  # <text> <what>...
  _t=$1; shift; N=$((N + 1)); _g=$(got "p$N" "$@")
  expect "$_t: passes ($_g)" test "${_g%% *}" -eq 5
}
ruled() {  # the same, for what a rule names
  _t=$1; shift; N=$((N + 1)); _g=$(got "p$N" "$@")
  if [ "$WANT" = drop ]; then expect "$_t: dropped ($_g)" test "${_g%% *}" = 0
  else expect "$_t: not enforced, passes ($_g)" test "${_g%% *}" -eq 5; fi
}
all_probes() {
  WANT=$1
  ruled  "0 the ACL's: udp dport 5300"              dport=5300
  passes "0 near miss: udp dport 5301"              dport=5301
  ruled  "A DSCP 46"                                dscp=46
  ruled  "A DSCP 46, tcp"                           dscp=46 proto=6
  passes "A near miss: DSCP 45"                     dscp=45
  ruled  "B flow label 4660"                        flow=4660
  passes "B near miss: flow label 4661"             flow=4661
  ruled  "C 1000 bytes"                             size=1000
  passes "C near miss: 999 bytes"                   size=999
  ruled  "D port 5900 and no protocol, udp"         dport=5900 size=200
  ruled  "D the same, tcp"                          dport=5900 size=200 proto=6
  ruled  "D the same, its first fragment"           dport=5900 size=200 frag=0,1
  passes "D near miss: ESP with 5900 in that place" dport=5900 size=200 proto=50
  passes "D near miss: a later fragment, tcp"       dport=5900 size=200 proto=6 frag=20,1
  ruled  "E a later fragment, udp"                  frag=20,1
  ruled  "E the last fragment, udp"                 frag=40,0
  passes "E near miss: the first fragment"          frag=0,1
  passes "E near miss: not a fragment"              dport=7001
  N=$((N + 1)); _f=$(got "p$N" dport=5500 size=900)
  N=$((N + 1)); _k=$(got "p$N" dport=5800)
  if [ "$WANT" = drop ]; then
    expect "F 1000 B/s: the burst passes and the rest does not ($_f)" test "${_f%% *}" -ge 1 -a "${_f%% *}" -le 4
    expect "K marked 46 ($_k)" test "$_k" = "5 46"
  else
    expect "F not limited ($_f)" test "${_f%% *}" -eq 5
    expect "K not marked ($_k)" test "$_k" = "5 0"
  fi
}

# ------------------------------------------------------------ the box
cat > /tmp/cfg-b <<'XEOF'
interface host-b-s
ipv6 address 2001:db8:10::1/64
exit
interface host-b-d
ipv6 address 2001:db8:20::1/64
exit
router bgp 65001
bgp router-id 10.0.0.1
no bgp ebgp-requires-policy
no bgp default ipv4-unicast
neighbor 2001:db8::2 remote-as 65002
address-family ipv6 unicast
neighbor 2001:db8::2 activate
exit
address-family ipv6 flowspec
neighbor 2001:db8::2 activate
exit
exit
XEOF
OUT=$(type_at /tmp/cfg-b); printf '%s\n' "$OUT" | tail -4 | sed 's/^/  b: /'
expect_in "the box commits its IPv6 interfaces and session" "commit complete" "$OUT"
cat > /tmp/exa.conf <<'XEOF'
neighbor 2001:db8::1 {
    router-id 10.0.0.2; local-address 2001:db8::2; local-as 65002; peer-as 65001;
    family { ipv6 unicast; ipv6 flow; }
    static { route 2001:db8:20::/64 next-hop 2001:db8::2; route 2001:db8::/64 next-hop 2001:db8::2; }
    flow {
        route Z { match { destination 2001:db8:20::/64/0; next-header udp; destination-port =5300; } then { discard; } }
        route A { match { destination 2001:db8:20::/64/0; traffic-class =46; } then { discard; } }
        route B { match { destination 2001:db8:20::/64/0; flow-label =4660; } then { discard; } }
        route C { match { destination 2001:db8:20::/64/0; packet-length >=1000; } then { discard; } }
        route D { match { destination 2001:db8:20::/64/0; destination-port =5900; packet-length >=100; } then { discard; } }
        route E { match { destination 2001:db8:20::/64/0; next-header udp; fragment is-fragment; } then { discard; } }
        route F { match { destination 2001:db8:20::/64/0; next-header udp; destination-port =5500; } then { rate-limit 1000; } }
        route K { match { destination 2001:db8:20::/64/0; next-header udp; destination-port =5800; } then { mark 46; } }
        route G { match { destination 2001:db8:20::1/128/0; traffic-class =10; } then { discard; } }
    }
}
XEOF
ip netns exec peer env exabgp.daemon.daemonize=false exabgp.log.destination=/tmp/exabgp.log \
  exabgp /tmp/exa.conf > /tmp/exa.out 2>&1 &
_n=0
until [ "$(hx -c "show flowspec" 2>/dev/null | grep -c '^2001:db8::2')" -ge 9 ] || [ "$_n" -ge 60 ]; do sleep 1; _n=$((_n + 1)); done
SHOW=$(hx -c "show flowspec" 2>&1); printf '%s\n' "$SHOW" | head -24 | sed 's/^/  show: /'
[ "$(printf '%s\n' "$SHOW" | grep -c '^2001:db8::2')" -ge 9 ] || tail -25 /tmp/exabgp.log /tmp/exa.out
expect "bgpd holds the nine rules" test "$(printf '%s\n' "$SHOW" | grep -c '^2001:db8::2')" -ge 9

echo
echo "=========== before the peer is accepted: everything passes ==========="
got warm dport=7002 > /dev/null     # the first one waits for the neighbour
all_probes pass

echo
echo "=========== the peer accepted ==========="
if [ "$MODE" != off ]; then
  OUT=$(typed "flowspec interface host-b-s" "flowspec peer 2001:db8::2")
  printf '%s\n' "$OUT" | tail -2 | sed 's/^/  b: /'
  expect_in "the box commits flowspec" "commit complete" "$OUT"
fi
ip netns exec b env $BOXENV python3 /src/src/prismash/prismash.py --watch-events > /tmp/watch-b.log 2>&1 &
_n=0
until [ "$(hx -c "show flowspec" 2>/dev/null | grep -c '^2001.* enforced ')" -ge 8 ] || [ "$_n" -ge 40 ]; do sleep 2; _n=$((_n + 1)); done
SHOW=$(hx -c "show flowspec" 2>&1); printf '%s\n' "$SHOW" | head -40 | sed 's/^/  show: /'
all_probes drop
expect_in "the rule for this box's own address is refused by name" "is this box's own address" "$SHOW"
_o=$(ip netns exec dst ping -6 -c 3 -i 0.3 -W 1 -Q 0xb8 2001:db8:20::1 2>/dev/null | grep -oE '[0-9]+ received')
expect "this box answers with DSCP 46 at its address in the attacked prefix ($_o)" test "${_o%% *}" -ge 1
vb show policer | head -4 | sed 's/^/  vpp: /'; head -c 600 /tmp/watch-b.log | sed 's/^/  watch: /'

if [ "$MODE" != off ]; then
  echo
  echo "=========== no longer accepted: everything passes again ==========="
  typed "no flowspec interface host-b-s" "no flowspec peer 2001:db8::2" | tail -1 | sed 's/^/  b: /'
  _n=0; until ! vb show policer | grep -q "fv" || [ "$_n" -ge 30 ]; do sleep 2; _n=$((_n + 1)); done
  all_probes pass
  expect "and no policer of its own is left" test "$(vb show policer | grep -c fv)" = 0
fi
verdict
