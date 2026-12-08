#!/bin/sh
# No two definitions in PRISMA-ROUTING-MIB name the same parent and number.
#
# lab/snmp runs smilint at its strictest, which says so - but smilint is in
# the lab's image and nowhere else, so a collision waited for a full lab run
# to be seen. #642 (0.157.4) gave prSteeringGroup { prGroups 19 } and #643
# (0.157.5) gave prPppoeClientGroup the same, and that shipped in six releases
# before the suite run for 0.158.0 read it (#653). A strict manager refuses
# the module or keeps one of the two groups.
set -u
fail=0
ok()  { echo "  [ ok ] $*"; }
bad() { echo "  FAIL: $*"; fail=$((fail+1)); }
REPO=$(cd "$(dirname "$0")/.." && pwd)
MIB=$REPO/appliance/PRISMA-ROUTING-MIB.in

# dups <mib>: each "{ parent n }" assigned more than once, one a line.
dups() {
  grep -oE '::= *\{ *[A-Za-z][A-Za-z0-9-]* +[0-9]+ *\}' "$1" \
    | sed -E 's/::= *\{ *([A-Za-z0-9-]+) +([0-9]+) *\}/\1 \2/' | sort | uniq -d
}

echo "=== every OID PRISMA-ROUTING-MIB assigns, assigned once ==="
n=$(grep -cE '::= *\{ *[A-Za-z][A-Za-z0-9-]* +[0-9]+ *\}' "$MIB")
[ "$n" -gt 100 ] || bad "only $n assignments read from $MIB: the pattern no longer reads it"
d=$(dups "$MIB")
if [ -z "$d" ]; then
  ok "$n assignments, no two under the same parent and number"
else
  for pair in $(echo "$d" | tr ' ' ':'); do
    bad "{ ${pair%:*} ${pair#*:} } is assigned twice: smilint refuses the module"
  done
fi

echo
echo "=== and the check refuses what it is for ==="
# The state 0.157.5 to 0.157.10 shipped.
CUT=$(mktemp); trap 'rm -f "$CUT"' EXIT
sed 's/::= { prGroups 20 }/::= { prGroups 19 }/' "$MIB" > "$CUT"
if [ "$(dups "$CUT")" = "prGroups 19" ]; then
  ok "prPppoeClientGroup back on { prGroups 19 } is refused, naming it"
else
  bad "the collision 0.157.5 shipped gave '$(dups "$CUT" | tr '\n' ' ')', not prGroups 19"
fi

if [ "$fail" -eq 0 ]; then echo; echo "ALL TESTS PASSED"; exit 0; fi
echo; echo "$fail FAILURES"; exit 1
