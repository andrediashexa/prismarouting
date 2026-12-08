#!/bin/sh
# Every program a systemd unit runs out of /usr/lib/prisma-routing is one
# appliance/install.sh puts there.
#
# appliance/upgrade runs install.sh and may add lines of its own after it; the
# medium runs install.sh alone. A script installed only by the upgrade exists
# on an upgraded box and not on an installed one, and the unit that calls it
# fails at boot with nothing in a lab to see it - every lab is a tree mounted
# in place, and a box upgraded once has it either way. prisma-pppoe-client
# was in that state from 0.157.5 to 0.157.10 (#644): a box installed from the
# 0.157.0 medium dialled no PPPoE WAN at boot until its first system upgrade.
#
# install.sh puts a file there one of two ways: an `install` line naming it,
# or the loop over src/prismash/*.py. A name that is neither is refused.
set -u
fail=0
ok()  { echo "  [ ok ] $*"; }
bad() { echo "  FAIL: $*"; fail=$((fail+1)); }
REPO=$(cd "$(dirname "$0")/.." && pwd)
INSTALL=$REPO/appliance/install.sh

names=$(grep -ho '/usr/lib/prisma-routing/[A-Za-z0-9._-]*' \
          "$REPO"/appliance/systemd/*.service | sort -u | sed 's|.*/||')
[ -n "$names" ] || { echo "  FAIL: no unit names a program under /usr/lib/prisma-routing"; exit 1; }

# missing <installer>: the names no line of <installer> installs, one a line.
missing() {
  for name in $names; do
    grep -q "/usr/lib/prisma-routing/$name\"" "$1" && continue
    [ -f "$REPO/src/prismash/$name" ] \
      && grep -q 'for f in "$REPO"/src/prismash/\*.py' "$1" && continue
    echo "$name"
  done
}

echo "=== the programs the units run, against what install.sh installs ==="
gone=$(missing "$INSTALL")
if [ -z "$gone" ]; then
  ok "all $(echo $names | wc -w) of them are installed by install.sh, the medium's installer"
else
  for name in $gone; do
    bad "$name is run by a unit and appliance/install.sh does not install it: a box installed from the medium has no $name"
  done
fi

echo
echo "=== and the check refuses what it is for ==="
# The state 0.157.5 to 0.157.10 shipped: no prisma-pppoe-client line in
# install.sh, only in appliance/upgrade.
CUT=$(mktemp); trap 'rm -f "$CUT"' EXIT
grep -v 'prisma-routing/prisma-pppoe-client"' "$INSTALL" > "$CUT"
if [ "$(missing "$CUT")" = "prisma-pppoe-client" ]; then
  ok "install.sh without its prisma-pppoe-client line is refused, naming it"
else
  bad "install.sh without prisma-pppoe-client gave '$(missing "$CUT" | tr '\n' ' ')', not that one name"
fi

if [ "$fail" -eq 0 ]; then echo; echo "ALL TESTS PASSED"; exit 0; fi
echo; echo "$fail FAILURES"; exit 1
