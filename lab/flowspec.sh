#!/bin/sh
# OFF-RED-AT-LEAST: 14
# BGP FlowSpec enforced in the dataplane (#730, stage 2): a peer announces
# rules, the box drops the matching traffic and only that.
#
#   sh tools/lab.sh flowspec        -> LAB PASSED
#   sh tools/lab.sh flowspec off    -> LAB FAILED: no `flowspec peer`
#
#   netns b     the Prisma box: VPP, FRR (zebra mgmtd staticd bgpd), the
#               host's watcher (`prismash --watch-events`)
#     host-b-s  10.10.0.1/24 <-> ns src  10.10.0.2 (and .99)    the attacker
#     host-b-d  10.20.0.1/24 <-> ns dst  10.20.0.2              the victim
#     b-c       10.0.0.1/24, a kernel veth to ns peer 10.0.0.2, where ExaBGP
#               announces the rules (not VPP's: BGP is the box's own)
#
#   A udp dport 5300  B tcp dport 8080  C udp port 5400 (source or destination)
#   D source 10.10.0.99  E icmp type 8   -> dropped, and nothing else
#   F rate-limit 1000  K mark 46  P length >= 1400 (any protocol) -> policer / classifier
#   V redirect to a VRF whose route goes to ns scrub, which holds 10.20.0.2 too
#   H two port operands -> refused by name, traffic passes
#   G destination = the box's own address  -> refused, never installed
#
# What is asserted is TRAFFIC, not the table: a datagram, a SYN and an echo
# sent from the attacker, counted at the victim, before the peer is accepted
# (everything passes), after it (the rules' traffic does not and the near
# misses do), and after the peer goes away (everything passes again).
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
  vb create host-interface name b-r hw-addr 02:00:00:00:0b:03 >/dev/null
  vb set interface state host-b-s up
  vb set interface state host-b-d up
  vb set interface state host-b-r up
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
for x in b src dst peer scrub; do ip netns add "$x"; ip netns exec "$x" ip link set lo up; done
mkveth() {  # <box side> <other ns> <other side>
  ip link add "$1" type veth peer name "$3"
  ip link set "$1" netns b; ip link set "$3" netns "$2"
  ip netns exec b ip link set "$1" up
  ip netns exec "$2" ip link set "$3" up
}
mkveth b-s src s-b
mkveth b-d dst d-b
mkveth b-c peer c-b
mkveth b-r scrub r-b
ip netns exec scrub ip addr add 10.30.0.2/24 dev r-b
ip netns exec scrub ip addr add 10.20.0.2/32 dev lo
ip netns exec src ip addr add 10.10.0.2/24 dev s-b
ip netns exec src ip addr add 10.10.0.99/24 dev s-b
ip netns exec src ip route add default via 10.10.0.1
ip netns exec dst ip addr add 10.20.0.2/24 dev d-b
ip netns exec dst ip route add default via 10.20.0.1
ip netns exec b ip addr add 10.0.0.1/24 dev b-c
ip netns exec peer ip addr add 10.0.0.2/24 dev c-b
# Checksums a veth leaves to an offload that never runs (lab/sdwan-steer.sh).
for pair in "src s-b" "dst d-b" "scrub r-b" "b b-s" "b b-d" "b b-r"; do
  set -- $pair
  ip netns exec "$1" python3 - "$2" <<'PY'
import array, fcntl, socket, struct, sys
ev = array.array("I", [0x17, 0])
fcntl.ioctl(socket.socket(), 0x8946,
            struct.pack("16sP", sys.argv[1].encode(), ev.buffer_info()[0]))
PY
done
start_vpp
start_frr_box
# The VTY gives each interface a pair in the host, and the pair answers ARP
# with a MAC of its own, which VPP then drops ("l3 mac mismatch": measured in
# a first run of this lab, every frame the attacker sent). A permanent entry
# aimed at the interface's own MAC is what a router's neighbour would learn.
ip netns exec src ip neigh replace 10.10.0.1 lladdr 02:00:00:00:0b:01 dev s-b nud permanent
ip netns exec dst ip neigh replace 10.20.0.1 lladdr 02:00:00:00:0b:02 dev d-b nud permanent
ip netns exec scrub ip neigh replace 10.30.0.1 lladdr 02:00:00:00:0b:03 dev r-b nud permanent
echo "  VPP $(dpkg-query -W -f='${Version}' vpp), FRR $(dpkg-query -W -f='${Version}' frr)"

# ------------------------------------------------------------ the probes
cat > /tmp/udprecv.py <<'PY'
import socket, sys
s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
s.bind(("10.20.0.2", int(sys.argv[1]))); s.settimeout(2.5)
n = 0
try:
    while True:
        s.recv(2000); n += 1
except OSError:
    pass
print(n)
PY
cat > /tmp/udptos.py <<'PY'
import socket, sys
s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
s.setsockopt(socket.IPPROTO_IP, socket.IP_RECVTOS, 1)
s.bind(("10.20.0.2", int(sys.argv[1]))); s.settimeout(2.5)
dscp = []
try:
    while True:
        _, anc, _, _ = s.recvmsg(2000, 64)
        for lvl, typ, data in anc:
            if lvl == socket.IPPROTO_IP and typ == socket.IP_TOS:
                dscp.append(data[0] >> 2)
except OSError:
    pass
print(" ".join(str(d) for d in dscp) if dscp else "none")
PY
cat > /tmp/udpsend.py <<'PY'
import socket, sys, time
s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
src, sport = sys.argv[2], int(sys.argv[3])
size = int(sys.argv[4]) if len(sys.argv) > 4 else 64
tos = int(sys.argv[5]) if len(sys.argv) > 5 else 0
s.setsockopt(socket.IPPROTO_IP, socket.IP_TOS, tos)
s.setsockopt(socket.IPPROTO_IP, 10, 0)   # IP_MTU_DISCOVER: don't: fragment
s.bind((src, sport))
for _ in range(5):
    s.sendto(b"x" * size, ("10.20.0.2", int(sys.argv[1]))); time.sleep(0.1)
PY
cat > /tmp/tcpserve.py <<'PY'
import socket, threading
def serve(p):
    s = socket.socket(); s.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    s.bind(("10.20.0.2", p)); s.listen(8)
    while True:
        c, _ = s.accept(); c.close()
for p in (8080, 8081, 5300):
    threading.Thread(target=serve, args=(p,), daemon=True).start()
threading.Event().wait()
PY
cat > /tmp/tcpconn.py <<'PY'
import socket, sys
s = socket.socket(); s.settimeout(2.5)
try:
    s.bind((sys.argv[2], 0)); s.connect(("10.20.0.2", int(sys.argv[1]))); print(1)
except OSError:
    print(0)
PY
ip netns exec dst python3 /tmp/tcpserve.py > /dev/null 2>&1 &
cat > /tmp/watch.py <<'PY'
# What reaches the victim's card: `frags <dport>` prints first/later fragments
# to it, `raw <protocol>` the packets of a protocol.
import socket, sys, time
s = socket.socket(socket.AF_PACKET, socket.SOCK_RAW, socket.htons(0x0800))
s.bind(("d-b", 0)); s.settimeout(0.5)
first, later, raw, ids, end = 0, 0, 0, set(), time.time() + 2.5
while time.time() < end:
    try:
        p, who = s.recvfrom(4000)
    except OSError:
        continue
    if who[2] == socket.PACKET_OUTGOING or p[30:34] != bytes([10, 20, 0, 2]):
        continue
    fo = int.from_bytes(p[20:22], "big")
    if sys.argv[1] == "raw":
        raw += p[23] == int(sys.argv[2])
    elif p[23] == 17 and fo & 0x3FFF:
        if fo & 0x1FFF:
            later += 1
        else:
            first += int.from_bytes(p[36:38], "big") == int(sys.argv[2])
print(raw if sys.argv[1] == "raw" else f"{first}/{later}")
PY
cat > /tmp/rawsend.py <<'PY'
import socket, sys, time
s = socket.socket(socket.AF_INET, socket.SOCK_RAW, int(sys.argv[1]))
s.bind(("10.10.0.2", 0))
port = int(sys.argv[2]).to_bytes(2, "big")
for _ in range(5):
    s.sendto(port + port + b"x" * 200, ("10.20.0.2", 0)); time.sleep(0.1)
PY
frags_got() {  # <dport>: first/later fragments of 5 datagrams of 1200 bytes
  # In pieces of 900: at 1500 the first one is rule L's (length >= 1000).
  ip netns exec src ip route replace default via 10.10.0.1 mtu lock 900
  ip netns exec dst python3 /tmp/watch.py frags "$1" > /tmp/frag.out 2>&1 &
  _r=$!; sleep 0.5
  ip netns exec src python3 /tmp/udpsend.py "$1" 10.10.0.2 0 1200
  wait $_r; cat /tmp/frag.out
  ip netns exec src ip route replace default via 10.10.0.1
}
raw_got() {  # <protocol> <number where a port would be>: packets of 5
  ip netns exec dst python3 /tmp/watch.py raw "$1" > /tmp/raw.out 2>&1 &
  _r=$!; sleep 0.5
  ip netns exec src python3 /tmp/rawsend.py "$1" "$2"
  wait $_r; cat /tmp/raw.out
}
scrub_got() {  # <dport>: datagrams of 5 that ns scrub got for the victim's address
  ip netns exec scrub python3 /tmp/udprecv.py "$1" > /tmp/scrub.out 2>&1 &
  _r=$!; sleep 0.5
  ip netns exec src python3 /tmp/udpsend.py "$1" 10.10.0.2 0 64 0
  wait $_r; cat /tmp/scrub.out
}
udp_got() {  # <dport> [source address] [source port] [size] [tos]: datagrams the victim got of 5
  ip netns exec dst python3 /tmp/udprecv.py "$1" > /tmp/udp.out 2>&1 &
  _r=$!; sleep 0.5
  ip netns exec src python3 /tmp/udpsend.py "$1" "${2:-10.10.0.2}" "${3:-0}" "${4:-64}" "${5:-0}"
  wait $_r; cat /tmp/udp.out
}
tcp_got() { ip netns exec src python3 /tmp/tcpconn.py "$1" "${2:-10.10.0.2}"; }
udp_dscp() {  # <dport>: the DSCP of each datagram the victim got (sent with DSCP 0)
  ip netns exec dst python3 /tmp/udptos.py "$1" > /tmp/udp.out 2>&1 &
  _r=$!; sleep 0.5
  ip netns exec src python3 /tmp/udpsend.py "$1" 10.10.0.2 0 64 0
  wait $_r; cat /tmp/udp.out
}
ping_size() {  # <address> <payload size>: echoes answered of 2
  ip netns exec src ping -c 2 -W 1 -s "$2" "$1" 2>/dev/null | awk '/packets transmitted/ {print $4}'
}
ping_got() {
  ip netns exec src ping -c 3 -W 1 -I "${1:-10.10.0.2}" 10.20.0.2 2>/dev/null \
    | awk '/packets transmitted/ {print $4}'
}
passes() { expect "$1" test "$2" -ge 1; }
dropped() { expect "$1" test "$2" -eq 0; }
all_probes() {  # <phase>: the near misses pass; the rules' traffic does what $2 says
  _want=$1
  _chk=passes; [ "$_want" = drop ] && _chk=dropped
  $_chk "A: udp dport 5300" "$(udp_got 5300)"
  passes "A near miss: udp dport 5301" "$(udp_got 5301)"
  passes "A near miss: tcp dport 5300 (A is udp)" "$(tcp_got 5300)"
  $_chk "B: tcp dport 8080" "$(tcp_got 8080)"
  passes "B near miss: tcp dport 8081" "$(tcp_got 8081)"
  $_chk "C: udp to port 5400" "$(udp_got 5400)"
  $_chk "C: udp from source port 5400" "$(udp_got 5499 10.10.0.2 5400)"
  passes "C near miss: udp 5401" "$(udp_got 5401)"
  $_chk "D: source 10.10.0.99" "$(udp_got 5301 10.10.0.99)"
  passes "D near miss: source 10.10.0.2" "$(udp_got 5301 10.10.0.2)"
  $_chk "E: icmp echo" "$(ping_got)"
  $_chk "L: packet length >= 1000 (payload 1200)" "$(udp_got 5701 10.10.0.2 0 1200)"
  passes "L near miss: payload 800" "$(udp_got 5701 10.10.0.2 0 800)"
  $_chk "Q: DSCP 46" "$(udp_got 5702 10.10.0.2 0 64 184)"
  passes "Q near miss: DSCP 40" "$(udp_got 5702 10.10.0.2 0 64 160)"
  passes "Q near miss: DSCP 0" "$(udp_got 5702 10.10.0.2 0 64 0)"
  $_chk "R: fragments (payload 2000)" "$(udp_got 5703 10.10.0.2 0 2000)"
  # is-fragment is every fragment but the first (RFC 8955, 4.2.2.12).
  _fr=$(frags_got 5703)
  if [ "$_want" = drop ]; then
    expect "R: the first fragments pass and the later ones do not (first/later: $_fr)" test "$_fr" = "5/0"
  else
    expect "R not enforced: first and later fragments both arrive ($_fr)" test "$_fr" = "5/5"
  fi
  $_chk "Y: port 5900 and no protocol, by udp (payload 200)" "$(udp_got 5900 10.10.0.2 0 200)"
  passes "Y near miss: protocol 253 with 5900 where a port would be" "$(raw_got 253 5900)"
  passes "R near miss: not fragmented" "$(udp_got 5703 10.10.0.2 0 100)"
  if [ "$_want" = drop ]; then
    _f=$(udp_got 5500 10.10.0.2 0 900)
    expect "F: rate 1000 B/s lets the burst through and drops the rest (got $_f of 5)" test "$_f" -ge 1 -a "$_f" -le 4
    dscp=$(udp_dscp 5800)
    expect_in "K: marking 46 reaches the victim marked ($dscp)" "46" "$dscp"
    dropped "P: packet length >= 1400, any protocol (ping 10.20.0.2, 1400 bytes)" "$(ping_size 10.20.0.2 1400)"
  else
    passes "F unmetered: 5 of 5" "$(udp_got 5500 10.10.0.2 0 900)"
    expect_in "K unmarked: DSCP 0" "0" "$(udp_dscp 5800)"
    passes "P not applied: ping 10.20.0.2, 1400 bytes" "$(ping_size 10.20.0.2 1400)"
  fi
  passes "F near miss: udp 5501 is not limited" "$(udp_got 5501 10.10.0.2 0 900)"
  passes "P: the box's own address (10.20.0.1) answers a 1400-byte ping" "$(ping_size 10.20.0.1 1400)"
  if [ "$_want" = drop ]; then
    expect "V: udp dport 6200 goes to the VRF's scrubber ($(scrub_got 6200) of 5)" test "$(cat /tmp/scrub.out)" -eq 5
    expect "V: and none to the victim" test "$(udp_got 6200)" -eq 0
    passes "V near miss: udp dport 6201 to the victim" "$(udp_got 6201)"
  else
    passes "V not enforced: udp dport 6200 reaches the victim" "$(udp_got 6200)"
  fi
  passes "H (two operands, refused): udp 5600 still passes" "$(udp_got 5600)"
}

# ------------------------------------------------------------ the VTY
cat > /tmp/cfg-b <<'XEOF'
interface host-b-s
ipv4 address 10.10.0.1/24
exit
interface host-b-d
ipv4 address 10.20.0.1/24
exit
interface host-b-r
vrf 10
ipv4 address 10.30.0.1/24
exit
vrf red table 10
router bgp 65001
bgp router-id 10.0.0.1
no bgp ebgp-requires-policy
no bgp default ipv4-unicast
neighbor 10.0.0.2 remote-as 65002
neighbor 10.0.0.3 remote-as 65003
address-family ipv4 unicast
neighbor 10.0.0.2 activate
exit
address-family ipv4 flowspec
neighbor 10.0.0.2 activate
neighbor 10.0.0.3 activate
exit
exit
router bgp 65001 vrf red
address-family ipv4 unicast
rt redirect import 65001:100
exit
exit
XEOF
echo
echo "=========== the configuration, typed at the VTY ($MODE) ==========="
CFG=$(type_at /tmp/cfg-b)
printf '%s\n' "$CFG" | tail -4 | sed 's/^/  b: /'
expect_in "the box commits it" "commit complete" "$CFG"
# the box's pass over the frames needs the pairs up
sleep 2
vb ip route add 10.20.0.0/24 table 10 via 10.30.0.2 host-b-r
cat > /tmp/exa.conf <<'XEOF'
neighbor 10.0.0.1 {
    router-id 10.0.0.2; local-address 10.0.0.2; local-as 65002; peer-as 65001;
    family { ipv4 unicast; ipv4 flow; }
    #ROUTES
    flow {
        route A { match { destination 10.20.0.0/24; protocol udp; destination-port =5300; } then { discard; } }
        route B { match { destination 10.20.0.0/24; protocol tcp; destination-port =8080; } then { discard; } }
        route C { match { destination 10.20.0.0/24; protocol udp; port =5400; } then { discard; } }
        route D { match { destination 10.20.0.0/24; source 10.10.0.99/32; } then { discard; } }
        route E { match { destination 10.20.0.0/24; protocol icmp; icmp-type =8; } then { discard; } }
        route F { match { destination 10.20.0.0/24; protocol udp; destination-port =5500; } then { rate-limit 1000; } }
        route K { match { destination 10.20.0.0/24; protocol udp; destination-port =5800; } then { mark 46; } }
        route P { match { destination 10.20.0.0/24; packet-length >=1400; } then { discard; } }
        route G { match { destination 10.0.0.1/32; } then { discard; } }
        route L { match { destination 10.20.0.0/24; protocol udp; packet-length >=1000; } then { discard; } }
        route Q { match { destination 10.20.0.0/24; protocol udp; dscp =46; } then { discard; } }
        route R { match { destination 10.20.0.0/24; protocol udp; fragment [ is-fragment ]; } then { discard; } }
        route Y { match { destination 10.20.0.0/24; destination-port =5900; packet-length >=100; } then { discard; } }
        route X { match { destination 10.20.0.0/24; protocol udp; destination-port =6100; } then { mark 10; } }
        route V { match { destination 10.20.0.0/24; protocol udp; destination-port =6200; } then { redirect 65001:100; } }
        route H { match { destination 10.20.0.0/24; protocol udp; destination-port [ =5600 =5601 ]; } then { discard; } }
    }
}
XEOF
# A second peer, which nobody accepts, says "discard" to the match X marks, and
# its path is bgpd's best (the lower router-id). Until 0.162.8 its action was
# enforced as 10.0.0.2's.
ip -n peer addr add 10.0.0.3/24 dev "$(ip -n peer -o -4 addr show | awk '/10.0.0.2\// {print $2}')"
cat > /tmp/exa3.conf <<'XEOF'
neighbor 10.0.0.1 {
    router-id 1.1.1.1; local-address 10.0.0.3; local-as 65003; peer-as 65001;
    family { ipv4 flow; }
    flow {
        route X { match { destination 10.20.0.0/24; protocol udp; destination-port =6100; } then { discard; } }
    }
}
XEOF
ip netns exec peer env exabgp.daemon.daemonize=false exabgp.log.destination=/tmp/exabgp3.log \
  exabgp /tmp/exa3.conf > /tmp/exa3.out 2>&1 &
EXA3=$!
ip netns exec peer env exabgp.daemon.daemonize=false exabgp.log.destination=/tmp/exabgp.log \
  exabgp /tmp/exa.conf > /tmp/exa.out 2>&1 &
EXA=$!
_n=0
until [ "$(hx -c "show flowspec" 2>/dev/null | grep -c '^10.0.0.2')" -ge 15 ] || [ "$_n" -ge 60 ]; do sleep 1; _n=$((_n + 1)); done
SHOW=$(hx -c "show flowspec" 2>&1)
printf '%s\n' "$SHOW" | head -30 | sed 's/^/  show: /'
expect_in "bgpd holds the fifteen rules" "10.0.0.2" "$SHOW"

echo
echo "=========== before the peer is accepted: nothing is dropped ==========="
all_probes pass
expect_in "the screen says none is enforced" "none of these is enforced" "$SHOW"

echo
echo "=========== the peer accepted ==========="
if [ "$MODE" != off ]; then
  OUT=$(typed "flowspec interface host-b-s" "flowspec peer 10.0.0.2")
  printf '%s\n' "$OUT" | tail -3 | sed 's/^/  b: /'
  expect_in "the box commits flowspec" "commit complete" "$OUT"
fi
ip netns exec b env $BOXENV python3 /src/src/prismash/prismash.py --watch-events \
  > /tmp/watch-b.log 2>&1 &
WATCH=$!
if [ "$MODE" != off ]; then
  echo
  echo "=========== accepted, but it routes none of the destinations: nothing is dropped ==========="
  _n=0
  until hx -c "show flowspec" 2>/dev/null | grep -q "not valid" || [ "$_n" -ge 30 ]; do sleep 2; _n=$((_n + 1)); done
  all_probes pass
  expect_in "and the screen says why" "no unicast route covers its destination" "$(hx -c "show flowspec" 2>&1)"
fi
sed -i 's/#ROUTES/static { route 10.20.0.0\/24 next-hop 10.0.0.2; route 10.0.0.0\/24 next-hop 10.0.0.2; }/' /tmp/exa.conf
kill -USR1 "$EXA"
echo
echo "=========== it announces the routes: its rules are valid and act ==========="
_n=0
until [ "$(hx -c "show flowspec" 2>/dev/null | grep -c '^10.* enforced ')" -ge 14 ] || [ "$_n" -ge 60 ]; do sleep 2; _n=$((_n + 1)); done
SHOW=$(hx -c "show flowspec" 2>&1)
printf '%s\n' "$SHOW" | head -60 | sed 's/^/  show: /'
all_probes drop
[ "$MODE" = off ] || expect_in "X: the accepted peer's marking, not the other peer's drop" "10 10 10 10 10" "$(udp_dscp 6100 | tr '\n' ' ')"
if [ "$MODE" != off ]; then
  # What a rule matched, against what was sent: 5 datagrams to 5300 (an entry of
  # the ACL) and 5 of DSCP 46 (a policer that drops), and nothing twice.
  matched() { hx -c "show flowspec" 2>&1 | grep -A2 -F "$1" | grep -o "matched [0-9]* packets" | grep -o "[0-9]*" | head -1; }
  sleep 12; _a=$(matched "destination port = 5300"); _q=$(matched "DSCP = 46")
  udp_got 5300 >/dev/null; udp_got 5301 10.10.0.2 0 64 184 >/dev/null
  sleep 14; _a2=$(matched "destination port = 5300"); _q2=$(matched "DSCP = 46")
  expect "the ACL's rule counted the 5 datagrams it dropped (${_a:-none} then ${_a2:-none})" test "$((${_a2:-0} - ${_a:-0}))" -eq 5
  expect "and the policer's its 5 (${_q:-none} then ${_q2:-none})" test "$((${_q2:-0} - ${_q:-0}))" -eq 5
  hx -c "show flowspec" 2>&1 | grep -B2 "matched\|redirected" | head -30 | sed 's/^/  show: /'
fi
expect_in "the own-address rule is refused by name" "is this box's own address" "$SHOW"
expect_in "a two-operand rule is refused by name" "several operands" "$SHOW"
expect_in "the rate limit is enforced, not refused" "rate 1000 B/s" "$SHOW"
POL=$(vb show policer)
printf '%s\n' "$POL" | head -8 | sed 's/^/  vpp: /'
expect_in "the dataplane holds the policers" "fs" "$POL"
ACL=$(vb show acl-plugin acl)
printf '%s\n' "$ACL" | head -14 | sed 's/^/  vpp: /'
expect_in "the dataplane holds the ACL" "prisma-flowspec" "$ACL"
expect_not_in "and the box's own address is not dropped" "deny src 0.0.0.0/0 dst 10.0.0.1/32" "$ACL"
expect_in "the gateway of the attacked prefix is let through first" "permit src 0.0.0.0/0 dst 10.20.0.1/32" "$ACL"
expect_in "the victim can still reach the box's own address" "1" "$(ip netns exec dst ping -c 2 -W 1 10.20.0.1 2>/dev/null | awk '/packets transmitted/ {print ($4>0)}')"
expect_in "applied on the interface" "input acl" "$(vb show acl-plugin interface)"

echo
echo "=========== the peer changes its rules: the new ones act, the old ones stop ==========="
# VPP answers "ok" to an attach on an interface that already has a classifier
# and changes nothing (in_out_acl.c, policer_classify.c: "Return ok on ADD").
tables() { vb show classify tables 2>&1 | grep -cE "^ +[0-9]+ +[0-9]+ "; }
TABLES=$(tables)
sed -i -e 's/packet-length >=1000/packet-length >=700/' \
       -e 's/destination-port =5800/destination-port =5900/' \
       -e '/route Q /d' /tmp/exa.conf
kill -USR1 "$EXA"
_n=0
until hx -c "show flowspec" 2>/dev/null | grep -q "5900" || [ "$_n" -ge 40 ]; do sleep 1; _n=$((_n + 1)); done
_n=0
_t=$(date +%s)
until [ "$(hx -c "show flowspec" 2>/dev/null | grep -c '^10.* enforced ')" -ge 13 ] || [ "$_n" -ge 60 ]; do sleep 1; _n=$((_n + 1)); done
[ "$MODE" = off ] || { sleep 12; expect "a rule that did not change keeps its count ($(matched "destination port = 5300") after ${_a2:-none})" test "$(matched "destination port = 5300")" -ge "${_a2:-1}"; }
echo "  the change was enforced $(($(date +%s) - _t)) s after bgpd had it"
hx -c "show flowspec" 2>&1 | grep -A1 "enforced\|pending" | head -40 | sed 's/^/  show: /'
if [ "$MODE" != off ]; then
  expect "the changed length rule drops 800 bytes" test "$(udp_got 5301 10.10.0.2 0 800)" -eq 0
  passes "the withdrawn DSCP rule drops nothing" "$(udp_got 5301 10.10.0.2 0 64 184)"
  expect_in "the marking moved to 5900" "46" "$(udp_dscp 5900)"
  expect_not_in "and left 5800" "46" "$(udp_dscp 5800)"
fi
[ "$MODE" = off ] || expect "the previous tables are gone ($TABLES held before, $(tables) now)" test "$(tables)" -le "$TABLES"

if [ "$MODE" != off ]; then
  echo
  echo "=========== the dataplane restarts: the rules are put back, and nobody else's are touched ==========="
  # A new VPP gives out the same table and policer numbers from 0 again: the ones
  # the watcher wrote down are then somebody else's, and in the first version
  # they were its own new ones, deleted as the old (#744).
  hx -c save >/dev/null 2>&1
  _was=$(matched "destination port = 5300")
  kill "$(cat /run/vpp/b/vpp.pid)"; sleep 3
  start_vpp
  hx --load "$E/prisma-routing.conf" 2>&1 | tail -3 | sed 's/^/  load: /'
  vb ip route add 10.20.0.0/24 table 10 via 10.30.0.2 host-b-r
  _n=0
  until vb show acl-plugin acl | grep -q prisma-flowspec && [ "$(vb show policer | grep -c '"fs')" -gt 0 ] || [ "$_n" -ge 40 ]; do sleep 2; _n=$((_n + 1)); done
  sleep 12
  hx -c "show flowspec" 2>&1 | grep -A3 ' pending ' | head -8 | sed 's/^/  show: /'
  sed 's/^/  watch: /' /tmp/watch-b.log | tail -20
  expect "every policer the screen counts on is there ($(vb show policer | grep -c '"fs') held)" test "$(vb show policer | grep -c '"fs')" -ge 6
  dropped "A: udp dport 5300 is dropped again" "$(udp_got 5300)"
  expect "the length rule drops 800 bytes again" test "$(udp_got 5301 10.10.0.2 0 800)" -eq 0
  expect_in "the marking marks again" "46" "$(udp_dscp 5900)"
  expect "the redirect redirects again ($(scrub_got 6200) of 5)" test "$(cat /tmp/scrub.out)" -eq 5
  passes "and a near miss passes" "$(udp_got 5301)"
  sleep 12
  expect "A's count went on from ${_was:-none}" test "$(matched "destination port = 5300")" -gt "${_was:-999999}"
fi

if [ "$MODE" != off ]; then
  echo
  echo "=========== the watcher is killed and its record lost ==========="
  # What a pass cut short leaves: policers and chains in the dataplane that
  # nobody recorded. Up to 0.162.11 that was for good ("restart the
  # dataplane"), and it happened by itself in some restarts of VPP (#751).
  kill -9 "$WATCH" 2>/dev/null; sleep 1
  pkill -9 -f 'prismash.py --watch-event[s]' 2>/dev/null
  _t0=$(tables); _p0=$(vb show policer | grep -c '"fs')
  rm -f "$R/flowspec.json"
  ip netns exec b env $BOXENV python3 /src/src/prismash/prismash.py --watch-events \
    > /tmp/watch-b2.log 2>&1 &
  WATCH=$!
  _n=0
  until [ "$(hx -c "show flowspec" 2>/dev/null | grep -c '^10.* enforced ')" -ge 13 ] || [ "$_n" -ge 60 ]; do sleep 2; _n=$((_n + 1)); done
  hx -c "show flowspec" 2>&1 | grep -A3 ' pending ' | head -8 | sed 's/^/  show: /'
  sed 's/^/  watch: /' /tmp/watch-b2.log | tail -5
  expect "every rule is enforced again" test "$(hx -c "show flowspec" 2>/dev/null | grep -c '^10.* enforced ')" -ge 13
  expect "with no table or policer left over ($(tables) and $(vb show policer | grep -c '"fs'), $_t0 and $_p0 before)" \
    test "$(tables)" -eq "$_t0" -a "$(vb show policer | grep -c '"fs')" -eq "$_p0"
  expect "the length rule drops 800 bytes" test "$(udp_got 5301 10.10.0.2 0 800)" -eq 0
  expect_in "the marking marks" "46" "$(udp_dscp 5900)"
  expect "the redirect redirects ($(scrub_got 6200) of 5)" test "$(cat /tmp/scrub.out)" -eq 5
  passes "and a near miss passes" "$(udp_got 5301)"

  echo
  echo "=========== a limit for this peer alone: two of its rules, the rest refused by name ==========="
  enforced() { hx -c "show flowspec" 2>/dev/null | grep -c '^10.* enforced '; }
  _all=$(enforced)
  OUT=$(typed "flowspec peer 10.0.0.2 maximum-rules 2")
  expect_in "the box commits the limit" "commit complete" "$OUT"
  _n=0
  until [ "$(enforced)" -eq 2 ] || [ "$_n" -ge 30 ]; do sleep 2; _n=$((_n + 1)); done
  expect "two are enforced ($(enforced), $_all before)" test "$(enforced)" -eq 2
  expect_in "the rest are refused, with the peer named" "more than 2 rules from 10.0.0.2" "$(hx -c "show flowspec" 2>&1)"
  hx -c "show flowspec" 2>&1 | grep '^10.* enforced ' -A1 | sed 's/^/  show: /'
  vb show acl-plugin acl | sed 's/^/  vpp: /'; vb show policer | grep '"fs' | sed 's/^/  vpp: /'
  # A rule for "port", either one, is two entries of the ACL, and policers come
  # with one more, the unmetered: what is held against what two rules need.
  _need=$(python3 -c "
import json; d = json.load(open('$R/flowspec.json'))
k = [x for x in d['keys'] if x]; p = d['police'].get('names') or []
print(len(set(k)) + max(0, len(p) - 1) + len({x for x, v in d['verdicts'].items() if v == ['enforced', 'redirect']}), len(k) + len(p))")
  _held=$(( $(vb show acl-plugin acl | grep -c ' deny ') + $(vb show policer | grep -c '"fs') ))
  expect "and the dataplane holds what two rules need, no more (rules and entries $_need, held $_held)" test "$_need" = "2 $_held"
  OUT=$(typed "no flowspec peer 10.0.0.2 maximum-rules")
  _n=0
  until [ "$(enforced)" -eq "$_all" ] || [ "$_n" -ge 30 ]; do sleep 2; _n=$((_n + 1)); done
  expect "without the limit all $_all are enforced again" test "$(enforced)" -eq "$_all"
fi

echo
echo "=========== the peer goes away: the rules go with it ==========="
kill "$EXA" "$EXA3" 2>/dev/null; pkill exabgp 2>/dev/null
_n=0
until [ "$(vb show acl-plugin acl | grep -c prisma-flowspec)" -eq 0 ] || [ "$_n" -ge 40 ]; do sleep 2; _n=$((_n + 1)); done
expect_not_in "the dataplane holds none of it" "prisma-flowspec" "$(vb show acl-plugin acl)"
passes "A: udp dport 5300 passes again" "$(udp_got 5300)"
passes "B: tcp dport 8080 passes again" "$(tcp_got 8080)"
expect "no classifier table and no policer is left behind" test "$(tables)" -eq 0 -a "$(vb show policer | grep -c '"fs')" -eq 0
if [ "$MODE" != off ]; then
  sleep 12
  LOG=$(hx -c "show log last 200 kind flowspec" 2>&1)
  printf '%s\n' "$LOG" | tail -12 | cut -c1-170 | sed 's/^/  log: /'
  LOG=$(printf '%s\n' "$LOG" | tr -s ' \n' '  ')     # a sentence wraps at 79 columns
  expect_in "the record says a rule was enforced" "enforced: ipv4" "$LOG"
  expect_in "that one was refused, and why" "is this box's own address" "$LOG"
  expect_in "and that they were removed, with the peer" "from 10.0.0.2 removed from the dataplane" "$LOG"
fi
dropped_gone=$(hx -c "show flowspec" 2>&1)
expect_in "and says there is no rule" "no FlowSpec rule received" "$dropped_gone"
kill "$WATCH" 2>/dev/null
verdict
