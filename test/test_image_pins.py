#!/usr/bin/env python3
"""The runtime images, read off their Dockerfiles rather than started.

WHY A FILE-READING CHECK AT ALL, when `sh tools/build-images.sh check` starts
both images and asks them what they hold. Because that one needs docker, a
network and four minutes, and `make test` has none of the three. What it
cannot answer and this one can is whether the pins in the two Dockerfiles are
still the pins the MEDIUM installs: those drift with an edit, silently, and
the image that carries the other version starts, runs, and is a second
product.

The class is #396's, and it is the same argument appliance/build-upgrade.sh
makes about the artifact: the version a box runs is a fact about this
repository, written in one place and read everywhere else. Three readers of
that fact now - the medium, the artifact and the images.
"""
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(HERE)
fails = 0


def ok(msg):
    print(f"  [ ok ] {msg}")


def bad(msg):
    global fails
    fails += 1
    print(f"  FAIL: {msg}")


def read(*parts):
    with open(os.path.join(REPO, *parts), encoding="utf-8") as f:
        return f.read()


def iso_pin(name):
    """The version appliance/build-iso.sh installs into the medium."""
    m = re.search(rf"^{name}=\$\{{{name}:-([^}}]+)\}}",
                  read("appliance", "build-iso.sh"), re.M)
    return m.group(1) if m else None


def arg_pin(dockerfile, name):
    """The default a Dockerfile's ARG carries, which is what an unargued
    `docker build` uses - and `docker build` is run unargued by hand far more
    often than through the tool."""
    m = re.search(rf"^ARG {name}=(.+)$", read("build", dockerfile), re.M)
    return m.group(1).strip() if m else None


print("=== the images pin what the medium installs ===")
for dockerfile, name in (("Dockerfile.vpp", "VPP_VERSION"),
                         ("Dockerfile.frr", "FRR_VERSION")):
    want, got = iso_pin(name), arg_pin(dockerfile, name)
    if want is None:
        bad(f"appliance/build-iso.sh no longer pins {name}, so nothing here "
            f"knows what the medium installs")
    elif got is None:
        bad(f"build/{dockerfile} carries no ARG {name}, so an unargued "
            f"`docker build` takes whatever the repository holds today")
    elif want != got:
        bad(f"build/{dockerfile} pins {name}={got} and the medium installs "
            f"{want}: a box upgraded to the images would change its {name} "
            f"without a release saying so")
    else:
        ok(f"{dockerfile}: {name}={got}, the same the medium installs")

print("\n=== and the tool reads the pin rather than repeating it ===")
# A THIRD COPY IS WHAT THIS PREVENTS. The ARG defaults above are for a human
# typing `docker build`; the tool passes --build-arg, and if it carried its
# own literal there would be two numbers to keep equal instead of one.
tool = read("tools", "build-images.sh")
if "build-iso.sh" in tool and "--build-arg" in tool:
    ok("tools/build-images.sh takes both pins out of appliance/build-iso.sh")
else:
    bad("tools/build-images.sh no longer reads the pins out of "
        "appliance/build-iso.sh, so the images and the medium have two "
        "sources for one fact")
for name in ("26.06", "10.7.1"):
    if re.search(rf"^[^#]*{re.escape(name)}", tool, re.M):
        bad(f"tools/build-images.sh writes {name} in its own code: the pin "
            f"belongs in appliance/build-iso.sh, and a copy here is a copy "
            f"that can be right while the other is not")
ok("and it writes neither version in its own code")

print("\n=== the dataplane image carries the crypto engines (#627) ===")
# Without them no WireGuard packet crosses the dataplane: measured for #625,
# sw_scheduler alone and "Keypair error" in wg4-output-tun on every packet.
# At the pin, like every other VPP package in the image.
if re.search(r"^\s*vpp-crypto-engines=\$\{VPP_VERSION\}",
             read("build", "Dockerfile.vpp"), re.M):
    ok("Dockerfile.vpp installs vpp-crypto-engines at the VPP pin")
else:
    bad("build/Dockerfile.vpp does not install vpp-crypto-engines="
        "${VPP_VERSION}: a WireGuard tunnel on that image forwards nothing")

print("\n=== the runtime images are not the build image ===")
# build/Dockerfile.dev carries gcc, cmake, ninja, gdb and the -dev packages
# because its whole job is to compile the plugin. An appliance image that
# carries them ships a build environment to every customer, and `check`'s
# equivalent assertion can only run where docker can.
vpp_df = read("build", "Dockerfile.vpp")
frr_df = read("build", "Dockerfile.frr")
for what, df in (("Dockerfile.vpp", vpp_df), ("Dockerfile.frr", frr_df)):
    for pkg in ("vpp-dev", "libvppinfra-dev", "build-essential", "cmake",
                "ninja-build", "gdb"):
        if re.search(rf"^\s*{re.escape(pkg)}[=\s\\]", df, re.M):
            bad(f"build/{what} installs {pkg}: that is build/Dockerfile.dev's "
                f"job, and an appliance image carrying a compiler ships one "
                f"to every customer")
    ok(f"{what} installs nothing that builds")

print("\n=== the transceiver read's offsets are the pinned VPP's (#590) ===")
# src/plugins/bpa/bpa_dpdk_syms.h holds where five DPDK functions sit inside
# dpdk_plugin.so, read by tools/dpdk-symbols.sh from vpp-dbg for ONE build.
# The plugin refuses a different build at run time (bpa_transceiver.c compares
# the build-id), so a pin moved without re-running the tool is not a crash on
# a box - it is every transceiver read saying "unavailable". This is where
# that is caught instead: the header names the VPP it was read from, and it
# must be the one every image and the medium install.
syms = read("src", "plugins", "bpa", "bpa_dpdk_syms.h")
m = re.search(r'BPA_DPDK_SYMS_VPP_VERSION "([^"]+)"', syms)
pins = {"appliance/build-iso.sh": iso_pin("VPP_VERSION"),
        "build/Dockerfile.dev": arg_pin("Dockerfile.dev", "VPP_VERSION"),
        "build/Dockerfile.vpp": arg_pin("Dockerfile.vpp", "VPP_VERSION")}
if not m:
    bad("bpa_dpdk_syms.h names no VPP version")
else:
    for where, pin in pins.items():
        if pin != m.group(1):
            bad(f"bpa_dpdk_syms.h was read from VPP {m.group(1)} and {where} "
                f"pins {pin}: run tools/dpdk-symbols.sh")
    ok(f"bpa_dpdk_syms.h is VPP {m.group(1)}'s, the pin of all three")
if not re.search(r'BPA_DPDK_SYMS_BUILD_ID "[0-9a-f]{40}"', syms):
    bad("bpa_dpdk_syms.h carries no 40-digit build-id to compare")
symtool = read("tools", "dpdk-symbols.sh")
want = re.search(r'^SYMS="([^"]+)"', symtool, re.M).group(1).split()
src = read("src", "plugins", "bpa", "bpa_transceiver.c")
for sym in want:
    d = "BPA_DPDK_OFF_" + sym.upper()
    if not re.search(rf"^#define {d} 0x[0-9a-f]+$", syms, re.M):
        bad(f"bpa_dpdk_syms.h has no offset for {sym}")
    if d not in src:
        bad(f"bpa_transceiver.c does not call {sym} through {d}")
ok(f"the {len(want)} functions the tool reads are the ones the plugin calls")

print("\n=== the WireGuard peer layout is the pinned VPP's (#627) ===")
# src/plugins/bpa/bpa_wg_syms.h holds where wireguard_plugin.so keeps its
# peer pool and where in a peer the handshake time sits, read by
# tools/wg-symbols.sh from vpp-dbg for ONE build. bpa_wireguard.c refuses a
# different build at run time, so a pin moved without re-running the tool is
# `show tunnel` saying the handshake age is unavailable on every box - caught
# here instead, as the transceiver's offsets are above.
wsyms = read("src", "plugins", "bpa", "bpa_wg_syms.h")
m = re.search(r'BPA_WG_SYMS_VPP_VERSION "([^"]+)"', wsyms)
if not m:
    bad("bpa_wg_syms.h names no VPP version")
else:
    for where, pin in pins.items():
        if pin != m.group(1):
            bad(f"bpa_wg_syms.h was read from VPP {m.group(1)} and {where} "
                f"pins {pin}: run tools/wg-symbols.sh")
    ok(f"bpa_wg_syms.h is VPP {m.group(1)}'s, the pin of all three")
if not re.search(r'BPA_WG_SYMS_BUILD_ID "[0-9a-f]{40}"', wsyms):
    bad("bpa_wg_syms.h carries no 40-digit build-id to compare")
wsrc = read("src", "plugins", "bpa", "bpa_wireguard.c")
for d in ("PEER_POOL", "DST", "FLAGS", "WG_SW_IF_INDEX", "PERSISTENT_KEEPALIVE_INTERVAL",
          "LAST_SENT_PACKET", "LAST_RECEIVED_PACKET", "SESSION_DERIVED"):
    if not re.search(rf"^#define BPA_WG_OFF_{d} (0x[0-9a-f]+|[0-9]+)$",
                     wsyms, re.M):
        bad(f"bpa_wg_syms.h has no offset for {d.lower()}")
    if f"BPA_WG_OFF_{d}" not in wsrc:
        bad(f"bpa_wireguard.c does not read {d.lower()} through its offset")
for d in ("BPA_WG_EP_OFF_ADDR", "BPA_WG_EP_OFF_PORT", "BPA_WG_FLAGS_SIZE"):
    if not re.search(rf"^#define {d} [0-9]+$", wsyms, re.M):
        bad(f"bpa_wg_syms.h does not say {d}: the endpoint's layout or the "
            f"flags' width would be assumed rather than read")
    if d not in wsrc:
        bad(f"bpa_wireguard.c does not use {d}")
ok("the pool and the seven fields the command reads have their offsets")

print("\n=== the plugin is copied in, never compiled there ===")
# A plugin compiled against one VPP and loaded by another does not load, and
# that is the entire reason this product pins a VPP version. Building it
# inside the image would be a second compile against a second apt resolution,
# on a different day.
if "COPY vpp_plugins/" not in vpp_df:
    bad("build/Dockerfile.vpp does not COPY the plugin in, so either the "
        "image has no CGNAT or it compiles its own - and a plugin built "
        "against a different VPP than the one loading it does not load")
elif re.search(r"^RUN.*(cmake|ninja|make)\b", vpp_df, re.M):
    bad("build/Dockerfile.vpp compiles inside the image: the plugin this "
        "repository built is the one that must be in it")
else:
    ok("the dataplane image takes the plugin this repository compiled")


# THE COPY INSTRUCTION, not the string. A Dockerfile mentions that file in
# its comment too, so `"vpp-stop-drain.conf" in text` is satisfied by a
# COPY that has been commented out - measured: that mutation passed.
def copies(df, name):
    """Is there an uncommented COPY whose text names `name`?"""
    joined, out = "", []
    for line in df.splitlines():
        if line.lstrip().startswith("#"):
            continue
        joined += line
        if joined.rstrip().endswith("\\"):
            joined = joined.rstrip()[:-1]
            continue
        out.append(joined)
        joined = ""
    return any(l.strip().startswith("COPY") and name in l for l in out)


print("\n=== the dataplane image runs the wrapper, and carries its drain ===")
# The ordering itself is test/test_vpp_entrypoint.sh's - it drives the
# wrapper with stubs and requires the drain's line first. What is read here
# is that the image will actually RUN it: an image whose entrypoint is vpp
# would take SIGTERM straight to the graph, and the release record for every
# block it held would be written into a dataplane that has stopped.
if not any(l.strip().startswith("ENTRYPOINT") and "vpp-entrypoint" in l
           for l in vpp_df.splitlines() if not l.lstrip().startswith("#")) \
        or not copies(vpp_df, "appliance/vpp-entrypoint"):
    bad("build/Dockerfile.vpp does not make appliance/vpp-entrypoint its "
        "ENTRYPOINT, so `docker stop` signals VPP with no drain in front of "
        "it and a stopped box looks exactly like one that fell over (#217)")
else:
    ok("PID 1 is the wrapper")
if not copies(vpp_df, "vpp-stop-drain.conf"):
    bad("build/Dockerfile.vpp does not copy the drain's drop-in in, and the "
        "wrapper reads the command out of it: it would start VPP and drain "
        "nothing on the way down")
else:
    ok("and the drop-in it reads the drain out of is in the image")
# NOT RETYPED. The whole argument for copying that file is that there is one
# statement of what stopping this dataplane means; a wrapper with the command
# written into it is a second one, which can be right while the drop-in is
# wrong.
entry = read("appliance", "vpp-entrypoint")
if "bpa stop-drain" in entry:
    bad("appliance/vpp-entrypoint writes the drain command in its own code: "
        "it is read out of the drop-in so that systemd and the container "
        "cannot come to disagree about what stopping means")
else:
    ok("and the wrapper reads that command rather than repeating it")

print("\n=== the compose file, read against the measurement it depends on ===")
# THE GRACE PERIOD IS NOT A TASTE. `docker stop` sends SIGTERM, waits
# stop_grace_period, and then SIGKILLs - and the drain runs inside that
# window. Too short and the release records are cut off mid-flight, which is
# the swallowed record again and shows up only on the boxes with the most
# blocks to give back. lab/ipfix-stop.sh measures the drain at 504 ms for one
# block, 500 ms of which is a deliberate suspend, and the slope past one
# block is unmeasured - so the floor here is generous on purpose and the
# comment says which number it comes from.
DRAIN_MEASURED_MS = 504
GRACE_FLOOR_S = 10
compose_path = os.path.join(REPO, "appliance", "compose.yaml")
if not os.path.exists(compose_path):
    bad("appliance/compose.yaml is gone, and tools/build-images.sh "
        "compose-check has nothing left to start")
else:
    compose = read("appliance", "compose.yaml")
    m = re.search(r"^\s*stop_grace_period:\s*(\d+)([smh])\s*$", compose, re.M)
    if not m:
        bad("appliance/compose.yaml sets no stop_grace_period, so docker "
            "stop uses its 10 s default and nothing here says whether the "
            f"drain - {DRAIN_MEASURED_MS} ms for ONE block, slope unmeasured "
            "- fits inside it")
    else:
        secs = int(m.group(1)) * {"s": 1, "m": 60, "h": 3600}[m.group(2)]
        if secs < GRACE_FLOOR_S:
            bad(f"appliance/compose.yaml gives the drain {secs}s, under the "
                f"{GRACE_FLOOR_S}s floor. The drain is "
                f"{DRAIN_MEASURED_MS} ms for one block and its slope is not "
                f"measured: a box with 200,000 subscribers gives back rather "
                f"more, and what it loses is the release record")
        else:
            ok(f"the drain is given {secs}s, against {DRAIN_MEASURED_MS} ms "
               f"measured for one block")

    # HOST NETWORKING, BOTH OF THEM, and it is not a shortcut. linux_cp pairs
    # every dataplane card into Linux, FRR routes over those TAPs and
    # prismash reads them, so all three are in the namespace VPP runs in. A
    # compose file that isolates them is a box whose control plane cannot see
    # its own interfaces - and on a one-card box, one nobody can reach.
    for svc in ("vpp", "frr"):
        blk = re.search(rf"^  {svc}:\n(.*?)(?=^  \w|\Z)", compose,
                        re.M | re.S)
        if not blk:
            bad(f"appliance/compose.yaml has no {svc} service")
        elif not re.search(r"^\s*network_mode:\s*host\s*$", blk.group(1), re.M):
            bad(f"the {svc} service is not on the host's network namespace: "
                f"linux_cp's TAPs live there, and a control plane that "
                f"cannot see them routes over nothing")
        else:
            ok(f"{svc} shares the namespace linux_cp pairs its cards into")

    # NOT PRIVILEGED, and the capability set that replaced it. Each entry
    # was measured by removing it and reading what broke (#396):
    # SYS_NICE -> `set_mempolicy: Operation not permitted` and the EAL dies;
    # NET_ADMIN -> `create tap: ioctl(TUNSETIFF): Operation not permitted`,
    # so linux_cp pairs no card into Linux. IPC_LOCK is the one entry no box
    # here can exercise - it is the locked memory VFIO needs to map DMA -
    # and it is kept for that reason, said out loud rather than dropped on
    # the strength of a machine with no IOMMU.
    #
    # The comments in that file say `privileged: true` while explaining why
    # it is not there, so the lines are read without them.
    code = "\n".join(l for l in compose.splitlines()
                     if not l.lstrip().startswith("#"))
    if re.search(r"^\s*privileged:\s*true\s*$", code, re.M):
        bad("appliance/compose.yaml is back to privileged: true. The "
            "dataplane runs on SYS_NICE, NET_ADMIN and IPC_LOCK - measured "
            "by removing each and reading what broke - and `privileged` "
            "hands it every capability the kernel has instead")
    else:
        ok("the dataplane is not privileged")
    for cap, why in (("SYS_NICE", "DPDK's EAL calls set_mempolicy and dies "
                                  "without it"),
                     ("NET_ADMIN", "linux_cp creates the TAP every dataplane "
                                   "card is paired into Linux through"),
                     ("IPC_LOCK", "VFIO maps DMA out of locked memory")):
        if not re.search(rf"^\s*-\s*{cap}\s*$", code, re.M):
            bad(f"appliance/compose.yaml does not grant {cap}: {why}")
    ok("and it is granted the three capabilities it was measured needing")
    # AND THE DEVICES linux_cp REACHES FOR. With NET_ADMIN and no
    # /dev/net/tun the failure is "open '/dev/net/tun': No such file or
    # directory"; with the tun device and no /dev/vhost-net it moves on to
    # that one. Both, and the interface appears.
    for dev in ("/dev/net/tun", "/dev/vhost-net"):
        if not re.search(rf"^\s*-\s*{re.escape(dev)}\s*$", code, re.M):
            bad(f"appliance/compose.yaml does not pass {dev}, which "
                f"linux_cp opens to create the pair: the dataplane would "
                f"come up and have no way to reach Linux")
    ok("and the two devices linux_cp opens are passed in")

    # AND NOTHING OVERRIDES THE ENTRYPOINT. A compose file that sets
    # `entrypoint:` or a `command:` reaching vpp directly puts the drain back
    # outside the stop path, and every other check here would stay green.
    if re.search(r"^\s*entrypoint:", compose, re.M):
        bad("appliance/compose.yaml overrides the entrypoint, which is the "
            "wrapper that drains before the signal: the stop would then "
            "reach VPP with nothing in front of it")
    else:
        ok("and nothing in it overrides the wrapper")


print("\n=== and nothing here has been started, which is the other check ===")
# Said out loud, because a suite that reads a file and reports on an image is
# the shape that lets a broken image pass. `sh tools/build-images.sh check`
# starts both and asks VPP for its plugin list; it is not in make test
# because make test has no docker.
if "check" not in tool:
    bad("tools/build-images.sh has no `check` mode any more, so nothing "
        "starts these images at all and this file is the only reader left")
else:
    ok("tools/build-images.sh check is what starts them")

print("\nALL TESTS PASSED" if not fails else f"\n{fails} FAILURES")
sys.exit(1 if fails else 0)
