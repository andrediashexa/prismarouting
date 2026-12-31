#!/bin/sh
# Builds the two runtime images and, given `save`, writes the file a medium
# would carry.
#
#   sh tools/build-images.sh          -> prisma-vpp:<version>, prisma-frr:<version>
#   sh tools/build-images.sh save     -> prisma-routing-images.tar.gz
#   sh tools/build-images.sh check    -> starts them and asks what they hold
#   sh tools/build-images.sh compose-check -> starts the stack and stops it
#
# WHAT THIS IS FOR, stated so it is not mistaken for the appliance changing
# shape: #396 phase 1 asks for the images to exist and to be shippable. The
# box still runs VPP and FRR as systemd units, and nothing here is started by
# anything. Phase 2 is what gives them a job.
#
# The sizes are printed because the size IS the phase-1 result. Measured on
# 0.111.2: 211 MB for the dataplane image, 216 MB for the control plane, and
# 118 MB for the two of them saved and gzipped - against a 325 MB medium that
# already installs both sets of packages into its own root. Shipping them
# inside it is a 36% bigger medium carrying a second copy of what it has.
set -e

REPO=$(cd "$(dirname "$0")/.." && pwd)
# PRISMA_IMAGE_TAG builds under another tag (#627): a branch built on the
# host the releases are cut on would otherwise overwrite the released
# version's images, which carry that version's number until the next bump.
VERSION=${PRISMA_IMAGE_TAG:-$(cat "$REPO/VERSION")}
TARGET=${1:-build}

# The same re-exec tools/build.sh does: on this VM the docker group only
# takes effect in a new login.
if ! docker ps >/dev/null 2>&1; then
  exec sg docker -c "PRISMA_IMAGE_TAG='${PRISMA_IMAGE_TAG:-}' '$0' '$TARGET'"
fi

# The pins come from appliance/build-iso.sh and from nowhere else, so the
# images and the medium cannot drift apart. build-upgrade.sh reads the same
# two lines for the same reason.
pin() {
  grep -m1 "^$1=" "$REPO/appliance/build-iso.sh" \
    | sed 's/.*:-//; s/}.*//'
}
VPP_VERSION=$(pin VPP_VERSION)
FRR_VERSION=$(pin FRR_VERSION)
if [ -z "$VPP_VERSION" ] || [ -z "$FRR_VERSION" ]; then
  echo "error: could not read the VPP and FRR pins out of" >&2
  echo "       appliance/build-iso.sh: got vpp '$VPP_VERSION'," >&2
  echo "       frr '$FRR_VERSION'. The images would then be built" >&2
  echo "       against whatever the repositories hold today, which is" >&2
  echo "       the drift the pins exist to stop." >&2
  exit 1
fi

# THE PLUGIN THIS REPOSITORY COMPILED, not one the image builds for itself.
# A plugin built inside the dataplane image would be a second compile against
# a second apt resolution, and the whole reason the version is pinned is that
# a plugin and a VPP that disagree do not load.
PLUGIN_SO=$REPO/.build-vpp/lib/vpp_plugins/bpa_plugin.so
if [ ! -f "$PLUGIN_SO" ]; then
  echo "error: $PLUGIN_SO is not there, so the dataplane image would" >&2
  echo "       carry VPP and no CGNAT at all - which starts and forwards" >&2
  echo "       nothing this product exists for." >&2
  echo "       Build it:  sh tools/build.sh plugin" >&2
  exit 1
fi

CTX=$(mktemp -d)
trap 'rm -rf "$CTX"' EXIT
mkdir -p "$CTX/vpp_plugins" "$CTX/vpp_api" "$CTX/appliance/systemd"
cp "$PLUGIN_SO" "$CTX/vpp_plugins/"
# VPP's DPDK plugin with this repository's patch, over the packaged one (#765).
sh "$REPO/tools/build-dpdk-plugin.sh" "$VPP_VERSION" "$CTX/vpp_plugins/dpdk_plugin.so"
# The CGNAT's plugin calls into it at the offsets of ONE build (#590).
_id=$(readelf -n "$CTX/vpp_plugins/dpdk_plugin.so" | awk '/Build ID/ {print $3}')
if ! grep -q "BUILD_ID \"$_id\"" "$REPO/src/plugins/bpa/bpa_dpdk_syms.h"; then
  echo "error: src/plugins/bpa/bpa_dpdk_syms.h was not read from this DPDK" >&2
  echo "       plugin ($_id), so no transceiver" >&2
  echo "       would be read. Run tools/dpdk-symbols.sh, build the plugin" >&2
  echo "       again and commit the header." >&2
  exit 1
fi
# The plugin's API definitions, built with it (#527): what the management
# image's vpp_papi reads to reach the plugin at all.
API_JSON=$REPO/.build-vpp/src/plugins/bpa/bpa.api.json
if [ ! -f "$API_JSON" ]; then
  echo "error: $API_JSON is not there, and it is built with the plugin:" >&2
  echo "       the build did not finish. Build it:  sh tools/build.sh plugin" >&2
  exit 1
fi
cp "$API_JSON" "$CTX/vpp_api/"
# The entrypoint and the drop-in it reads, at the paths the Dockerfile names.
# A build context of the whole repository would send 200 MB of history to the
# daemon and would let a Dockerfile copy in anything; this one holds the four
# files the images are made of.
cp "$REPO/appliance/vpp-entrypoint" "$CTX/appliance/"
cp "$REPO/appliance/frr-entrypoint" "$CTX/appliance/"
cp "$REPO/appliance/systemd/vpp-stop-drain.conf" "$CTX/appliance/systemd/"
# And the management plane's (#448, phase C): the VTY and its launcher.
mkdir -p "$CTX/src/prismash"
cp "$REPO"/src/prismash/*.py "$CTX/src/prismash/"
cp "$REPO/appliance/prismash-launcher" "$CTX/appliance/"
# The tuner, which the VTY loads for show system tuning advice (#596).
cp "$REPO/appliance/prisma-routing-tune" "$CTX/appliance/"
# The management API's contract and the generator of its stubs (#532): the
# image builds the stubs itself, with the protoc of its own Debian.
mkdir -p "$CTX/api" "$CTX/tools"
# All of api/, not api/prisma alone: gen-api.sh compiles every contract under
# it, and 0.149.2's first gate failed here when api/health arrived (#533).
cp -r "$REPO"/api/* "$CTX/api/"
cp "$REPO/tools/gen-api.sh" "$CTX/tools/"
# The log container's process (#550): its source and the exporter it is
# compiled from, the way test/test_prisma_logd.c compiles it.
mkdir -p "$CTX/logd-src/src/logger" "$CTX/logd-src/src/plugins/bpa" \
         "$CTX/logd-src/test"
cp "$REPO"/src/logger/*.c "$CTX/logd-src/src/logger/"
cp "$REPO"/src/plugins/bpa/bpa_log*.c "$REPO"/src/plugins/bpa/bpa_log*.h \
   "$REPO"/src/plugins/bpa/bpa_identity.[ch] "$REPO"/src/plugins/bpa/bpa_frame.h \
   "$REPO"/src/plugins/bpa/bpa_sock.h "$REPO"/src/plugins/bpa/bpa_seq.h \
   "$CTX/logd-src/src/plugins/bpa/"
cp "$REPO"/test/bpa_shim.h "$REPO"/test/bpa_vec_shim.h "$REPO"/test/bpa_tcp_shim.h \
   "$REPO"/test/bpa_log_shim.h "$CTX/logd-src/test/"

# The PPPoE container's (#597): accel-ppp-ng's recipe and this repository's
# delta to it, the entrypoint, the CLI wrapper and the session hook.
mkdir -p "$CTX/build"
cp "$REPO/build/accel-ppp-build.sh" "$REPO/build/accel-ppp-ng.patch" \
   "$REPO/build/prisma_rate.c" "$REPO/build/prisma_trail.c" "$CTX/build/"
cp "$REPO/appliance/prisma-bng-entrypoint" "$REPO/appliance/prisma-bng-cli" \
   "$REPO/appliance/prisma-bng-session" "$REPO/appliance/dictionary.prisma" \
   "$CTX/appliance/"

# The IKE container's (#628): its daemon, strongSwan's settings, the
# entrypoint - and the PPPoE client's (#643), which is the same image under
# its own entrypoint (src/ike/pppoed.py is copied with the rest).
mkdir -p "$CTX/src/ike"
cp "$REPO"/src/ike/*.py "$CTX/src/ike/"
cp "$REPO/appliance/strongswan-prisma.conf" \
   "$REPO/appliance/prisma-ike-entrypoint" \
   "$REPO/appliance/prisma-pppoe-client-entrypoint" "$CTX/appliance/"

echo "==> dataplane image, VPP $VPP_VERSION with this tree's plugin"
docker build -q -f "$REPO/build/Dockerfile.vpp" \
  --build-arg "VPP_VERSION=$VPP_VERSION" \
  -t "prisma-vpp:$VERSION" "$CTX" > /dev/null

echo "==> control-plane image, FRR $FRR_VERSION"
docker build -q -f "$REPO/build/Dockerfile.frr" \
  --build-arg "FRR_VERSION=$FRR_VERSION" \
  -t "prisma-frr:$VERSION" "$CTX" > /dev/null

echo "==> management-plane image, the VTY on the dataplane's own clients"
docker build -q -f "$REPO/build/Dockerfile.mgmt" \
  --build-arg "BASE=prisma-vpp:$VERSION" \
  --build-arg "FRR_VERSION=$FRR_VERSION" \
  --build-arg "VPP_VERSION=$VPP_VERSION" \
  -t "prisma-mgmt:$VERSION" "$CTX" > /dev/null

echo "==> log image, the TCP log streams out of the dataplane (#550)"
docker build -q -f "$REPO/build/Dockerfile.log" \
  --build-arg "BASE=prisma-vpp:$VERSION" \
  -t "prisma-log:$VERSION" "$CTX" > /dev/null

echo "==> PPPoE image, accel-ppp-ng at its pin against VPP $VPP_VERSION (#597)"
docker build -q -f "$REPO/build/Dockerfile.bng" \
  --build-arg "BASE=prisma-vpp:$VERSION" \
  --build-arg "VPP_VERSION=$VPP_VERSION" \
  -t "prisma-bng:$VERSION" "$CTX" > /dev/null

echo "==> IKE image, strongSwan and prisma-ike-sync (#628)"
docker build -q -f "$REPO/build/Dockerfile.ike" \
  --build-arg "BASE=prisma-vpp:$VERSION" \
  --build-arg "VPP_VERSION=$VPP_VERSION" \
  -t "prisma-ike:$VERSION" "$CTX" > /dev/null

# BYTES, and the megabyte is left to the one place that prints it. A size()
# that formatted its own answer would give docs/appliance.md's measured table
# a second opinion about what a megabyte is.
size() {
  docker image inspect "$1" --format '{{.Size}}'
}
printf '    prisma-vpp:%s  %s MB\n' "$VERSION" "$(( $(size "prisma-vpp:$VERSION") / 1048576 ))"
printf '    prisma-frr:%s  %s MB\n' "$VERSION" "$(( $(size "prisma-frr:$VERSION") / 1048576 ))"
printf '    prisma-mgmt:%s %s MB\n' "$VERSION" "$(( $(size "prisma-mgmt:$VERSION") / 1048576 ))"
printf '    prisma-log:%s  %s MB\n' "$VERSION" "$(( $(size "prisma-log:$VERSION") / 1048576 ))"
printf '    prisma-bng:%s  %s MB\n' "$VERSION" "$(( $(size "prisma-bng:$VERSION") / 1048576 ))"
printf '    prisma-ike:%s  %s MB\n' "$VERSION" "$(( $(size "prisma-ike:$VERSION") / 1048576 ))"

if [ "$TARGET" = check ]; then
  # WHAT THE IMAGE HOLDS, asked of the image rather than of the Dockerfile.
  # test/test_image_pins.py reads the file and can say what was written; only
  # a started container can say what apt resolved, what the plugin loads
  # against and whether a compiler came along for the ride.
  fails=0
  bad() { echo "  [FAIL] $*"; fails=$((fails + 1)); }
  ok()  { echo "  [ ok ] $*"; }

  echo "==> the dataplane image, started"
  # --entrypoint sh, because the image HAS one now: without it the `sh -c`
  # below becomes an argument to the wrapper, which ignores it and starts VPP
  # for ever. Measured the slow way - a container sat Up for twenty minutes
  # while this check waited for output it was never going to get.
  out=$(docker run --rm --privileged --entrypoint sh "prisma-vpp:$VERSION" -c '
    mkdir -p /run/vpp
    cat > /tmp/check.conf <<CONF
unix { nodaemon cli-listen /run/vpp/cli.sock }
api-segment { gid 0 }
plugins { plugin default { disable } plugin bpa_plugin.so { enable } }
CONF
    vpp -c /tmp/check.conf >/dev/null 2>&1 &
    sleep 6
    vppctl show plugins 2>/dev/null | grep -i bpa_plugin
    vppctl show version 2>/dev/null | head -1' 2>/dev/null)

  # THE PLUGIN LOADS, which is the whole point of the image. An image with
  # VPP and no CGNAT starts, listens, forwards, and is not this product.
  if echo "$out" | grep -q "bpa_plugin.so"; then
    ok "the bpa plugin is loaded"
  else
    bad "the image started VPP and the bpa plugin is not among its plugins"
  fi

  # AND IT IS THIS TREE'S PLUGIN. The stamp is the version and the commit,
  # and an image built around a plugin from some other build is an image
  # whose CGNAT is not the one in this checkout.
  # ONE WORD PER HOLE. The stamp is "<version> (<commit>)" and printing it
  # whole puts three words inside one slot of the row - which is how a page
  # quoting this screen keeps a word the tool stopped printing, and what
  # test/test_wiki_screens.py counts and refuses.
  # WITHOUT THE -dirty SUFFIX, and this is not a loosening. The stamp is
  # `<version> (<commit>)`, and version-stamp.sh appends `-dirty` when the
  # working tree has uncommitted changes - which is every moment somebody is
  # working. Requiring it to match would make this check red on the developer
  # who just ran it and green only on a clean checkout, so the tree's state
  # is SAID on its own row instead of failing a row that is about the image.
  stamp=$(sh "$REPO/tools/version-stamp.sh" "$REPO")
  sver=${stamp%% *}
  scommit=$(echo "$stamp" | sed -n 's/.*(\(.*\))/\1/p')
  clean=${scommit%-dirty}
  if echo "$out" | grep -q "$sver ($clean"; then
    ok "and it is this tree's plugin: $sver, commit $clean"
  else
    got=$(echo "$out" | sed -n 's/.*bpa_plugin.so  *\([^ ]*\) *(\([^)]*\)).*/\1 \2/p' | head -1)
    bad "the plugin in the image is stamped '$got' and this tree is '$sver $clean'"
  fi
  if [ "$scommit" != "$clean" ]; then
    ok "the tree has uncommitted changes, so only the commit is compared"
  fi

  if echo "$out" | grep -q "vpp v$VPP_VERSION"; then
    ok "VPP is the pinned $VPP_VERSION"
  else
    bad "the image resolved a VPP that is not the pin: $(echo "$out" | grep -m1 '^vpp v')"
  fi

  # THE CRYPTO ENGINES, AND WIREGUARD FORWARDING THROUGH THEM (#627), asked
  # of the image as built. The Dockerfile can say it installs the package;
  # only a started VPP says it found the engines, and only a packet says
  # they work: #625 measured the image without them listing sw_scheduler
  # alone and forwarding no WireGuard packet at all ("Keypair error").
  # Two VPPs in one container, joined by memif, a WireGuard tunnel between
  # them with keys VPP makes itself (nothing written anywhere), and a ping
  # across it.
  wg=$(docker run --rm --privileged --entrypoint sh "prisma-vpp:$VERSION" -c '
    mkdir -p /run/vpp
    for b in a b; do cat > /tmp/$b.conf <<CONF
unix { nodaemon cli-listen /run/vpp/$b.sock runtime-dir /run/vpp/$b }
api-segment { prefix $b }
memory { main-heap-size 512M main-heap-page-size 4k }
buffers { buffers-per-numa 16384 page-size 4k }
plugins { plugin default { disable } plugin wireguard_plugin.so { enable }
          plugin memif_plugin.so { enable } plugin ping_plugin.so { enable } }
CONF
      mkdir -p /run/vpp/$b; vpp -c /tmp/$b.conf >/dev/null 2>&1 &
    done
    sleep 6
    a() { vppctl -s /run/vpp/a.sock "$@" | tr -d "\r"; }
    b() { vppctl -s /run/vpp/b.sock "$@" | tr -d "\r"; }
    a show crypto engines | awk "NR>1{print \"engine\", \$1}"
    # ONE SOCKET FILE NAMED FOR BOTH: memif'"'"'s default lives under each
    # VPP'"'"'s runtime-dir, so two boxes with their own never met - measured,
    # the first version of this check had memif0/0 "interface is down" and
    # reported the image as forwarding nothing.
    a create memif socket id 1 filename /run/vpp/wg-check.sock
    b create memif socket id 1 filename /run/vpp/wg-check.sock
    a create interface memif socket-id 1 id 0 master >/dev/null
    b create interface memif socket-id 1 id 0 slave >/dev/null
    a set interface ip address memif1/0 192.0.2.1/30
    b set interface ip address memif1/0 192.0.2.2/30
    a set interface state memif1/0 up; b set interface state memif1/0 up
    n=0; until a show memif memif1/0 | grep -q connected || [ $n -ge 10 ]; do
      sleep 1; n=$((n + 1)); done
    a ping 192.0.2.2 repeat 2 interval 0.2 >/dev/null
    a wireguard create listen-port 51820 src 192.0.2.1 generate-key >/dev/null
    b wireguard create listen-port 51820 src 192.0.2.2 generate-key >/dev/null
    pa=$(a show wireguard interface | sed -n "s/.*public-key:\([^ ]*\) .*/\1/p")
    pb=$(b show wireguard interface | sed -n "s/.*public-key:\([^ ]*\) .*/\1/p")
    a set interface state wg0 up; b set interface state wg0 up
    a set interface ip address wg0 10.255.0.1/30
    b set interface ip address wg0 10.255.0.2/30
    a wireguard peer add wg0 public-key "$pb" endpoint 192.0.2.2 allowed-ip 0.0.0.0/0 dst-port 51820 >/dev/null
    b wireguard peer add wg0 public-key "$pa" endpoint 192.0.2.1 allowed-ip 0.0.0.0/0 dst-port 51820 >/dev/null
    a ip route add 10.255.0.2/32 via 10.255.0.2 wg0
    b ip route add 10.255.0.1/32 via 10.255.0.1 wg0
    a ping 10.255.0.2 repeat 5 interval 0.3 >/dev/null
    a ping 10.255.0.2 repeat 5 interval 0.2 | sed -n "s/.* \([0-9]*\) received.*/received \1/p"
    a show errors | grep -i -E "keypair|crypto engine" | sed "s/^/error /"' 2>/dev/null)
  for e in native ipsecmb openssl; do
    if echo "$wg" | grep -q "^engine $e\$"; then
      ok "the dataplane image has the $e crypto engine"
    else
      bad "the dataplane image lists no $e crypto engine: $(echo "$wg" | grep '^engine' | tr '\n' ' ')"
    fi
  done
  got=$(echo "$wg" | sed -n 's/^received //p' | tail -1)
  if [ "${got:-0}" = 5 ]; then
    ok "and forwards WireGuard through them: 5/5 across a tunnel inside the image"
  else
    bad "WireGuard inside the image answered ${got:-0}/5: $(echo "$wg" | grep '^error' | tr '\n' ' ')"
  fi

  # NO COMPILER, and this is not tidiness. build/Dockerfile.dev exists to
  # build things and carries gcc, cmake, ninja and vpp-dev; an appliance
  # image that carries them ships a build environment to every customer, and
  # the first person to notice will be the one asking why the dataplane can
  # compile.
  for tool in gcc cc cmake ninja; do
    if docker run --rm --entrypoint sh "prisma-vpp:$VERSION" -c "command -v $tool" >/dev/null 2>&1; then
      bad "the dataplane image carries $tool: it is a runtime image and this is build/Dockerfile.dev's job"
    fi
  done
  [ "$fails" -eq 0 ] && ok "and no compiler came with it"

  # PID 1 IS THE WRAPPER, asked of the image rather than of the Dockerfile.
  # test/test_vpp_entrypoint.sh proves the wrapper waits for the drain; this
  # proves the image is actually running it, which is the half a file cannot
  # answer.
  ep=$(docker image inspect "prisma-vpp:$VERSION" --format '{{json .Config.Entrypoint}}')
  case "$ep" in
    *vpp-entrypoint*) ok "PID 1 in the dataplane image is the wrapper" ;;
    *) bad "the image's entrypoint is $ep, so a stop would signal VPP with no drain in front of it" ;;
  esac
  # AND THE DROP-IN IS IN THERE, because the wrapper reads the drain out of
  # it and one that finds none says so and drains nothing.
  if docker run --rm --entrypoint sh "prisma-vpp:$VERSION" -c \
       'grep -q "^ExecStop" /etc/systemd/system/vpp.service.d/vpp-stop-drain.conf' \
       >/dev/null 2>&1; then
    ok "and the drain it reads is in the image"
  else
    bad "the image carries no vpp-stop-drain.conf, so the wrapper would start VPP and drain nothing on the way down"
  fi

  echo "==> the log image (#550), started"
  # The same rule as the dataplane's: it is the dataplane's layers and ONE
  # binary, compiled in a stage that does not ship.
  for tool in gcc cc; do
    if docker run --rm --entrypoint sh "prisma-log:$VERSION" -c "command -v $tool" >/dev/null 2>&1; then
      bad "the log image carries $tool: its compiler stage leaked into it"
    fi
  done
  if docker run --rm --entrypoint sh "prisma-log:$VERSION" -c \
       'test -x /usr/bin/prisma-logd' >/dev/null 2>&1; then
    ok "the log image carries prisma-logd and no compiler"
  else
    bad "the log image has no /usr/bin/prisma-logd"
  fi

  echo "==> the IKE image (#628), started"
  # charon started inside it (in a namespace of its own: NET_ADMIN for its
  # XFRM socket and nothing of the host's), asked which algorithms it
  # loaded - the suites docs/sdwan.md 4 allows must all be there, ECP and
  # Curve25519 included, since a missing plugin is a proposal refused at a
  # peer's first message - and the daemon's own modules imported.
  ikeout=$(docker run --rm --cap-add NET_ADMIN --entrypoint sh "prisma-ike:$VERSION" -c '
    mkdir -p /run/prisma-routing/ike /var/log/prisma-routing/ike
    /usr/lib/ipsec/charon >/dev/null 2>&1 &
    n=0; until [ -S /run/prisma-routing/ike/charon.vici ] || [ $n -ge 30 ]; do sleep 0.2; n=$((n+1)); done
    algs=$(swanctl --list-algs --uri unix:///run/prisma-routing/ike/charon.vici 2>&1)
    for a in AES_GCM_16 AES_CBC HMAC_SHA2_256_128 HMAC_SHA2_384_192 \
             PRF_HMAC_SHA2_384 ECP_256 ECP_384 CURVE_25519 MODP_2048; do
      echo "$algs" | grep -q "$a" || echo "no $a"
    done
    python3 -c "import sys; sys.path.insert(0, \"/usr/lib/prisma-ike\"); import ikesync, vici, vpp_papi" 2>&1 | tail -1
    test -x /usr/local/bin/prisma-ike-entrypoint || echo "no entrypoint"
    echo done' 2>&1)
  if [ "$(echo "$ikeout" | tail -1)" = done ] && [ "$(echo "$ikeout" | wc -l)" -eq 1 ]; then
    ok "the IKE image runs charon with AES-GCM, AES-CBC, SHA-2, ECP and Curve25519, and its daemon imports"
  else
    bad "the IKE image is incomplete: $(echo "$ikeout" | tr '\n' ' ')"
  fi

  echo "==> the PPPoE client in the IKE image (#643)"
  # pppd and rp-pppoe where the daemon looks for them, the daemon imports,
  # its entrypoint is there, and `ip` for its ip-up.
  pcout=$(docker run --rm --entrypoint sh "prisma-ike:$VERSION" -c '
    test -x /usr/sbin/pppd || echo "no pppd"
    ls /usr/lib/pppd/*/rp-pppoe.so >/dev/null 2>&1 || echo "no rp-pppoe.so"
    command -v ip >/dev/null 2>&1 || echo "no ip"
    python3 -c "import sys; sys.path.insert(0, \"/usr/lib/prisma-ike\"); import pppoed" 2>&1 | tail -1
    test -x /usr/local/bin/prisma-pppoe-client-entrypoint || echo "no entrypoint"
    echo done' 2>&1)
  if [ "$(echo "$pcout" | tail -1)" = done ] && [ "$(echo "$pcout" | wc -l)" -eq 1 ]; then
    ok "the IKE image carries pppd with rp-pppoe, ip, and the PPPoE client's daemon"
  else
    bad "the PPPoE client is incomplete in the IKE image: $(echo "$pcout" | tr '\n' ' ')"
  fi

  echo "==> the PPPoE image (#597), started"
  for tool in gcc cc cmake; do
    if docker run --rm --entrypoint sh "prisma-bng:$VERSION" -c "command -v $tool" >/dev/null 2>&1; then
      bad "the PPPoE image carries $tool: its compiler stage leaked into it"
    fi
  done
  # THE DAEMON LOADS EVERY MODULE THE VTY CAN NAME, asked of the image: a
  # module missing or linked against a library the runtime stage did not
  # install is a container that exits at start on a box with PPPoE. accel-
  # pppd reads the file, loads the modules and stops on the first it cannot.
  bngout=$(docker run --rm --entrypoint sh "prisma-bng:$VERSION" -c '
    for m in vyos_vpp pppoe auth_pap auth_chap_md5 auth_mschap_v2 radius \
             chap-secrets ippool pppd_compat log_file; do
      f=/usr/lib64/accel-ppp/lib$m.so
      [ -f "$f" ] || { echo "missing $m"; continue; }
      ldd "$f" | grep -q "not found" && echo "unlinked $m"
    done
    ldd /usr/sbin/accel-pppd | grep -q "not found" && echo "unlinked accel-pppd"
    test -x /usr/lib/prisma-bng/session || echo "no session hook"
    test -x /usr/bin/prisma-bng-cli || echo "no cli wrapper"
    command -v ip >/dev/null || echo "no ip"
    command -v vppctl >/dev/null || echo "no vppctl"
    echo done' 2>&1)
  if [ "$(echo "$bngout" | tail -1)" = done ] && [ "$(echo "$bngout" | wc -l)" -eq 1 ]; then
    ok "the PPPoE image carries accel-pppd, every module it is configured with, linked"
  else
    bad "the PPPoE image is incomplete: $(echo "$bngout" | tr '\n' ' ')"
  fi

  echo "==> the control-plane image, asked its version"
  # /usr/lib/frr, not the PATH: FRR installs its daemons there and puts none
  # of them on the PATH, so `bgpd --version` is "executable file not found"
  # and reads like an image without FRR in it.
  frr=$(docker run --rm --entrypoint /usr/lib/frr/bgpd "prisma-frr:$VERSION" --version 2>&1 | head -1)
  # The package pin carries a Debian revision (10.7.1-0~deb12u1) and the
  # daemon prints the upstream version (10.7.1), so the comparison is against
  # the part they share rather than against the whole string.
  if echo "$frr" | grep -q "${FRR_VERSION%%-*}"; then
    ok "FRR is the pinned ${FRR_VERSION%%-*}"
  else
    bad "the image resolved an FRR that is not the pin: $frr"
  fi

  if [ "$fails" -eq 0 ]; then
    echo "IMAGES PASSED"
  else
    echo "IMAGES FAILED: $fails check(s)"
    exit 1
  fi
  exit 0
fi

if [ "$TARGET" = compose-check ]; then
  # THE STACK, STARTED AND STOPPED FOR REAL, and the one question it is here
  # to answer: does a `docker compose stop` drain before the dataplane dies?
  # Everything else about decision 4 is proven with stubs
  # (test/test_vpp_entrypoint.sh) or read off a file - this is the only place
  # the actual supervisor sends the actual signal to the actual image (#396).
  #
  # The shipped appliance/compose.yaml is used as it ships, with ONE override
  # layered on top: its volumes are the box's paths - /etc/vpp, /dev/vfio,
  # /var/log/prisma-routing - which this machine has not got. The override
  # replaces those and nothing else, so `stop_grace_period`, `network_mode`,
  # the entrypoint and the image tags are the shipped ones under test.
  fails=0
  bad() { echo "  [FAIL] $*"; fails=$((fails + 1)); }
  ok()  { echo "  [ ok ] $*"; }

  CDIR=$(mktemp -d)
  trap 'docker compose -p prismacheck -f "$REPO/appliance/compose.yaml" -f "$CDIR/override.yaml" -f "$CDIR/devices.yaml" down -t 5 >/dev/null 2>&1; rm -rf "$CDIR" "$CTX"' EXIT
  mkdir -p "$CDIR/vpp" "$CDIR/run" "$CDIR/log" "$CDIR/frr"
  # A dataplane with no card and no DPDK: this check is about the STOP, and a
  # VPP that spends its startup failing to bind a NIC this machine does not
  # have would fail it for a reason that is not the question.
  # DPDK ON, AND WORKERS PINNED, because that is what an appliance runs and
  # because the privileges below are only interesting against it: a VPP with
  # the EAL disabled starts under no privileges at all and would report this
  # check green on a container that could not run the product (#396).
  #
  # `no-pci`: this machine has no card DPDK can bind, which is the gap #28
  # records. The EAL still initialises, still wants its hugepages and still
  # calls set_mempolicy, which is the part being measured here.
  #
  # `gid vpp` IN BOTH STANZAS, which is what appliance/etc/vpp-base.conf
  # writes and what this check left at `gid 0` for its whole life. It is the
  # difference between measuring the product and measuring the check: with
  # gid 0 the CLI socket comes out root's on any box, so the one thing an
  # operator account needs from that socket was never being read (#426).
  #
  # The plugins stanza is the one appliance/prisma-routing-tune writes on a
  # tuned box - default, bpa, linux_cp, linux_nl - and not a shorter list
  # chosen here. With `plugin default { disable }` even `create tap` is not a
  # command this VPP has, so a check written against that list would be
  # measuring a dataplane the product never runs.
  cat > "$CDIR/vpp/startup.conf" <<CONF
unix { nodaemon cli-listen /run/vpp/cli.sock gid vpp }
api-segment { gid vpp }
cpu { main-core 1 corelist-workers 2-3 }
dpdk { no-pci }
plugins {
  plugin default { enable }
  plugin bpa_plugin.so { enable }
  plugin linux_cp_plugin.so { enable }
  plugin linux_nl_plugin.so { enable }
}
CONF
  cat > "$CDIR/override.yaml" <<OVR
services:
  vpp:
    volumes:
      - $CDIR/vpp:/etc/vpp:ro
      - $CDIR/run:/run/vpp
      - $CDIR/log:/var/log/prisma-routing
  frr:
    volumes:
      - $CDIR/frr:/etc/frr
      - $CDIR/frr:/var/run/frr
  bng:
    volumes:
      - $CDIR/run:/run/vpp
      - $CDIR/bng:/etc/prisma-routing/bng:ro
      - $CDIR/bngrun:/run/prisma-routing/bng
      - $CDIR/log:/var/log/prisma-routing
OVR

  # THE FRAGMENT THE UNIT GENERATES, generated the way the unit generates it
  # (#396). prisma-routing-containers.service runs
  # `bind-dataplane-nic --compose-devices` into a file and hands that file to
  # `docker-compose -f`, so the file has to be one compose accepts - and the
  # case that is easy to get wrong is the box that names no card, where the
  # mode used to print nothing at all and compose refuses an empty file with
  # "Top level object needs to be a mapping".
  #
  # THIS MACHINE IS THAT BOX. It has no card DPDK can bind (#28), and the
  # startup.conf above says `no-pci` - so the fragment generated from it is
  # the empty-list one, and starting the stack with it layered on is the
  # direct measurement that a no-pci box can run the containers at all.
  # PRISMA_STARTUP_CONF and not PRISMA_ROOT: the file the container reads is
  # $CDIR/vpp/startup.conf, mounted at /etc/vpp, and pointing the mode at the
  # same copy is what makes the fragment describe THIS check's dataplane
  # rather than a second one written to suit it.
  PRISMA_STARTUP_CONF=$CDIR/vpp/startup.conf \
    sh "$REPO/appliance/bind-dataplane-nic" --compose-devices \
    > "$CDIR/devices.yaml" 2>/dev/null || true
  if grep -q "^services:" "$CDIR/devices.yaml"; then
    ok "the generated device fragment is a mapping compose can read"
  else
    bad "bind-dataplane-nic --compose-devices wrote something compose refuses: $(head -c 120 "$CDIR/devices.yaml")"
  fi

  echo "==> the stack, started by compose"
  export PRISMA_VERSION=$VERSION
  # THE NUMBER THE BOX WOULD PASS IN. On an appliance it is the gid of the
  # box's own `vpp` group; here it is this user's, which is a gid this
  # machine really has - what is being measured is that the CLI socket comes
  # out owned by the number that was passed, and not by the image's 999.
  # Without it an operator account on the box is told "the dataplane is not
  # answering" by a dataplane that answers root (#426).
  export PRISMA_VPP_GID=$(id -g)
  if ! docker compose -p prismacheck -f "$REPO/appliance/compose.yaml" \
       -f "$CDIR/override.yaml" -f "$CDIR/devices.yaml" up -d >/dev/null 2>&1; then
    bad "compose could not start the stack"
  else
    _n=0
    while [ "$_n" -lt 30 ] && ! docker compose -p prismacheck \
        -f "$REPO/appliance/compose.yaml" -f "$CDIR/override.yaml" -f "$CDIR/devices.yaml" \
        exec -T vpp vppctl show version >/dev/null 2>&1; do
      sleep 1; _n=$((_n + 1))
    done
    if docker compose -p prismacheck -f "$REPO/appliance/compose.yaml" \
       -f "$CDIR/override.yaml" -f "$CDIR/devices.yaml" exec -T vpp vppctl show plugins 2>/dev/null \
       | grep -q bpa_plugin; then
      ok "the dataplane came up under compose, with the plugin, in ${_n}s"
    else
      bad "the dataplane did not answer under compose after ${_n}s"
    fi

    # WITHOUT `privileged: true`, and the EAL is what says so: it is the
    # first thing that fails when SYS_NICE is missing, with
    # "set_mempolicy: Operation not permitted" and then
    # "rte_eal_init failed: Cannot allocate memory". A dpdk plugin that
    # loaded is an EAL that came up under the capability set in the shipped
    # compose file.
    # grep -v on the comments first: the file EXPLAINS that it is not
    # privileged, and the sentence saying so contains the words. Measured -
    # this check went red on its own documentation.
    if grep -v '^[[:space:]]*#' "$REPO/appliance/compose.yaml" \
       | grep -q "privileged: *true"; then
      bad "appliance/compose.yaml is back to privileged: true, so this check no longer measures a narrowed dataplane"
    elif docker compose -p prismacheck -f "$REPO/appliance/compose.yaml" \
         -f "$CDIR/override.yaml" -f "$CDIR/devices.yaml" exec -T vpp vppctl show plugins 2>/dev/null \
         | grep -q dpdk_plugin; then
      ok "and DPDK initialised with no privileged flag, on cap_add alone"
    else
      bad "the DPDK plugin is not loaded, so the EAL did not come up: the capability set in appliance/compose.yaml is short of what the dataplane needs"
    fi

    # A TAP, WHICH IS WHAT NET_ADMIN IS FOR. linux_cp pairs every dataplane
    # card into Linux through one, and on a one-card box the address the
    # operator reaches moves onto that pair. Measured with the capability
    # removed: `create tap: ioctl(TUNSETIFF): Operation not permitted`, and
    # with it, `tap0`.
    tapout=$(docker compose -p prismacheck -f "$REPO/appliance/compose.yaml" \
             -f "$CDIR/override.yaml" -f "$CDIR/devices.yaml" exec -T vpp vppctl create tap 2>&1 | head -1)
    case "$tapout" in
      tap[0-9]*) ok "and linux_cp's door is open: created $tapout" ;;
      *) bad "the dataplane could not create a TAP ('$tapout'), so linux_cp would pair no card into Linux and the control plane would route over nothing" ;;
    esac

    # THE BINARY API, ON THIS HOST'S /dev/shm, WHICH IS WHERE THE VTY LOOKS.
    # prismash is a host tool - one of the costs written on #396 - and it
    # maps /dev/shm/global_vm and /dev/shm/vpe-api. Docker gives a container
    # its own 64 MB /dev/shm by default, and the segments then exist only
    # inside it: the box would run, forward, and have a VTY that cannot
    # commit anything. `ipc: host` in the shipped compose file is what puts
    # them here, and this reads THIS MACHINE's /dev/shm rather than the
    # container's, because the container's is not the question.
    if [ -e /dev/shm/global_vm ] && [ -e /dev/shm/vpe-api ]; then
      ok "the API segments are on the host's /dev/shm, where the VTY maps them"
    else
      bad "the dataplane's API segments are not on this host's /dev/shm, so prismash - which runs on the box and not in a container - would have no binary API and every commit would fail: appliance/compose.yaml needs ipc: host"
    fi

    # THE CONTROL PLANE IS ACTUALLY ROUTING, and this is the reading whose
    # absence cost four lab runs. The image used to run
    # `/usr/lib/frr/frrinit.sh start` as its command; that script starts
    # watchfrr and RETURNS, so PID 1 exited - and on an installed box
    # `prismash --load` was told `router bgp 65000: bgpd is not running` and
    # refused the whole saved configuration. Nothing here looked, because
    # nothing here asked the control plane a question.
    #
    # bgpd SPECIFICALLY, and not "some daemon is up": which daemons run is
    # /etc/frr/daemons' business, the override below enables bgpd the way the
    # installer does on a box, and bgpd is the one the validator asks about.
    printf 'zebra=yes\nbgpd=yes\nmgmtd=yes\nstaticd=yes\n' > "$CDIR/frr/daemons"
    docker compose -p prismacheck -f "$REPO/appliance/compose.yaml" \
      -f "$CDIR/override.yaml" -f "$CDIR/devices.yaml" restart frr >/dev/null 2>&1
    _n=0
    while [ "$_n" -lt 30 ] && ! docker compose -p prismacheck \
        -f "$REPO/appliance/compose.yaml" -f "$CDIR/override.yaml" \
        -f "$CDIR/devices.yaml" exec -T frr sh -c 'pidof bgpd' >/dev/null 2>&1; do
      sleep 1; _n=$((_n + 1))
    done
    if docker compose -p prismacheck -f "$REPO/appliance/compose.yaml" \
       -f "$CDIR/override.yaml" -f "$CDIR/devices.yaml" \
       exec -T frr sh -c 'pidof bgpd' >/dev/null 2>&1; then
      ok "and bgpd is running in the control plane, as /etc/frr/daemons asks"
    else
      bad "bgpd is not running in the control-plane container although /etc/frr/daemons enables it: prismash --load refuses a saved configuration that names 'router bgp', so a box booting on this stack comes up with no BGP and no CGNAT at all"
    fi

    # AND THE CLI SOCKET CARRIES THAT GROUP, read off the bind mount from
    # outside the container - which is where the box's operator accounts
    # look at it from.
    sockgid=$(stat -c %g "$CDIR/run/cli.sock" 2>/dev/null)
    if [ "$sockgid" = "$PRISMA_VPP_GID" ]; then
      ok "and the dataplane's CLI socket is group $sockgid, the one it was given"
    else
      bad "the CLI socket is group '${sockgid:-<not there>}' and the stack was given $PRISMA_VPP_GID: on a box that number is the operator accounts' own group, and a socket carrying the image's instead tells every one of them the dataplane is not answering"
    fi

    # AND IT RUNS CONFINED, which is a reading this check did not take and
    # should have. Docker loads its `docker-default` AppArmor profile before
    # starting a container on a kernel that has AppArmor enabled - and on a
    # box WITHOUT apparmor_parser it does not start the container at all:
    # `exec: "apparmor_parser": executable file not found in $PATH`. That is
    # what an installed box did (#426), while this check passed on a build
    # host that has had the package all along. Reading the profile here is
    # what makes the two boxes comparable.
    prof=$(docker compose -p prismacheck -f "$REPO/appliance/compose.yaml" \
           -f "$CDIR/override.yaml" -f "$CDIR/devices.yaml" \
           exec -T vpp cat /proc/self/attr/current 2>/dev/null | tr -d '\0')
    # TWO HOLES OF ONE WORD EACH, and not one hole holding "docker-default
    # (enforce)". A hole that swallows a word is how a page keeps a word the
    # box stopped printing, and test/test_wiki_screens.py counts them: this
    # line was the sixth against a ceiling of five, which is a ceiling that
    # may only go down.
    case "$prof" in
      *docker-default*)
        case "$prof" in
          *"(enforce)"*) _mode=enforcing ;;
          *) _mode=complaining ;;
        esac
        ok "and the dataplane runs confined by ${prof%% *}, $_mode" ;;
      unconfined*)
        # Not a failure here: a build host with AppArmor disabled is a
        # legitimate machine and this check must not depend on which one it
        # is. What it must not do is stay silent about which was measured.
        echo "  [info] this host runs containers unconfined, so the profile"
        echo "         the appliance gets was not measured by this run" ;;
      *)
        echo "  [info] could not read the container's AppArmor profile" ;;
    esac

    # AND THE KERNEL HAS THE OOM SCORE, read off /proc and not off the
    # compose file. `oom_score_adj` is a key compose 1.29.2 parses under the
    # 3.9 schema; whether it reaches the kernel is a different question, and
    # a box whose dataplane is choosable while a file says it is not is
    # exactly the shape #328 was about. -1000 takes VPP out of selection:
    # the 2 GB box that killed it while it held 19 MB resident is in
    # vpp-oom-protect.conf with the rest of the measurement.
    vpppid=$(docker compose -p prismacheck -f "$REPO/appliance/compose.yaml" \
             -f "$CDIR/override.yaml" -f "$CDIR/devices.yaml" \
             ps -q vpp 2>/dev/null \
             | head -1 | xargs -r docker inspect -f '{{.State.Pid}}' 2>/dev/null)
    oomadj=$(cat "/proc/${vpppid:-0}/oom_score_adj" 2>/dev/null)
    case "$oomadj" in
      -1000) ok "and the kernel has the dataplane out of the OOM killer's choice" ;;
      "") bad "could not read /proc/${vpppid:-?}/oom_score_adj, so nothing here says whether the containerised dataplane is choosable by the OOM killer" ;;
      *) bad "the containerised dataplane's oom_score_adj is $oomadj and not -1000, so the kernel may kill the dataplane for somebody else's allocation - which is how it came to be killed on a 2 GB box while holding 19 MB" ;;
    esac

    # AND THE WORKERS ARE WHERE startup.conf PUT THEM. The tuner computes
    # `corelist-workers` from the NIC's NUMA node and the physical cores, and
    # a container that confines the process to some other set would leave
    # those threads wherever the cgroup allowed - quietly, at a fraction of
    # the forwarding, which is the failure this whole product's tuning
    # exists to prevent.
    thr=$(docker compose -p prismacheck -f "$REPO/appliance/compose.yaml" \
          -f "$CDIR/override.yaml" -f "$CDIR/devices.yaml" exec -T vpp vppctl show threads 2>/dev/null)
    cores=$(printf '%s' "$thr" | awk '$2 ~ /^vpp_wk_/ {print $(NF-3)}' | sort -n | tr '\n' ' ')
    case "$cores" in
      "2 3 ") ok "and both workers are on the cores startup.conf named: 2 3" ;;
      "") bad "the dataplane reported no worker threads at all: $(printf '%s' "$thr" | head -2)" ;;
      *) bad "the workers are on core(s) '$cores' and startup.conf asked for 2 and 3: the container placed them somewhere the tuning did not" ;;
    esac
  fi

  # LOGGING ON, so the drain takes its real branch. With it off the command
  # answers "logging is not enabled; nothing to drain" and returns before the
  # suspend - which proves the wrapper RAN it, and not that the path a box in
  # service takes works. There are no blocks to release on a dataplane with
  # no cards, so the honest claim this buys is the branch, not the record;
  # lab/ipfix-stop.sh is where a real allocation is drained and read off a
  # collector.
  # A COLLECTOR FIRST, and the refusal if there is none is the product's own
  # (#209): VPP's exporter has no destination unless something sets one, and
  # `bpa logging enable` says so rather than enabling an export to nowhere.
  # Loopback is the destination here because nothing needs to arrive - this
  # check reads the drain's answer, not a collector's.
  cexec() {
    docker compose -p prismacheck -f "$REPO/appliance/compose.yaml" \
      -f "$CDIR/override.yaml" -f "$CDIR/devices.yaml" exec -T vpp vppctl "$@" 2>&1
  }
  cexec set ipfix exporter collector 127.0.0.1 port 4739 src 127.0.0.1 \
    >/dev/null 2>&1
  logmsg=$(cexec bpa logging enable)
  case "$logmsg" in
    "") ok "logging enabled, so the drain below takes a box's own branch" ;;
    *)  bad "the dataplane would not enable logging ('$logmsg'), so the \
drain below cannot take the branch a box in service takes" ;;
  esac

  # THE PPPOE CONTAINER IS NOT PART OF `up` (#597). Its profile keeps it out,
  # so a box with no PPPoE never runs it; and the limits that keep a crash
  # or a leak in it away from forwarding are what compose hands the engine.
  # Created and not started: with no configuration generated, its
  # entrypoint would only say so and exit.
  echo "==> the PPPoE container (#597): out of 'up', and its limits"
  ccompose() {
    docker compose -p prismacheck -f "$REPO/appliance/compose.yaml" \
      -f "$CDIR/override.yaml" -f "$CDIR/devices.yaml" "$@"
  }
  if [ -z "$(ccompose ps -aq bng 2>/dev/null)" ]; then
    ok "'up' left the PPPoE container out: its profile is not active"
  else
    bad "'up' started the PPPoE container on a box with no PPPoE"
  fi
  # `up --no-start`, not `create`: compose v2's create takes no --no-deps,
  # and this must not touch the running vpp.
  ccompose --profile bng up --no-start --no-deps bng >/dev/null 2>&1 || true
  lim=$(docker inspect -f '{{.HostConfig.Memory}} {{.HostConfig.PidsLimit}} {{.HostConfig.OomScoreAdj}} {{.HostConfig.NetworkMode}}' \
        "$(ccompose --profile bng ps -aq bng 2>/dev/null)" 2>/dev/null || true)
  if [ "$lim" = "536870912 512 500 host" ]; then
    ok "named, it is created with 512 MB, 512 processes, OOM's first choice, on the host's network"
  else
    bad "the PPPoE container's limits reached the engine as '$lim'"
  fi
  ccompose --profile bng rm -f bng >/dev/null 2>&1 || true
  # And the PPPoE client's (#643), profiled the same way: a box whose WANs
  # do not dial never runs it.
  if [ -z "$(ccompose ps -aq pppoe-client 2>/dev/null)" ]; then
    ok "'up' left the PPPoE client's container out: its profile is not active"
  else
    bad "'up' started the PPPoE client's container on a box with no WAN dialling"
  fi

  echo "==> and stopped, which is the question"
  docker compose -p prismacheck -f "$REPO/appliance/compose.yaml" \
    -f "$CDIR/override.yaml" -f "$CDIR/devices.yaml" stop -t 30 >/dev/null 2>&1
  logs=$(docker compose -p prismacheck -f "$REPO/appliance/compose.yaml" \
         -f "$CDIR/override.yaml" -f "$CDIR/devices.yaml" logs vpp 2>/dev/null)

  # THE WRAPPER'S OWN LINE. Whatever the drain answered - blocks released, or
  # "logging is not enabled" on a box exporting nothing - it can only have
  # been answered by a dataplane that was still running when the stop began.
  # A container whose PID 1 is VPP prints nothing here at all.
  said=$(printf '%s' "$logs" | sed -n 's/.*vpp-entrypoint: //p' | head -1)
  # ONE WORD IN THE HOLE. The drain's own sentence is five words long, and a
  # verdict row whose slot swallows five words is a row a page can keep after
  # the product has stopped printing it - which test/test_wiki_screens.py
  # counts and refuses. The count is what this check is about anyway.
  nblocks=$(printf '%s' "$said" | sed -n 's/^released \([0-9][0-9]*\) .*/\1/p')
  case "$said" in
    "released "*) ok "the drain ran before the signal, releasing $nblocks block(s)" ;;
    "") bad "nothing in the container's log says the drain ran, so compose stopped the dataplane with no drain in front of it" ;;
    *)  bad "the drain answered '$said' rather than releasing: it did not take the branch a box in service takes" ;;
  esac

  # AND IT STOPPED WITHIN THE GRACE PERIOD rather than being killed at the
  # end of it: a box that is SIGKILLed after 30 s has not drained, it has
  # been cut off, and the exit code is how that is told apart.
  code=$(docker inspect -f '{{.State.ExitCode}}' \
         "$(docker compose -p prismacheck -f "$REPO/appliance/compose.yaml" \
            -f "$CDIR/override.yaml" -f "$CDIR/devices.yaml" ps -aq vpp 2>/dev/null)" 2>/dev/null)
  case "$code" in
    137) bad "the dataplane was SIGKILLed at the end of the grace period: the drain did not finish inside stop_grace_period" ;;
    "")  bad "the dataplane container's exit code could not be read" ;;
    *)   ok "and it exited on its own, code $code, inside the grace period" ;;
  esac

  if [ "$fails" -eq 0 ]; then
    echo "COMPOSE PASSED"
  else
    echo "COMPOSE FAILED: $fails check(s)"
    exit 1
  fi
  exit 0
fi

if [ "$TARGET" = save ]; then
  OUT=${OUT:-$REPO/prisma-routing-images.tar.gz}
  echo "==> saving both, which is what a medium would carry"
  # ONE save for the two images: they share the debian:12 base, and saving
  # them separately writes it twice. Measured: 84 MB for the dataplane alone
  # and 118 MB for both, not 84 + 90.
  # The log image (#550) is the dataplane's layers and one binary: in the
  # same save it costs that binary and nothing more.
  docker save "prisma-vpp:$VERSION" "prisma-frr:$VERSION" "prisma-mgmt:$VERSION" \
    "prisma-log:$VERSION" "prisma-bng:$VERSION" "prisma-ike:$VERSION" \
    | gzip -1 > "$OUT"
  printf '    %s  %s MB\n' "$OUT" "$(( $(wc -c < "$OUT") / 1048576 ))"
fi
