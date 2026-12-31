#!/bin/sh
# VPP's DPDK plugin, built from VPP's own source with this repository's patch
# (#765), because the packaged one drops the second port of a ConnectX-3.
#
#   sh tools/build-dpdk-plugin.sh <vpp version> <output file>
#   sh tools/build-dpdk-plugin.sh <vpp version> --kept    prints the path of the
#                                 one already built, or nothing, and builds none
#
# The version is the pin, `26.06-release`; the source is the tag it was cut
# from, `v26.06`. The rest of the dataplane stays fd.io's package.
#
# KEPT IN /var/cache/prisma, keyed on the version and the patch: it compiles
# DPDK, which no release changes. The release gate clones into a fresh
# directory, so a cache inside the tree would never be hit.
#
# BUILT AGAIN IT IS ANOTHER BUILD, with another build-id, and the CGNAT's
# plugin calls into this one at fixed offsets. After a new build run
# tools/dpdk-symbols.sh and commit the header; tools/build-images.sh refuses
# the pair when they differ.
set -e

REPO=$(cd "$(dirname "$0")/.." && pwd)
VPP_VERSION=${1:?the VPP version}
OUT=${2:?where the plugin goes}
PATCH=$REPO/build/vpp-dpdk-two-ports.patch
CACHE=${PRISMA_DPDK_CACHE:-/var/cache/prisma/dpdk-plugin}
TAG=v${VPP_VERSION%-release}
KEY=$VPP_VERSION-$(sha256sum < "$PATCH" | cut -c1-16)
KEPT=$CACHE/$KEY/dpdk_plugin.so

if [ "$OUT" = --kept ]; then
  [ ! -s "$KEPT" ] || echo "$KEPT"
  exit 0
fi
if [ -s "$KEPT" ] && (cd "$CACHE/$KEY" && sha256sum -c --quiet dpdk_plugin.so.sha256); then
  echo "==> DPDK plugin for VPP $VPP_VERSION, kept from an earlier build"
  cp "$KEPT" "$OUT"
  exit 0
fi

echo "==> DPDK plugin for VPP $VPP_VERSION, from $TAG with the patch"
mkdir -p "$CACHE/$KEY"
# https, not http: a network that lets only 443 out stopped here once.
docker run --rm -i -v "$PATCH:/two-ports.patch:ro" -v "$CACHE/$KEY:/out" \
  -e TAG="$TAG" -e OWNER="$(id -u):$(id -g)" debian:12 sh -e <<'BUILD'
export DEBIAN_FRONTEND=noninteractive UNATTENDED=y
apt-get update -qq
apt-get install -y -qq git make sudo lsb-release python3 ca-certificates curl > /dev/null
git clone -q --depth 1 -b "$TAG" https://github.com/FDio/vpp.git /vpp
cd /vpp
git config --global --add safe.directory /vpp
git apply /two-ports.patch
sed -i 's#http://github#https://github#g' build/external/packages/*.mk
make install-dep > /tmp/dep.log 2>&1 || { tail -20 /tmp/dep.log; exit 1; }
make install-ext-deps > /tmp/ext.log 2>&1 || { tail -40 /tmp/ext.log; exit 1; }
make -C build-root PLATFORM=vpp TAG=vpp vpp-configure > /tmp/conf.log 2>&1 \
  || { tail -40 /tmp/conf.log; exit 1; }
cd build-root/build-vpp-native/vpp
PATH=/opt/vpp/external/x86_64/bin:$PATH ninja dpdk_plugin > /tmp/plugin.log 2>&1 \
  || { tail -40 /tmp/plugin.log; exit 1; }
so=$(find . -name dpdk_plugin.so -type f | head -1)
strip -g -o /out/dpdk_plugin.so.new "$so"
cd /out
mv dpdk_plugin.so.new dpdk_plugin.so
sha256sum dpdk_plugin.so > dpdk_plugin.so.sha256
chown "$OWNER" dpdk_plugin.so dpdk_plugin.so.sha256
BUILD
[ -s "$KEPT" ] || { echo "error: no plugin came out of the build" >&2; exit 1; }
cp "$KEPT" "$OUT"
