#!/bin/sh
# One vppctl command in a loop, each call timed (#728). Runs ON THE BOX, pushed
# there by lab/bench3vm.sh barrier.
#
#   sh bench3vm_clilat.sh <tag> <seconds> <gap> <vppctl words...>
#
# WHY ON THE BOX AND NOT OVER SSH. A call timed from outside carries the ssh
# round trip, which is tens of milliseconds and varies more than the thing
# measured. Here the clock is the box's own, and what is left in each figure
# is `vppctl` starting, connecting to VPP's CLI socket, the command, and
# exiting - the same on every phase, which is what the control (`show version`,
# mp-safe) prices so the difference can be read off it.
#
# One figure a line, in microseconds, to /tmp/lat-<tag>.txt.
tag=$1
secs=$2
gap=$3
shift 3
out=/tmp/lat-$tag.txt
: > "$out"
end=$(( $(date +%s) + secs ))
while [ "$(date +%s)" -lt "$end" ]; do
  s=$(date +%s%N)
  vppctl "$@" >/dev/null 2>&1
  e=$(date +%s%N)
  echo $(( (e - s) / 1000 )) >> "$out"
  sleep "$gap"
done
