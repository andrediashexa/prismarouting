#!/bin/sh
# Where the MPLS labels live, measured (#731): what VPP does with a label by itself, and whether a label FRR gives the kernel reaches VPP.
. /src/lab/lib.sh   # startup_conf, use_binary_api
# A measuring lab, not an asserting one: stage 1 of #731 cannot be designed until
# these are known, and the manual is not a measurement. Every line it prints
# starts with FOUND, and says what the box DID, not what it was meant to do.
#
#   [netns peer] 10.0.0.2          [default] VPP, 10.0.0.1 on host-veth-vpp
#     veth-out  ------(veth)------  veth-vpp -> VPP; its linux_cp pair is vppwan0
#
# Four questions, in this order because each needs the one before:
#   A. does VPP push, swap and pop labels from its own CLI, and how deep a stack?
#   B. does VPP resolve a route recursively through a labelled route, and what
#      leaves the wire (the stack, read with tcpdump on the peer)?
#   C. 6PE: can an IPv6 prefix be given a label over an IPv4 next hop?
#   D. THE ONE THAT DECIDES THE DESIGN: a label put in the KERNEL's table (which
#      is where zebra puts it) - does linux_nl carry it to VPP's MPLS FIB, and an
#      `encap mpls` route to the FIB's out-labels?
set -u
mkdir -p /run/vpp /vpp_plugins
(cd /src/.build-vpp && ninja >/dev/null 2>&1) || {
  mkdir -p /src/.build-vpp && cd /src/.build-vpp && cmake -G Ninja /src >/dev/null && ninja
}
cd /src

found() { echo "FOUND: $*"; }

ip link add veth-out type veth peer name veth-vpp 2>/dev/null
ip link set veth-vpp up
ip netns add peer 2>/dev/null
ip link set veth-out netns peer
ip netns exec peer ip link set lo up
ip netns exec peer ip link set veth-out up
ip netns exec peer ip addr add 10.0.0.2/24 dev veth-out
ip netns exec peer ip -6 addr add 2001:db8:0::2/64 dev veth-out nodad 2>/dev/null

found "kernel: mpls_router $(lsmod 2>/dev/null | grep -c '^mpls_router') loaded, platform_labels $(cat /proc/sys/net/mpls/platform_labels 2>&1 | head -1)"
sysctl -p /src/appliance/etc/sysctl.conf >/dev/null 2>&1 || true

vpp -c "$(startup_conf lcp)" > /tmp/vpp.log 2>&1 &
n=0; until vppctl show version >/dev/null 2>&1 || [ "$n" -ge 30 ]; do sleep 1; n=$((n+1)); done
vppctl show version >/dev/null 2>&1 || { echo "VPP did not start"; tail -25 /tmp/vpp.log; exit 1; }
use_binary_api
HX="python3 /src/src/prismash/prismash.py"
found "VPP: $(vppctl show version | head -1)"
found "plugins with mpls or nl in the name: $(vppctl show plugins | grep -i -E 'mpls|nl_|linux' | awk '{print $2}' | tr '\n' ' ')"

vppctl create host-interface name veth-vpp >/dev/null
vppctl set interface state host-veth-vpp up
$HX -c "configure" -c "interface host-veth-vpp" -c "linux-name vppwan0" -c "exit" -c "commit" 2>&1 | tail -1 | sed 's/^/  pair: /'
vppctl set interface mtu 1500 host-veth-vpp
vppctl set interface ip address host-veth-vpp 10.0.0.1/24
vppctl set interface ip address host-veth-vpp 2001:db8:0::1/64
ip link set vppwan0 up 2>/dev/null

# The peer sends toward whatever the labelled routes are for, so VPP has a packet to forward.
ip netns exec peer ip route add 192.0.2.0/24 via 10.0.0.1
ip netns exec peer ip route add 198.51.100.0/24 via 10.0.0.1
ip netns exec peer ip route add 203.0.113.0/24 via 10.0.0.1
ip netns exec peer ping -c 2 -W 1 10.0.0.1 >/dev/null 2>&1
ip netns exec peer ip -6 route add 2001:db8:77::/48 via 2001:db8:0::1
ip netns exec peer ip -6 route add 2001:db8:79::/48 via 2001:db8:0::1

# What leaves the wire for the peer, as tcpdump prints it: the stack, top first.
# Started BEFORE the traffic, and read after it, because a capture started
# after the packet is a capture of nothing.
wire() {   # wire <seconds> <ping target> -> the first MPLS line seen
  rm -f /tmp/cap.txt
  ip netns exec peer timeout "$1" tcpdump -l -nn -e -Q in -i veth-out -c 1 mpls > /tmp/cap.txt 2>/dev/null &
  sleep 1
  ip netns exec peer ping -c 3 -W 1 -i 0.3 "$2" >/dev/null 2>&1
  wait
  grep -o 'MPLS.*' /tmp/cap.txt | head -1
}
labels() { sed 's/(label \([0-9]*\)[^)]*)/\1/g' | grep -o 'MPLS.*' ; }

echo
echo "=== A. what VPP does with a label by itself ==="
vppctl mpls table add 0 2>&1 | head -1
vppctl set interface mpls host-veth-vpp enable
found "show mpls interface: $(vppctl show mpls interface | tr '\n' ' ' | cut -c1-120)"
for depth in 1 2 3 5 8 9 10 12 14 15 16; do
  ls=""; i=0; while [ $i -lt $depth ]; do ls="$ls $((100 + i))"; i=$((i + 1)); done
  r=$(vppctl ip route add 192.0.2.1/32 via 10.0.0.2 host-veth-vpp out-labels $ls 2>&1 | head -1)
  w=$(wire 5 192.0.2.1)
  found "push, $depth labels: CLI says [${r:-accepted}], the wire has [$(echo "$w" | grep -o 'label [0-9]*' | tr '\n' ' ' | cut -c1-100)]"
  vppctl ip route del 192.0.2.1/32 via 10.0.0.2 host-veth-vpp out-labels $ls >/dev/null 2>&1
done

# Swap: the peer sends a labelled packet and VPP changes the label. The peer's
# own kernel pushes the label (mpls_iptunnel), so no packet is hand-made.
ip netns exec peer sysctl -qw net.mpls.platform_labels=1000
ip netns exec peer ip route add 198.51.100.7/32 encap mpls 300 via inet 10.0.0.1 dev veth-out 2>&1 | head -1
found "mpls local-label add eos 300 (swap to 400): [$(vppctl mpls local-label add eos 300 via 10.0.0.2 host-veth-vpp out-labels 400 2>&1 | head -1)]"
found "mpls local-label add non-eos 300: [$(vppctl mpls local-label add non-eos 300 via 10.0.0.2 host-veth-vpp out-labels 400 2>&1 | head -1)]"
found "swap 300->400, the wire: [$(wire 5 198.51.100.7 | grep -o 'label [0-9]*' | tr '\n' ' ')]"
found "show mpls fib 300: $(vppctl show mpls fib 300 | tr '\n' ' ' | tr -s ' ' | cut -c1-260)"
vppctl mpls local-label del eos 300 >/dev/null 2>&1; vppctl mpls local-label del non-eos 300 >/dev/null 2>&1

echo
echo "=== B. recursion: a route whose next hop is only reachable through a label ==="
vppctl ip route add 10.9.9.9/32 via 10.0.0.2 host-veth-vpp out-labels 100 2>&1 | head -1
r=$(vppctl ip route add 203.0.113.0/24 via 10.9.9.9 out-labels 500 2>&1 | head -1)
found "203.0.113.0/24 via 10.9.9.9 (an LSP) with a service label 500: CLI says [${r:-accepted}]"
found "its FIB entry: $(vppctl show ip fib 203.0.113.5/32 | tr '\n' ' ' | tr -s ' ' | cut -c1-300)"
found "the wire, top label first: [$(wire 5 203.0.113.5 | grep -o 'label [0-9]*' | tr '\n' ' ')]  (want 100 then 500)"
vppctl ip route del 10.9.9.9/32 via 10.0.0.2 host-veth-vpp out-labels 100 >/dev/null 2>&1
sleep 1
found "the LSP withdrawn; the recursive route now: $(vppctl show ip fib 203.0.113.5/32 | tr '\n' ' ' | tr -s ' ' | cut -c1-240)"
found "and the wire after the withdrawal: [$(wire 5 203.0.113.5 | grep -o 'label [0-9]*' | tr '\n' ' ')]  (nothing is right)"
vppctl ip route del 203.0.113.0/24 via 10.9.9.9 out-labels 500 >/dev/null 2>&1

echo
echo "=== C. 6PE: an IPv6 prefix given a label over an IPv4 next hop ==="
r=$(vppctl ip route add 2001:db8:77::/48 via 10.0.0.2 host-veth-vpp out-labels 100 2 2>&1 | head -1)
found "IPv6 prefix via an IPv4 next hop with labels 100 2: CLI says [${r:-accepted}]"
r=$(vppctl ip route add 2001:db8:78::/48 via ::ffff:10.0.0.2 out-labels 100 2 2>&1 | head -1)
found "IPv6 prefix via ::ffff:10.0.0.2 (the 6PE next hop): CLI says [${r:-accepted}]"
r=$(vppctl ip route add 2001:db8:79::/48 via 2001:db8:0::2 host-veth-vpp out-labels 100 2 2>&1 | head -1)
found "IPv6 prefix via an IPv6 next hop with labels (what MPLS-over-IPv6 would be): CLI says [${r:-accepted}]"
found "IPv6 FIB for the first: $(vppctl show ip6 fib 2001:db8:77::1/128 | tr '\n' ' ' | tr -s ' ' | cut -c1-260)"
found "the wire for an IPv6 destination (labels 100 2 over an IPv4 next hop): [$(wire 5 2001:db8:77::1 | grep -o 'label [0-9]*' | tr '\n' ' ')]"
found "the same frame as tcpdump prints it: $(grep -o 'ethertype [A-Za-z0-9 ()]*' /tmp/cap.txt | head -1), payload $(ip netns exec peer true; grep -o 'IP6\|IP ' /tmp/cap.txt | head -1)"

echo
echo "=== D. a label in the KERNEL (where zebra puts it): does VPP get it? ==="
sysctl -qw net.mpls.platform_labels=1000 2>&1 | head -1
sysctl -qw net.mpls.conf.vppwan0.input=1 2>&1 | head -1
found "kernel mpls on the TAP: platform_labels $(cat /proc/sys/net/mpls/platform_labels 2>&1 | head -1), vppwan0 input $(cat /proc/sys/net/mpls/conf/vppwan0/input 2>&1 | head -1)"
vppctl show mpls fib 500 2>&1 | head -2 | tr '\n' ' ' > /tmp/before.txt
r=$(ip -f mpls route add 500 as 600 via inet 10.0.0.2 dev vppwan0 2>&1 | head -1)
found "ip -f mpls route add 500 as 600 via 10.0.0.2 dev vppwan0: kernel says [${r:-accepted}]"
sleep 2
found "kernel's own table: $(ip -f mpls route show | tr '\n' ' ')"
found "VPP's MPLS FIB for 500 BEFORE: [$(cat /tmp/before.txt | cut -c1-120)]"
found "VPP's MPLS FIB for 500 AFTER:  [$(vppctl show mpls fib 500 2>&1 | tr '\n' ' ' | tr -s ' ' | cut -c1-260)]"
ip netns exec peer ip route add 198.51.100.50/32 encap mpls 500 via inet 10.0.0.1 dev veth-out 2>&1 | head -1
found "a packet the peer sends with label 500 (swapped by the kernel-sourced binding to 600): the wire [$(wire 5 198.51.100.50 | grep -o 'label [0-9]*' | tr '\n' ' ')]"
r=$(ip route add 192.0.2.0/24 encap mpls 700 via inet 10.0.0.2 dev vppwan0 2>&1 | head -1)
found "ip route add 192.0.2.0/24 encap mpls 700 via 10.0.0.2: kernel says [${r:-accepted}]"
sleep 2
found "VPP's IP FIB for 192.0.2.5: $(vppctl show ip fib 192.0.2.5/32 | tr '\n' ' ' | tr -s ' ' | cut -c1-300)"
found "the wire for it: [$(wire 5 192.0.2.5 | grep -o 'label [0-9]*' | tr '\n' ' ')]  (700 means the label crossed)"
ip -f mpls route del 500 2>&1 | head -1
sleep 2
found "after the kernel withdrew 500, VPP's MPLS FIB for 500: [$(vppctl show mpls fib 500 2>&1 | tr '\n' ' ' | tr -s ' ' | cut -c1-200)]"
ip route del 192.0.2.0/24 2>&1 | head -1
sleep 2
found "after the kernel withdrew the encap route, VPP's FIB for 192.0.2.5: $(vppctl show ip fib 192.0.2.5/32 | tr '\n' ' ' | tr -s ' ' | cut -c1-200)"
found "linux-nl in the VPP log: $(grep -i -E 'mpls|unsupported|unknown family' /tmp/vpp.log | head -3 | tr '\n' ' ' | cut -c1-240)"
echo
echo "done"
