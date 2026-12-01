# Two dataplanes in one container, for the SD-WAN measurement labs (#625).
# Sourced, not executed, and named without .sh so that tools/lab.sh does not
# list it as a lab.
#
# Each box is one VPP in its own network namespace, with its own runtime
# directory, API prefix and main core - the arrangement lab/vrrp.sh uses. The
# main core is pinned so that "clocks per packet per core" in show runtime is
# one core's work and not the scheduler's average over several.

# sd_conf <box> <main core> <plugin lines> -> path of the startup file
sd_conf() {
  mkdir -p "/run/vpp/$1"
  cat > "/tmp/startup-$1.conf" <<CONF
unix {
  nodaemon
  runtime-dir /run/vpp/$1
  cli-listen /run/vpp/$1/cli.sock
  log /tmp/vpp-$1.unix.log
}
api-segment { prefix sd$1 }
socksvr { socket-name /run/vpp/$1/api.sock }
cpu { main-core $2 }
memory { main-heap-size 1G main-heap-page-size 4k }
buffers { buffers-per-numa 65536 page-size 4k }
statseg { socket-name /run/vpp/$1/stats.sock }
${SD_EXTRA_CONF:-}
plugins {
  path /vpp_plugins:/usr/lib/x86_64-linux-gnu/vpp_plugins
  plugin dpdk_plugin.so { disable }
  $3
}
CONF
  echo "/tmp/startup-$1.conf"
}

vb() {  # <box> <vppctl arguments...>
  _b=$1; shift
  vppctl -s "/run/vpp/$_b/cli.sock" "$@" | tr -d '\r' | sed 's/\x1b\[[0-9;]*m//g'
}

# sd_box <box> <main core> [plugin lines] - namespace, dataplane, wait.
sd_box() {
  ip netns add "$1" 2>/dev/null
  ip netns exec "$1" ip link set lo up
  # SD_CORE_SHIFT moves every box's main core, so that a second container
  # running one of these labs does not pin its boxes onto the same cores.
  ip netns exec "$1" vpp -c "$(sd_conf "$1" "$(( $2 + ${SD_CORE_SHIFT:-0} ))" "${3:-}")" > "/tmp/vpp-$1.log" 2>&1 &
  _n=0
  # vppctl itself and not vb: vb ends in a pipe, whose status is tr's.
  until vppctl -s "/run/vpp/$1/cli.sock" show version >/dev/null 2>&1 \
        || [ "$_n" -ge 30 ]; do
    sleep 1; _n=$((_n + 1))
  done
  vppctl -s "/run/vpp/$1/cli.sock" show version >/dev/null 2>&1 || {
    echo "VPP did not start"; tail -20 "/tmp/vpp-$1.log"; exit 1; }
}

# sd_veth <box a> <box b> - a veth whose ends sit in the two namespaces, taken
# by each dataplane as host-<box>-u. Returns nothing; the interfaces are
# host-a-u and host-b-u.
sd_veth() {
  ip link add "$1-u" type veth peer name "$2-u"
  ip link set "$1-u" netns "$1"; ip link set "$2-u" netns "$2"
  for _x in "$1" "$2"; do
    ip netns exec "$_x" ip link set "$_x-u" up
    vb "$_x" create host-interface name "$_x-u" >/dev/null
    vb "$_x" set interface state "host-$_x-u" up
  done
}

# sd_down - stop every dataplane and remove the namespaces. VPP renames its
# main thread vpp_main, so pgrep -x vpp finds nothing (measured: the first
# version of this killed no box, and the next start failed on the socket).
sd_down() {
  for _p in $(pgrep -x vpp_main); do kill "$_p"; done
  _n=0
  while pgrep -x vpp_main >/dev/null && [ "$_n" -lt 10 ]; do sleep 1; _n=$((_n + 1)); done
  for _x in $(ip netns list | awk '{print $1}'); do ip netns del "$_x"; done
  rm -f /run/vpp/sd-memif.sock
}

# Packages the image does not ship come from apt like any other, and land in
# the cache tools/lab.sh mounts at /cache for these labs.
if [ -d /cache ]; then
  mkdir -p /cache/apt/partial
  echo 'Dir::Cache::archives "/cache/apt";' > /etc/apt/apt.conf.d/98sdwan-cache
fi
