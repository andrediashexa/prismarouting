#!/bin/sh
# A box whose cards DPDK has no driver for, installed from the medium (#754).
#
#   sh tools/lab.sh onboard-nic        the box as it ships
#   sh tools/lab.sh onboard-nic off    the same box without the list of the
#                                      cards DPDK can drive, which is every
#                                      box before #754: the card is bound to a
#                                      DPDK driver that cannot use it
#
# THE BOX IS THE DL360 GEN9'S SHAPE. Its onboard ports are a BCM5719: tg3
# drives them in Linux, DPDK has nothing for them, tg3 has no native XDP. qemu
# has no BCM5719; rtl8139 is the same three things (8139cp in Linux, no DPDK
# driver, no native XDP), and every card of this guest is one.
#
#   this container --user net, ssh--- ens9   the management card, Linux's
#   this container --tap 198.51.100.2/30--- ens16  the dataplane's
#
# WHAT IT PROVES: installed from the ISO, the box boots with its dataplane up,
# the card is on it under its own name, an address committed in the VTY is
# answered THROUGH the dataplane, and all of that again after `system dataplane
# restart` and after a reboot. The ISO is the one in the tree (/src), or ISO=.
# What it does not: the speed of a real card, and tg3 itself.
set -u
. /src/lab/verdict.sh
MODE=${1:-on}
[ -w /dev/kvm ] || { echo "no /dev/kvm"; exit 2; }
ISO=${ISO:-$(ls -t /src/*.iso 2>/dev/null | head -1)}
[ -f "$ISO" ] || { echo "no ISO in the tree: make iso first"; exit 2; }
T=/tmp/onboard; rm -rf "$T"; mkdir -p "$T/bf" /mnt/iso
HOST=onboard; PW=onboard-secret-754; PORT=2201; PIDS=""
trap 'for p in $PIDS; do kill -9 "$p" 2>/dev/null; done; rm -rf "$T"' EXIT INT TERM
ssh-keygen -q -t ed25519 -N '' -f "$T/key"
SSHO="-F /dev/null -i $T/key -o StrictHostKeyChecking=no -o UserKnownHostsFile=/dev/null -o LogLevel=ERROR -o ConnectTimeout=5"
# not a unit: ssh to the guest
on() { ssh $SSHO -p $PORT root@127.0.0.1 "$@"; }
# not a unit: wait until a command on the guest succeeds
until_on() {  # <seconds> <command>
  _n=0
  while [ "$_n" -lt "$1" ]; do on "$2" >/dev/null 2>&1 && return 0; sleep 4; _n=$((_n + 4)); done
  return 1
}
# not a unit: does the box answer through its dataplane port
answers() { ping -c 5 -i 0.3 -W 1 "${1:-198.51.100.1}" 2>/dev/null | grep -oE '[0-9]+ received' | cut -d' ' -f1; }

echo "=========== installed from $(basename "$ISO") ==========="
mount -o loop,ro "$ISO" /mnt/iso && cp /mnt/iso/live/vmlinuz /mnt/iso/live/initrd "$T/bf/"; umount /mnt/iso
qemu-img create -f qcow2 "$T/box.qcow2" 40G >/dev/null
NET="-netdev user,id=mgmt,restrict=on,hostfwd=tcp:127.0.0.1:$PORT-:22 -device rtl8139,netdev=mgmt,addr=0x9,mac=52:54:00:07:54:01"
timeout 1500 qemu-system-x86_64 -enable-kvm -cpu host -m 6144 -smp 4 -nographic -no-reboot \
  -cdrom "$ISO" -kernel "$T/bf/vmlinuz" -initrd "$T/bf/initrd" \
  -drive file="$T/box.qcow2",format=qcow2,if=virtio $NET \
  -append "boot=live components console=ttyS0,115200 prisma-routing.install=/dev/vda \
           prisma-routing.yes prisma-routing.mgmt-address=dhcp prisma-routing.mgmt-interface=ens9 \
           prisma-routing.log-gb=2 prisma-routing.hostname=$HOST prisma-routing.timezone=UTC \
           prisma-routing.password=$PW" > "$T/install.log" 2>&1
grep -aq "Prisma Routing installed to /dev/vda" "$T/install.log" \
  || { tail -25 "$T/install.log"; echo "the install did not finish"; exit 1; }
echo "  installed"

ip tuntap add dev tdp mode tap && ip addr add 198.51.100.2/30 dev tdp && ip link set tdp up
ip link add link tdp name tdp.7 type vlan id 7 && ip addr add 198.51.100.6/30 dev tdp.7 && ip link set tdp.7 up
qemu-system-x86_64 -enable-kvm -cpu host -m 6144 -smp 4 -display none \
  -drive file="$T/box.qcow2",format=qcow2,if=virtio \
  -chardev socket,id=s0,path=$T/box.sock,server=on,wait=off,logfile=$T/console.log -serial chardev:s0 \
  $NET -netdev tap,id=dp,ifname=tdp,script=no,downscript=no \
  -device rtl8139,netdev=dp,addr=0x10,mac=52:54:00:07:54:02 > "$T/qemu.log" 2>&1 &
PIDS="$PIDS $!"
timeout 1000 python3 /src/lab/bench3vm_console.py "$T/box.sock" "$T/drive.log" "$HOST" "$PW" "$T/key.pub" \
  || { tail -40 "$T/console.log"; echo "the console did not take the key"; exit 1; }
until_on 300 true || { echo "no ssh"; exit 1; }
if [ "$MODE" = off ]; then
  echo "  MODE=off: the list is taken away, and the box started again without it"
  on 'rm -f /usr/share/prisma-routing/dpdk-pci-ids; systemctl reboot' 2>/dev/null
  sleep 25; until_on 400 true
fi
until_on 400 'systemctl is-active prisma-routing.service'

echo
echo "=========== as it came up ==========="
SHOWN=$(on "prismash -c 'show interface'" 2>&1); echo "$SHOWN" | sed 's/^/  /'
HW=$(on "prismash -c 'show hardware'" 2>&1); echo "$HW" | sed 's/^/  /' | head -30
DRV=$(on 'for d in 0000:00:09.0 0000:00:10.0; do echo "$d $(basename "$(readlink /sys/bus/pci/devices/$d/driver)")"; done'); echo "$DRV" | sed 's/^/  /'
on 'cat /run/prisma-routing/hot-cards; journalctl -b --no-pager -u prisma-routing.service -u "prisma-routing-hot-card@*" | grep hot-card' 2>&1 | sed 's/^/  | /'

echo
echo "=========== an address, committed and saved ==========="
on "prismash -c configure -c 'interface ens16' -c 'ipv4 address 198.51.100.1/30' -c 'no shutdown' -c exit -c 'interface ens16.7' -c 'vlan 7' -c 'ipv4 address 198.51.100.5/30' -c 'no shutdown' -c exit -c commit -c exit -c save" 2>&1 | sed 's/^/  /'
sleep 5; P1=$(answers); V1=$(answers 198.51.100.5); echo "  answered: ${P1:-0} of 5, and ${V1:-0} of 5 on VLAN 7"
CNT=$(on "vppctl show interface ens16" 2>&1); echo "$CNT" | sed 's/^/  /' | head -8

echo
echo "=========== system dataplane restart ==========="
on "prismash -c 'system dataplane restart'" 2>&1 | tail -4 | sed 's/^/  /'
sleep 5; until_on 300 'systemctl is-active prisma-routing.service'; sleep 5
P2=$(answers); echo "  answered: ${P2:-0} of 5"

echo
echo "=========== a reboot ==========="
on 'systemctl reboot' 2>/dev/null; sleep 25
until_on 400 'systemctl is-active prisma-routing.service'; sleep 8
P3=$(answers); V3=$(answers 198.51.100.5); echo "  answered: ${P3:-0} of 5, and ${V3:-0} of 5 on VLAN 7"
NOTE=$(on "prismash -c 'show interface'" 2>&1); echo "$NOTE" | sed 's/^/  /'
SELF=$(tr -d '\r' < "$T/console.log" | tail -150); echo "$SELF" | grep -E -A3 "NOT LOADED" | sed 's/^/  | /'
SPEED=$(on 'command -v iperf3 >/dev/null && echo yes || echo no')
echo "  iperf3 on the box: $SPEED (the speed is not measured here)"

echo
echo "=========== VERDICT ==========="
expect_in "the card DPDK cannot drive is on the dataplane under its own name" "ens16" "$SHOWN"
expect_in "and is still on its kernel driver" "0000:00:10.0 8139cp" "$DRV"
expect_in "the management card is Linux's, as installed" "0000:00:09.0 8139cp" "$DRV"
expect "the box answers through the dataplane" test "${P1:-0}" -ge 4
expect "and on a VLAN, whose tag this card takes off in hardware" test "${V1:-0}" -ge 4
expect_in "and the dataplane counted the packets" "rx packets" "$CNT"
expect "again after 'system dataplane restart'" test "${P2:-0}" -ge 4
expect "again after a reboot, from the saved configuration" test "${P3:-0}" -ge 4 -a "${V3:-0}" -ge 4
expect "and the VLAN has its Linux end, so FRR sees it (#756)" \
  sh -c "printf '%s\n' \"\$1\" | awk '\$1 == \"ens16.7\" && \$NF == \"ens16.7\" {f=1} END {exit !f}'" - "$NOTE"
expect_in "'show interface' says how it forwards" "ens16: NOT LOADED BY DPDK" "$NOTE"
expect_in "'show hardware' does not promise it to DPDK" "DPDK has no driver for this card" "$HW"
expect_in "and the self-test says so on the console" "NOT LOADED BY DPDK" "$SELF"
verdict
