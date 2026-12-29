#!/usr/bin/env python3
"""
Device configuration model: parse, serialise and diff.

The whole device configuration is one text document with two halves: the CGNAT
statements this project owns, and the routing statements FRR owns. Keeping
them in one document is what makes `commit` and `rollback` cover both - a
rollback that restored CGNAT and left routing untouched would leave the box in
a state that never existed.
"""

from __future__ import annotations

import copy
import difflib
import ipaddress
import re
import unicodedata
import hashlib

import policy as policy_mod
import eventfwd
import aaa as aaa_mod
import steering as steering_mod
import trafficeng as te_mod
import l2seg as seg_mod
import flowspec as fs_mod
import cardrings
import pppoe as pppoe_mod

from system import (SSH_FIELDS, SSH_DEFAULTS, User, validate_ssh,
                    dns_error, DNS_MAX, hostname_error,
                    address_error,
                    is_number,
                    validate_role, validate_operator,
                    SNMP_FIELDS, SNMP_DEFAULTS, SnmpUser, validate_snmp,
                    API_FIELDS, API_DEFAULTS, validate_api,
                    validate_trap_host)

CGNAT_PREFIXES = ("cgnat ", "no cgnat ")

#: How many hex characters of the digest are shown. Sixteen is 64 bits, which
#: is far past any accident two configurations could have; what decides the
#: number is the operator reading one off a console and comparing it against
#: the other box, so it is short enough to be read aloud without being
#: re-read. It is a LABEL for a text both boxes can print whole, never a
#: security boundary: nothing here defends against somebody choosing a
#: configuration to collide with another.
MAPPING_DIGEST_CHARS = 16


def mapping_digest(lines) -> str:
    """The digest of a mapping text, in one place so both halves agree."""
    return hashlib.sha256("\n".join(lines).encode()).hexdigest()[
        :MAPPING_DIGEST_CHARS]


# Unicast RPF modes, as VPP names them. "off" is accepted in configuration text
# so that an operator can write the absence explicitly, but it is stored as the
# absence of an entry: a configuration that lists every default would diff
# against every device that changes one.
URPF_MODES = ("strict", "loose", "off")

# VRRP, RFC 5798. The numbers are the RFC's, not this product's choice, and
# they are here rather than beside the parser because the VTY's help table
# prints them and a second copy would drift from the check.
#
# 255 is NOT accepted although the field takes it: the RFC reserves it for the
# router that OWNS the virtual address, and a box sharing a service address
# with a peer is never that. A configuration that claims ownership wins every
# election and never gives the address back, which on a pair is not a priority
# but a permanent split.
VRID_MIN, VRID_MAX = 1, 255
VRRP_PRIORITY_MIN, VRRP_PRIORITY_MAX = 1, 254
VRRP_PRIORITY_DEFAULT = 100        # RFC 5798 section 6.1
# What an interface going down takes off the priority. The RFC leaves this to
# the implementation; VPP takes it per tracked interface.
VRRP_DECREMENT_MIN, VRRP_DECREMENT_MAX = 1, 254
ROUTING_HEADER = "! routing"

#: The headers of the printed configuration's other sectors (#663). Comments:
#: the parser skips every `!` line that is not one of the two above, so a file
#: with them and a file without load to the same candidate.
SECTOR_INTERFACES = "! interfaces"
SECTOR_SYSTEM = "! system"
SECTOR_SERVICES = "! services"
SECTOR_ACCESS = "! access"
SECTOR_SNMP = "! snmp"

#: The hierarchy CGNAT lives under, and the block static routes live in.
#:
#: Neither exists in the tool underneath: VPP's plugin knows `cgnat`, and FRR
#: has no `router static` at all - static routes are top-level `ip route`
#: statements. The model holds the tools' words; the file and the prompt use
#: these. Since #446 CGNAT is a block, `nat` > `cgnat`, and the one-line form
#: that used to be accepted beside it is refused - the maintainer's decision
#: of 2026-09-24. A box whose saved file still has it refuses the file at
#: boot, which is why the upgrade page says `save` comes before the reboot.
NAT_HIERARCHY = "nat"
STATIC_BLOCK = "router static"


#: The level under `nat` that CGNAT is (#446). A level of its own, and not
#: `nat` itself, so that other kinds of translation can sit beside it.
CGNAT_LEVEL = "cgnat"
#: NAT64's level under `nat` (#572), beside `cgnat`: the maintainer's decision
#: of 2026-10-05, which moved the NAT64 pools of #485 out of `cgnat`. The
#: dataplane keeps one pool table and one namespace for both, so the model
#: keeps one `pools` dict and a Pool says which level it is written under.
NAT64_LEVEL = "nat64"
#: Where a NAT64 pool is written now, said by every refusal of the old form.
NAT64_WHERE = "nat > nat64 > pool"
#: The machine's own configuration, as levels (#457): `system` > `dataplane`
#: > `interface <card>`. The maintainer asked for the dataplane statement
#: under `system` and nothing else yet (2026-09-25).
SYSTEM_HIERARCHY = "system"
#: The routing policy's hierarchy (#458), Junos-style.
POLICY_HIERARCHY = "policy-options"
DATAPLANE_LEVEL = "dataplane"
#: The cores by role (#466): `system` > `cpu`, beside `dataplane`.
CPU_LEVEL = "cpu"
#: The statements `cpu` takes, and the tune.env key each is written to. The
#: order is the order the block is written in.
CPU_KEYS = {"control-plane": "PRISMA_CONTROL_PLANE_CORES",
            "main-thread": "PRISMA_MAIN_THREAD",
            "workers": "PRISMA_MAX_WORKERS",
            "cgnat-workers": "PRISMA_CGNAT_WORKERS"}
#: A bound on a typo, not on a machine: the tuner gives what the node has and
#: says so.
CPU_CORES_MAX = 1024


def cpu_error(key, value):
    """Why `cpu <key> <value>` cannot be taken, or None."""
    if key == "control-plane":
        if not is_number(value) or not 1 <= int(value) <= CPU_CORES_MAX:
            return (f"expected: control-plane <1-{CPU_CORES_MAX}>, a number "
                    f"of physical cores")
        return None
    if key == "main-thread":
        if value not in ("shared", "dedicated"):
            return "expected: main-thread <shared|dedicated>"
        return None
    if key == "workers":
        if not is_number(value) or not 1 <= int(value) <= CPU_CORES_MAX:
            return (f"expected: workers <1-{CPU_CORES_MAX}>, at most how "
                    f"many cores VPP polls with")
        return None
    if key == "cgnat-workers":
        if not is_number(value) or not 1 <= int(value) <= CPU_CORES_MAX:
            return (f"expected: cgnat-workers <1-{CPU_CORES_MAX}>, how many "
                    f"workers translate")
        return None
    return ("under 'cpu' there is 'control-plane', 'main-thread', "
            "'workers' and 'cgnat-workers'")


#: The memory by role (#466): `system` > `memory`, beside `cpu`.
MEMORY_LEVEL = "memory"
MEMORY_KEYS = {"control-plane": "PRISMA_CONTROL_PLANE_MEMORY_GB",
               "buffers": "PRISMA_BUFFERS_PER_NUMA"}
#: Bounds on a typo, not on a machine: the tuner caps what is asked at what
#: the box has, and says so. VPP takes up to 2^32 - 1 buffers per node; a
#: million is already 2 GB of 2 KB buffers.
MEMORY_GB_MAX = 4096
BUFFERS_MAX = 16777216


def memory_error(key, value):
    """Why `memory <key> <value>` cannot be taken, or None."""
    if key == "control-plane":
        if not is_number(value) or not 1 <= int(value) <= MEMORY_GB_MAX:
            return (f"expected: control-plane <1-{MEMORY_GB_MAX}>, whole GB "
                    f"kept out of the hugepages")
        return None
    if key == "buffers":
        if not is_number(value) or not 1024 <= int(value) <= BUFFERS_MAX:
            return (f"expected: buffers <1024-{BUFFERS_MAX}>, packet "
                    f"buffers per NUMA node")
        return None
    return "under 'memory' there is 'control-plane' and 'buffers'"


#: The card drivers' own settings (#574): `system` > `hardware`, beside
#: `cpu` and `memory`. One today: whether ixgbe takes an SFP+ module it does
#: not list. Measured on 10.40.200.166 (X520, 2026-10-05): a module that had
#: been taken on earlier boots read as `SFP+: 65535`, ixgbe refused the card
#: ("unsupported SFP+ or QSFP module type"), and the box came up with no
#: X520. With allow_unsupported_sfp=1 the same card came up at 10 Gbps.
HARDWARE_LEVEL = "hardware"
#: The rings of the dataplane's cards (#723) are the same kind of setting:
#: tune.env, read when the dataplane starts, so a reboot.
HARDWARE_KEYS = {"unsupported-sfp": "PRISMA_ALLOW_UNSUPPORTED_SFP",
                 "rx-ring": "PRISMA_RX_DESC",
                 "tx-ring": "PRISMA_TX_DESC"}


def ring_error(key, value):
    """
    Why `<rx|tx>-ring <value>` cannot be taken, or None: not a figure, or not
    one the installed card takes. The card is cardrings.current()'s, so a box
    with the dataplane's card in startup.conf is told its own limits and one
    that has none is held to what every card takes.

    The value is not repeated: the operator has just typed it, and the VTY
    prefixes the level (`hardware: `), so a ten-digit figure and two driver
    names would not fit a 79-column console.
    """
    if not is_number(value) or int(value) < 1:
        return f"expected: {key} <descriptors>, a whole number"
    seen = cardrings.current()
    if cardrings.error(int(value), seen["limits"]) is None:
        return None
    who = " and ".join(seen["families"]) if seen["known"] \
        else "an unknown card"
    # The mlx5 parenthesis is for the screen, which has the room.
    rule = cardrings.describe(seen["limits"]).split(" (")[0]
    return f"{key} must be {rule} on {who}"


def hardware_error(key, value):
    """Why `hardware <key> <value>` cannot be taken, or None."""
    if key == "unsupported-sfp":
        if value not in ("allow", "refuse"):
            return ("expected: unsupported-sfp <allow|refuse>; refuse is "
                    "the default")
        return None
    if key in ("rx-ring", "tx-ring"):
        return ring_error(key, value)
    return ("under 'hardware' there is 'unsupported-sfp', 'rx-ring' and "
            "'tx-ring'")


#: Where the box's record of events goes (#588 phase 3): `system` >
#: `logging` > `host <address> ...`, remote syslog destinations - not the
#: CGNAT's connection records, which are `nat` > `cgnat` > `logging`.
LOGGING_LEVEL = "logging"
#: What a `system` level other than these is told, at the prompt and in a
#: file. One row on an 80-column console with "error: " in front of it.
#: With `management` (#580) the quoted list no longer fits that row, so
#: the names go unquoted.
SYSTEM_LEVELS_SAY = ("under 'system': dataplane, cpu, memory, hardware, "
                     "logging, management")
#: Management in a VRF of its own (#580): `system` > `management` > `vrf
#: <name>`, beside `hardware`. The name is a VRF device of this configuration
#: (`vrf <name> table <id>`, #540), and the management interface is put in it
#: by its own `vrf <id>`. What this statement adds is the box's side: the
#: services that listen in the main table answer on that VRF too
#: (tcp/udp_l3mdev_accept), and what the box itself sends - DNS, NTP, the
#: upgrade's download, SNMP traps, the log export over TCP - leaves by the
#: VRF's default unless the main table has a more specific route for it, so
#: the main table's default is free for the subscribers. Asked for on
#: 10.40.200.166, where management is enp6s18 (10.40.200.1) and the
#: subscribers' default is the SW-CORE on VLAN 802.
MANAGEMENT_LEVEL = "management"
MANAGEMENT_KEYS = {"vrf": "PRISMA_MANAGEMENT_VRF"}
#: tune.env's second key, which no statement names: the VRF's table, written
#: by the commit beside the name so the boot's tuner can put the rules in
#: before the VRF device exists - `prismash --load` makes the device later.
MANAGEMENT_TABLE_KEY = "PRISMA_MANAGEMENT_TABLE"


def management_error(key, value):
    """Why `management <key> <value>` cannot be taken, or None."""
    if key == "vrf":
        why = policy_mod.vrf_name_error(value) if value else "no name"
        if why or value == "default" \
                or value.startswith(VRF_RESERVED_PREFIX):
            return ("expected: vrf <name>, a VRF of this configuration "
                    "('vrf <name> table <id>')")
        return None
    return "under 'management' there is 'vrf'"


def management_table(cfg) -> int:
    """The table of the management VRF `cfg` names, or 0: none named, or a
    name with no `vrf <name> table <id>` beside it."""
    name = (getattr(cfg, "management", None) or {}).get("vrf", "")
    return int(cfg.vrf_devices.get(name, 0)) if name else 0


def management_vrf_error(cfg):
    """
    Why `cfg`'s `management vrf` cannot be applied, as (verdict, prose), or
    None (#580): the VRF must be one this configuration makes, or the rules
    would send the box's own traffic to a table nothing fills.
    """
    name = (getattr(cfg, "management", None) or {}).get("vrf", "")
    if name and name not in cfg.vrf_devices:
        return (f"management vrf {name}: no such VRF here",
                f"'vrf {name} table <id>' makes it, and the management "
                f"interface goes in with its own 'vrf <id>'")
    return None


def management_members_error(cfg):
    """
    Why `cfg`'s `management vrf` would strand the box's own traffic, as
    (verdict, prose), or None (#580): a VRF no interface is in. The rules
    send what the box originates to the VRF's table, and zebra gives every
    VRF table an unreachable default - so it would go nowhere, the replies
    to a session opened on the main table with it. Asked of a commit that
    changes the setting, never of a boot: a card missing at boot (#575) is
    a box that comes up without it, not one that refuses its file.
    """
    table = management_table(cfg)
    if table and table not in set(getattr(cfg, "vrfs", {}).values()):
        name = cfg.management["vrf"]
        return (f"management vrf {name}: no interface is in it",
                f"the management interface goes in with 'vrf {table}', in "
                f"this commit or an earlier one; the box's own traffic "
                f"would otherwise go to a table with no way out")
    return None


#: The levels under `system` that are tune.env settings: each one's keys and
#: the rule its values are read by. One table, so the file, the prompt, the
#: readback and the commit cannot each know a different list.
SYSTEM_SETTINGS = {CPU_LEVEL: (CPU_KEYS, cpu_error),
                   MEMORY_LEVEL: (MEMORY_KEYS, memory_error),
                   HARDWARE_LEVEL: (HARDWARE_KEYS, hardware_error),
                   MANAGEMENT_LEVEL: (MANAGEMENT_KEYS, management_error)}
#: The most memory `cgnat memory` takes, in GB (#454): a bound on a typo, not
#: on a machine. The tuner caps what is asked at what the box's RAM can give,
#: and says so.
CGNAT_MEMORY_MAX_GB = 4096

#: What a statement in the one-line form is told, at the prompt and in a file.
#: The maintainer's decision of 2026-09-24 was to take the form away rather
#: than keep two spellings, which is the precedent of #436.
ONE_LINE_GONE = ("the one-line CGNAT form is gone: enter 'nat', then "
                 "'cgnat', and type the rest there")


def one_line_cgnat(words) -> bool:
    """Is this the one-line form #446 removed - `nat cgnat ...` or the older
    `cgnat ...`, with or without `no` in front?"""
    w = list(words)
    if w[:1] == ["no"]:
        w = w[1:]
    return w[:1] == [CGNAT_LEVEL] or w[:2] == [NAT_HIERARCHY, CGNAT_LEVEL]


def nest_cgnat(flat) -> list[str]:
    """
    The model's flat CGNAT statements - `cgnat pool p`, its ` inside ...`
    lines, `cgnat interface ...`, `cgnat timeout ...` - as the `nat` >
    `cgnat` block (#446). The inverse of denest_nat(), and the one writer of
    the block: what the box saves, shows and reads back are one shape.
    """
    # One body per level (#572): `nat64 pool p` and its lines go under
    # ` nat64`, beside ` cgnat`, each level written only when it has
    # something, `cgnat` first.
    bodies = {CGNAT_LEVEL: [], NAT64_LEVEL: []}
    level = CGNAT_LEVEL
    for line in flat:
        if line.startswith(" "):
            bodies[level].append("  " + line)
            continue
        for lv in (CGNAT_LEVEL, NAT64_LEVEL):
            if line.startswith(lv + " "):
                level = lv
                bodies[lv].append("  " + line[len(lv) + 1:])
                break
        else:
            raise ValueError(f"not a CGNAT statement: {line!r}")
    out = []
    for lv in (CGNAT_LEVEL, NAT64_LEVEL):
        if bodies[lv]:
            out += [f" {lv}"] + bodies[lv] + ["  exit"]
    if not out:
        return []
    return [NAT_HIERARCHY] + out + [" exit"]


def nat_level_block(block, level) -> list[str]:
    """
    One level's statements out of the `nat` block nest_cgnat() wrote, at the
    indent they are typed at when standing in it: what `show this` prints
    under `nat` > `cgnat` or `nat` > `nat64` (#572).
    """
    out, inside = [], False
    for line in block:
        if line == f" {level}":
            inside = True
        elif inside and line == "  exit":
            inside = False
        elif inside:
            out.append(line[2:])
    return out


def denest_nat(numbered):
    """
    The `nat` > `cgnat` block of a file, as the flat statements the model
    holds: `pool residencial` under `cgnat` becomes `cgnat pool residencial`,
    and a pool's own lines keep their one-space indent.

    `numbered` is [(lineno, line)]. Returns the same list with the block
    rewritten, and [(lineno, statement, why)] for what cannot be read: the
    one-line form (#446), and anything under `nat` that is not `cgnat`.

    DONE BEFORE THE PARSE, not inside it, so that the parser - and every
    check it makes on a pool, an attachment or a global - reads one form, the
    one it has always read. Only the CGNAT section is rewritten: the routing
    section is FRR's, and its words are not this file's to reinterpret.
    """
    out, bad = [], []
    depth = 0          # 0 top, 1 in nat, 2 in cgnat or nat64, 3 in a pool
    level = CGNAT_LEVEL
    routing = False
    for n, raw in numbered:
        s = raw.strip()
        if routing or s == ROUTING_HEADER:
            routing = True
            out.append((n, raw))
            continue
        if not s or s.startswith("!"):
            out.append((n, raw))
            continue
        if depth == 0:
            if s == NAT_HIERARCHY:
                depth = 1
            # At column 0 only: indented, `cgnat inside` is a statement of
            # the interface block it sits in (#465), not the one-line form.
            elif not raw[:1].isspace() and one_line_cgnat(s.split()):
                bad.append((n, s, ONE_LINE_GONE))
            else:
                out.append((n, raw))
        elif depth == 1:
            if s in (CGNAT_LEVEL, NAT64_LEVEL):
                depth = 2
                level = s
            elif s in ("exit", "quit", "end"):
                depth = 0
            else:
                bad.append((n, s, NAT_LEVELS_SAY))
        elif depth == 2:
            if s in ("exit", "quit", "end"):
                depth = 1
                continue
            if level == NAT64_LEVEL and not (
                    s.startswith("pool ") or s.startswith("no pool ")):
                # `nat64` holds pools and nothing else: the interfaces, the
                # logging, the timeouts and the memory are the CGNAT's, shared
                # by both kinds of pool (#572).
                bad.append((n, s, NAT64_LEVEL_SAYS))
                continue
            if s.startswith("pool "):
                depth = 3
            if s.startswith("no "):
                out.append((n, f"no {level} {s[3:]}"))
            else:
                out.append((n, f"{level} {s}"))
        else:
            # A pool's own lines are indented under it. One that is not - a
            # pool a hand closed without its `exit` - ends the pool, and the
            # line is read at the `cgnat` level it is indented for.
            if len(raw) - len(raw.lstrip()) <= 2:
                depth = 2
                if s in ("exit", "quit", "end"):
                    depth = 1
                elif s.startswith("no "):
                    out.append((n, f"no {level} {s[3:]}"))
                else:
                    if s.startswith("pool "):
                        depth = 3
                    out.append((n, f"{level} {s}"))
                continue
            out.append((n, " " + s))
            if s == "exit":
                depth = 2
    return out, bad


#: What a word under `nat` that is neither level is told, in a file and at the
#: prompt (#572).
NAT_LEVELS_SAY = "under 'nat' there is 'cgnat' and 'nat64'"
#: And a statement under `nat64` that is not a pool.
NAT64_LEVEL_SAYS = ("under 'nat64' there are pools; interfaces, logging and "
                    "timeouts are under 'cgnat'")


def nest_system(dataplane_if, cpu=None, memory=None,
                hardware=None, logging=None, management=None) -> list[str]:
    """
    The `system` block a file carries (#457): `dataplane` for the card, and
    `cpu` for the cores by role (#466), each only when it says something -
    and nothing at all when neither does. The one writer of the block: the
    box saves, shows and reads back one shape. `logging` is the remote
    syslog destinations (#588 phase 3), eventfwd's dicts.
    """
    body = []
    if dataplane_if:
        body += [f" {DATAPLANE_LEVEL}", f"  interface {dataplane_if}",
                 "  exit"]
    for level, held in ((CPU_LEVEL, cpu or {}), (MEMORY_LEVEL, memory or {}),
                        (HARDWARE_LEVEL, hardware or {}),
                        (MANAGEMENT_LEVEL, management or {})):
        if held:
            body.append(f" {level}")
            body += [f"  {k} {held[k]}" for k in SYSTEM_SETTINGS[level][0]
                     if k in held]
            body.append("  exit")
    if logging:
        body += [f" {LOGGING_LEVEL}"]
        body += [f"  {eventfwd.host_words(d)}" for d in logging]
        body.append("  exit")
    if not body:
        return []
    return [SYSTEM_HIERARCHY] + body + [" exit"]


def stage_logging(hosts, words):
    """
    `logging host <address> [...]` or `no logging host <address>` - the
    model's words for what is typed under `system` > `logging` (#588 phase
    3) - applied to `hosts`, the destinations; None, or why not. The file's
    rule and the prompt's, so a saved file cannot hold what the prompt
    refuses. A second `host` to an address already there replaces it: one
    destination per address, as `snmp trap-host` has.
    """
    w = list(words)
    neg = w[:1] == ["no"]
    if neg:
        w = w[1:]
    if w[:2] != [LOGGING_LEVEL, "host"] or len(w) < 3:
        return ("under 'logging' there is 'host <address> [port <n>] "
                "[protocol udp|tcp] [severity <level>] [source-address "
                "<address>] [vrf <name>]'")
    if neg:
        try:
            gone = str(ipaddress.ip_address(w[2]))
        except ValueError:
            return f"no host: '{w[2]}' is not an address"
        if len(w) > 3:
            return "no host <address>: the address alone"
        if gone not in [d["address"] for d in hosts]:
            return f"no host: {gone} is not a destination here"
        hosts[:] = [d for d in hosts if d["address"] != gone]
        return None
    d, why = eventfwd.parse_host(w[2:])
    if why:
        return why
    at = [i for i, x in enumerate(hosts) if x["address"] == d["address"]]
    if at:
        hosts[at[0]] = d
    elif len(hosts) >= eventfwd.HOSTS_MAX:
        return (f"at most {eventfwd.HOSTS_MAX} destinations; 'no host "
                f"<address>' takes one away")
    else:
        hosts.append(d)
    return None


def denest_system(numbered):
    """
    The `system` > `dataplane` block of a file as the statement the model
    holds (#457): `interface ens19` under `dataplane` is `dataplane interface
    ens19`. Returns the rewritten list and [(lineno, statement, why)] for what
    cannot be read.

    THE OLD FLAT LINE IS STILL READ. Every box in service has a saved file and
    up to twenty rollback revisions that say `dataplane interface <card>` at
    the top, and prisma-routing.service replays the file at every boot on a
    machine nobody is watching; the next `save` writes the block. Only the
    prompt refuses the old spelling - where there is somebody to be told.
    """
    out, bad = [], []
    depth = 0          # 0 top, 1 in system, 2 in dataplane or cpu
    level = DATAPLANE_LEVEL
    routing = False
    for n, raw in numbered:
        s = raw.strip()
        if routing or s == ROUTING_HEADER:
            routing = True
            out.append((n, raw))
            continue
        if not s or s.startswith("!"):
            out.append((n, raw))
            continue
        if depth == 0:
            if s == SYSTEM_HIERARCHY:
                depth = 1
            else:
                out.append((n, raw))
        elif depth == 1:
            if s in (DATAPLANE_LEVEL, LOGGING_LEVEL) or s in SYSTEM_SETTINGS:
                depth = 2
                level = s
            elif s in ("exit", "quit", "end"):
                depth = 0
            else:
                bad.append((n, s, SYSTEM_LEVELS_SAY))
        else:
            if s in ("exit", "quit", "end"):
                depth = 1
            elif s.startswith("no "):
                out.append((n, f"no {level} {s[3:]}"))
            else:
                out.append((n, f"{level} {s}"))
    return out, bad


def denest_aaa(numbered):
    """
    The `aaa` > `radius` block of a file (#607) as the statements the model
    holds: `server ...` under `radius` is `aaa radius server ...`. Returns
    the rewritten list and [(lineno, statement, why)] for what cannot be
    read at this depth - a level under `aaa` that is not `radius`; the
    statements themselves are checked by aaa.stage(), the prompt's rule.
    """
    out, bad = [], []
    depth = 0          # 0 top, 1 in aaa, 2 in radius
    routing = False
    for n, raw in numbered:
        s = raw.strip()
        if routing or s == ROUTING_HEADER:
            routing = True
            out.append((n, raw))
            continue
        if depth == 0:
            if s == aaa_mod.AAA_HIERARCHY:
                depth = 1
            else:
                out.append((n, raw))
            continue
        if not s or s.startswith("!"):
            continue
        if depth == 1:
            if s == aaa_mod.RADIUS_LEVEL:
                depth = 2
            elif s in ("exit", "quit", "end"):
                depth = 0
            else:
                bad.append((n, s, aaa_mod.LEVELS_SAY))
        elif s in ("exit", "quit", "end"):
            depth = 1
        elif s.startswith("no "):
            out.append((n, f"no {aaa_mod.AAA_HIERARCHY} "
                           f"{aaa_mod.RADIUS_LEVEL} {s[3:]}"))
        else:
            out.append((n, f"{aaa_mod.AAA_HIERARCHY} "
                           f"{aaa_mod.RADIUS_LEVEL} {s}"))
    return out, bad


def denest_pppoe(numbered):
    """
    The `pppoe` block of a file (#597) as the statements the model holds:
    `interface host-acc0` under `pppoe` is `pppoe interface host-acc0`.
    Returns the rewritten list and [(lineno, statement, why)] for what cannot
    be read - which is nothing at this depth: the statements themselves are
    checked by pppoe.stage(), the prompt's rule.
    """
    out = []
    inside = False
    routing = False
    for n, raw in numbered:
        s = raw.strip()
        if routing or s == ROUTING_HEADER:
            routing = True
            out.append((n, raw))
            continue
        if not inside:
            if s == pppoe_mod.PPPOE_HIERARCHY:
                inside = True
            else:
                out.append((n, raw))
            continue
        if not s or s.startswith("!"):
            continue
        if s in ("exit", "quit", "end"):
            inside = False
        elif s.startswith("no "):
            out.append((n, f"no {pppoe_mod.PPPOE_HIERARCHY} {s[3:]}"))
        else:
            out.append((n, f"{pppoe_mod.PPPOE_HIERARCHY} {s}"))
    return out, []


#: The statements that OPEN an FRR block.
#:
#: The same list `Shell.do_config` pushes onto `frr_ctx`, so that the prompt
#: naming the block an operator stands in and `show this` naming what that
#: block holds cannot disagree about what a block is.
FRR_BLOCK_OPENERS = ("router ", "interface ", "vrf ", "route-map ",
                     "address-family ", "mpls ldp")

#: LDP's own block (#731, stage 2). What it holds is FRR's grammar and not a
#: dataplane statement: `address-family ipv4` nests in it, and `interface
#: <name>` nests in THAT - an interface LDP runs on, closed by its own `exit`,
#: which is not the `interface` block of the same word at the top of the
#: configuration (that one is the box's port). Told apart by what encloses it.
LDP_BLOCK = "mpls ldp"


def in_ldp(ctx) -> bool:
    """Is a statement typed here inside LDP's block, however deep?"""
    return LDP_BLOCK in ctx

#: What ends one. `exit-address-family` is FRR's word for leaving an
#: address-family and `exit-vrf` for leaving a VRF; each closes one level.
FRR_BLOCK_CLOSERS = ("exit", "quit", "end", "exit-vrf", "exit-address-family")


#: The two blocks that live INSIDE `bfd` (#559): a session and a named set of
#: timers. They nest in `bfd` the way `address-family` nests in `router bgp`,
#: and a second one replaces the first rather than nesting in it - measured on
#: FRR 10.7.1, which writes every `peer` and `profile` one column in under
#: `bfd`, each closed by its own ` exit`.
BFD_BLOCK_WORD = "bfd"
BFD_SUBBLOCK_OPENERS = ("peer ", "profile ")


def bfd_uses_profile(block: str, line: str) -> bool:
    """
    Is `line`, typed inside `block`, a BFD session taking a profile (#559)?

    The same words open a profile at the `bfd` level and apply one inside a
    `peer`, measured on FRR 10.7.1:

        bfd
         profile fast        <- a block: the profile itself
         exit
         peer 10.0.0.2
          profile fast       <- a statement: this session uses it
    """
    return block.strip().startswith("peer ") \
        and line.strip().startswith("profile ")


def opens_frr_block(line: str) -> bool:
    """Does this statement open a block? `rpki` and `bfd` take no name."""
    s = line.strip()
    return (s.startswith(FRR_BLOCK_OPENERS) or s in ("rpki", BFD_BLOCK_WORD)
            or s.startswith(BFD_SUBBLOCK_OPENERS))


def block_paths(routing: list) -> list:
    """
    The block path of every line of `routing`, index for index.

    Entry i is the list of block headers enclosing `routing[i]`, outermost
    first - so `[]` for a top-level statement, and for a block's own header
    the path of its PARENT. It is `None` where the line is not a statement of
    the configuration at all: a blank, one of FRR's `!` separators, or a
    block's own `exit`. Index for index rather than a filtered list, because
    the caller that writes the configuration file has to put the lines it did
    not touch back where they were.

    It exists because `routing` is a flat list of verbatim FRR statements
    that carries no record of which block each one is in, and arrives in two
    different shapes: read back from FRR it is INDENTED, and typed at the VTY
    it is not - `Shell.feed` strips leading whitespace before dispatch.
    Everything that has had to ask "which block is this line in" -
    `route_map_findings`, `bgp_errors`, `ospf_state`, `show this` (#180) - has
    answered it again, and by indentation alone it is answered wrongly for
    every line typed in the current session.

    Each shape is read by the evidence it actually carries:

    * An INDENTED line states its level outright: it is inside whatever line
      above it is less indented. Nothing has to be known about which
      statements are blocks, which is what makes a `key chain` or a
      `segment-routing` stanza this VTY does not model itself come out right.
    * A line at column 0 is read by its statement, the way `do_config` reads
      it: an opener starts a block, a closer leaves one, anything else belongs
      to the block currently open.

    A column-0 opener closes what FRR's own grammar says it closes:
    `address-family` is the only one that nests, and it nests in the `router`
    above it. `interface` and `route-map` are top-level contexts in FRR even
    when the VTY let somebody walk into one from inside `router bgp`.
    """
    out = []
    stack = []                  # [indent, statement, children were indented]
    for raw in routing:
        stmt = raw.strip()
        indent = len(raw) - len(raw.lstrip())
        if not stmt:
            out.append(None)
            continue
        if stmt.startswith("!"):
            # FRR separates top-level stanzas with it, and releases before 8.1
            # emit no `exit` at all. `feed` cuts `!` off anything typed, so one
            # reaching here is FRR's own separator.
            #
            # It means "back to the top" only AT COLUMN 0. FRR 10.7.1 also
            # writes an INDENTED one inside a stanza, and reading that as a
            # return to the top put every statement after it in the wrong
            # block. Captured from a live 10.7.1 rather than reasoned about:
            #
            #   router bgp 65000
            #    !
            #    address-family ipv4 unicast
            #     network 200.150.9.16/28
            #    exit-address-family
            #   exit
            #   !
            #
            # The `network` there belongs to `router bgp 65000`, and with the
            # stack cleared by the line above it belonged to nothing. That is
            # the shape of EVERY commit after the first, because cfg.routing is
            # read back from FRR - so a check asking "is this statement under
            # router bgp" answered no for a box that had typed it there.
            if not indent:
                stack = []
            out.append(None)
            continue
        if indent:
            # An indented CLOSER ends the block written at its own level -
            # FRR writes ` exit-address-family` one column in, under the
            # ` address-family` it closes - so only what is nested deeper goes
            # here, and the closer below takes its own block. Popping at its
            # level as well closed that block here and the closer then closed
            # `router bgp` too: every statement of a second address family read
            # as outside BGP, so the IPv6 family's `network` for a NAT64 prefix
            # was never seen (#485, measured with block_paths itself).
            # And at its own level only what is not a block: ` exit-vrf` sits
            # one column in under a `vrf` at column 0, beside the statements
            # of that vrf, and has to close the vrf rather than the last of
            # them.
            closer = stmt in FRR_BLOCK_CLOSERS
            while stack and (stack[-1][0] > indent
                             or (stack[-1][0] == indent
                                 and (not closer
                                      or not opens_frr_block(stack[-1][1])))):
                stack.pop()
            if stack:
                stack[-1][2] = True
        else:
            # Column 0 has to be read two ways, and which one applies is
            # decided by how the block above was written rather than guessed.
            # A block whose statements arrived INDENTED is over at column 0 -
            # that is what the indentation was saying. A block entered at this
            # VTY has no indentation to end it, so it stays open until its
            # own `exit`, exactly as `do_config` keeps it open.
            #
            # The second loop takes back a line pushed as a POSSIBLE header:
            # in indented text that is the only way `key chain KC-CORE` or a
            # `segment-routing` stanza is known to be a block at all - the
            # next line comes in indented under it and nothing was declared.
            while stack and (stack[-1][0] > 0 or stack[-1][2]):
                stack.pop()
            while stack and not opens_frr_block(stack[-1][1]):
                stack.pop()
        if stmt in FRR_BLOCK_CLOSERS:
            # Whatever the loops above left open is the block this closes.
            if stack:
                stack.pop()
            out.append(None)
            continue
        if not indent and bfd_uses_profile(stack[-1][1] if stack else "",
                                           stmt):
            # `profile <name>` INSIDE a session is the session taking that
            # profile, a statement and not a block (#559).
            out.append([f[1] for f in stack])
            continue
        if not indent and opens_frr_block(stmt):
            if stmt.startswith("address-family "):
                while stack and stack[-1][1].startswith("address-family "):
                    stack.pop()         # a sibling family, not a parent
            elif stmt.startswith(BFD_SUBBLOCK_OPENERS):
                # A session or a profile nests in `bfd` (#559), and a second
                # one is its sibling.
                while stack and stack[-1][1].startswith(BFD_SUBBLOCK_OPENERS):
                    stack.pop()
            else:
                stack = []
        out.append([f[1] for f in stack])
        stack.append([indent, stmt, False])
    return out


def statement_extent(routing: list, at: int) -> int:
    """
    One past the last line `routing[at]` owns (#570): itself when it is a
    statement, and when it opens a block, its body and the closer that ends
    it.

    `no <header>` used to delete the header line alone. Measured on
    10.40.200.166 (0.150.8): `no bfd` left ` peer 10.40.200.1 interface
    enp6s18` and its ` exit` at the top of the routing half, vtysh refused
    the file (`% Unknown command:  peer ...`), and `commit check` failed with
    frr-reload's diff of a file it had read as empty. `no peer X` inside
    `bfd` left the session's own lines behind the same way; with a `profile`
    in them, the orphan was read as a NEW profile block and passed.

    The body is read by block_paths, in both shapes it handles: the lines
    whose path runs through this header. The closer is the first FRR block
    closer after them - this block's own `exit`, never the enclosing one's,
    which comes after a closer of this block's.
    """
    paths = block_paths(routing)
    header = routing[at].strip()
    if not opens_frr_block(header) or paths[at] is None:
        return at + 1
    depth = len(paths[at])
    end, nested = at + 1, 0
    j = at + 1
    while j < len(routing):
        p, s = paths[j], routing[j].strip()
        if p is None:
            if s in FRR_BLOCK_CLOSERS:
                if not nested:
                    return j + 1      # this block's own closer
                nested -= 1           # a sub-block's - a profile in `bfd`
            j += 1                    # a `!` inside the block
            continue
        if len(p) > depth and p[depth] == header:
            if opens_frr_block(s) and not bfd_uses_profile(p[-1], s):
                nested += 1
            end = j + 1
            j += 1
            continue
        break
    return end


def block_of(routing: list, stmt: str) -> list:
    """
    The block path `routing` holds `stmt` in, outermost first.

    `as_hierarchy` needs it and cannot derive it: a refusal is handed a
    STRIPPED statement, because `routing_added` deduplicates the candidate
    into bare words and `unreachable_next_hops` returns the same shape. The
    position the statement was typed in is left behind there, and position is
    the whole question for a static route.

    The FIRST occurrence answers, and a configuration holding the same route
    in the global table and in a VRF is therefore named by the global one. It
    is the safe way round: the two are different routes, the operator is
    looking at a prefix that really is in `router static`, and the alternative
    is a message naming a VRF for a route that is also outside it.
    """
    for path, line in zip(block_paths(routing), routing):
        if path is not None and line.strip() == stmt.strip():
            return path
    return []


def as_hierarchy(stmt: str, ctx=()) -> str:
    """
    A canonical FRR statement, named in the words the VTY takes for it.

    A refusal has to name something the operator can find. Typed inside
    `router static`, a route is translated to FRR's `ip route ...` before any
    check runs, so every refusal about one used to name a statement that
    appears nowhere in what the operator typed and nowhere in `show
    configuration` either - which now prints the block. Searching for `ip
    route` after reading the error found nothing.

    `ctx` is where the statement sits, as `block_paths` reports it, and it is
    a parameter because `router static` is the GLOBAL table and a route is
    only in it when nothing encloses it. MEASURED at FRR 10.7.1: a route typed
    into `vrf red` is read back INSIDE that block, indented, still spelled `ip
    route 10.9.0.0/16 10.0.0.9` - so `router static / route ...` names a table
    the route is not in. An operator sent there finds nothing, and typing the
    route where the message said it was puts it in the global table (#251).
    """
    s = stmt.strip()
    if s.split()[:2] in (["ip", "route"], ["ipv6", "route"]):
        # `router static` in the path IS the global table, not an enclosing
        # block: it is this VTY's own word for where a top-level `ip route`
        # goes. The VTY never puts it in `cfg.routing` - `hierarchy_rewrite`
        # consumes it and `Config.parse` calls `ungroup_static` - but a caller
        # holding a configuration in the block spelling would otherwise be
        # told the route is one level deeper than it is.
        path = [c.strip() for c in ctx if c.strip() != STATIC_BLOCK]
        if path:
            # Named the way `show configuration` prints it: FRR keeps a VRF's
            # static routes in their own spelling inside the block, and
            # `group_static` only ever hoists the top-level ones.
            return " / ".join(path + [s])
        return f"{STATIC_BLOCK} / " + static_route_words(s)
    return s


def is_static_route(line: str) -> bool:
    """
    A static route as FRR writes one - the statement, not the position.

    Whether it is a TOP-LEVEL one is a separate question and belongs to
    `block_paths`: FRR puts a VRF's static routes inside its `vrf red`
    block, and hoisting one of those into a `router static` block would move
    the route to another table. That used to be decided here by reading column
    0, which is right for a configuration read back from FRR and wrong for
    every line typed at this VTY, where a route typed inside `vrf red` sits at
    column 0 like everything else.
    """
    return bool(line) and line.split()[:2] in (["ip", "route"],
                                               ["ipv6", "route"])


#: The next hops that are not an address or an interface: FRR's words for
#: "drop it here". Offered by name, and not checked as an address.
STATIC_DROP_HOPS = ("blackhole", "Null0", "reject")

#: What may follow `bfd` on a static route (#559), FRR 10.7.1's own words.
STATIC_BFD_WORDS = ("multi-hop", "source", "profile")
#: Where a static route's own words end and the next begins (#436).
STATIC_KEYWORDS = ("distance", "tag", "description")


def static_route(words):
    """
    A statement typed inside `router static`, as (frr_line, description,
    refusal). Exactly one of frr_line and refusal is None.

    ONE PARSER FOR BOTH DOORS (#436): the prompt calls it from
    `hierarchy_rewrite` and the file from `ungroup_static`, so a route the
    prompt refuses is a route a saved file cannot carry either.

    Two spellings. The one an operator types:

        <prefix> next-hop <hop> [distance <1-255>] [tag <1-4294967295>]
                 [description <text>]

    and nothing else. The spelling before it, `route <prefix> <hop>`, is
    REFUSED at both doors, by the maintainer's decision of 2026-09-24 not to
    carry it (#436). A box whose saved file still has it refuses that file at
    boot, and the upgrade page of the wiki says so before anybody upgrades.

    distance and tag in either order; description last, because it takes
    the rest of the line. Words between the hop and the first of those -
    an interface after an address, `onlink` - are FRR's, handed over as
    typed, and FRR's grammar checks them where they are typed (#431).
    MEASURED on FRR 10.7.1: `ip route P NH tag T D` is the spelling FRR reads
    back, whatever order it was given in, so that is the one produced here.

    The refusal is (verdict, prose): the operator's words go in the prose,
    for the width #363 gives.
    """
    if not words:
        return None, None, ("an empty static route",
                            "type '<prefix> next-hop <next-hop>'")
    if words[0] == "route":
        return None, None, ("'route' is not a statement here any more",
                            "a static route is '<prefix> next-hop "
                            "<next-hop>', as in '192.168.0.0/24 next-hop "
                            "172.16.0.1'")
    prefix = words[0]
    try:
        net = ipaddress.ip_network(prefix, strict=False)
        if "/" not in prefix:
            raise ValueError
    except ValueError:
        return None, None, ("a static route starts with its prefix",
                            f"'{prefix}' is not one; type "
                            f"'<prefix> next-hop <next-hop>', as in "
                            f"'192.168.0.0/24 next-hop 172.16.0.1'")
    if len(words) < 3 or words[1] != "next-hop":
        return None, None, ("a static route needs 'next-hop <next-hop>'",
                            f"after '{prefix}': an address, an interface, "
                            f"or " + ", ".join(STATIC_DROP_HOPS))
    hop = words[2]
    if hop not in STATIC_DROP_HOPS and any(c in hop for c in ".:"):
        try:
            addr = ipaddress.ip_address(hop)
        except ValueError:
            return None, None, ("the next hop is not an address",
                                f"'{hop}' is not one, nor an interface or "
                                + ", ".join(STATIC_DROP_HOPS))
        if addr.version != net.version:
            return None, None, ("the next hop is not in the prefix's family",
                                f"'{hop}' is IPv{addr.version} and "
                                f"'{prefix}' is IPv{net.version}")
    extra, distance, tag, description, bfd = [], None, None, None, None
    i = 3
    while i < len(words):
        w = words[i]
        if w == "bfd":
            # The route withdrawn while its BFD session is down (#559):
            # `bfd [multi-hop] [source <address>] [profile <name>]`, each
            # once and in any order, written after the distance because that
            # is where FRR 10.7.1 reads it back - `ip route P NH tag 5 10 bfd
            # multi-hop source S`, measured.
            if bfd is not None:
                return None, None, ("bfd: given twice",
                                    "a route has one BFD session")
            bfd, seen, i = ["bfd"], set(), i + 1
            while i < len(words) and words[i] in STATIC_BFD_WORDS \
                    and words[i] not in seen:
                opt = words[i]
                seen.add(opt)
                if opt == "multi-hop":
                    bfd.append(opt)
                    i += 1
                    continue
                if i + 1 >= len(words):
                    return None, None, (f"bfd {opt}: no value after it",
                                        "source takes an address, profile "
                                        "a profile's name")
                value = words[i + 1]
                if opt == "source":
                    try:
                        src = ipaddress.ip_address(value)
                    except ValueError:
                        return None, None, ("bfd source: not an address",
                                            f"'{value}' is not one")
                    if src.version != net.version:
                        return None, None, (
                            "bfd source: not in the prefix's family",
                            f"'{value}' is IPv{src.version} and "
                            f"'{prefix}' is IPv{net.version}")
                bfd += [opt, value]
                i += 2
            continue
        if w == "description":
            text = " ".join(words[i + 1:])
            if not text:
                return None, None, ("description: no text after it",
                                    "it takes the rest of the line")
            why = text_error("static route description", text)
            if why:
                return None, None, why
            description = text
            break
        if w in ("distance", "tag"):
            if i + 1 >= len(words):
                return None, None, (f"{w}: no value after it",
                                    "distance is 1-255, tag 1-4294967295")
            value = words[i + 1]
            top = 255 if w == "distance" else 4294967295
            if not (is_number(value)
                    and 1 <= int(value) <= top):
                return None, None, (f"{w}: expected 1-{top}",
                                    f"'{value}' is not in that range")
            if (distance if w == "distance" else tag) is not None:
                return None, None, (f"{w}: given twice",
                                    "a route has one of each")
            if w == "distance":
                distance = str(int(value))
            else:
                tag = str(int(value))
            i += 2
            continue
        if bfd is not None and distance is None and tag is None:
            return None, None, ("a static route: a word bfd does not take",
                                f"'{w}' is not one; after 'bfd' come "
                                f"'multi-hop', 'source <address>' and "
                                f"'profile <name>'")
        if distance is not None or tag is not None:
            return None, None, ("a static route: words after distance or tag",
                                f"'{w}' comes after them; FRR's own words go "
                                f"straight after the next hop, and "
                                f"'description' last")
        extra.append(w)
        i += 1
    family = "ipv6" if net.version == 6 else "ip"
    line = f"{family} route {prefix} {hop}"
    if extra:
        line += " " + " ".join(extra)
    if tag is not None:
        line += f" tag {tag}"
    if distance is not None:
        line += f" {distance}"
    if bfd is not None:
        line += " " + " ".join(bfd)
    return line, description, None


def static_route_key(line: str) -> str:
    """
    A static route's identity: its FRR line without the tag and distance.

    A route IS its prefix and next hop (and whatever else FRR keys it on - an
    interface, a table). Its tag and distance are attributes: typing the
    same pair again with a different tag changes that route, and `no <prefix>
    next-hop <hop>` removes it whatever it carries (#436). A distance is the
    bare number in FRR's spelling, so it is told apart from a `table <n>` or
    a `label <n>` by the word in front of it.
    """
    w, _ = _bfd_tail(line.split())
    keep, i = w[:4], 4
    while i < len(w):
        if w[i] == "tag" and i + 1 < len(w):
            i += 2
            continue
        if is_number(w[i]) and w[i - 1] not in ("table", "label", "color"):
            i += 1
            continue
        keep.append(w[i])
        i += 1
    return " ".join(keep)


def static_route_words(line: str, description=None) -> str:
    """
    An FRR static route, in the words `router static` takes (#436).

    The inverse of static_route(): FRR's `ip route P NH [..] tag T D` becomes
    `P next-hop NH [..] distance D tag T`, with the description this box
    keeps for it on the end. What FRR carries that this spelling has no word
    for stays where FRR put it, after the next hop, so it survives the trip.
    """
    w, bfd = _bfd_tail(line.split())
    extra, distance, tag, i = [], None, None, 4
    while i < len(w):
        if w[i] == "tag" and i + 1 < len(w):
            tag, i = w[i + 1], i + 2
            continue
        if is_number(w[i]) and w[i - 1] not in ("table", "label", "color"):
            distance, i = w[i], i + 1
            continue
        extra.append(w[i])
        i += 1
    out = f"{w[2]} next-hop {w[3]}"
    if extra:
        out += " " + " ".join(extra)
    if distance is not None:
        out += f" distance {distance}"
    if tag is not None:
        out += f" tag {tag}"
    if bfd:
        out += " " + " ".join(bfd)
    if description:
        out += f" description {description}"
    return out


def _bfd_tail(w):
    """
    An FRR static route's words split at its `bfd` (#559): (the route, the
    BFD words). FRR writes them last, after the distance, so everything from
    `bfd` on is the session's - and none of it is the route's identity: the
    same prefix and next hop with BFD added is the same route, watched.
    """
    if "bfd" in w[4:]:
        at = w.index("bfd", 4)
        return w[:at], w[at:]
    return w, []


def group_static(routing: list, descriptions=None) -> list:
    """
    FRR's flat `ip route` lines, shown as the block this VTY takes.

    Emitted where the FIRST static route was, so a configuration read back
    from FRR and written out again keeps its order. FRR groups them anyway;
    this does not depend on that.
    """
    paths = block_paths(routing)
    top = [p == [] and is_static_route(l) for p, l in zip(paths, routing)]
    statics = [l for l, t in zip(routing, top) if t]
    if not statics:
        return list(routing)
    out, emitted = [], False
    for line, t in zip(routing, top):
        if not t:
            out.append(line)
            continue
        if emitted:
            continue          # already inside the block above
        out.append(STATIC_BLOCK)
        out += [" " + static_route_words(
                    s, (descriptions or {}).get(static_route_key(s)))
                for s in statics]
        out.append(" exit")
        emitted = True
    return out


def frr_block_lines(routing: list, ctx: list, descriptions=None) -> list:
    """
    What the block at path `ctx` holds, in the words it was entered in.

    Lines of blocks NESTED below `ctx` come too, indented one space per level:
    an operator standing in `router bgp 65001` is asking what that router
    holds, and its address-families are part of the answer.

    `group_static` first, because `router static` is a block FRR does not have
    - its statements are top-level `ip route` lines - and an operator being
    shown the hierarchy they are editing must be shown it in its own words.
    That transform is the one the configuration file already goes through, so
    what `show this` says a block holds is what a commit will write.
    """
    want = [c.strip() for c in ctx]
    grouped = group_static(routing, descriptions)
    out = []
    for path, line in zip(block_paths(grouped), grouped):
        if path is not None and path[:len(want)] == want:
            out.append(" " * (len(path) - len(want) + 1) + line.strip())
    return out


def ungroup_static(lines: list, descriptions=None, refused=None) -> list:
    """
    The inverse: a `router static` block back into what FRR understands.

    The family comes from the prefix rather than from a keyword, because a
    prefix with a colon in it is IPv6 and nothing else, and asking the operator
    to say so twice is asking them to contradict themselves.
    """
    out, inside = [], False
    for idx, line in enumerate(lines):
        s = line.strip()
        if s == STATIC_BLOCK:
            inside = True
            continue
        if inside and s in ("exit", "exit-vrf"):
            inside = False
            continue
        if inside:
            # The prompt's parser, so the file refuses what the prompt
            # refuses (#436). A line it refuses is REPORTED, index and
            # reason, and not passed to FRR: `refused` is how Config.parse
            # names it with its line number.
            w = s.split()
            neg = w[:1] == ["no"]
            frr, desc, why = static_route(w[1:] if neg else w)
            if why is not None:
                if refused is not None:
                    refused.append((idx, s, " - ".join(why)))
                continue
            if neg:
                out.append("no " + frr)
                continue
            out.append(frr)
            if desc and descriptions is not None:
                descriptions[static_route_key(frr)] = desc
            continue
        out.append(line)
    return out
CGNAT_HEADER = "! cgnat"


#: A pool's two prefix statements, as each spelling is read (#531). They are
#: `prefix-inside` and `prefix-outside`: under `nat` > `cgnat` the bare words
#: `inside` and `outside` also name an INTERFACE's role (#465), and an
#: operator on the X520 bench read the pool's "inside and outside required" as
#: asking for that. The old spellings are still read - every box saved them,
#: a rollback revision holds them, and `show bpa config` still prints the
#: dataplane's own `inside`/`outside` - and nothing this VTY writes uses them.
POOL_PREFIX_WORDS = {"prefix-inside": "inside", "prefix-outside": "outside",
                     "inside": "inside", "outside": "outside"}

#: A pool's two prefix-list statements (#589), by the side each gives. One
#: side is given by its prefixes or by its list, never both: the commit
#: refuses a pool that has both on one side (Config.resolve_pool_lists).
POOL_LIST_WORDS = {"prefix-list-inside": "inside",
                   "prefix-list-outside": "outside"}

#: The most prefixes one dataplane message carries (#589): n_prefixes is a
#: u8 in bpa.api's bpa_pool_add_del and bpa_pool_lists_set alike.
POOL_MESSAGE_PREFIXES = 255


def prefix_list_entries(routing, name, family="ip"):
    """
    The entries of `family prefix-list name` in the order FRR walks them:
    [(seq, action, prefix, ge, le)], ge and le None when not stated. None
    when the list has no entry at all (#589).

    An entry typed with no `seq` is numbered as FRR numbers it - the highest
    so far, rounded down to a multiple of 5, plus 5 - and a seq typed twice is
    the later line, which is what FRR keeps. `any` is 0.0.0.0/0 with `le 32`,
    FRR's own meaning.
    """
    entries = {}
    top = 0
    for raw in routing:
        w = raw.strip().split()
        if w[:3] != [family, "prefix-list", name] or len(w) < 5:
            continue
        rest = w[3:]
        if rest[0] == "seq" and len(rest) > 1 and is_number(rest[1]):
            seq, rest = int(rest[1]), rest[2:]
        elif rest[0] in ("permit", "deny"):
            seq = top // 5 * 5 + 5
        else:
            continue
        if len(rest) < 2 or rest[0] not in ("permit", "deny"):
            continue
        top = max(top, seq)
        action, pfx, tail = rest[0], rest[1], rest[2:]
        ge = le = None
        if pfx == "any":
            pfx = "0.0.0.0/0" if family == "ip" else "::/0"
            le = 32 if family == "ip" else 128
        try:
            ipaddress.ip_network(pfx, strict=False)
        except ValueError:
            # FRR's to refuse, at the prompt and at commit; nothing an
            # address set can be read from.
            continue
        for k in ("ge", "le"):
            if k in tail and tail.index(k) + 1 < len(tail) \
                    and is_number(tail[tail.index(k) + 1]):
                n = int(tail[tail.index(k) + 1])
                if k == "ge":
                    ge = n
                else:
                    le = n
        entries[seq] = (seq, action, pfx, ge, le)
    if not entries:
        return None
    return [entries[s] for s in sorted(entries)]


def prefix_entry_covers_addresses(prefix, ge, le) -> bool:
    """
    Does this entry match an ADDRESS (#589)? A CGNAT pool reads a list as a
    set of addresses, and FRR's rule - a route matches when its length is in
    the entry's window - asks about routes, under which `permit
    45.237.115.128/28` matches no single address at all and the issue's own
    example would describe an empty pool. So: an entry with neither ge nor le
    covers every address in its prefix; with either, an address is a /32 and
    the entry covers its prefix when 32 is in the window (`ge` alone runs to
    32, FRR's rule). Decided with the operator on 2026-10-05. The list keeps
    FRR's route rule wherever BGP or a route-map uses it: only this reader
    reads it as addresses.
    """
    if ge is None and le is None:
        return True
    length = ipaddress.ip_network(prefix, strict=False).prefixlen
    lo = ge if ge is not None else length
    hi = le if le is not None else 32
    return lo <= 32 <= hi


def _span_minus(lo, hi, taken):
    """[lo, hi] less the sorted disjoint spans `taken`, as spans."""
    out = []
    for a, b in taken:
        if b < lo or a > hi:
            continue
        if a > lo:
            out.append((lo, a - 1))
        lo = b + 1
        if lo > hi:
            return out
    out.append((lo, hi))
    return out


def _span_union(spans):
    """The sorted, merged union of spans: adjacent ones are one."""
    out = []
    for a, b in sorted(spans):
        if out and a <= out[-1][1] + 1:
            out[-1] = (out[-1][0], max(out[-1][1], b))
        else:
            out.append((a, b))
    return out


def spans_as_prefixes(spans) -> list:
    """
    The spans as CIDR prefixes, in address order, each span in the fewest -
    the decomposition format_bpa_range_as_prefixes() in bpa_cli.c gives a
    merged range back in, so what the VTY sends is what `show bpa config`
    reads back, line for line (#589).
    """
    out = []
    for a, b in _span_union(spans):
        out += [str(n) for n in ipaddress.summarize_address_range(
            ipaddress.IPv4Address(a), ipaddress.IPv4Address(b))]
    return out


def prefix_list_spans(entries):
    """
    (permitted, denied, covering, inert): the addresses whose FIRST matching
    entry permits and denies, as merged spans; every address some permit
    covers, matched first or not; and the entries that can match no address
    (#589). First match wins, in seq order, as in a routing prefix-list; an
    address no entry matches is in neither.
    """
    taken, permit, deny, covering, inert = [], [], [], [], []
    for seq, action, pfx, ge, le in entries:
        if not prefix_entry_covers_addresses(pfx, ge, le):
            inert.append((seq, action, pfx, ge, le))
            continue
        net = ipaddress.IPv4Network(pfx, strict=False)
        lo, hi = int(net.network_address), int(net.broadcast_address)
        fresh = _span_minus(lo, hi, taken)
        (permit if action == "permit" else deny).extend(fresh)
        if action == "permit":
            covering.append((lo, hi))
        taken = _span_union(taken + fresh)
    return (_span_union(permit), _span_union(deny), _span_union(covering),
            inert)


def list_entry_key(line):
    """
    `ip L 10`: the family, the list and the seq that name one prefix-list
    entry, or None for a line that is not a numbered entry (#589). The key a
    description is kept under, since FRR keeps none on an entry.
    """
    w = line.strip().split()
    if len(w) >= 6 and w[0] in ("ip", "ipv6") and w[1] == "prefix-list" \
            and w[3] == "seq" and is_number(w[4]) \
            and w[5] in ("permit", "deny"):
        return f"{w[0]} {w[2]} {w[4]}"
    return None


def split_list_description(line):
    """
    (the entry as FRR takes it, its description or None, why or None) for a
    prefix-list entry carrying `description "<text>"` after its prefix
    (#589). FRR 10.7 has `ip prefix-list L description` for a whole list and
    nothing for an entry, so the text comes off here and is kept by this box;
    a list's own description - `ip prefix-list L description x` - is FRR's
    and is left alone. The quotes are the operator's way of keeping spaces;
    they are not part of the text.
    """
    w = line.strip().split()
    if len(w) < 5 or w[0] not in ("ip", "ipv6") or w[1] != "prefix-list" \
            or "description" not in w[4:]:
        return line, None, None
    at = w.index("description", 4)
    if not any(x in ("permit", "deny") for x in w[3:at]):
        return line, None, None
    text = " ".join(w[at + 1:])
    if len(text) >= 2 and text[0] == text[-1] == '"':
        text = text[1:-1]
    entry = " ".join(w[:at])
    if not text:
        return entry, None, ("prefix-list description: no text",
                             'e.g. description "management range"')
    why = text_error("prefix-list description", text)
    if why:
        return entry, None, why
    if list_entry_key(entry) is None:
        return entry, None, ("prefix-list description: the entry has no seq",
                             "a description is kept by the entry's seq; "
                             "type it as 'ip prefix-list <name> seq <n> ...'")
    return entry, text, None


def with_list_descriptions(routing, descriptions) -> list:
    """The routing lines with each numbered prefix-list entry's description
    put back on it (#589), as `show configuration` and a saved file read."""
    out = []
    for line in routing:
        text = descriptions.get(list_entry_key(line) or "")
        out.append(f'{line} description "{text}"' if text else line)
    return out


def number_list_entries(routing, name, family="ip") -> list:
    """
    The routing lines with every entry of `family prefix-list name` that was
    typed with no seq given the seq FRR would give it (#589): an entry is
    moved by its number, so before `insert` or `resequence` every entry has
    to have one written down.
    """
    out, top = [], 0
    for line in routing:
        w = line.strip().split()
        if w[:3] == [family, "prefix-list", name] and len(w) > 4:
            if w[3] == "seq" and is_number(w[4]):
                top = max(top, int(w[4]))
            elif w[3] in ("permit", "deny"):
                top = top // 5 * 5 + 5
                line = " ".join(w[:3] + ["seq", str(top)] + w[3:])
        out.append(line)
    return out


def list_moves(seqs, n, where, m):
    """
    {old seq: new seq} that moves entry `n` just `where` ("before" or
    "after") entry `m` of a list numbered `seqs`, Junos's `insert` (#589);
    or a string saying why it cannot. Only `n` moves when there is a free
    number between its new neighbours; when there is none the whole list is
    renumbered by 10 in its new order, which is the one way to make room
    without moving any other entry relative to the rest.
    """
    if n not in seqs:
        return f"there is no entry seq {n}"
    if m not in seqs:
        return f"there is no entry seq {m}"
    if n == m:
        return "an entry cannot move relative to itself"
    rest = [s for s in sorted(seqs) if s != n]
    at = rest.index(m) + (1 if where == "after" else 0)
    lo = rest[at - 1] if at > 0 else 0
    hi = rest[at] if at < len(rest) else None
    if hi is None:
        return {n: lo // 5 * 5 + 5}
    if hi - lo >= 2:
        return {n: (lo + hi) // 2}
    order = rest[:at] + [n] + rest[at:]
    return {old: 10 * (i + 1) for i, old in enumerate(order)}


def renumber_list(routing, descriptions, name, mapping, family="ip"):
    """
    (routing, descriptions) with the entries of one prefix-list renumbered by
    `mapping`, {old seq: new seq}, every entry at once so no two collide on
    the way; each description moves with its entry (#589).
    """
    out = []
    for line in routing:
        w = line.strip().split()
        if w[:3] == [family, "prefix-list", name] and len(w) > 4 \
                and w[3] == "seq" and is_number(w[4]) \
                and int(w[4]) in mapping:
            line = " ".join(w[:4] + [str(mapping[int(w[4])])] + w[5:])
        out.append(line)
    descs = {}
    head = f"{family} {name} "
    for key, text in descriptions.items():
        seq = key[len(head):]
        if key.startswith(head) and is_number(seq) and int(seq) in mapping:
            key = head + str(mapping[int(seq)])
        descs[key] = text
    return out, descs


def prefix_entry_text(entry) -> str:
    """One entry as it is typed, for a refusal to name (#589)."""
    seq, action, pfx, ge, le = entry
    return (f"seq {seq} {action} {pfx}"
            + (f" ge {ge}" if ge is not None else "")
            + (f" le {le}" if le is not None else ""))


class Pool:
    """One CGNAT pool. Order of prefixes is preserved for a stable diff."""

    FIELDS = ("block-size", "ports", "policy", "mode")

    # Order matters: lines() has to emit these in the SAME order as the
    # device's own "show bpa config", or the running configuration and a
    # candidate built from it differ on every commit for no reason.
    TIMEOUTS = ("udp", "icmp", "tcp-syn", "gre", "tcp-transitory",
                "tcp-established", "port-holddown", "alg-expect")
    FILTERS = ("endpoint-independent", "address-dependent")

    # Mirrors BPA_MSS_MIN and BPA_MSS_MAX in bpa_mss.h. The device refuses
    # outside this range too; refusing here as well is what makes the reason
    # arrive at the prompt rather than a commit later.
    MSS_MIN, MSS_MAX = 536, 9000

    @staticmethod
    def check_mss(v: str):
        """None if `v` is a legal clamp, otherwise why it is not."""
        if v == "auto":
            return None
        if not is_number(v):
            return f"tcp-mss '{v}': expected a size in bytes, or auto"
        if not Pool.MSS_MIN <= int(v) <= Pool.MSS_MAX:
            return (f"tcp-mss {v}: expected {Pool.MSS_MIN}-{Pool.MSS_MAX}. "
                    "Below the MSS every IPv4 host must accept (RFC 1122) the "
                    "clamp is legal and useless; above a jumbo frame it "
                    "describes no path.")
        return None

    #: The two ends of every pool setting this box holds a number for, and the
    #: only place they are written down. `?` reads them, both parsers refuse by
    #: them, and the wiki is generated from the same tree.
    #:
    #: Each pair is the DATAPLANE'S field, not a round number chosen here:
    #: `max_blocks` is a u8 in `bpa_pool_t` and in bpa.api, so 256 arrives as
    #: 0 and `bpa_pool_init` resolves 0 to 1 - an operator who asked for 256
    #: blocks per subscriber got one block, from a VTY whose help said
    #: `<1-65535>` and whose parser took anything (#351). `block_stride` and
    #: `block_reserve` are u16; the session limits and the timeouts are u32.
    #:
    #: 0 is IN range for the four where it means something the operator can
    #: ask for - no stride, no reserve, no session cap, no rate cap - and OUT
    #: of it for the timeouts, where the message that carries them reads zero
    #: as "leave this one alone".
    RANGES = {
        "block-size": (64, 32768),
        # BOTH ends of `ports`, and the one row that is read twice - once for
        # the min and once for the max. 65535 is the dataplane's field:
        # port_min and port_max are u16 in bpa.api and in bpa_pool_t, and
        # nothing bounded either of them, so `ports 70000 80000` was staged,
        # saved, cast on the way in and arrived as 4464-14464 - the pool that
        # commits is not the pool that was typed, and no refusal downstream
        # can name 70000 because by then 70000 is not the number any more.
        # 1 and not 0 because a source port of 0 is not one a translation can
        # hand out, which is bpa_pool.c's own first clause (#361).
        "ports": (1, 65535),
        "utilisation-alarm": (1, 100),
        "max-blocks": (1, 255),
        # In ports, because ports are what an operator sells (#462). The top
        # is the most a subscriber can hold at all - 255 blocks of the
        # largest block - and the commit check is what holds it to this
        # pool's own `max-blocks`.
        "initial-allocation": (1, 255 * 65536),
        "block-stride": (0, 65535),
        "reserve": (0, 65535),
        # A NAT64 pool's subscriber, an IPv6 prefix of this length (#485):
        # bpa_set6_build()'s own bounds.
        "subscriber-length": (32, 128),
        "max-sessions": (0, 4294967295),
        "max-session-rate": (0, 4294967295),
        "timeout": (1, 4294967295),
        # 0 is IN range for a POOL's two, and out of it for an interface's:
        # VPP numbers the default table 0, so `vrf 0` names a real table here,
        # while on an interface the same word with the same number is how an
        # operator takes the statement back off. Two meanings, two ranges, and
        # the hints say so - ARG_VRF against ARG_VRF_ID.
        "vrf": (0, 4294967295),
        "outside-vrf": (0, 4294967295),
    }

    @staticmethod
    def check_range(name: str, v: str, what=""):
        """
        None if `v` is in the range `name` is offered with, otherwise why not.

        Named after the STATEMENT rather than taking two numbers, because the
        two numbers are what the help text quotes and a caller that passes its
        own is a second copy of them - the thing that lets the screen and the
        box disagree. `what` names the half being refused when one statement
        carries two numbers, the way `vlan_tag_error` does.
        """
        lo, hi = Pool.RANGES[name]
        label = f"{name} {what}".rstrip()
        if not is_number(v):
            return f"{label} '{v}': expected a number {lo}-{hi}"
        if not lo <= int(v) <= hi:
            return f"{label} {v}: expected {lo}-{hi}"
        return None

    #: The statements whose number also has to be a POWER OF TWO, and the
    #: reason this is a set of its own rather than another row in RANGES: a
    #: range asks whether a number lies between two others, and this asks what
    #: shape it has. Bending RANGES to carry it would make one table answer
    #: two different questions, and `check_range` would have to know which.
    #:
    #: `?` has said "ports per block, power of two" since block-size was
    #: written, and until #360 nothing in the VTY kept the second half of
    #: that: `block-size 100` was taken at the prompt, staged, written to the
    #: file, and refused by bpa_pool.c at commit time - after the operator had
    #: built a candidate that was probably going to change something else too.
    POW2 = frozenset(("block-size",))

    @staticmethod
    def check_pow2(name: str, v: str):
        """
        None if `v` is a power of two, otherwise why not and what is nearest.

        Named after the STATEMENT for the same reason `check_range` is: the
        constraint belongs to the statement, and a caller that passes its own
        predicate is a second copy of a rule the help text already quotes.

        The two nearest powers are IN the refusal because "not a power of two"
        leaves an operator doing arithmetic at a prompt, and the numbers they
        need are the two the box would have accepted on either side.
        """
        if name not in Pool.POW2:
            # As loud as check_range's KeyError on an unknown statement. A
            # caller asking about a statement that does not carry this
            # constraint is a bug, and a quiet None would answer "fine".
            raise KeyError(name)
        if not is_number(v) or int(v) < 1:
            # check_range owns that refusal and runs first; saying it twice in
            # two spellings is how the two drift apart.
            return None
        n = int(v)
        if not n & (n - 1):
            return None
        lo = 1 << (n.bit_length() - 1)
        return (f"{name} {v} is not a power of two: "
                f"the nearest are {lo} and {lo << 1}")

    @staticmethod
    def check_number(name: str, v: str, what=""):
        """
        None if `v` is a number at all, otherwise why it is not.

        THE SHAPE, AND DELIBERATELY NOT THE RANGE, which is the whole reason
        this is not `check_range` with the two numbers left off. This function
        is reached from `_pool_line`, and `_pool_line` reads THREE things: a
        statement typed at the prompt, a saved file, and the running
        configuration read back out of the dataplane by `show bpa config`.

        #357 is what happens when a range is enforced there. A pool the
        dataplane had built with `block-size 4` - which it accepts, and which
        lab/detreserve.sh uses to keep a block cheap - came back unmodellable,
        so `running_config()` reported that committing would REMOVE it and
        every commit on that box was then refused. The operator could no
        longer configure anything at all.

        "Is this a number" does not have that failure mode, and that is
        measured rather than assumed: every field this check guards is
        rendered `%u` by `show bpa config` in `bpa_cli.c` - block-size and
        ports at lines 2929 and 2931, max-blocks, block-stride, reserve, vrf,
        outside-vrf and utilisation-alarm at 2954 to 2972, and the timeouts
        and the session limits beside them. A `%u` cannot print a word, so
        the readback cannot reach this refusal. The request is bounded where
        the request is made, in Shell.pool_range.

        Without this, seven `int()` calls below raised a ValueError that
        nothing caught, and `prismash --load` ended in a traceback - on a file
        `prisma-routing.service` replays at every boot, with no line number and
        no statement named. That is #94's shape with the diagnosis removed.
        """
        if is_number(v):
            return None
        label = f"{name} {what}".rstrip()
        # No range in the sentence, for the reason above: quoting one here
        # would be quoting a bound this parser does not enforce, and an
        # operator reading a file back off their own box would be told the
        # number it printed is out of range.
        return f"{label} '{v}': expected a number"

    #: The statements carrying TWO numbers whose order is part of the
    #: statement, and a third table for the same reason POW2 is a second one:
    #: a range asks where one number lies and this asks how two of them stand
    #: to each other. `ports 9000 100` is two perfectly legal port numbers
    #: written the wrong way round, so RANGES has nothing to say about it and
    #: a refusal borrowed from RANGES would send the operator to check two
    #: numbers that are both fine.
    ORDERED = frozenset(("ports",))

    @staticmethod
    def check_order(name: str, first: str, second: str,
                    lo_word="min", hi_word="max"):
        """
        None if `first` <= `second`, otherwise why not, said as an ordering.

        Named after the STATEMENT like check_range and check_pow2, and for the
        same reason: the constraint belongs to the statement, and a caller
        that passes its own predicate is a second copy of a rule the help text
        already quotes.

        The words for the two halves come from the hint the operator has just
        read - `<min> <max>` - because "9000 is greater than 100" names
        arithmetic and not the mistake, which is that the two were typed in
        the wrong order.
        """
        if name not in Pool.ORDERED:
            # As loud as check_range's KeyError on an unknown statement.
            raise KeyError(name)
        if not is_number(first) or not is_number(second):
            # check_range owns that refusal and runs first; saying it twice in
            # two spellings is how the two drift apart.
            return None
        if int(first) <= int(second):
            return None
        return f"{name} {first} {second}: the {hi_word} is below the {lo_word}"

    # Mirrors foreach_bpa_alg in bpa_pool.h, in the same order and with the
    # same bits. A pool a VTY cannot express is a pool an operator cannot
    # configure, so this list and that macro have to be kept in step; the lab
    # asserts a round trip through the dataplane, which is what catches it.
    ALG_BITS = {"ftp": 1 << 0, "rtsp": 1 << 1, "pptp": 1 << 2, "esp": 1 << 3,
                "sip": 1 << 4}
    ALG_DEFAULT_ON = ("ftp", "rtsp", "pptp", "esp", "sip")

    def __init__(self, name: str, level: str = CGNAT_LEVEL):
        self.name = name
        # The level under `nat` the pool is written under (#572): `cgnat` for
        # an IPv4 inside, `nat64` for an IPv6 one. Held, not derived from the
        # inside, so that a NAT64 pool typed under `cgnat` - the form of
        # 0.150.0-0.150.11 - is a pool nat64_fits() can refuse by name rather
        # than one the file silently moves.
        self.level = level
        self.inside: list[str] = []
        self.outside: list[str] = []
        self.block_size = "512"
        self.ports = ""                 # "" means the device default
        self.policy = "interleaved"
        self.mode = "deterministic"
        # The VRF this pool serves, and the one translated traffic leaves by.
        # "" means every VRF, which is what a configuration that says nothing
        # has always meant - and is a different answer from VRF 0.
        self.vrf = ""
        self.outside_vrf = ""
        # Overrides only. An absent entry means "inherit", which is what the
        # device means by zero, so emitting the inherited value would turn a
        # global change into a diff against every pool.
        self.timeouts: dict[str, int] = {}
        self.max_blocks = 0             # 0 means the device default of one
        # The first allocation, in ports (#462): what a new subscriber of a
        # dynamic pool is given at once, where max_blocks is the most it may
        # grow to. 0 is one block, every configuration written before this.
        # Ports and not blocks because the maintainer asked for it in ports -
        # "a first allocation of 512, then steps of 256" - and the plugin's
        # own `initial-blocks` is derived from it and read back into it.
        self.initial_ports = 0
        # Blocks between the ones a subscriber holds. 0 is the device's own
        # behaviour and every configuration written before this existed:
        # an extra block goes wherever the pool has one free.
        self.block_stride = 0
        # Blocks per public address held out of the deterministic formula, so
        # a subscriber that fills its block can be given another. Zero is
        # every configuration written before this existed.
        #
        # NOT an in-place setting, unlike max_blocks and block_stride beside
        # it: a reserve is taken out of capacity, and capacity is the mapping.
        # It is rendered by lines() outside the `in_place` guard for that
        # reason, which is what puts it in pool_replace and sends it through
        # the re-mapping warning at commit (issue #23).
        self.block_reserve = 0
        # A NAT64 pool (#485): its inside is IPv6, one subscriber is a prefix
        # of this length, and the IPv4 destinations live under nat64_prefix
        # - "" is the well-known 64:ff9b::/96. Both change the mapping.
        self.subscriber_length = 0
        self.nat64_prefix = ""
        # TCP MSS clamp: "" is off, "auto" derives it from the interface
        # MTUs, anything else is the number of bytes.
        self.tcp_mss = ""
        # Raise an alarm when a subscriber's block is this full, in percent.
        # Zero is off.
        self.util_alarm = 0
        # Per-subscriber bounds. Zero is unlimited in both.
        self.max_sessions = 0
        self.max_rate = 0
        # Prefixes that leave untranslated. Kept sorted, because the device
        # prints them in address order and these lines are compared against
        # its own output.
        self.bypass_src: list[str] = []
        self.bypass_dst: list[str] = []
        # The prefix-lists a side is given by instead of its prefixes (#589),
        # "" when that side is typed. What they resolve to is held beside
        # them: list_inside and list_outside are the EFFECTIVE sets - permits
        # less denies - which are the pool's mapping; untranslated is what
        # the inside list denies, which leaves with its own address; and
        # outside_excluded is what the outside list's denies took out of its
        # permits, carried so the trail and `show` can name it. Filled by
        # Config.resolve_pool_lists() from the routing half, or read back
        # from the dataplane, which holds all four.
        self.inside_list = ""
        self.outside_list = ""
        self.list_inside: list[str] = []
        self.list_outside: list[str] = []
        self.untranslated: list[str] = []
        self.outside_excluded: list[str] = []
        self.filter = "endpoint-independent"
        self.algs: dict[str, bool] = {}  # only where the operator chose
        # Static port forwards, as (proto, public port, private ip, private
        # port). Sorted the way the device sorts them - by public port, TCP
        # before UDP - because these lines are compared against the device's
        # own "show bpa config" and any other order is a diff on every commit.
        self.forwards: list[tuple[str, int, str, int]] = []

    FWD_PROTOS = ("tcp", "udp")

    @staticmethod
    def _fwd_key(f):
        return (f[1], Pool.FWD_PROTOS.index(f[0]))

    def lines(self, in_place=True, effective=False) -> list[str]:
        """
        The pool as configuration text.

        `effective` adds, under each prefix-list statement, what the list
        resolved to, as `!` lines (#589): `show | compare` is where an
        operator changing a list must see the pools it moves, and the
        statement itself does not change when only the list did.

        `in_place=False` gives only the part of a pool that can be changed
        ONLY by recreating it: the prefixes, the block size, the port range,
        the policy and the mode. Those change the MAPPING, and every session on
        the pool is invalid the moment they change.

        Everything else is left out, because the dataplane can change it on a
        pool that is carrying traffic and redefining the pool to do so would
        drop every session it holds. A whole subscriber base disconnected to
        turn off one ALG, cap one infected host or give one customer an inbound
        port is not a change anyone would ask for (issue #69).
        """
        out = [f"{self.level} pool {self.name}"]
        # The MAPPING text (in_place=False) carries the effective sets
        # whichever way a side was given (#589): a prefix-list change that
        # moves an address re-maps subscribers exactly as typing the prefix
        # would, and two HA peers that reach one set two ways map alike. The
        # whole text carries what was typed: the list's name, never the
        # prefixes it resolved to, which are the routing half's to say.
        out += [f" prefix-inside {p}" for p in (
            self.eff_inside if not in_place else self.inside)]
        if in_place and self.inside_list:
            out.append(f" prefix-list-inside {self.inside_list}")
            out += [f" ! {self.name} translates {p}"
                    for p in self.list_inside if effective]
            out += [f" ! {self.name} leaves untranslated {p}"
                    for p in self.untranslated if effective]
        # Rendered with the prefix even when none was typed, because the
        # dataplane prints the one it took and these lines are compared with
        # its readback: a pool that said nothing would differ on every
        # commit.
        if self.subscriber_length:
            out.append(f" subscriber-length {self.subscriber_length}")
        # And whenever it was typed, IPv4 inside or not: nat64_fits() refuses
        # that at commit, and it can only refuse what it is shown.
        if self.is_nat64 or self.nat64_prefix:
            out.append(f" nat64-prefix {self.nat64_prefix_eff}")
        out += [f" prefix-outside {p}" for p in (
            self.eff_outside if not in_place else self.outside)]
        if in_place and self.outside_list:
            out.append(f" prefix-list-outside {self.outside_list}")
            out += [f" ! {self.name} translates to {p}"
                    for p in self.list_outside if effective]
            out += [f" ! {self.name} excludes {p}"
                    for p in self.outside_excluded if effective]
        out.append(f" block-size {self.block_size}")
        if self.ports:
            out.append(f" ports {self.ports}")
        out.append(f" policy {self.policy}")
        out.append(f" mode {self.mode_word}")
        # Deliberately not behind `in_place`. A reserve reduces capacity,
        # which is the divisor under the blocked policy and the ceiling under
        # every policy - so changing it re-maps subscribers and the pool has
        # to be rebuilt, exactly like a prefix or a block size. Classifying it
        # as in-place would send it through bpa_pool_settings_set, which
        # cannot change a mapping, and the reserve would silently never
        # arrive.
        if self.block_reserve:
            out.append(f" reserve {self.block_reserve}")
        # Not behind `in_place`: changing which VRF a pool serves changes which
        # subscribers it maps, so every session on it is invalid - exactly like
        # a change of prefix, and it rebuilds the pool for the same reason.
        if self.vrf != "":
            out.append(f" vrf {self.vrf}")
        if self.outside_vrf != "":
            out.append(f" outside-vrf {self.outside_vrf}")
        if in_place:
            for t in self.TIMEOUTS:
                if t in self.timeouts:
                    out.append(f" timeout {t} {self.timeouts[t]}")
            if self.max_blocks > 1:
                out.append(f" max-blocks {self.max_blocks}")
            if self.initial_ports:
                out.append(f" initial-allocation {self.initial_ports}")
            if self.block_stride:
                out.append(f" block-stride {self.block_stride}")
        if in_place:
            out += [f" bypass source {p}" for p in sorted(self.bypass_src)]
            out += [f" bypass destination {p}"
                    for p in sorted(self.bypass_dst)]
        if in_place and self.util_alarm:
            out.append(f" utilisation-alarm {self.util_alarm}")
        if in_place and self.max_sessions:
            out.append(f" max-sessions {self.max_sessions}")
        if in_place and self.max_rate:
            out.append(f" max-session-rate {self.max_rate}")
        if in_place:
            if self.tcp_mss:
                out.append(f" tcp-mss {self.tcp_mss}")
            if self.filter != "endpoint-independent":
                out.append(f" filter {self.filter}")
            for a in self.ALG_BITS:
                if a in self.algs:
                    out.append(
                        f" alg {a} {'on' if self.algs[a] else 'off'}")
        if in_place:
            for proto, pub, ip, priv in sorted(self.forwards,
                                               key=self._fwd_key):
                out.append(f" forward {proto} {pub} to {ip} {priv}")
        out.append(" exit")
        return out

    # not a unit: a property is read and never called, so no test can name
    # it for the reader; test_cgnat_prefix_lists.py reads it all the same
    @property
    def eff_inside(self) -> list:
        """The inside the dataplane is given: the list's, when one names it
        (#589), otherwise the prefixes typed."""
        return list(self.list_inside) if self.inside_list else list(
            self.inside)

    # not a unit: a property, as eff_inside above
    @property
    def eff_outside(self) -> list:
        """The outside the dataplane is given, the same way (#589)."""
        return list(self.list_outside) if self.outside_list else list(
            self.outside)

    def lists_api_args(self) -> dict:
        """
        bpa_pool_lists_set's arguments (#589): the two names, the sources
        the inside list denies - which leave untranslated - and the public
        addresses the outside list's denies took out, replaced whole like a
        bypass list and for its reason.
        """
        return {
            "name": self.name,
            "inside_list": self.inside_list,
            "outside_list": self.outside_list,
            "n_untranslated": len(self.untranslated),
            "n_prefixes": len(self.untranslated) + len(self.outside_excluded),
            "prefixes": list(self.untranslated) + list(self.outside_excluded),
        }

    def device_command(self) -> str:
        parts = ["bpa pool", self.name]
        for p in self.eff_inside:
            parts += ["inside", p]
        if self.subscriber_length:
            parts += ["subscriber-length", str(self.subscriber_length)]
        if self.nat64_prefix:
            parts += ["nat64-prefix", self.nat64_prefix]
        for p in self.eff_outside:
            parts += ["outside", p]
        parts += ["block", self.block_size]
        if self.ports:
            parts += ["ports", self.ports.replace(" ", "-")]
        parts += ["policy", self.policy, "mode", self.mode]
        if self.block_reserve:
            parts += ["reserve", str(self.block_reserve)]
        if self.vrf != "":
            parts += ["vrf", self.vrf]
        if self.outside_vrf != "":
            parts += ["outside-vrf", self.outside_vrf]
        for t in self.TIMEOUTS:
            if t in self.timeouts:
                parts += ["timeout", t, str(self.timeouts[t])]
        if self.max_blocks > 1:
            parts += ["max-blocks", str(self.max_blocks)]
        if self.initial_blocks() > 1:
            parts += ["initial-blocks", str(self.initial_blocks())]
        if self.block_stride:
            parts += ["block-stride", str(self.block_stride)]
        for p in sorted(self.bypass_src):
            parts += ["bypass", "source", p]
        for p in sorted(self.bypass_dst):
            parts += ["bypass", "destination", p]
        if self.util_alarm:
            parts += ["utilisation-alarm", str(self.util_alarm)]
        if self.max_sessions:
            parts += ["max-sessions", str(self.max_sessions)]
        if self.max_rate:
            parts += ["max-session-rate", str(self.max_rate)]
        if self.tcp_mss:
            parts += ["tcp-mss", self.tcp_mss]
        if self.filter != "endpoint-independent":
            parts += ["filter", self.filter]
        for a in self.ALG_BITS:
            if a in self.algs:
                parts += ["alg", a, "on" if self.algs[a] else "off"]
        # Included here and NOT in api_args(): this command is what `commit
        # check` sends, and a forward can only be judged against the pool it
        # belongs to - for a pool that does not exist yet, that pool is this
        # line. Applying them is a separate message; see forward_api_args().
        for proto, pub, ip, priv in sorted(self.forwards, key=self._fwd_key):
            parts += ["forward", proto, str(pub), "to", ip, str(priv)]
        return " ".join(parts)

    def bypass_api_args(self, is_dst: bool) -> dict:
        """One list, entire: the device replaces it rather than editing it."""
        prefixes = self.bypass_dst if is_dst else self.bypass_src
        return {
            "name": self.name,
            "is_destination": bool(is_dst),
            "n_prefixes": len(prefixes),
            "prefixes": sorted(prefixes),
        }

    def settings_api_args(self) -> dict:
        """
        Every setting the device can change without recreating the pool.

        Sent whole rather than as a diff: the dataplane takes them together
        under one worker barrier, and a pool half-way between two settings is a
        pool behaving as neither.
        """
        api_t = {"udp": "udp", "icmp": "icmp", "tcp-syn": "tcp_syn",
                 "tcp-transitory": "tcp_transitory",
                 "tcp-established": "tcp_established", "gre": "gre",
                 "port-holddown": "port_holddown",
                 "alg-expect": "alg_expect"}
        timeouts = {v: 0 for v in api_t.values()}
        for k, v in self.timeouts.items():
            timeouts[api_t[k]] = int(v)

        alg, alg_set = self.alg_masks()

        return {
            "name": self.name,
            "filter": "BPA_API_FILTER_"
                      + self.filter.upper().replace("-", "_"),
            "max_blocks": int(self.max_blocks),
            "initial_blocks": self.initial_blocks(),
            "block_stride": int(self.block_stride),
            "alg": alg,
            "alg_set": alg_set,
            "tcp_mss": 0 if self.tcp_mss in ("", "auto") else int(self.tcp_mss),
            "tcp_mss_auto": self.tcp_mss == "auto",
            "util_alarm": int(self.util_alarm),
            "timeouts": timeouts,
        }

    def alg_masks(self):
        """
        The two masks the dataplane stores: what is enabled, and what the
        operator chose. Anything not chosen is left to bpa_pool_init(), so a
        pool that says nothing about ALGs gets the documented defaults - except
        a NAT64 pool, whose default is every ALG off and which says so in
        both (#485): RFC 6384 section 4 has FTP64 on only where it is
        needed. Its creation message carries no ALG at all; this reaches it
        through bpa_pool_settings_set.
        """
        if self.is_nat64:
            alg = sum(bit for name, bit in self.ALG_BITS.items()
                      if self.algs.get(name, False))
            return alg, sum(self.ALG_BITS.values())
        alg = alg_set = 0
        for name, bit in self.ALG_BITS.items():
            if self.algs.get(name, name in self.ALG_DEFAULT_ON):
                alg |= bit
            if name in self.algs:
                alg_set |= bit
        return alg, alg_set

    # not a unit: a property is read and never called, so no test can name
    # it for the reader; test_prismash_config.py reads it all the same
    @property
    def is_nat64(self) -> bool:
        """An IPv6 inside is a NAT64 pool (#485)."""
        return any(":" in p for p in self.inside)

    NAT64_WKP = "64:ff9b::/96"

    #: The statement's words for the two modes (#573, the maintainer's
    #: decision of 2026-10-05): BPA, bulk port allocation, is the on-demand
    #: mode, and its word is `bpa`. The model keeps the dataplane's value,
    #: "dynamic" - BPA_API_MODE_DYNAMIC and `show bpa config`'s word - so the
    #: plugin and the log are not touched by a rename of a VTY word.
    MODE_WORDS = {"deterministic": "deterministic", "bpa": "dynamic"}

    # not a unit: a property is read and never called, so no test can name
    # it for the reader; test_prismash_config.py reads it all the same
    @property
    def mode_word(self) -> str:
        """The mode as the statement writes it: `bpa` for on demand (#573)."""
        return "bpa" if self.mode == "dynamic" else self.mode

    # not a unit: a property is read and never called, so no test can name
    # it for the reader; test_prismash_config.py reads it all the same
    @property
    def nat64_prefix_eff(self) -> str:
        return self.nat64_prefix or self.NAT64_WKP

    def nat64_fits(self):
        """
        Why this pool cannot be the NAT64 pool it says, or None: a tuple of
        the verdict row and its prose, the way pool_prefixes_missing answers.

        Of the finished pool, for block_fits()'s reason - `prefix-inside`,
        `subscriber-length` and the rest may be typed in any order. What the
        dataplane does not do with a NAT64 pool yet is
        bpa_nat64_unsupported()'s list, in its order; refused there as well,
        so this is the answer arriving before anything was applied.
        """
        v6 = [p for p in self.inside if ":" in p]
        n = f"pool '{self.name}'"
        # THE LEVEL FIRST (#572): NAT64 is written under `nat` > `nat64`, and
        # a pool under `cgnat` that says anything NAT64 is the old form,
        # refused with no automatic move - the maintainer's decision of
        # 2026-10-05.
        if self.level == CGNAT_LEVEL and (
                v6 or self.subscriber_length or self.nat64_prefix):
            return (f"{n}: NAT64 is not written under 'cgnat'",
                    f"a NAT64 pool is written as {NAT64_WHERE} "
                    f"{self.name}; remove it here and enter it there")
        # A prefix-list is a set of IPv4 addresses to this box (#589), and an
        # inside deny's untranslated path is the one a NAT64 pool has none of
        # - the bypass refusal below, for the same reason.
        if self.level == NAT64_LEVEL and (self.inside_list
                                          or self.outside_list):
            return (f"{n}: a NAT64 pool takes no prefix-list",
                    "a CGNAT pool's prefix-list-inside and "
                    "prefix-list-outside are IPv4 sets; a NAT64 pool's "
                    "sides are its prefixes")
        if self.level == NAT64_LEVEL and self.inside and not v6:
            return (f"{n}: an IPv4 inside is not NAT64",
                    "a pool with an IPv4 prefix-inside is a CGNAT pool, "
                    "written under 'nat' > 'cgnat'")
        if not v6 and any(":" in f[2] for f in self.forwards):
            return (f"{n}: a forward names an IPv6 host",
                    "an IPv6 host is a NAT64 pool's, whose prefix-inside is "
                    "IPv6")
        if not v6:
            if self.subscriber_length or self.nat64_prefix:
                return (f"{n}: subscriber-length and nat64-prefix need an "
                        "IPv6 inside",
                        "they describe a NAT64 pool, whose prefix-inside is "
                        "IPv6")
            return None
        if len(v6) != len(self.inside):
            return (f"{n}: an inside is IPv4 or IPv6, not both",
                    "a NAT64 pool and a NAT44 pool are two pools")
        if not self.subscriber_length:
            return (f"{n}: an IPv6 inside needs subscriber-length",
                    "the prefix one subscriber holds, e.g. "
                    "'subscriber-length 56'")
        for p in v6:
            if ipaddress.IPv6Network(p).prefixlen > self.subscriber_length:
                return (f"{n}: {p} is longer than subscriber-length "
                        f"{self.subscriber_length}", "")
        if any(":" in p for p in self.outside):
            return (f"{n}: prefix-outside is IPv4 on a NAT64 pool", "")
        # Dynamic, with max-blocks, initial-allocation and block-stride,
        # since #485's phase 3; what is below is still refused by name.
        # Refused for good, not "yet": a NAT64 subscriber's packet is
        # addressed into the NAT64 prefix and reaches an IPv4 host only
        # translated, so there is no untranslated path for a bypass to name.
        if self.bypass_src or self.bypass_dst:
            return (f"{n}: a NAT64 pool takes no bypass",
                    "an IPv6 packet to the NAT64 prefix reaches IPv4 only "
                    "translated, so there is no path to leave untranslated")
        # A forward names a host of the pool's own family (#485 phase 4).
        for f in self.forwards:
            if ":" not in f[2]:
                return (f"{n}: forward {f[0]} {f[1]} names an IPv4 host",
                        "a NAT64 pool's forward names an IPv6 host of one "
                        "of its subscribers")
        # The ALGs (#485 phase 5): FTP is translated (RFC 6384); the others
        # are refused for good, each for its own reason, in
        # bpa_nat64_unsupported()'s order.
        for alg in ("rtsp", "sip", "pptp", "esp"):
            if self.algs.get(alg):
                return (f"{n}: a NAT64 pool runs no {alg} ALG",
                        self.NAT64_NO_ALG[alg])
        return None

    # Why each ALG but ftp has nothing to do on a NAT64 pool: the prose of
    # the refusal, and the dataplane's own sentence in other words.
    NAT64_NO_ALG = {
        "rtsp": "RTSP's SDP carries addresses, and no RFC translates RTSP "
                "between IPv6 and IPv4",
        "sip": "RFC 6157 has IPv6-IPv4 SIP cross by ICE and relays, not by "
               "a translator rewriting SDP",
        "pptp": "stateful NAT64 (RFC 6146) carries TCP, UDP and ICMP, and "
                "PPTP's data is GRE",
        "esp": "stateful NAT64 (RFC 6146) carries TCP, UDP and ICMP; IPsec "
               "crosses it as NAT-T over UDP 4500, with no ALG",
    }

    def nat64_api_args(self) -> dict:
        """
        The pool as bpa_nat64_pool_add, the message a NAT64 pool is created
        by (#485). Deleted, like any pool, through api_args(is_add=False).
        """
        a = self.api_args()
        n64 = self.nat64_prefix or "::/0"
        keep = ("name", "block_size", "port_min", "port_max", "policy",
                "mode", "filter", "max_blocks", "initial_blocks",
                "block_stride", "block_reserve", "timeouts", "vrf_id",
                "out_vrf_id", "n_inside", "n_prefixes", "prefixes")
        out = {k: a[k] for k in keep}
        out["subscriber_length"] = int(self.subscriber_length)
        out["nat64_prefix"] = n64
        return out

    def add_message(self):
        """(message, arguments) that create this pool on the dataplane."""
        if self.is_nat64:
            return "bpa_nat64_pool_add", self.nat64_api_args()
        return "bpa_pool_add_del", self.api_args()

    def limits_api_args(self) -> dict:
        """Both bounds, always together: the device takes them as a pair."""
        return {
            "name": self.name,
            "max_sessions": int(self.max_sessions),
            "max_rate": int(self.max_rate),
        }

    def forward_message(self, fwd, is_add=True):
        """(message, arguments) for one forward (#485): a NAT64 pool's names
        an IPv6 host, and goes by its own message."""
        if ":" in fwd[2]:
            proto, pub, ip, priv = fwd
            return "bpa_nat64_forward_add_del", {
                "is_add": bool(is_add), "name": self.name,
                "proto": "BPA_API_FWD_" + proto.upper(),
                "port_pub": int(pub), "port_priv": int(priv), "host": ip}
        return "bpa_forward_add_del", self.forward_api_args(fwd, is_add)

    def forward_api_args(self, fwd, is_add=True) -> dict:
        proto, pub, ip, priv = fwd
        return {
            "is_add": bool(is_add),
            "name": self.name,
            "proto": "BPA_API_FWD_" + proto.upper(),
            "port_pub": int(pub),
            "port_priv": int(priv),
            "ip_priv": ip,
        }

    def forward_command(self, fwd, is_add=True, check=False) -> str:
        proto, pub, ip, priv = fwd
        if not is_add:
            return f"bpa forward {self.name} {proto} {pub} del"
        tail = " check" if check else ""
        return f"bpa forward {self.name} {proto} {pub} to {ip} {priv}{tail}"

    def api_args(self, is_add=True) -> dict:
        """
        The same pool as binary-API arguments.

        Kept next to device_command() on purpose: the two describe one pool in
        two languages, and a field added to one and forgotten in the other is a
        setting the operator configures and the dataplane never receives.
        """
        port_min, port_max = 1024, 65535
        if self.ports:
            parts = self.ports.replace("-", " ").split()
            if len(parts) == 2:
                port_min, port_max = int(parts[0]), int(parts[1])
        alg, alg_set = self.alg_masks()

        api_t = {"udp": "udp", "icmp": "icmp", "tcp-syn": "tcp_syn",
                 "tcp-transitory": "tcp_transitory",
                 "tcp-established": "tcp_established", "gre": "gre",
                 "port-holddown": "port_holddown",
                 "alg-expect": "alg_expect"}
        timeouts = {v: 0 for v in api_t.values()}
        for k, v in self.timeouts.items():
            timeouts[api_t[k]] = int(v)

        return {
            "is_add": bool(is_add),
            "name": self.name,
            "block_size": int(self.block_size),
            "port_min": port_min,
            "port_max": port_max,
            "policy": f"BPA_API_POLICY_{self.policy.upper()}",
            # 4294967295 is ~0: "every VRF". Zero would be VRF 0.
            "vrf_id": 4294967295 if self.vrf == "" else int(self.vrf),
            "out_vrf_id": (4294967295 if self.outside_vrf == ""
                           else int(self.outside_vrf)),
            "mode": f"BPA_API_MODE_{self.mode.upper()}",
            "filter": "BPA_API_FILTER_"
                      + self.filter.upper().replace("-", "_"),
            "max_blocks": int(self.max_blocks),
            "initial_blocks": self.initial_blocks(),
            "block_stride": int(self.block_stride),
            # On the creation message only. bpa_pool_settings_set has no such
            # field, because everything on that message is safe to change on a
            # pool that is carrying traffic and this is not.
            "block_reserve": int(self.block_reserve),
            "tcp_mss": 0 if self.tcp_mss in ("", "auto") else int(self.tcp_mss),
            "tcp_mss_auto": self.tcp_mss == "auto",
            "alg": alg,
            "alg_set": alg_set,
            "timeouts": timeouts,
            "n_inside": len(self.eff_inside),
            "n_prefixes": len(self.eff_inside) + len(self.eff_outside),
            "prefixes": self.eff_inside + self.eff_outside,
        }

    def initial_blocks(self) -> int:
        """
        The first allocation in the plugin's unit, blocks (#462): what
        `initial-blocks` and the API's initial_blocks carry. 0 when there is
        none, and when the ports are not a whole number of blocks -
        initial_fits() refuses that at commit, and nothing else should turn
        it into a number of blocks the operator did not ask for.
        """
        if not self.initial_ports or not is_number(str(self.block_size)):
            return 0
        size = int(self.block_size)
        if size == 0 or self.initial_ports % size:
            return 0
        return self.initial_ports // size

    def initial_fits(self):
        """
        Why this pool's first allocation cannot be what it says, or None.

        A method on the finished pool, for block_fits()'s reason: it reads
        `block-size`, `max-blocks` and `mode`, each of which may be typed
        after it. The same two refusals the dataplane makes in
        bpa_pool_initial_refusal() - dynamic pools only, and not above the
        cap - plus the one only ports can get wrong: a number of ports that is
        not a whole number of blocks.
        """
        if not self.initial_ports:
            return None
        if self.mode != "dynamic":
            return ("initial-allocation applies to bpa pools only; a "
                    "deterministic subscriber's first block is the formula's")
        if not is_number(str(self.block_size)) or not int(self.block_size):
            return None
        size = int(self.block_size)
        if self.initial_ports % size:
            return (f"initial-allocation is a whole number of {size}-port "
                    f"blocks, not {self.initial_ports}")
        cap = max(int(self.max_blocks), 1)
        if self.initial_ports // size > cap:
            return (f"initial-allocation is above the {cap * size} ports "
                    f"max-blocks {cap} allows: {self.initial_ports}")
        return None

    def block_fits(self):
        """
        Why this pool has no room for a single block, or None if it has.

        THE CHECK THAT NEEDS TWO STATEMENTS, and the reason it is a method on
        the finished pool rather than a guard beside either of them: an
        operator may type `block-size` after `ports`, or `ports` after
        `block-size`, and both are legal editing orders. A guard at either
        line would read the other statement in whatever state the pool
        happens to be halfway through being written, and would refuse a pool
        that is about to be correct. So it is asked once, of the whole pool,
        by the commit check - which is where the pool is finished.

        A pool with no `ports` statement is skipped rather than measured
        against the device default: 1024-65535 is 64512 ports and holds every
        block size `?` offers, so there is nothing there to refuse.

        A range this cannot read is skipped too, and that is the #357 rule
        applied to a check rather than to a reader: the numbers may have come
        out of a file somebody edited by hand, and a check that raised on them
        would turn a pool the VTY merely disagrees with into a box that cannot
        commit at all. The dataplane refuses those, and names them.
        """
        parts = self.ports.replace("-", " ").split()
        if len(parts) != 2 or not all(is_number(p) for p in parts):
            return None
        lo, hi = int(parts[0]), int(parts[1])
        if lo > hi:
            # check_order owns that one and says it in the operator's words.
            return None
        count = hi - lo + 1
        size = int(self.block_size)
        if size <= count:
            return None
        # bpa_pool.c's own clause, near enough to recognise: "block size %u
        # exceeds the %u usable ports". An operator who meets this from the
        # VTY on one box and from the plugin on the next reads one sentence.
        return f"block-size {size} exceeds the {count} usable ports"

    def stride_inert(self) -> bool:
        """
        Whether this pool carries a `block-stride` no allocator will read.

        A stride steps along the MAPPED blocks of a public address, which is
        the walk a dynamic pool's extension makes. A deterministic pool's
        extension comes out of the reserve, an index space of its own, so the
        setting is never read there - at any worker count and on any box -
        and the dataplane refuses the pair in bpa_pool_init() and in
        bpa_pool_settings_set() (#375).

        THE ONE PYTHON OWNER of that rule. The commit check refuses on it and
        `--load` drops on it, and they have to agree on which pools they mean:
        a pool the check would refuse at the prompt and the boot would then
        apply, or the other way round, is a file `save` writes and `--load`
        cannot take. Two copies of the test is how they stop agreeing.
        """
        return bool(self.block_stride) and self.mode != "dynamic"

    def __eq__(self, other):
        return isinstance(other, Pool) and self.lines() == other.lines()


def mac_error(value: str, request: bool = True):
    """
    None if `value` is a MAC an interface can answer to, else why not.

    Rows, like `prefix_error`, and joined by `mac_why` for the file.

    THREE RULES, and none of them is pedantry:

      * six octets of hexadecimal. The whole check until #414 was that the
        word had six colon-separated parts, so `zz:zz:zz:zz:zz:zz` and
        `1:2:3:4:5:6789` were staged, saved and handed to the dataplane, which
        answers a bare retval - which is why `linux-name` is already refused in
        this parser rather than at commit.
      * not `ff:ff:ff:ff:ff:ff`. An interface that answers to the broadcast
        address answers to every frame on the segment.
      * the GROUP BIT clear - the low bit of the first octet. A multicast
        source address is not a unicast interface identity, and a switch will
        not learn it, so the box goes unreachable through a port that is up.

    NOT a fourth rule: the locally-administered bit is neither required nor
    encouraged. An operator matching a peer's filter or a licence may need a
    globally-unique address, and refusing one would refuse a real
    configuration. Written down so the next reader does not add it as the
    obvious next rule.

    ONE TO TWO digits per octet, not two, because VPP's own
    `unformat_ethernet_address` takes `1:2:3:4:5:6` and this VTY refusing what
    `vppctl` accepts is a disagreement with the box. `mac_normal` is what
    makes that safe - see it for the diff this used to produce.
    """
    if not value:
        return ("mac-address: expected an address", "")
    parts = value.split(":")
    if len(parts) != 6:
        return (f"mac-address '{value}': expected six octets",
                "as in 02:00:00:00:00:01")
    for octet in parts:
        if not 1 <= len(octet) <= 2 or any(
                c not in "0123456789abcdefABCDEF" for c in octet):
            return (f"mac-address '{value}': '{octet}' is not a hex octet",
                    "each octet is one or two hexadecimal digits")
    if not request:
        # A FACT, and the shape is all that can be asked of it. `device_macs`
        # reads l2_address out of sw_interface_dump, which is six bytes and
        # carries no opinion about what they are - so a box whose port really
        # holds a multicast MAC would have `save` write it and `--load` refuse
        # the whole file, and the box would come up with no configuration at
        # all. That is the #357 rule and it is why the two rules below are the
        # prompt's (#419).
        return None
    if all(int(o, 16) == 0xff for o in parts):
        return ("mac-address ff:ff:ff:ff:ff:ff: that is the broadcast address",
                "an interface answering to it answers to every frame on the "
                "segment")
    if int(parts[0], 16) & 1:
        return (f"mac-address '{value}': the group bit is set",
                "the low bit of the first octet marks a multicast address, "
                "which no switch will learn as this port's")
    return None


def mac_why(refusal) -> str:
    """`mac_error` as one sentence, for the file. See `vrrp_why`."""
    verdict, prose = refusal
    return f"{verdict} - {prose}" if prose else verdict


#: The AS numbers that are not an AS a box configures itself as, and what to
#: say about each. Data rather than branches, because the reason is the whole
#: value of the finding and a branch would leave it in a sentence nobody can
#: compare against the RFC.
#:
#: AS_TRANS is the only one. The private ranges are NOT here, and that is the
#: decision: 64512-65534 and 4200000000-4294967294 (RFC 6996) are an ordinary
#: thing for an ISP to run internally, and a checker that warns about what is
#: merely unusual is one an operator learns to work around.
AS_NOTABLE = {
    23456: ("AS_TRANS", "RFC 6793 reserves it for a 2-byte speaker to stand "
                        "in with; it is not an AS to be"),
}

#: 1 to 2^32-1. Zero is reserved (RFC 7607) and 4294967295 is the last one
#: RFC 7300 reserves, but both are refused here for the plainer reason that
#: neither is an AS anybody is assigned - and the hint beside `remote-as` has
#: said `<1-4294967295>` since it was written while nothing kept it.
ASN_MIN, ASN_MAX = 1, 4294967295


def asn_error(what: str, value: str):
    """
    None if `value` is an AS number, else why not, in rows.

    REFUSED is everything that is not a number and everything outside
    1-4294967295: neither is an AS under any reading, and until #415 nothing
    in this VTY asked. `router bgp 0`, `router bgp 4294967296` and
    `router bgp banana` were all staged, and FRR refused them at commit - one
    step after the operator had built a candidate that probably changes
    something else too. That is the argument #351, #360 and #361 already won
    for the pool: a bound enforced only by the thing downstream is a bound the
    operator meets one commit late.

    SAID is AS_TRANS, through `asn_note`, because refusing it would refuse a
    lab somebody built deliberately.

    `internal`, `external` and `auto` are not handled here: they are real FRR
    spellings of `remote-as` and the caller keeps them, because this function
    answers about a NUMBER and those are not one.
    """
    if not value:
        return (f"{what}: expected an AS number", "")
    if not is_number(value):
        return (f"{what} '{value}': expected an AS number",
                f"an AS number is {ASN_MIN} to {ASN_MAX}")
    n = int(value)
    if not ASN_MIN <= n <= ASN_MAX:
        return (f"{what} {value}: out of range",
                f"an AS number is {ASN_MIN} to {ASN_MAX}")
    return None


def asn_why(refusal) -> str:
    """`asn_error` as one sentence, for the file. See `vrrp_why`."""
    verdict, prose = refusal
    return f"{verdict} - {prose}" if prose else verdict


def mac_normal(value: str) -> str:
    """
    A MAC as the dataplane writes it: two lowercase digits per octet.

    MEASURED, not tidiness. `sw_interface_dump` gives `01:02:03:04:05:06` and
    the VTY stored whatever was typed, so `mac-address 1:2:3:4:5:6` left the
    candidate and the running configuration permanently unequal: `delta_to`
    reported `mac_set` on every commit, the box re-applied the MAC forever and
    `show configuration compare` was never clean. Normalising here is what
    makes accepting the short spelling safe.
    """
    return ":".join(f"{int(o, 16):02x}" for o in value.split(":"))

def asn_note(value: str):
    """
    What is worth saying about an AS number that is legal, or None.

    A FINDING and never a refusal - see AS_NOTABLE for why the private ranges
    produce nothing at all.
    """
    if not is_number(value):
        return None
    entry = AS_NOTABLE.get(int(value))
    if not entry:
        return None
    name, why = entry
    return f"AS {value} is {name}: {why}"


#: How many BYTES each name and each piece of free text may carry, and where
#: the number comes from. The source is in the table because a bound with no
#: source is a number somebody chose, and the next person cannot tell one from
#: the other.
#:
#: BYTES and not characters: every one of these travels in a fixed-size field
#: of the binary API, and a letter carrying an accent is one character and two
#: bytes in UTF-8. A limit counted in characters would let a value past the
#: field it has to fit in, which is the whole defect - and the operators this
#: box is sold to write accented text, so it is the ordinary case rather than
#: an exotic one.
#:
#: `test_prismash_config.py` reads `src/plugins/bpa/bpa.api` and compares the
#: three rows that come from it, so this table cannot drift from the messages
#: it describes. The other two are cited rather than read: VPP's own
#: `interface.api` is not in this repository, and `useradd(8)` is a manual
#: page. Both are named so the next reader can check them in one command.
#: THE USABLE MAXIMUM, which is not the field's width.
#:
#: `string name[64]` holds 64 BYTES, and a C string spends one of them on the
#: terminator. The dataplane was asked, one length at a time, through
#: `vat2 bpa_pool_add_del` on a running box (#423):
#:
#:    63 characters   retval 0, and `show bpa pool` reads all 63 back
#:    64 characters   retval -7
#:    65, 100, 200    retval -7
#:
#: It REFUSES; it does not truncate and it does not crash, which is the
#: question #416 left open and the reason `vppapi.unsendable()` needs no
#: length guard. What it also means is that a bound written as the field's
#: width lets exactly one value through the prompt that the commit then
#: refuses - and a refusal that arrives at the commit rather than at the
#: prompt is the thing the candidate model exists to avoid.
#:
#: Only the pool name is measured. The other entries keep the field width,
#: because a limit lowered on the argument that C strings have terminators is
#: a limit lowered on a guess, and this table is read by the refusal an
#: operator sees.
TEXT_LIMITS = {
    "cgnat pool": (63, "bpa.api, bpa_pool_add_del name[64], which holds 63 "
                       "characters and a terminator"),
    #: 63, and VPP is the one that decided it (#424). Asked through
    #: `vat2 sw_interface_tag_add_del` and read back with
    #: `sw_interface_dump`: 63, 64, 65 and 100 characters all answer
    #: `retval: 0`, and every one of them reads back as 63. It TRUNCATES,
    #: silently, where the pool name refuses - so a 64-character
    #: description was accepted by every screen and kept one character
    #: shorter, and a saved file is written from the readback (#419).
    "description": (63, "VPP's vnet/interface.api, "
                        "sw_interface_tag_add_del tag[64], which keeps 63 "
                        "characters and truncates the rest"),
    #: 255, measured twice. #424 measured 257 with vat2, which carried a
    #: longer path than `string path[256]` declares, and set this to 256. The
    #: VTY has sent over vpp_papi since #527, and papi refuses a string of
    #: more than its field less one - room for the NUL - so 256 was refused
    #: at send with "cannot be sent over the binary API" (#553, lab/syslog.sh
    #: on 0.149.7: 255 taken, 256 refused that way). The dataplane's handler
    #: copies the field with snprintf into char[256], which keeps 255 as
    #: well. So 255 is what both ends hold, and the refusal says so at the
    #: prompt, before the send.
    #: A static route's description is not held by FRR at all - `ip route
    #: ... description x` is `% Unknown command` on 10.7.1 - so it lives in
    #: this box's own file and the bound is this box's choice (#436). The same
    #: 63 an interface description has, so one habit fits both.
    "static route description": (63, "this box's own file; kept to what an "
                                     "interface description holds"),
    #: A pool's prefix-list name travels to the dataplane, which keeps it so
    #: `show bpa config` can give it back (#589).
    "prefix-list": (63, "bpa.api, bpa_pool_lists_set inside_list[64], which "
                        "holds 63 characters and a terminator"),
    #: A prefix-list entry's description, which FRR has no field for: kept
    #: in this box's own file like a static route's, and to its bound (#589).
    "prefix-list description": (63, "this box's own file; FRR keeps no "
                                    "description on an entry"),
    "cgnat identity file": (255, "bpa.api, bpa_identity_source_set path[256], "
                                     "which holds 255 characters and a NUL"),
    "cgnat identity dhcp-leases": (255, "bpa.api, bpa_identity_source_set "
                                            "path[256], which holds 255 "
                                            "characters and a NUL"),
    #: 127, measured with a packet (#425). A secret cannot be read back -
    #: the box does not print one, correctly - so it was asked the only way
    #: it can be: RFC 2866 signs the Accounting-Request with the secret, so
    #: a NAS that is answered has proved which secret the box holds.
    #: Configured with 128 characters through BOTH doors, the box answers a
    #: NAS signing with the first 127 and not one signing with all 128 - the
    #: same terminator `name[64]` spends, one field wider.
    "cgnat identity radius secret": (
        127, "bpa.api, bpa_identity_radius_set secret[128], which holds 127 "
             "characters and a terminator"),
    "user": (32, "useradd(8): usernames may only be up to 32 characters long"),
}


def text_error(what: str, value: str, request: bool = True):
    """
    None if `value` fits the field it travels in and carries no control
    characters, else why not, in rows.

    TWO QUESTIONS, and they are here together because they are the same
    statement's - a name or a piece of free text an operator types.

    THE LENGTH comes from `TEXT_LIMITS`, never from a number written beside a
    handler. Nothing bounded any of these: a 200-character pool name and a
    4000-character description were staged, saved and handed to fields of 64
    bytes. What the dataplane then does with them is NOT measured here - it
    needs a running one, and #416 names the lab.

    CONTROL CHARACTERS are refused rather than stripped. Stripped is how the
    two doors came to disagree: the prompt silently removed a BEL from a
    description and a saved file kept it, so one statement meant two things
    depending on how it arrived. And a description is read back to an operator
    by `show configuration` on the terminal they are sitting at, so what goes
    in comes out at a console.

    Accented text is NOT a control character and is not refused. The wiki is
    in Portuguese and an operator names a port in their own language; the rule
    is about what a terminal executes, not about what alphabet it is in.
    """
    if what not in TEXT_LIMITS:
        # As loud as check_range's KeyError. A caller asking about text this
        # table does not bound is a bug, and a quiet None would answer "fine".
        raise KeyError(what)
    limit, source = TEXT_LIMITS[what]
    # THE CONTROL CHARACTER IS THE PROMPT'S RULE. An interface tag is six-four
    # bytes of whatever a byte can be, and `device_descriptions` reports what
    # the box holds - so refusing one in the parser means `save` writing a
    # file that `--load` refuses whole, and a box with no configuration (#419).
    # The LENGTH stays at both doors: the field cannot hold more than its own
    # width, so no readback can exceed it.
    for ch in (value if request else ""):
        if unicodedata.category(ch) in ("Cc", "Cf", "Cs"):
            return (f"{what}: a control character is not text",
                    f"{ch!r} is read back to a console by "
                    f"'show configuration'")
    size = len(value.encode("utf-8"))
    if size > limit:
        return (f"{what}: {size} bytes, and the limit is {limit}",
                f"the field it travels in is {source}")
    return None


def text_why(refusal) -> str:
    """`text_error` as one sentence, for the file. See `vrrp_why`."""
    verdict, prose = refusal
    return f"{verdict} - {prose}" if prose else verdict



#: The statements whose two doors DELIBERATELY give different answers, and
#: why. Declared HERE, in the product, rather than as an allowlist inside the
#: check that reads it - for the reason `NOT_LABS` holds its reasons as data:
#: an exception nobody can read is one nobody re-examines.
#:
#: There is one entry and it is a whole class. `Config._pool_line` is the
#: reader for THREE things - a statement typed at the prompt, a saved file,
#: and the running configuration read back out of the dataplane by `show bpa
#: config` - and the third is a FACT rather than a request. #357 put a range
#: there and a pool the dataplane had built with `block-size 4` came back
#: unmodellable, so every commit on that box was refused.
#:
#: So a pool's NUMBERS are bounded where the request is made, in
#: Shell.pool_range, and not in the parser. The SHAPE is checked in both
#: (#412), because "is this a number" is a question the dataplane's own %u
#: output always answers yes to.
DOORS_DIFFER = {
    "pool numbers": (
        "pool", tuple(sorted(Pool.RANGES)),
        "the file parser also reads `show bpa config`, where a number outside "
        "the range the prompt enforces is a fact about a running box rather "
        "than a request (#357). The shape is checked at both doors; the range "
        "is not."),
    "interface mtu and vrf": (
        "interface", ("mtu", "vrf"),
        "a saved file is WRITTEN FROM the readback - `running_config` fills "
        "these from `device_mtus()` and `device_vrfs()` - so a value outside "
        "the range the prompt offers, on a box that really has one, would be "
        "written by `save` and refuse the whole file at the next boot. #417 "
        "bounded them here and #419 took the bound back out."),
    "interface mac-address": (
        "interface", ("mac-address",),
        "the SHAPE is checked at both doors and the two policy rules - not "
        "the broadcast address, and the group bit clear - are the prompt's. "
        "`device_macs` reads six bytes out of sw_interface_dump and carries "
        "no opinion about what they are, so a port that really holds a "
        "multicast MAC must still round-trip through `save` (#419)."),
    "interface description": (
        "interface", ("description",),
        "the LENGTH is checked at both doors, because the field cannot hold "
        "more than its own width. The control-character rule is the prompt's: "
        "an interface tag is 64 bytes of whatever a byte can be, and refusing "
        "one in the parser would refuse a file the box itself wrote (#419)."),
}



def prefix_error(what: str, value: str):
    """
    None if `value` is an IPv4 network this dataplane can hold, else why not.

    A TUPLE of rows, the way `vrrp_statement` answers and for the same reason
    (#355): the prompt prints the first through `err` and the rest as prose,
    and the file parser joins them with `prefix_why`, because an entry in
    `unknown` is one line by construction. Composed as one sentence, the IPv6
    refusal reaches a console at 132 columns.

    Four questions, and every one of them is `bpa_cli.c`'s rather than this
    file's opinion:

      * IPv4. All four statements that reach here - `inside`, `outside`,
        `bypass source`, `bypass destination` - are `unformat_ip4_address` in
        the plugin, and the datapath nodes are `ip4`. An IPv6 prefix is a
        statement the dataplane has no way to hold.
      * A prefix length, and one of at most 32. The plugin refuses `len > 32`
        with "inside prefix length %u invalid", one commit later than here.
      * NO HOST BITS. This is the one that is a decision, and the refusal is
        safe for the reason that decides every refusal in this parser: the
        dataplane MASKS them on the way in - `base & ~(count - 1)` in
        bpa_cli.c - and `show bpa config` renders from that masked base, so
        the readback can only ever produce a network address and can never
        reach this refusal. That is the #357 hazard, answered by measurement.

        Refused rather than masked here, because masking is a configuration
        whose text does not round-trip: the operator types 100.64.0.5/10,
        `save` writes 100.64.0.0/10, and the file is not the file. The network
        they meant is in the prose, so the fix is a copy and paste.
      * It parses at all. `inside potato` was staged, saved and committed.
    """
    if not value:
        return (f"{what}: expected a prefix", "")
    if "/" not in value:
        return (f"{what} '{value}': expected a prefix", "a prefix carries its "
                "length, as in 100.64.0.0/10")
    if ":" in value:
        return (f"{what} '{value}': expected an IPv4 prefix",
                "this CGNAT translates IPv4, and the dataplane has no way to "
                "hold an IPv6 one")
    try:
        ipaddress.IPv4Network(value, strict=True)
    except ipaddress.AddressValueError:
        return (f"{what} '{value}': not an IPv4 prefix", "")
    except ipaddress.NetmaskValueError:
        return (f"{what} '{value}': not a prefix length", "a length is 1 to 32")
    except ValueError:
        # strict=True refuses exactly one thing the two above do not: host
        # bits. Naming the network the operator meant is the whole value of
        # saying it here rather than letting the dataplane mask it in silence.
        try:
            meant = ipaddress.IPv4Interface(value).network
        except ValueError:
            return (f"{what} '{value}': not an IPv4 prefix", "")
        return (f"{what} '{value}': host bits are set",
                f"the prefix this names is {meant}")
    # A /0 IS EVERY ADDRESS (#473). The dataplane cannot hold one - a range's
    # count is a u32, and 1u << 32 is undefined: before #473 a /0 bypass
    # reached it as the single address 0.0.0.0 - and every address is no
    # pool and no bypass either.
    if ipaddress.IPv4Network(value).prefixlen == 0:
        return (f"{what} '{value}': a /0 is every address",
                "a range here holds at most half the space, and a box meant "
                "to translate nothing has no 'cgnat inside'")
    return None


def prefix6_error(what: str, value: str):
    """
    None if `value` is an IPv6 network a NAT64 pool's inside can hold, else
    why not - prefix_error's tuple, for prefix_error's reasons (#485).

    The bounds are bpa_set6_build()'s: a length of 1-128, no host bits.
    Whether the length fits the pool's subscriber-length is asked of the
    finished pool, Pool.nat64_fits(), because either may be typed first.
    """
    if "/" not in value:
        return (f"{what} '{value}': expected a prefix", "a prefix carries its "
                "length, as in 2001:db8:1200::/40")
    try:
        ipaddress.IPv6Network(value, strict=True)
    except ipaddress.AddressValueError:
        return (f"{what} '{value}': not an IPv6 prefix", "")
    except ipaddress.NetmaskValueError:
        return (f"{what} '{value}': not a prefix length",
                "a length is 1 to 128")
    except ValueError:
        try:
            meant = ipaddress.IPv6Interface(value).network
        except ValueError:
            return (f"{what} '{value}': not an IPv6 prefix", "")
        return (f"{what} '{value}': host bits are set",
                f"the prefix this names is {meant}")
    if ipaddress.IPv6Network(value).prefixlen == 0:
        return (f"{what} '{value}': a /0 is every address", "")
    return None


#: RFC 6052 2.2's lengths; bpa_nat64_prefix_valid() is the dataplane's copy.
NAT64_LENGTHS = (32, 40, 48, 56, 64, 96)


def nat64_prefix_error(value: str):
    """None if `value` is an RFC 6052 prefix, else why not (#485)."""
    why = prefix6_error("nat64-prefix", value)
    if why:
        return why
    net = ipaddress.IPv6Network(value)
    if net.prefixlen not in NAT64_LENGTHS:
        return (f"nat64-prefix '{value}': not an RFC 6052 length",
                "RFC 6052 takes /32, /40, /48, /56, /64 or /96")
    if (int(net.network_address) >> 56) & 0xff:
        return (f"nat64-prefix '{value}': bits 64-71 must be zero",
                "RFC 6052 2.2 keeps them for the u octet")
    return None


#: What FRR advertises for a bare `ipv6 nd nat64` (RFC 6052's well-known
#: prefix), and what it writes back for it - measured on FRR 10.7.1.
PREF64_DEFAULT = "64:ff9b::/96"


def pref64_value(words):
    """
    `ipv6 nd nat64 [<prefix>]`'s argument as (why, prefix): why is None and
    prefix the RFC 5952 form when it is one RFC 8781's PLC can carry (the
    RFC 6052 lengths), else why is the refusal. A bare statement is the
    well-known prefix, which is what FRR writes back for it; `lifetime` is
    not taken - FRR's own, three times the advertising interval, is what
    RFC 8781 4.1 asks for.
    """
    if len(words) > 1:
        return (("ipv6 nd nat64 takes one prefix",
                 "type the statement once per prefix to advertise several"),
                "")
    value = words[0] if words else PREF64_DEFAULT
    why = prefix6_error("ipv6 nd nat64", value)
    if why:
        return why, ""
    net = ipaddress.IPv6Network(value)
    if net.prefixlen not in NAT64_LENGTHS:
        return ((f"ipv6 nd nat64 '{value}': not a length PREF64 carries",
                 "RFC 8781 takes /32, /40, /48, /56, /64 or /96"), "")
    return None, str(net)


def pref64_sorted(prefixes) -> list:
    """Prefixes in one order, by address then length, so the prompt's list
    and FRR's read-back cannot differ by the order they were typed in."""
    nets = sorted({ipaddress.IPv6Network(p) for p in prefixes},
                  key=lambda n: (int(n.network_address), n.prefixlen))
    return [str(n) for n in nets]


def pref64_remove(pref64: dict, iface: str, words):
    """`no ipv6 nd nat64 [<prefix>]`: the one prefix, or every one."""
    if words:
        _, p = pref64_value(words)
        left = [x for x in pref64.get(iface, []) if x != p]
    else:
        left = []
    if left:
        pref64[iface] = left
    else:
        pref64.pop(iface, None)


#: The statements the box writes into FRR for PREF64 and takes back out of
#: what FRR reads back (#485, phase 6): they are the box's, made from the
#: dataplane-side `ipv6 nd nat64` and `no ipv6 nd suppress-ra`, never routing
#: an operator typed into FRR.
PREF64_FRR = ("ipv6 nd nat64", "no ipv6 nd suppress-ra", "ipv6 nd suppress-ra")


def _pref64_owned(stmt: str) -> bool:
    return any(stmt == k or stmt.startswith(k + " ") for k in PREF64_FRR)


def with_pref64(routing: list, cfg) -> list:
    """
    `routing` with what makes FRR advertise PREF64 on each interface that has
    `ipv6 nd nat64` (#485, phase 6): `no ipv6 nd suppress-ra` and one
    `ipv6 nd nat64 <prefix>` per prefix, in the stanza of the pair's Linux
    end - the netdev FRR sees - opened if the routing has none.

    FRR and not VPP because VPP 26.06's advertisement has no PREF64 option
    (src/vnet/ip6-nd/ip6_ra.c writes the source address, the MTU and the
    prefixes, nothing else); FRR 10.7's does, and its advertisement leaves
    the box through the pair - measured, lab/pref64.sh. VPP's own is kept
    suppressed on that interface (Config.ra_by_dataplane), so the subscriber
    hears one router, not two.
    """
    pref64 = getattr(cfg, "pref64", None)
    if not pref64:
        return list(routing)
    out = list(routing)
    for iface in sorted(pref64):
        name = cfg.linux_names.get(iface, iface)
        body = ["no ipv6 nd suppress-ra"] + [f"ipv6 nd nat64 {p}"
                                             for p in pref64[iface]]
        at = None
        for i, (path, line) in enumerate(zip(block_paths(out), out)):
            if path == [] and line.split() == ["interface", name]:
                at = i
                break
        if at is None:
            out += [f"interface {name}"] + [f" {b}" for b in body] + ["exit"]
        else:
            out[at + 1:at + 1] = [f" {b}" for b in body]
    return out


def take_pref64(routing: list, linux_names: dict):
    """
    FRR's running routing split into what the operator typed and what
    with_pref64() wrote: (routing, pref64, advertising). `pref64` is keyed
    by the interface's own name, mapped back from the Linux end the stanza
    is written under; `advertising` the interfaces FRR advertises on. A
    stanza left with nothing in it once those lines are out was the box's
    alone, and goes with them.
    """
    back = {v: k for k, v in linux_names.items()}
    pref64, advertising = {}, set()
    kept, stanza, took = [], None, False
    paths = block_paths(routing)
    for path, line in zip(paths, routing):
        stmt = line.strip()
        w = stmt.split()
        if path == [] and len(w) == 2 and w[0] == "interface":
            stanza, took = (len(kept), w[1]), False
            kept.append(line)
            continue
        if stanza and path is not None and path[:1] \
                and path[0].split() == ["interface", stanza[1]] \
                and _pref64_owned(stmt):
            iface = back.get(stanza[1], stanza[1])
            if w[:3] == ["ipv6", "nd", "nat64"]:
                p = w[3] if len(w) > 3 else PREF64_DEFAULT
                pref64.setdefault(iface, []).append(canonical_prefix(p))
            elif stmt == "no ipv6 nd suppress-ra":
                advertising.add(iface)
            took = True
            continue
        if stanza and path is None and stmt in FRR_BLOCK_CLOSERS:
            if took and len(kept) == stanza[0] + 1:
                del kept[stanza[0]:]            # the box's stanza alone
            else:
                kept.append(line)
            stanza = None
            continue
        if stanza and path == []:
            stanza = None
        kept.append(line)
    return kept, {k: pref64_sorted(v) for k, v in pref64.items()}, advertising


def pref64_findings(cfg) -> list:
    """
    Why `cfg`'s PREF64 statements cannot be committed (#485, phase 6), as
    (verdict, prose) pairs: an interface that does not advertise has no
    advertisement to carry the option, and a prefix no NAT64 pool here
    translates sends every subscriber's CLAT into nothing - its IPv4 would
    leave for a prefix the box drops.
    """
    out = []
    pools = {}
    for pool in cfg.pools.values():
        if pool.is_nat64:
            pools.setdefault(canonical_prefix(pool.nat64_prefix_eff),
                             []).append(pool.name)
    for iface in sorted(cfg.pref64):
        if iface not in cfg.ra_enabled:
            out.append((f"ipv6 nd nat64 on {iface}: the interface does not "
                        "advertise",
                        "PREF64 rides in router advertisements; add 'no ipv6 "
                        "nd suppress-ra' to the interface"))
        for p in cfg.pref64[iface]:
            if p in pools:
                continue
            have = ", ".join(sorted(pools)) or "none"
            out.append((f"ipv6 nd nat64 {p} on {iface}: no NAT64 pool "
                        "translates it",
                        "a CLAT that learns it sends its IPv4 to a prefix "
                        "this box drops; advertise a NAT64 pool's "
                        f"nat64-prefix (here: {have})"))
    return out


def canonical_prefix(value: str) -> str:
    """
    An IPv6 prefix in RFC 5952's form - the form the dataplane prints it
    back in - and anything else as it was. Without it `2001:DB8::/32`
    typed and `2001:db8::/32` read back are a difference on every commit.
    """
    if ":" not in value:
        return value
    try:
        return str(ipaddress.IPv6Network(value, strict=True))
    except ValueError:
        return value


def prefix_why(refusal) -> str:
    """`prefix_error` as one sentence, for the file. See `vrrp_why`."""
    verdict, prose = refusal
    return f"{verdict} - {prose}" if prose else verdict


def _address_family_error(keyword: str, prefix: str):
    """
    None when the prefix matches the keyword, a sentence when it does not.

    `ipv6 address 10.0.0.1/24` is a typo, not a configuration. VPP would take
    it - the message carries one prefix field for both families and infers the
    family from the value - so without this check the box would accept the line
    and quietly configure something the operator did not write.
    """
    is_v6 = ":" in prefix
    if keyword == "ipv6" and not is_v6:
        return f"'{prefix}' is not an IPv6 prefix"
    if keyword == "ipv4" and is_v6:
        return f"'{prefix}' is not an IPv4 prefix"
    if "/" not in prefix:
        return f"'{prefix}' has no prefix length"
    # AND IT HAS TO PARSE, which nothing asked until #413: `999.1.1.1/24` and
    # `2001:zz::1/64` were staged, saved and handed to the dataplane.
    #
    # ip_interface and not ip_network, and that is the decision this statement
    # turns on: on an interface the host bits ARE the address, so `10.0.0.5/8`
    # is the ordinary way a router is configured and refusing it would refuse
    # every real configuration. A pool prefix is the opposite thing and
    # prefix_error() above says so.
    try:
        ipaddress.ip_interface(prefix)
    except ValueError:
        return f"'{prefix}' is not an address with a prefix length"
    return None


VRRP_USAGE = ("vrrp <vrid> address <IPv4 | IPv6> | priority <n> | "
              "track <interface> decrement <n>")

#: The same thing as a refusal, split so that it FITS: the whole grammar on
#: one row reaches a console at 92 columns and folds inside the words (#355).
#: The verdict carries the statement an operator most often means, the prose
#: carries the other two.
VRRP_USAGE_REFUSAL = (
    "usage: vrrp <vrid> address <IPv4 or IPv6 address>",
    "or 'vrrp <vrid> priority <n>', or 'vrrp <vrid> track <interface> "
    "decrement <n>'")


def vrrp_statement(vrrp: dict, iface: str, words: list):
    """
    Apply one `vrrp ...` statement to a configuration's virtual routers.

    Returns None when it was taken and `(verdict, prose)` when it was not,
    and the caller decides what a refusal looks like - the VTY prints the
    verdict and folds the prose under it, the file parser files both under
    `unknown` with the line number. ONE implementation for both, because a
    statement a running box takes and a saved file refuses is a box that
    cannot reload its own configuration (#121 is that shape).

    Two parts and not one sentence, because a refusal has to FIT: a verdict
    long enough to carry the reason reaches the console at whatever width the
    operator's window happens to be and folds inside the words (#355). The
    verdict says what was refused; the prose says why.

    `no vrrp <vrid>` removes the whole virtual router and is handled here too:
    removing one address of two is a different statement, and an operator who
    means "this box stops standing for that service" means all of it.
    """
    if len(words) < 2:
        return VRRP_USAGE_REFUSAL
    try:
        vrid = int(words[1])
    except ValueError:
        return (f"vrrp '{words[1]}': the virtual router id is a number", "")
    if not VRID_MIN <= vrid <= VRID_MAX:
        return (f"vrrp {vrid}: the virtual router id is "
                f"{VRID_MIN} to {VRID_MAX}", "")
    vr = vrrp.get(iface, {}).get(vrid)
    rest = words[2:]

    # not a unit: a closure over this statement's interface and id, measured
    # through vrrp_statement, which is the only thing that can call it
    def make():
        return vrrp.setdefault(iface, {}).setdefault(
            vrid, {"addresses": [], "priority": VRRP_PRIORITY_DEFAULT,
                   "track": {}})

    if rest[:1] == ["address"] and len(rest) == 2:
        a = rest[1]
        if "/" in a:
            return (f"vrrp {vrid} address '{a}': write it without a prefix "
                    "length",
                    "the virtual address is one of the addresses on this "
                    "interface's subnet, not a subnet of its own")
        if ":" in a:
            return vrrp_take_ipv6(make, vr, vrid, a)
        if not _is_ipv4_address(a):
            return (f"vrrp {vrid} address '{a}': not an IPv4 address", "")
        entry = make()
        if a not in entry["addresses"]:
            entry["addresses"].append(a)
            vrrp_order(entry["addresses"])
        return None
    if rest[:1] == ["priority"] and len(rest) == 2:
        try:
            p = int(rest[1])
        except ValueError:
            return (f"vrrp {vrid} priority '{rest[1]}': a number", "")
        if p == 255:
            return ("vrrp: priority 255 is RFC 5798's address owner",
                    "a box that shares a service address with a peer is not "
                    "one. It would win every election and never hand the "
                    "address back")
        if not VRRP_PRIORITY_MIN <= p <= VRRP_PRIORITY_MAX:
            return (f"vrrp {vrid} priority {p}: the range is "
                    f"{VRRP_PRIORITY_MIN} to {VRRP_PRIORITY_MAX}", "")
        make()["priority"] = p
        return None
    if rest[:1] == ["track"] and len(rest) == 4 and rest[2] == "decrement":
        try:
            d = int(rest[3])
        except ValueError:
            return (f"vrrp {vrid} track: decrement '{rest[3]}': a number",
                    "")
        if not VRRP_DECREMENT_MIN <= d <= VRRP_DECREMENT_MAX:
            return (f"vrrp {vrid} track: decrement {d}: the range is "
                    f"{VRRP_DECREMENT_MIN} to {VRRP_DECREMENT_MAX}", "")
        if rest[1] == iface:
            return (f"vrrp {vrid} track {rest[1]}: an interface cannot "
                    "track itself",
                    "a virtual router on an interface that went down has "
                    "already stopped advertising. What is worth tracking is "
                    "the OTHER side - the uplink whose loss leaves this box "
                    "alive and useless")
        make()["track"][rest[1]] = d
        return None
    return VRRP_USAGE_REFUSAL


def vrrp_take_ipv6(make, vr, vrid, a):
    """
    An IPv6 address into a virtual router (#485), or `(verdict, prose)`.

    ONE VRID, BOTH FAMILIES. RFC 5798 runs one election per family - VPP
    keys a router by interface, id AND family - and this box builds both
    from one `vrrp <vrid>`: its priority, its tracking and its preempt are
    the IPv4 router's, so the IPv6 gateway a NAT64 subscriber uses moves
    with the IPv4 side that carries the public addresses, and never alone.
    Two settings that must never disagree are written once.

    The address is kept in its canonical text, because the dataplane hands
    it back that way: `2001:DB8::0:1` typed and `2001:db8::1` read back
    would be a change on every commit. A multicast, unspecified or loopback
    address is no gateway, and RFC 5798 section 5.2.9 has exactly ONE
    link-local address per router, first in its list.
    """
    try:
        ip = ipaddress.IPv6Address(a)
    except ValueError:
        return (f"vrrp {vrid} address '{a}': not an IPv6 address", "")
    if ip.is_multicast or ip.is_unspecified or ip.is_loopback:
        return (f"vrrp {vrid} address {ip}: not a gateway's address",
                "a virtual router stands for a unicast address a host on "
                "this link sends to")
    if ip.ipv4_mapped is not None:
        return (f"vrrp {vrid} address {ip}: an IPv4-mapped address",
                "write the IPv4 address itself")
    text = str(ip)
    if ip.is_link_local:
        held = [x for x in (vr or {}).get("addresses", [])
                if ":" in x and ipaddress.IPv6Address(x).is_link_local
                and x != text]
        if held:
            return (f"vrrp {vrid}: one link-local address, and it is "
                    f"{held[0]}",
                    "RFC 5798 section 5.2.9: an IPv6 virtual router has one "
                    "link-local address, the first it advertises. Remove "
                    "the router and write it again to change it")
    entry = make()
    if text not in entry["addresses"]:
        entry["addresses"].append(text)
        vrrp_order(entry["addresses"])
    return None


def vrrp_order(addresses: list) -> None:
    """
    A router's addresses in the order the dataplane gives them back, sorted
    in place: IPv4, then the IPv6 link-local, then the other IPv6 - each
    family in the order it was written.

    Two VPP routers carry one `vrrp <vrid>` (vrrp_take_ipv6), and
    Shell.device_vrrp reads them back IPv4 first; the IPv6 router is built
    with its link-local first because RFC 5798 section 5.2.9 requires it.
    A list in any other order would read back as a change on every commit,
    and a commit would rebuild a router nobody touched - two elections.
    """
    # not a unit: the sort key of vrrp_order, a closure over nothing,
    # measured through vrrp_order's own test in test_prismash_config.py
    def rank(a):
        if ":" not in a:
            return 0
        return 1 if ipaddress.IPv6Address(a).is_link_local else 2
    addresses.sort(key=rank)


def vrrp_problems(vrid, vr) -> list:
    """
    What keeps one router from being built, as `(verdict, prose)` refusals:
    nothing to stand for, or IPv6 addresses with no link-local among them.

    Asked by `commit check` and again by set_vrrp, so a check that passes
    is a commit that applies (the reason is beside the check in prismash).
    The link-local is not asked at the statement, because the global
    address is as likely to be typed first: a statement-time refusal would
    refuse the order an operator writes in, not the router.
    """
    if not vr["addresses"]:
        return [(f"vrrp {vrid} has no address",
                 "a virtual router with nothing to stand for would elect a "
                 "master that answers for nothing")]
    six = [a for a in vr["addresses"] if ":" in a]
    if six and not ipaddress.IPv6Address(six[0]).is_link_local:
        return [(f"vrrp {vrid} has no IPv6 link-local address",
                 "RFC 5798 section 5.2.9: an IPv6 virtual router's first "
                 "address is its link-local one, the gateway hosts on the "
                 "link are pointed at. Add one, such as: vrrp "
                 f"{vrid} address fe80::1")]
    return []


def vrrp_track_findings(vrrp: dict, addresses: dict) -> list:
    """
    Tracking that cannot work, as [(statement, why)]: an IPv4 router told to
    track an interface with no IPv4 address.

    VPP counts a tracked interface as up for the ROUTER'S family only
    (vrrp_intf_is_up in VPP's vrrp.c, measured in lab/ha-nat64.sh, #485): an
    IPv4 router tracking an interface with no IPv4 address advertises its
    priority less the decrement from the moment it starts, on both boxes, and
    a cable pulled there changes nothing. That is the IPv4 router of a NAT64
    pair tracking an IPv6-only subscriber side. The IPv6 half needs no
    finding: set_vrrp enables IPv6 on what an IPv6 router tracks
    (Shell.vrrp_track_ip6), and a link-local is all VPP asks for.

    WARNED, not refused: the pair still elects by the configured order, and
    a box already running such a router must still load its file.
    """
    out = []
    for ifname in sorted(vrrp):
        for vrid in sorted(vrrp[ifname]):
            vr = vrrp[ifname][vrid]
            if not any(":" not in a for a in vr.get("addresses", [])):
                continue
            for t in sorted(vr.get("track", {})):
                if not any(":" not in a for a in addresses.get(t, [])):
                    out.append((f"interface {ifname}: vrrp {vrid} track {t}",
                                f"{t} has no IPv4 address, and the dataplane "
                                "counts an interface with none as down for "
                                "an IPv4 router: this box advertises the "
                                "lower priority for good, and a cable pulled "
                                f"there moves nothing. Give {t} an IPv4 "
                                "address, or track another interface"))
    return out


def vrrp_remove(vrrp: dict, iface: str, words: list):
    """`no vrrp <vrid>`: the whole virtual router, or `(verdict, prose)`."""
    if len(words) != 2:
        return ("usage: no vrrp <vrid>", "")
    try:
        vrid = int(words[1])
    except ValueError:
        return (f"no vrrp '{words[1]}': the virtual router id is a number",
                "")
    if vrid not in vrrp.get(iface, {}):
        return (f"{iface} has no virtual router {vrid}", "")
    del vrrp[iface][vrid]
    if not vrrp[iface]:
        del vrrp[iface]
    return None


def vrrp_pair_findings(mine: dict, theirs: dict) -> list:
    """
    What two boxes' virtual routers say about each other, as sentences.

    Keyed by (virtual router id, virtual address) and NOT by interface name:
    the two boxes stand for the same address under the same id, and what that
    address is called locally is each box's own business - `ens18` here can
    be `ens19` there and the pair is still correct.

    Two findings, and both are configuration mistakes with no symptom until
    the day it matters:

    * **the same priority on both boxes.** RFC 5798 breaks the tie by the
      higher source address, so the pair works and which box holds the service
      is decided by something the operator never wrote down. The first
      failover lands wherever the addressing happens to put it.
    * **an id one box stands for and the other does not.** There is no
      standby for that address at all: the box holding it is alone, and the
      screen that was supposed to say so says nothing, because a comparison
      keyed by interface name would not have looked.

    A different ADDRESS under the same id is the second finding twice over -
    each box is alone for its own address - and comes out as two lines, which
    is what it is.
    """
    # not a unit: a closure over nothing, measured through the findings it
    # produces - there is no answer it can give that the four cases in
    # test_prismash_config.py do not read
    def by_key(vrrp):
        out = {}
        for ifname in vrrp:
            for vrid, vr in vrrp[ifname].items():
                for addr in vr["addresses"]:
                    out[(vrid, addr)] = (ifname, vr["priority"])
        return out

    here, there = by_key(mine), by_key(theirs)
    findings = []
    for key in sorted(set(here) | set(there)):
        vrid, addr = key
        if key in here and key not in there:
            findings.append(
                f"vrrp {vrid} stands for {addr} on this box and on no "
                "interface of the peer's, so nothing takes that address over")
        elif key in there and key not in here:
            findings.append(
                f"vrrp {vrid} stands for {addr} on the peer and on no "
                "interface of this box, so nothing takes that address over")
        elif here[key][1] == there[key][1]:
            findings.append(
                f"vrrp {vrid} for {addr} is priority {here[key][1]} on both "
                "boxes: RFC 5798 breaks that tie by the higher address, so "
                "which box holds the service is decided by the addressing "
                "and not by the configuration")
    return findings


def vrrp_why(refusal) -> str:
    """
    A refusal as ONE sentence, for the reader that has no console to fold in.

    `prismash --load` files this under `unknown` with the line number, and a
    file is read by a person looking at a log rather than at a prompt.
    """
    verdict, prose = refusal
    return f"{verdict} - {prose}" if prose else verdict


def _is_ipv4_address(a: str) -> bool:
    """A dotted quad, each octet in range. No prefix length, no name."""
    parts = a.split(".")
    if len(parts) != 4:
        return False
    for p in parts:
        if not is_number(p) or not 0 <= int(p) <= 255 or (
                len(p) > 1 and p[0] == "0"):
            return False
    return True


#: The two ends of a VLAN tag, and the only place they are written down.
#:
#: 802.1Q numbers a VLAN 1 to 4094. Zero is the priority tag - a frame with a
#: tag header and no VLAN in it - and 4095 is reserved; no switch on the far
#: end will trunk either, so a sub-interface built on one carries nothing and
#: looks configured.
#:
#: Here rather than in the VTY because THREE places need the same two numbers:
#: the `?` hint an operator reads before typing, the VTY's refusal when they
#: type one outside it, and the refusal `Config.parse` writes into `unknown`
#: for a saved file that carries one. Written out separately in each, they
#: drift, and the way they drift is the one measured in #312: the hint said
#: `<1-4094>` from the day it was written and nothing anywhere compared a
#: typed tag against it, so `vlan 0`, `vlan 4095` and `vlan 4096` were all
#: staged in silence (#350).
VLAN_MIN, VLAN_MAX = 1, 4094
VLAN_RANGE = f"<{VLAN_MIN}-{VLAN_MAX}>"

#: The same arrangement for the two other interface numbers, and for the same
#: reason VLAN_RANGE exists: 576-9216 was written out THREE times in
#: prismash.py - in the hint, in the usage line and in the refusal - and the
#: saved file was bounded by none of them (#417). A range written more than
#: once is a range that can disagree with itself.
#:
#: 576 is the smallest IPv4 datagram every host must accept (RFC 791); 9216 is
#: what this product offers as a jumbo frame.
MTU_MIN, MTU_MAX = 576, 9216
MTU_RANGE = f"<{MTU_MIN}-{MTU_MAX}>"

#: What VPP gives an interface when startup.conf sets no `ethernet {
#: default-mtu }` - appliance/prisma-routing-tune's ETHERNET_DEFAULT_MTU. It
#: is no longer what an interface with no `mtu` statement has (#592): that is
#: DEFAULT_MTU below. It stays named because it is still a fact about VPP -
#: the value a box upgraded from before 0.152.1 keeps its cards' frames at,
#: and the 9000 a sub-interface with no MTU of its own forwards at.
VPP_DEFAULT_MTU = 9000

#: The MTU an interface with no `mtu` statement has, and what `no mtu` goes
#: back to (#592). It was VPP's 9000, and on 10.40.200.166 that made
#: `tcp-mss auto` resolve to 8960 - a clamp that clamped nothing for
#: subscribers whose path is 1500. appliance/prisma-routing-tune's
#: BOX_DEFAULT_MTU is the same number, written into startup.conf; the tuner
#: lowers it on a card that cannot carry it (#382).
DEFAULT_MTU = 1500


def startup_default_mtu(text):
    """
    The MTU an interface with no `mtu` statement has on this box: the
    tuner's `ethernet { default-mtu <n> }` in startup.conf - DEFAULT_MTU, or
    less on a card that cannot carry it (#382) - and DEFAULT_MTU when the
    file has none (#560, #592).

    NOT VPP'S 9000 WHEN THE FILE HAS NO STANZA, since #592. The file has none
    on a box upgraded from before 0.152.1, whose cards keep VPP's 9000 frame
    (the tuner's MTU_KEPT_FILE) and whose interfaces were pinned at `mtu 9000`
    by that upgrade; `no mtu` there means the same as on every other box -
    the 1500 the operator decided on - and the card can carry it. It also has
    none between an upgrade and the reboot that re-runs the tuner.

    `no mtu` used to leave the last committed value on the device - the note
    it printed said "the driver default applies after the interface is
    recreated", which on a box nobody recreates is never - so the running
    configuration, read from the device, kept the statement the operator had
    just removed. This is the value it goes back to. Read from the file the
    dataplane started with, not guessed: the tuner lowers it on a card whose
    maximum is below 9000 (#382), and a box set back to 9000 there would be
    one the card refuses.
    """
    m = re.search(r"\bethernet\s*\{[^}]*?\bdefault-mtu\s+(\d+)", text or "",
                  re.S)
    if m:
        n = int(m.group(1))
        if MTU_MIN <= n <= MTU_MAX:
            return n
    return DEFAULT_MTU


def startup_claimed_cards(text):
    """
    The cards the tuner claimed on this boot, by the Linux name it gave each
    one: the `name` of every `dev <pci> { ... }` stanza in startup.conf, in
    file order. `dev default` carries no name, so it is no card.

    WHY THE VTY READS THIS AT ALL (#605). A card the dataplane has taken is
    gone from /sys/class/net, so a box with a management card and two data
    cards shows Linux ONE card - and `show hardware` counted that one as
    every card the box has, told the operator the reserve was overruled
    ("the only card this box has... the dataplane claims it") and that the
    next boot would take the management card. Measured on the #475 bench on
    0.153.0: the reserve held and nothing was taken. This file is the
    tuner's own record of what it claimed, so the screen counts the same
    cards the tuner did, and it is there whether or not the dataplane answers.
    """
    out = []
    for m in re.finditer(r"^\s*dev\s+(\S+)\s*\{([^}]*)\}", text or "", re.M):
        n = re.search(r"^\s*name\s+(\S+)", m.group(2), re.M)
        if n and n.group(1) not in out:
            out.append(n.group(1))
    return out

#: An interface's VRF. 0 is not in the range because on an INTERFACE that word
#: is how the statement is taken back off, which is the split Pool.RANGES'
#: comment on `vrf` describes: the same word with the same number means a real
#: table on a pool and "remove this" here.
IFACE_VRF_MIN, IFACE_VRF_MAX = 1, 4294967295
IFACE_VRF_RANGE = f"<{IFACE_VRF_MIN}-{IFACE_VRF_MAX}>"


#: The tables the kernel names for itself (#540): `ip route show table main`
#: is 254, and a VRF device given one of these would route through the box's
#: own table rather than one of its own.
LINUX_OWN_TABLES = {253: "default", 254: "main", 255: "local"}

#: The VRFs that are the box's own (#447, #537): prisma-bp, the containers'
#: backplane, and every name under the prefix. The VTY never makes, removes,
#: reads back or enslaves into one.
VRF_RESERVED_PREFIX = "prisma-"


def vrf_device_error(name, table):
    """
    Why `vrf <name> table <table>` cannot be a statement (#540), or None, as
    (verdict, prose). One predicate for the prompt, the file and the door.

    The name is FRR's VRF and the Linux device both, so it is what both
    take: policy.VRF_NAME, the rule `vrf-import` checks a name with (#537),
    which is a Linux interface name. The table is the interface statement's
    `vrf <n>`, the number VPP and the kernel key the same FIB by.
    """
    why = policy_mod.vrf_name_error(name)
    if why:
        return (f"vrf {name}: not a name", why)
    if name == "default":
        return ("vrf default: the table without a VRF",
                "FRR calls the main table 'default'; a device of that name "
                "would be a second VRF answering to it")
    if name.startswith(VRF_RESERVED_PREFIX):
        return (f"vrf {name}: {VRF_RESERVED_PREFIX}* is the box's own",
                "prisma-bp is the backplane the box's containers use; a VRF "
                "of the operator's takes another name")
    if not is_number(str(table)) or not (
            IFACE_VRF_MIN <= int(table) <= IFACE_VRF_MAX):
        return (f"vrf {name}: table {table} is not a table",
                f"the number an interface's 'vrf' takes, "
                f"{IFACE_VRF_RANGE}")
    if int(table) in LINUX_OWN_TABLES:
        return (f"vrf {name}: table {table} is the kernel's own",
                f"Linux calls {table} '{LINUX_OWN_TABLES[int(table)]}'; a "
                f"VRF routes through a table of its own")
    return None


def vrf_table_taken(devices, name, table):
    """
    Why `name` cannot take `table` beside `devices` ({name: table}), or
    None: two devices on one table would be two names FRR gives one FIB.
    """
    for other, t in devices.items():
        if other != name and str(t) == str(table):
            return (f"vrf {name}: table {table} is vrf {other}'s",
                    "one table, one VRF; 'no vrf <name> table' frees it")
    return None


def vlan_tag_error(word: str, what: str = "vlan"):
    """
    None when `word` is a VLAN tag, a sentence when it is not.

    `what` names the half being refused, because a sub-interface carries two
    tags and "vlan 4095" and "inner 4095" are different mistakes to have made
    - the outer one is the tag the sub-interface is NAMED after and the inner
    one is a Q-in-Q customer tag, and an operator reading a refusal has to
    know which of the two numbers on the line it is about.
    """
    if not is_number(word):
        return f"{what} '{word}': expected a VLAN tag {VLAN_RANGE}"
    # ONE ROW, and short. `err` prints what it is given and wraps nothing
    # (#252), and a racked box is read at 80 columns - so the reason why 0 and
    # 4095 are not tags belongs in `?` and in the wiki, not here. What this
    # row owes the operator is the number they typed and the two ends.
    if not VLAN_MIN <= int(word) <= VLAN_MAX:
        return (f"{what} {word} out of range ({VLAN_MIN}-{VLAN_MAX}): "
                "802.1Q reserves 0 and 4095")
    return None


#: The widest line this VTY prints to a console.
#:
#: A racked box is reached over a BMC or a serial console at 80 columns, and
#: that is the screen every message below is cut to. The budget stops one
#: column short so that a full line leaves the cursor inside the screen: a
#: terminal sitting exactly on the right margin decides for itself whether the
#: next character opens a new row, and a message whose shape depends on that
#: decision has not been measured, it has been guessed.
#:
#: It lives here, beside the marker whose sixteen characters were subtracted
#: from it, because more than one place spends the same budget: the marker,
#: the configuration display that appends it (#141), and the commit refusal
#: that quotes statements carrying it (#252). Written out separately in each
#: of them, the number drifts, and it drifts by one of them growing while
#: nobody re-measures the others - which is how the refusal came to print a
#: 178-column line under an 80-column rule the display had been keeping for
#: two releases.
CONSOLE_COLUMNS = 79

#: What a configuration display appends to a routing statement this VTY passed
#: to FRR without a grammar to read it by. Defined here because BOTH halves
#: need it: the display adds it and the parser takes it off, and two spellings
#: of the same string would be a marker that survives a copy-paste into a
#: configuration file.
#:
#: SIXTEEN CHARACTERS, and that is measured, not chosen for looks. The console
#: an operator reaches this box on when the network is down is 80 columns, and
#: the statements most likely to be marked are the long ones - `neighbor
#: 2001:db8:1::1 soft-reconfiguration inbound` is 51 of those columns on its
#: own. The sentence explaining what the mark means goes once at the end of
#: the configuration, in UNCHECKED_NOTE, instead of on every marked line,
#: because a marker that wraps onto a second line stops being read.
UNCHECKED_MARK = "  <- not checked"

#: What the closing sentence under a marked configuration starts with. Skipped
#: by the parser for the same reason the marker is stripped: an operator
#: copies what is on their screen into a file, and this file is read back at
#: boot. `!` opens a comment in this format and in FRR's, and the tag after it
#: keeps the skip from swallowing FRR's own `!` separators, which are part of
#: the routing statements and are handed back to FRR as they were.
UNCHECKED_NOTE = "! prismash:"


def global_key(line: str) -> str:
    """
    Which SETTING a top-level `cgnat ...` statement gives a value to.

    Two statements with the same key are the same setting said twice, and the
    later one replaces the earlier in the candidate. The first three words
    answer that for every one of them but the export state: `cgnat logging
    enable` and `cgnat logging disable` are ONE setting and two values, so
    keying on the value kept both - and the commit then applied both, in
    whatever order they had been typed in.

    Keys are compared whole. The candidate used to test the stored line
    against the key as a PREFIX, which is the same answer for every statement
    this hierarchy has and is one for reasons that hold by accident.
    """
    w = line.split()
    if w[:3] in (["cgnat", "logging", "enable"],
                 ["cgnat", "logging", "disable"]):
        return "cgnat logging"
    # The same shape (#633): `rebalance enable` and `rebalance disable` are
    # one setting, and keyed on the value both stayed in the candidate.
    if w[:2] == ["cgnat", "rebalance"]:
        return "cgnat rebalance"
    return " ".join(w[:3])


#: A `cgnat ...` setting whose ABSENCE is a value, and the statement that
#: applies that value (#633). The dataplane's running configuration leaves a
#: default unsaid, so a revision without the line means "off" - and a global
#: is otherwise only ever applied, so a rollback to such a revision, or a
#: saved file without it, left the box lending. Only this one: the others
#: here are values with no "off" a removed line could mean, and widening it
#: to `cgnat logging` is a change to the export, which is not this issue.
GLOBAL_DEFAULTS = {"cgnat rebalance": "cgnat rebalance disable"}


def globals_defaulted(running, target) -> list:
    """
    The statements that put a setting of GLOBAL_DEFAULTS back to its
    default: stated in `running`, stated nowhere in `target`, and not
    already at the default in `running`.
    """
    have = {global_key(g): g for g in running}
    want = {global_key(g) for g in target}
    return [off for key, off in sorted(GLOBAL_DEFAULTS.items())
            if key in have and key not in want and have[key] != off]


def ordered_globals(lines) -> list:
    """
    The `cgnat ...` statements in an order that can be applied as it stands.

    Alphabetical order puts `cgnat logging enable` before `cgnat logging udp
    <collector> src <source>`, and the dataplane refuses the first while the
    second has not been applied - so a saved configuration, which is written
    sorted, refused its own line on reload. That path is the one nobody types
    by hand: it is what the appliance runs at every boot and what `rollback`
    replays.

    The export state therefore goes last, and everything else stays
    alphabetical so that two boxes with the same configuration write the same
    file.
    """
    return sorted(lines, key=lambda l: (global_key(l) == "cgnat logging", l))


#: The longest name Linux gives a netdev. IFNAMSIZ is 16 WITH the terminator,
#: so a name is at most 15 characters, and it never carries a '/'. THE owner
#: of the 15: the `linux-name` check at the prompt and the one in a saved
#: file both ask linux_ifname_error() below, and so does the default a
#: claimed card's pair gets (#389).
LINUX_IFNAME_MAX = 15

#: The longest interface name FRR takes in a configuration. FRR's own check
#: says it - "Maximum interface name length is 16 characters", measured on
#: FRR 10.7.1 refusing `interface GigabitEthernet0/13/0` from every daemon at
#: once (#389). One more than Linux allows, so a 16-character dataplane name
#: reaches FRR as a stanza and a 21-character one is refused by prismash before
#: FRR is handed it. THE owner of the 16: prismash's commit check asks here.
FRR_IFNAME_MAX = 16


def linux_ifname_error(name: str):
    """
    Why Linux cannot name a netdev `name`, or None when it can.

    One sentence for the prompt and for a file, because the two had their
    own copies of the 15 and the reason. VPP's own names are full of '/',
    and copying one across as a `linux-name` is the obvious mistake to make.
    """
    if not name or len(name) > LINUX_IFNAME_MAX or "/" in name:
        return (f"'{name}' cannot be a Linux interface name "
                f"({LINUX_IFNAME_MAX} characters, no '/')")
    return None


def _is_loopback(name: str) -> bool:
    """
    Is this VPP's spelling of a loopback?

    `loop0`, `loop1`. Matched rather than guessed at, because naming an
    interface is how one gets CREATED here, and a typo that happened to look
    like a loopback would silently make one instead of being refused as an
    interface the box does not have.
    """
    return (name.startswith("loop") and len(name) > 4
            and is_number(name[4:]))


#: LACP bundles (#455): `interface ae<n>`, Junos's name for an aggregated
#: Ethernet. The dataplane's bond is renamed to it, so the configuration,
#: `show interface` and the Linux end all say ae0.
BUNDLE_DEFAULTS = {"lacp": "active", "rate": "slow", "hash": "l34"}
BUNDLE_CHOICES = {"lacp": ("active", "passive"), "rate": ("fast", "slow"),
                  "hash": ("l2", "l23", "l34")}
BUNDLE_MAX = 64


def _is_bundle(name: str) -> bool:
    """Is `name` an LACP bundle, `ae<n>`? Matched for _is_loopback's reason."""
    return (name.startswith("ae") and len(name) > 2 and is_number(name[2:])
            and int(name[2:]) < BUNDLE_MAX)


def new_bundle() -> dict:
    """A bundle with no members yet and the defaults."""
    return {"members": [], **BUNDLE_DEFAULTS}


def bundle_statement(bundle: dict, w) -> str:
    """
    One statement of an `interface ae<n>` block into `bundle` (#455); why it
    cannot be taken, or "". The same reader for a file and for the prompt.
    """
    neg = w[:1] == ["no"]
    if neg:
        w = w[1:]
    if w[:1] == ["member"] and len(w) == 2:
        if neg:
            if w[1] in bundle["members"]:
                bundle["members"].remove(w[1])
        elif w[1] not in bundle["members"]:
            bundle["members"].append(w[1])
        return ""
    for key, word in (("lacp", ["lacp", "mode"]), ("rate", ["lacp", "rate"]),
                      ("hash", ["load-balance"])):
        if w[:len(word)] == word:
            if neg:
                bundle[key] = BUNDLE_DEFAULTS[key]
                return ""
            val = w[len(word):]
            if len(val) != 1 or val[0] not in BUNDLE_CHOICES[key]:
                return (f"expected: {' '.join(word)} "
                        f"<{'|'.join(BUNDLE_CHOICES[key])}>")
            bundle[key] = val[0]
            return ""
    return ""   # not a bundle statement: the caller reads it


#: Tunnels (#626): `interface tun<n>`, created by being named like a loopback
#: or a bundle, its kind given by `tunnel mode`. GRE and IPIP first, then
#: WireGuard (#627) and IPsec (#628), further modes of the same object, which
#: is why the mode is a statement and not the name.
TUNNEL_MODES = ("gre", "ipip", "wireguard", "ipsec")
#: Whether a mode encrypts what it carries. GRE and IPIP do not, and the
#: screens that show one say so (docs/sdwan.md section 4); WireGuard and
#: IPsec do - and so does a GRE tunnel with `tunnel protection ipsec`
#: (tunnel_encrypted()).
TUNNEL_ENCRYPTED = {"gre": False, "ipip": False, "wireguard": True,
                    "ipsec": True}
#: tun0 to tun1023. linux_cp names the DATAPLANE end of a TUN pair tun<n>
#: from 4096 up - measured on VPP 26.06: `lcp create ipip0 host-if tun3 tun`
#: made `tun4096` - so the ceiling keeps the operator's names and the pair's
#: apart, and _is_lcp_tap() reads the pair's by the same number.
TUNNEL_MAX = 1024
TUNNEL_LCP_BASE = 4096
#: What a tunnel puts in front of the packet it carries, by mode and by the
#: family of its outer addresses: the outer IP header, and GRE's 4 bytes;
#: WireGuard's UDP header (8) and its own 32 (a 16-byte data header and the
#: 16-byte Poly1305 tag), which is where the 1420 every WireGuard
#: implementation defaults to comes from.
#: IPsec (#628): the outer header, UDP when a NAT is between (8), ESP's
#: header (8), AES-GCM's IV (8), the trailer (up to 3 bytes of padding and
#: 2) and the ICV (16) - the most AES-GCM costs. AES-CBC costs up to 20 more
#: (a 16-byte IV, padding to 16 bytes).
TUNNEL_OVERHEAD = {("gre", 4): 24, ("gre", 6): 44,
                   ("ipip", 4): 20, ("ipip", 6): 40,
                   ("wireguard", 4): 60, ("wireguard", 6): 80,
                   ("ipsec", 4): 65, ("ipsec", 6): 85}
#: What IPsec adds inside a GRE tunnel's outer header when it protects one
#: (transport mode): the same UDP, ESP, IV, trailer and ICV.
IPSEC_TRANSPORT_OVERHEAD = 45
#: The tunnel statements and what each is called in a refusal.
TUNNEL_USAGE = ("tunnel mode <gre|ipip|wireguard|ipsec> | tunnel source "
                "<address> | tunnel destination <address> | tunnel underlay "
                "vrf <id> | tunnel wireguard ... | tunnel ipsec ... | "
                "tunnel protection ipsec")
#: A WireGuard tunnel's own statements (#627), `tunnel wireguard <word>`,
#: and the key each is kept under in the tunnel's dict. ONE PEER PER TUNNEL:
#: a tunnel is a point-to-point interface of the product, routed over like a
#: GRE one, and VPP counts packets per interface and not per peer - so a
#: peer's bytes are its tunnel's only while it is the tunnel's one peer. A
#: hub has a tunnel per branch, each on a port of its own.
WG_WORDS = {"listen-port": "port", "private-key": "private",
            "peer-public-key": "peer", "peer-port": "peer_port",
            "allowed-prefix": "allowed", "keepalive": "keepalive",
            "preshared-key": "psk"}
#: The two that are secrets, masked on every screen and never returned by
#: the API (system.redact, typedcfg.shown_lines).
WG_SECRET_WORDS = ("private-key", "preshared-key")
#: WireGuard's own port, the one `wg` and RouterOS default to; a port that
#: is the default is written as no statement, as table 0 is.
WG_PORT_DEFAULT = 51820
#: What a peer is allowed to send from when nothing narrower is said: any
#: address. One peer per tunnel, so the routing decides what crosses it.
WG_ALLOWED_DEFAULT = ("0.0.0.0/0", "::/0")
WG_USAGE = ("tunnel wireguard listen-port <1-65535> | private-key <key|"
            "generate> | peer-public-key <key> | peer-port <1-65535> | "
            "allowed-prefix <prefix> | keepalive <1-65535> | preshared-key "
            "<key|generate>")


def _is_tunnel(name: str) -> bool:
    """Is `name` a tunnel, `tun<n>`? Matched for _is_loopback's reason."""
    return (name.startswith("tun") and len(name) > 3 and is_number(name[3:])
            and int(name[3:]) < TUNNEL_MAX)


def new_tunnel() -> dict:
    """A tunnel nothing has been said about: no mode, no ends, table 0, and
    none of WireGuard's statements (#627) - which a GRE or IPIP tunnel
    carries empty, so its read-back compares equal."""
    import ipsec
    t = {"mode": "", "source": "", "destination": "", "underlay": 0,
         "port": 0, "private": "", "peer": "", "peer_port": 0,
         "allowed": [], "keepalive": 0, "psk": "",
         # `tunnel source <interface>` (#631): the interface whose address
         # the source is; `source` is then what it resolved to at the last
         # commit, and the address the dataplane holds.
         "source_if": ""}
    # IPsec's (#628), empty the same way on every other tunnel.
    t.update(ipsec.new_ipsec())
    return t


def _tunnel_address(value: str):
    """`value` as an address in its canonical spelling, or None."""
    try:
        ip = ipaddress.ip_address(value)
    except ValueError:
        return None
    if ip.is_multicast or ip.is_unspecified:
        return None
    return str(ip)


def tunnel_statement(tunnel: dict, w) -> str:
    """
    One `tunnel ...` statement of an `interface tun<n>` block into `tunnel`
    (#626); why it cannot be taken, or "". The same reader for a file and
    for the prompt, as bundle_statement() is for a bundle.

    An address is kept in its canonical spelling, the one the dataplane's
    dump gives back, so a saved `2001:DB8::1` does not differ from the
    running configuration on every commit.
    """
    neg = w[:1] == ["no"]
    if neg:
        w = w[1:]
    if w[:1] != ["tunnel"] or len(w) < 2:
        return f"expected: {TUNNEL_USAGE}"
    what, val = w[1], w[2:]
    if what == "mode":
        if neg:
            tunnel["mode"] = ""
        elif len(val) != 1 or val[0] not in TUNNEL_MODES:
            return f"expected: tunnel mode <{'|'.join(TUNNEL_MODES)}>"
        else:
            tunnel["mode"] = val[0]
        return ""
    if what in ("source", "destination"):
        if neg:
            tunnel[what] = ""
            if what == "source":
                tunnel["source_if"] = ""
            return ""
        addr = _tunnel_address(val[0]) if len(val) == 1 else None
        if addr is None and what == "source" and len(val) == 1:
            # An interface's name (#631): the source follows its address.
            why = tunnel_source_if_error(val[0])
            if why:
                return why
            tunnel["source"], tunnel["source_if"] = "", val[0]
            return ""
        if addr is None:
            if what == "source":
                return ("expected: tunnel source <address|interface>, one "
                        "unicast address or an interface's name")
            return f"expected: tunnel {what} <address>, one unicast address"
        tunnel[what] = addr
        if what == "source":
            tunnel["source_if"] = ""
        return ""
    if what == "underlay" and val[:1] == ["vrf"]:
        if neg:
            tunnel["underlay"] = 0
            return ""
        if len(val) != 2 or not is_number(val[1]) \
                or not 0 <= int(val[1]) <= IFACE_VRF_MAX:
            return f"expected: tunnel underlay vrf <0-{IFACE_VRF_MAX}>"
        tunnel["underlay"] = int(val[1])
        return ""
    if what == "underlay" and neg and not val:
        tunnel["underlay"] = 0
        return ""
    if what == "wireguard":
        return wireguard_statement(tunnel, val, neg)
    if what == "ipsec":
        import ipsec
        return ipsec.ipsec_statement(tunnel, val, neg)
    # GRE over IPsec (#628): a GRE tunnel protected by IPsec in transport
    # mode, for a peer that expects GRE (docs/sdwan.md 4).
    if what == "protection":
        if neg:
            tunnel["protection"] = ""
            return ""
        if val != ["ipsec"]:
            return "expected: tunnel protection ipsec"
        tunnel["protection"] = "ipsec"
        return ""
    return f"expected: {TUNNEL_USAGE}"


def _wg_prefix(value: str):
    """`value` as a prefix in its canonical spelling, or None."""
    try:
        return str(ipaddress.ip_network(value, strict=False))
    except ValueError:
        return None


def wireguard_statement(tunnel: dict, w, neg=False) -> str:
    """
    One `tunnel wireguard <word> ...` statement (#627), its words after
    `wireguard` in `w`, into `tunnel`; why it cannot be taken, or "".

    `generate` is NOT taken here. This reader is the file's as well as the
    prompt's, and a file that said `private-key generate` would give the box
    a new key at every boot - and every peer a key it was never told. The
    prompt makes the key and hands this reader the key itself
    (Shell.wireguard_generate); a file carries the key.
    """
    import wgkeys
    if not w or w[0] not in WG_WORDS:
        return f"expected: {WG_USAGE}"
    word, val, key = w[0], w[1:], WG_WORDS[w[0]]
    if neg:
        if word == "allowed-prefix" and val:
            p = _wg_prefix(val[0]) if len(val) == 1 else None
            tunnel["allowed"] = [a for a in tunnel.get("allowed", [])
                                 if a != p]
            return ""
        tunnel[key] = [] if key == "allowed" else (
            0 if key in ("port", "peer_port", "keepalive") else "")
        return ""
    if len(val) != 1:
        return f"expected: {WG_USAGE}"
    v = val[0]
    if word in ("listen-port", "peer-port", "keepalive"):
        if not is_number(v) or not 1 <= int(v) <= 65535:
            return f"expected: tunnel wireguard {word} <1-65535>"
        n = int(v)
        tunnel[key] = 0 if word != "keepalive" and n == WG_PORT_DEFAULT else n
        return ""
    if word == "allowed-prefix":
        p = _wg_prefix(v)
        if p is None:
            return "expected: tunnel wireguard allowed-prefix <prefix>"
        if p not in tunnel.setdefault("allowed", []):
            tunnel["allowed"].append(p)
        return ""
    if v == "generate":
        return (f"'tunnel wireguard {word} generate' is typed at the prompt, "
                "which makes the key; a file carries the key itself")
    k = wgkeys.key_from_text(v)
    if k is None:
        return (f"expected: tunnel wireguard {word} <key>, 32 bytes in "
                "base64 (44 characters)")
    tunnel[key] = k
    return ""


def tunnel_error(tunnel: dict):
    """
    Why `tunnel` cannot be created yet, as (verdict, prose), or None. Asked
    by `commit check`: the dataplane takes a tunnel whole, with both ends
    and its kind, so one missing any of them is a statement it cannot hold.
    """
    import ipsec
    wg = tunnel.get("mode") == "wireguard"
    said = [k for k, v in WG_WORDS.items() if tunnel.get(v)]
    if said and tunnel.get("mode") and not wg:
        return (f"tunnel wireguard {said[0]} on a {tunnel['mode']} tunnel",
                "only a tunnel in mode wireguard takes the wireguard "
                "statements")
    if tunnel.get("protection") and tunnel.get("mode") not in ("", "gre"):
        return (f"tunnel protection ipsec on a {tunnel['mode']} tunnel",
                "protection is for GRE; an IPsec tunnel is 'tunnel mode "
                "ipsec'")
    isaid = ipsec.said(tunnel)
    if isaid and tunnel.get("mode") and not ipsec.protected(tunnel):
        return (f"tunnel ipsec {isaid[0]} on a {tunnel['mode']} tunnel",
                "only 'tunnel mode ipsec', or a GRE tunnel with 'tunnel "
                "protection ipsec', takes the ipsec statements")
    if wg:
        return wireguard_error(tunnel)
    if tunnel.get("mode") == "ipsec":
        # The far end is the SA's, not the interface's: a hub's tunnel to a
        # branch behind NAT or on a dynamic address has no destination.
        if not tunnel_has_source(tunnel):
            return ("no tunnel source",
                    "an IPsec tunnel is created with its source, the "
                    "address IKE listens on")
        if tunnel.get("destination"):
            why = _tunnel_ends_error(tunnel)
            if why:
                return why
        return ipsec.ipsec_error(tunnel)
    missing = [w for w in ("mode", "source", "destination")
               if not (tunnel_has_source(tunnel) if w == "source"
                       else tunnel.get(w))]
    if missing:
        return (f"no tunnel {missing[0]}",
                "a tunnel is created with its mode, its source and its "
                "destination, and this one lacks " + ", ".join(missing))
    return _tunnel_ends_error(tunnel) or (
        ipsec.ipsec_error(tunnel) if ipsec.protected(tunnel) else None)


def _tunnel_ends_error(tunnel: dict):
    """(verdict, prose) when the two ends cannot be one tunnel, or None.
    A source that is an interface's and has not resolved yet (#631) has
    nothing to compare: the commit resolves it first, and says when it
    cannot."""
    if not tunnel.get("source"):
        return None
    src = ipaddress.ip_address(tunnel["source"])
    dst = ipaddress.ip_address(tunnel["destination"])
    if src.version != dst.version:
        return ("source and destination differ in family",
                f"{src} is IPv{src.version} and {dst} IPv{dst.version}; "
                "the outer packet has one header")
    if src == dst:
        return ("source and destination are one address",
                f"{src} cannot be both ends of a tunnel")
    return None


def wireguard_error(tunnel: dict):
    """
    Why a WireGuard `tunnel` (#627) cannot be created yet, as (verdict,
    prose), or None. The destination is NOT required: a hub does not know
    the address a branch behind NAT will come from, and VPP learns it from
    the branch's handshake (measured: a peer added with no endpoint was
    ESTABLISHED at the address the far end sent from).
    """
    missing = [w for w, k in (("source", "source"),
                              ("wireguard private-key", "private"),
                              ("wireguard peer-public-key", "peer"))
               if not (tunnel_has_source(tunnel) if k == "source"
                       else tunnel.get(k))]
    if missing:
        return (f"no tunnel {missing[0]}",
                "a WireGuard tunnel is created with its source, its private "
                "key and its peer's public key, and this one lacks "
                + ", ".join(missing))
    if int(tunnel.get("underlay") or 0):
        # Measured for #625 (docs/sdwan.md 2.1, lab/sdwan-routing.sh): VPP
        # 26.06's WireGuard has no outer-table option, the tunnel pinged 0/5
        # and BGP stayed in Connect with the WAN in table 10.
        return ("tunnel underlay vrf on a WireGuard tunnel",
                "the dataplane's WireGuard sends and receives in table 0 "
                "only, so its WAN must be in the default table")
    if tunnel.get("destination"):
        return _tunnel_ends_error(tunnel)
    return None


def tunnel_twins(tunnels: dict) -> list:
    """
    [(name, the earlier tunnel it repeats)] for each tunnel of `tunnels`
    ({name: tunnel}) whose mode, ends and underlay table another one has
    (#626). The dataplane keys a tunnel by those four and refuses the
    second: measured in lab/tunnel.sh, tun1 made GRE with the ends of the
    GRE tun0 failed the commit with -79 ("exists"), while a GRE and an IPIP
    tunnel between the same two addresses coexist.
    """
    seen, out = {}, []
    for name in sorted(tunnels, key=lambda n: int(n[3:]) if is_number(n[3:])
                       else 0):
        t = tunnels[name]
        if not t.get("mode") or not tunnel_has_source(t):
            continue
        if t["mode"] == "ipsec":
            # An IPsec interface has no ends in the dataplane: its SAs
            # carry them, so two never collide there (#628). The IKE
            # daemon's own twins are ipsec.ipsec_twins().
            continue
        keys = [(t["mode"], t.get("source") or t.get("source_if"),
                 t.get("destination"), int(t.get("underlay") or 0))]
        if t["mode"] == "wireguard":
            # A WireGuard tunnel is keyed by what the dataplane demultiplexes
            # on instead: its UDP port - measured, VPP 26.06 took a second
            # WireGuard interface on 51820 with retval 0, on the same source
            # and on another, and which one a packet reaches is then not
            # this configuration's to say - and its peer's key, which
            # wireguard_peer_add refuses twice across the whole box
            # (VNET_API_ERROR_ENTRY_ALREADY_EXISTS in wg_peer_add).
            keys = [("wireguard port", int(t.get("port") or WG_PORT_DEFAULT))]
            if t.get("peer"):
                keys.append(("wireguard peer", t["peer"]))
        for key in keys:
            if key in seen:
                out.append((name, seen[key]))
                break
        for key in keys:
            seen.setdefault(key, name)
    return out


def tunnel_overhead(tunnel: dict) -> int:
    """The bytes `tunnel` adds to every packet, 0 while it is incomplete.
    The family is the source's, else - an interface's source not resolved
    yet (#631) - the destination's, else IPv4."""
    if not tunnel.get("mode") or not tunnel_has_source(tunnel):
        return 0
    ends = tunnel.get("source") or tunnel.get("destination") or ""
    family = 6 if ":" in ends else 4
    extra = IPSEC_TRANSPORT_OVERHEAD if tunnel.get("protection") == "ipsec" \
        else 0
    return TUNNEL_OVERHEAD.get((tunnel["mode"], family), 0) + extra


def tunnel_encrypted(tunnel: dict) -> bool:
    """Does `tunnel` encrypt what it carries: its mode does, or it is GRE
    protected by IPsec (#628)?"""
    return bool(TUNNEL_ENCRYPTED.get(tunnel.get("mode", ""))) or \
        tunnel.get("protection") == "ipsec"


def tunnel_dataplane(tunnel: dict) -> dict:
    """
    What of `tunnel` the dataplane holds (#628): every statement but the
    IPsec ones, which only the IKE daemon reads - so a new preshared key,
    proposal or identity rewrites strongSwan's configuration and leaves the
    interface, its addresses and its routing alone. An `ipsec` tunnel is
    VPP's IPsec interface, which has no ends of its own (its SAs carry
    them): its source and destination are the IKE daemon's too.
    """
    import ipsec
    # `protection` stays: a GRE tunnel that gains or loses it is made again,
    # so that its protection - blocking, then negotiated - is never taken
    # off a tunnel that keeps carrying traffic.
    # Nor the interface a source follows (#631): what the dataplane holds
    # is the address it resolved to, and naming the interface that has it
    # rebuilds nothing.
    out = {k: v for k, v in tunnel.items()
           if k not in ipsec.IPSEC_WORDS.values() and k != "source_if"}
    if tunnel.get("mode") == "ipsec":
        out["source"] = out["destination"] = ""
    return out


def tunnel_source_held(cfg, tunnel: dict) -> bool:
    """
    Whether an interface of `cfg` in the tunnel's underlay table holds its
    source address (#626). The dataplane creates a tunnel from an address it
    does not have - and sends from it: nothing answers what comes back.
    """
    src = tunnel.get("source")
    if tunnel.get("source_if"):
        return True        # followed, not held: tunnel_source_warnings()
    for name, addrs in cfg.addresses.items():
        if cfg.vrfs.get(name, 0) != int(tunnel.get("underlay") or 0):
            continue
        if any(a.split("/")[0] == src or _tunnel_address(a.split("/")[0])
               == src for a in addrs):
            return True
    return False


def quality_on(cfg) -> bool:
    """Does `cfg` measure a path (#630)? While it does, every BGP import
    map begins with the call of PQ-IN (quality.hook_lines)."""
    return any(q.get("probe") for q in getattr(cfg, "quality", {}).values())


def tunnel_lines(tunnel: dict) -> list:
    """The statements of `tunnel`, in the order a block carries them."""
    out = []
    if tunnel.get("mode"):
        out.append(f" tunnel mode {tunnel['mode']}")
    for k in ("source", "destination"):
        v = tunnel.get("source_if") if k == "source" else ""
        if v or tunnel.get(k):
            out.append(f" tunnel {k} {v or tunnel[k]}")
    if tunnel.get("underlay"):
        out.append(f" tunnel underlay vrf {tunnel['underlay']}")
    # WireGuard's (#627), in the order an operator says them: this end, then
    # the peer. The keys are written whole - this is the stored file's text,
    # and a box must reload its own key - and blanked on every screen by
    # system.redact().
    for word, key in WG_WORDS.items():
        v = tunnel.get(key)
        if key == "allowed":
            out += [f" tunnel wireguard allowed-prefix {p}" for p in v or []]
        elif v:
            out.append(f" tunnel wireguard {word} {v}")
    # IPsec's (#628), the preshared key whole for the same reason.
    import ipsec
    out += ipsec.ipsec_lines(tunnel)
    return out


# ------------------------------------------------------------ a WAN (#631)
#
# A branch's links come with their addressing: a DHCP lease on one, an
# address that changes on the next. Measured on VPP 26.06 with linux_cp
# (lab/branch-wan.sh, docs/sdwan.md 2.3): the dataplane's own `dhcp` client
# takes the lease on a dataplane interface, puts the address on it, and
# lcp-sync carries the address to the Linux end; on a lease that changes it
# swaps the address in both. Its default route it puts in the FIB itself, as
# source DHCP, and two leases there are two equal paths with no preference -
# so the route an operator can rank is the one this box hands FRR instead,
# at the interface's distance (Shell.wan_routes), which linux_nl brings back
# into the FIB as lcp-rt-dynamic and which outranks source DHCP.

#: The distance a lease's default route gets when nothing says otherwise.
#: Cisco's: a route anybody configured - a static, BGP over a tunnel - wins
#: over one a lease handed in, and two DHCP links need a distance each to
#: say which is preferred (equal, they are two equal paths).
DHCP_DISTANCE_DEFAULT = 254
DHCP_DISTANCE_MIN, DHCP_DISTANCE_MAX = 1, 255
DHCP_USAGE = ("ipv4 address dhcp | dhcp default-route distance "
              f"<{DHCP_DISTANCE_MIN}-{DHCP_DISTANCE_MAX}>")


def is_dhcp_statement(w) -> bool:
    """Is `w` (a statement's words, `no` and all) one of an interface's
    DHCP statements (#631): `ipv4 address dhcp` or `dhcp ...`?"""
    v = w[1:] if w[:1] == ["no"] else w
    return v[:3] == ["ipv4", "address", "dhcp"] or v[:1] == ["dhcp"]


def dhcp_statement(dhcp: dict, iface: str, w) -> str:
    """
    One DHCP statement of interface `iface` (#631) into `dhcp` ({interface:
    distance}); why it cannot be taken, or "". The same reader for a file
    and for the prompt.

    The distance is the lease's default route's, so it means nothing on an
    interface that takes no lease: refused there rather than kept for a
    statement that may never come. `no ipv4 address dhcp` takes both.
    """
    neg = w[:1] == ["no"]
    v = w[1:] if neg else w
    if v[:3] == ["ipv4", "address", "dhcp"]:
        if len(v) != 3:
            return f"expected: {DHCP_USAGE}"
        if neg:
            dhcp.pop(iface, None)
        else:
            dhcp.setdefault(iface, 0)
        return ""
    if neg and v[:2] in (["dhcp"], ["dhcp", "default-route"]) \
            and (len(v) <= 2 or v[2:3] == ["distance"]):
        if iface in dhcp:
            dhcp[iface] = 0
        return ""
    if v[:3] != ["dhcp", "default-route", "distance"] or len(v) != 4 \
            or not is_number(v[3]) \
            or not DHCP_DISTANCE_MIN <= int(v[3]) <= DHCP_DISTANCE_MAX:
        return f"expected: {DHCP_USAGE}"
    if iface not in dhcp:
        return ("dhcp default-route distance: this interface takes no "
                "lease; 'ipv4 address dhcp' comes first")
    n = int(v[3])
    dhcp[iface] = 0 if n == DHCP_DISTANCE_DEFAULT else n
    return ""


def dhcp_lines(dhcp: dict, iface: str) -> list:
    """The DHCP statements of `iface`'s block, in the order it carries
    them; a distance at its default is not written, as everywhere here."""
    if iface not in dhcp:
        return []
    out = [" ipv4 address dhcp"]
    if dhcp[iface]:
        out.append(f" dhcp default-route distance {dhcp[iface]}")
    return out


def dhcp_distance(dhcp: dict, iface: str) -> int:
    """The distance `iface`'s lease's default route is given."""
    return int(dhcp.get(iface) or DHCP_DISTANCE_DEFAULT)


def dhcp_errors(cfg) -> list:
    """
    [(verdict, prose)] for each interface of `cfg` that cannot take a lease
    as configured (#631), for `commit check`:

    * a loopback or a tunnel: there is no link to ask on;
    * an interface that also has an IPv4 address typed: the dataplane's
      client puts the lease's address BESIDE the others and takes it away
      at expiry, so which address the box answers from would depend on the
      lease - an interface's IPv4 address is leased or typed, not both.
    """
    out = []
    for name in sorted(cfg.dhcp):
        if name in cfg.loopbacks or _is_tunnel(name) \
                or _is_loopback(name):
            what = "tunnel" if _is_tunnel(name) else "loopback"
            out.append((f"interface {name}: ipv4 address dhcp on a {what}",
                        "a lease is asked for on a link, and a " + what +
                        " has none to ask on"))
            continue
        typed = [a for a in cfg.addresses.get(name, []) if ":" not in a]
        if typed:
            # The names in the prose, which folds: an interface's name and
            # an address on one verdict row reach past 79 columns.
            out.append(("an IPv4 address both leased and typed",
                        f"{name}: ipv4 address dhcp and ipv4 address "
                        f"{typed[0]}; an interface's IPv4 address is leased "
                        "or typed, not both: the lease's would stand beside "
                        "the typed one and go at its expiry"))
    return out


# ------------------------------------------------------------ PPPoE (#643)
#
# A WAN that dials its address by PPPoE. Measured first (lab/wan-pppoe-
# client-study.sh, docs/sdwan.md 2.5): pppd on the WAN's Linux pair dials
# through the dataplane's PPPoE guard, which hands it the discovery and the
# control frames and carries the session's IP itself on pppoe-client<n>, an
# interface of the bpa plugin's (bpa_pppoe_client.c). The VTY makes that
# interface at commit, pppd runs in the pppoe-client container, and the
# host's watcher hands the dataplane each session pppd agrees and FRR the
# default route through it - at the distance the interface says, as a DHCP
# lease's (#631).

#: The distance a session's default route gets when nothing says
#: otherwise: a DHCP lease's, for the same reason.
PPPOE_DISTANCE_DEFAULT = DHCP_DISTANCE_DEFAULT
PPPOE_USAGE = ("ipv4 address pppoe | pppoe username <name> | pppoe password "
               "<password> | pppoe service-name <name> | pppoe default-route "
               f"distance <{DHCP_DISTANCE_MIN}-{DHCP_DISTANCE_MAX}>")
#: The words under `pppoe` on an interface, and the key each is kept under.
PPPOE_WORDS = {"username": "user", "password": "password",
               "service-name": "service"}
#: What a username or a password may hold: printable ASCII with no space,
#: quote or backslash - pppd reads them out of a secrets file between
#: quotes - and at most what pppd keeps (MAXNAMELEN 256, MAXSECRETLEN 256;
#: bounded lower here, as a screen bounds them).
PPPOE_NAME_MAX = 64
PPPOE_PASSWORD_MAX = 128
_SERVICE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._-]{0,63}$")


def new_pppoe_client() -> dict:
    """What `ipv4 address pppoe` alone says: nothing yet but that it dials."""
    return {"user": "", "password": "", "service": "", "distance": 0}


def is_pppoe_client_statement(w) -> bool:
    """Is `w` (`no` and all) `ipv4 address pppoe` or an interface's
    `pppoe ...` (#643)?"""
    v = w[1:] if w[:1] == ["no"] else w
    return v[:3] == ["ipv4", "address", "pppoe"] or v[:1] == ["pppoe"]


def pppoe_value_error(word: str, value: str):
    """Why `value` cannot be `pppoe <word>`'s, or None (#643)."""
    if word == "service-name":
        if not _SERVICE.match(value):
            return ("a service name is 1 to 64 letters, digits, '.', '_' "
                    "or '-'")
        return None
    top = PPPOE_NAME_MAX if word == "username" else PPPOE_PASSWORD_MAX
    what = "a username" if word == "username" else "a password"
    if not 1 <= len(value) <= top or any(
            c in " \"\\" or not 33 <= ord(c) <= 126 for c in value):
        return (f"{what} is 1 to {top} printable characters with no space, "
                "quote or backslash")
    return None


def pppoe_client_statement(clients: dict, iface: str, w) -> str:
    """
    One PPPoE statement of interface `iface` (#643) into `clients`
    ({interface: new_pppoe_client()'s shape}); why it cannot be taken, or
    "". The same reader for a file and for the prompt, as DHCP's is.

    `pppoe ...` means nothing on an interface that does not dial, and is
    refused there; `no ipv4 address pppoe` takes every one of them.
    """
    neg = w[:1] == ["no"]
    v = w[1:] if neg else w
    if v[:3] == ["ipv4", "address", "pppoe"]:
        if len(v) != 3:
            return f"expected: {PPPOE_USAGE}"
        if neg:
            clients.pop(iface, None)
        else:
            clients.setdefault(iface, new_pppoe_client())
        return ""
    word = v[1] if len(v) > 1 else ""
    if word not in PPPOE_WORDS and word != "default-route":
        return f"expected: {PPPOE_USAGE}"
    if iface not in clients:
        return (f"pppoe {word}: this interface does not dial; 'ipv4 address "
                "pppoe' comes first")
    held = clients[iface]
    if word == "default-route":
        if neg and (len(v) == 2 or v[2:] == ["distance"]
                    or (v[2:3] == ["distance"] and len(v) == 4)):
            held["distance"] = 0
            return ""
        if v[2:3] != ["distance"] or len(v) != 4 or not is_number(v[3]) \
                or not DHCP_DISTANCE_MIN <= int(v[3]) <= DHCP_DISTANCE_MAX:
            return f"expected: {PPPOE_USAGE}"
        n = int(v[3])
        held["distance"] = 0 if n == PPPOE_DISTANCE_DEFAULT else n
        return ""
    if neg:
        if len(v) > 3:
            return f"expected: {PPPOE_USAGE}"
        held[PPPOE_WORDS[word]] = ""
        return ""
    if len(v) != 3:
        return f"expected: {PPPOE_USAGE}"
    why = pppoe_value_error(word, v[2])
    if why:
        return why
    held[PPPOE_WORDS[word]] = v[2]
    return ""


def pppoe_client_lines(clients: dict, iface: str) -> list:
    """The PPPoE statements of `iface`'s block (#643), in the order a file
    carries them; a distance at its default is not written."""
    held = clients.get(iface)
    if held is None:
        return []
    out = [" ipv4 address pppoe"]
    for word, key in PPPOE_WORDS.items():
        if held.get(key):
            out.append(f" pppoe {word} {held[key]}")
    if held.get("distance"):
        out.append(f" pppoe default-route distance {held['distance']}")
    return out


def pppoe_distance(clients: dict, iface: str) -> int:
    """The distance `iface`'s session's default route is given (#643)."""
    return int((clients.get(iface) or {}).get("distance")
               or PPPOE_DISTANCE_DEFAULT)


def pppoe_client_errors(cfg) -> list:
    """
    [(verdict, prose)] for each interface of `cfg` that cannot dial as
    configured (#643), for `commit check`:

    * a loopback or a tunnel: there is no link to dial on;
    * its IPv4 address typed or leased too: the session gives one, and an
      interface's IPv4 address comes from one place;
    * no username or no password: the concentrator asks for both;
    * a BNG access interface (`pppoe` > `interface`): the guard hands that
      interface's PPPoE to the subscribers' control plane, and the box would
      answer its own WAN's discovery as a server (docs/bng.md);
    * no Linux pair: pppd dials on it, and there is nothing else to dial on;
    * in a VRF: the session's interface is made in the main table, and the
      WAN's table is not followed in this release.
    """
    out = []
    access = set((getattr(cfg, "pppoe", None) or {}).get("interfaces") or [])
    for name in sorted(cfg.pppoe_client):
        held = cfg.pppoe_client[name]
        if name in cfg.loopbacks or _is_tunnel(name) or _is_loopback(name):
            what = "tunnel" if _is_tunnel(name) else "loopback"
            out.append((f"ipv4 address pppoe on a {what}",
                        f"interface {name}: a session is dialled on a link, "
                        f"and a {what} has none to dial on"))
            continue
        typed = [a for a in cfg.addresses.get(name, []) if ":" not in a]
        if typed or name in cfg.dhcp:
            other = f"ipv4 address {typed[0]}" if typed \
                else "ipv4 address dhcp"
            out.append(("two ways to the same IPv4 address",
                        f"{name}: ipv4 address pppoe and {other}; the "
                        "session gives the interface its address, and an "
                        "interface's IPv4 address comes from one place"))
        # Each verdict a literal: a screen quoting it is then one a reader
        # can find in this file (test/test_wiki_screens.py).
        for verdict, word, key in (("no pppoe username", "username", "user"),
                                   ("no pppoe password", "password",
                                    "password")):
            if not held.get(key):
                out.append((verdict,
                            f"interface {name}: the concentrator asks for a "
                            f"username and a password; 'pppoe {word} <...>' "
                            "gives it"))
        if name in access:
            out.append(("a WAN that is also a PPPoE access interface",
                        f"{name} dials as a client and is named under "
                        "'pppoe' > 'interface' too: the BNG would take its "
                        "concentrator's frames as a subscriber's; give the "
                        "BNG another interface"))
        if name not in cfg.linux_names:
            out.append(("a WAN with no Linux pair",
                        f"interface {name}: pppd dials on the interface's "
                        "Linux end, and it has none; its name may be one "
                        "Linux cannot take, which 'linux-name' changes"))
        if int(cfg.vrfs.get(name, 0) or 0):
            out.append(("a PPPoE WAN in a VRF",
                        f"interface {name} is in table {cfg.vrfs[name]}; the "
                        "session's interface is made in the main table, and "
                        "a WAN in a VRF does not dial in this release"))
    return out


def unresolved_source(name: str, v6=False) -> str:
    """
    The source tunnel `name` (tun<n>) is made from while the interface its
    source follows has no address (#631): an address of 0.0.0.0/8 (RFC 1122,
    "this network", never routed) or of 100::/64 (RFC 6666's discard
    prefix), one per tunnel. Per tunnel, because the dataplane keys a GRE or
    IPIP tunnel by its ends: measured on VPP 26.06, a second GRE tunnel from
    0.0.0.0 to the same destination was refused -79 ("exists"), and from
    0.0.0.1 and 0.0.0.2 both were made - two WANs' tunnels to one hub,
    loaded at boot before either lease, would otherwise fail the load.
    """
    n = (int(name[3:]) if is_number(name[3:]) else 0) + 1
    return f"100::{n:x}" if v6 else f"0.0.{n >> 8}.{n & 255}"


def is_unresolved_source(addr: str) -> bool:
    """Is `addr` no source yet: empty, or one unresolved_source() makes?"""
    try:
        ip = ipaddress.ip_address(addr)
    except ValueError:
        return True
    if ip.version == 4:
        return ip in ipaddress.ip_network("0.0.0.0/8")
    return ip in ipaddress.ip_network("100::/64")


def tunnel_has_source(tunnel: dict) -> bool:
    """Does `tunnel` say where its source is: an address, or an interface
    whose address it follows (#631)?"""
    return bool(tunnel.get("source") or tunnel.get("source_if"))


def tunnel_source_if_error(name: str):
    """
    Why `name` cannot be the interface a tunnel's source follows (#631), or
    None. Anything that reads as an address or a prefix was meant as one
    and is refused as one; a tunnel cannot carry another tunnel's outer
    packets from its own address.
    """
    try:
        ipaddress.ip_address(name)
        return ("expected: tunnel source <address|interface>, one unicast "
                "address or an interface's name")
    except ValueError:
        pass
    try:
        ipaddress.ip_network(name, strict=False)
        return ("expected: tunnel source <address|interface>: a prefix is "
                "neither")
    except ValueError:
        pass
    if _is_tunnel(name):
        return (f"tunnel source {name}: a tunnel's source is a port, a "
                "VLAN, a bundle or a loopback, never another tunnel")
    if name.startswith("<") or len(name) > 64:
        return ("expected: tunnel source <address|interface>, one unicast "
                "address or an interface's name")
    return None


def tunnel_source_address(tunnel: dict, prefixes) -> str:
    """
    The address `tunnel`'s source resolves to (#631), out of `prefixes`
    ("a/len" strings, the interface's own): of the destination's family when
    it has one, else IPv4 before IPv6; never a link-local IPv6 address,
    which no far end can reach. "" when the interface holds none.
    """
    want = None
    if tunnel.get("destination"):
        want = 6 if ":" in tunnel["destination"] else 4
    found = {4: [], 6: []}
    for p in prefixes or []:
        a = _tunnel_address(p.split("/")[0])
        if a is None:
            continue
        ip = ipaddress.ip_address(a)
        if ip.version == 6 and ip.is_link_local:
            continue
        found[ip.version].append(a)
    for fam in ((want,) if want else (4, 6)):
        if found[fam]:
            return found[fam][0]
    return ""


def tunnel_sources(tunnels: dict) -> dict:
    """{tun<n>: interface} for each tunnel of `tunnels` whose source
    follows an interface (#631): what WAN_PATH keeps of them."""
    return {n: t["source_if"] for n, t in sorted(tunnels.items())
            if t.get("source_if")}


def tunnel_destinations(tunnels: dict) -> dict:
    """{tun<n>: destination} for each tunnel of `tunnels` whose source
    follows an interface and whose far end is a typed IPv4 address (#646):
    what WAN_PATH keeps so the watcher can pin each one to its WAN."""
    out = {}
    for n, t in sorted(tunnels.items()):
        d = t.get("destination") or ""
        if t.get("source_if") and d and ":" not in d:
            out[n] = d
    return out


def tunnel_source_errors(cfg) -> list:
    """
    [(verdict, prose)] for each tunnel of `cfg` whose source names an
    interface it cannot follow (#631), for `commit check`: one the
    configuration has no block for, or one with no address to follow -
    neither typed, leased nor dialled (#643).
    """
    out = []
    names = cfg.interface_names()
    for tname in sorted(cfg.tunnels, key=lambda n: int(n[3:])
                        if is_number(n[3:]) else 0):
        src = cfg.tunnels[tname].get("source_if")
        if not src:
            continue
        if src not in names:
            out.append((f"interface {tname}: its source is not configured",
                        f"{src}: a tunnel's source follows an interface "
                        "this configuration gives an address, typed or by "
                        "DHCP"))
        elif src not in cfg.dhcp and src not in cfg.pppoe_client \
                and not cfg.addresses.get(src):
            out.append((f"interface {tname}: its source has no address",
                        f"{src} has none to follow: give it one, typed, "
                        "'ipv4 address dhcp' or 'ipv4 address pppoe', or "
                        "name an address as the source"))
    return out


def _ipsec_conf(tunnels: dict) -> str:
    """strongSwan's configuration for `tunnels` (ipsec.swanctl_conf), the
    text a commit compares to tell whether it changed."""
    import ipsec
    return ipsec.swanctl_conf(tunnels)


def ospf_on_interface(routing, ifname: str, addresses) -> tuple:
    """
    (runs, unicast) for interface `ifname` holding `addresses`, read off the
    FRR configuration `routing` (#627): whether OSPF runs on it - `ip ospf
    area` under the interface, or a `network` of a `router ospf` covering
    one of its addresses - and whether it is set up to cross a WireGuard
    tunnel: a non-broadcast network type with a `neighbor` to send hellos
    to.

    WHY. Measured for #625 (docs/sdwan.md 2.1): OSPF's hellos go to
    224.0.0.5, which no peer's allowed prefixes route to, and VPP's
    WireGuard dropped every one - no neighbour, ever. Unicast hellos to a
    configured neighbour formed the adjacency (Full, routes in 6 s).
    """
    runs = unicast = has_neighbor = False
    block = ""
    nets = []
    for a in addresses or []:
        try:
            nets.append(ipaddress.ip_interface(a).ip)
        except ValueError:
            pass
    for line in routing or []:
        if line and not line[0].isspace():
            block = line.strip()
            continue
        w = line.split()
        if block == f"interface {ifname}":
            if w[:3] == ["ip", "ospf", "area"]:
                runs = True
            if w[:3] == ["ip", "ospf", "network"] and \
                    "non-broadcast" in w[3:]:
                unicast = True
        elif block.startswith("router ospf"):
            if w[:1] == ["network"] and len(w) >= 2:
                try:
                    net = ipaddress.ip_network(w[1], strict=False)
                except ValueError:
                    continue
                if any(ip in net for ip in nets if ip.version == net.version):
                    runs = True
            elif w[:1] == ["neighbor"]:
                has_neighbor = True
    return runs, unicast and has_neighbor


def wireguard_far_end(address: str):
    """
    The one other address of the subnet `address` (an interface's, with its
    length) is on, for a /30 or /31 and an IPv6 /126 or /127; None for any
    other length (#627).

    WHY IT IS NEEDED. VPP's WireGuard interface is NBMA (wireguard_if.c,
    VNET_HW_INTERFACE_CLASS_FLAG_NBMA): a packet reaches a peer through an
    adjacency to a NEXT HOP that one of the peer's allowed prefixes covers,
    and the connected prefix an address installs is a glean that has none -
    measured for #625 and again here, pings to the far end of the /30 went
    0/3 until a route `<far>/32 via <far>` existed. The commit adds that
    route, and only a subnet with one other address says which one it is.
    """
    try:
        iface = ipaddress.ip_interface(address)
    except ValueError:
        return None
    net, me = iface.network, iface.ip
    if (net.version, net.prefixlen) in ((4, 31), (6, 127)):
        others = [a for a in (net.network_address, net.broadcast_address)
                  if a != me]
    elif (net.version, net.prefixlen) == (4, 30):
        others = [a for a in net.hosts() if a != me]
    elif (net.version, net.prefixlen) == (6, 126):
        # Read as a /30 is: ::1 and ::2 are the two ends. The first is the
        # subnet-router anycast (RFC 4291 2.6.1), and ::3 is left out so
        # that an end at ::3 is refused rather than guessed at.
        hosts = list(net)[1:3]
        others = [a for a in hosts if a != me]
    else:
        return None
    return str(others[0]) if len(others) == 1 else None


#: `tcp-mss <n>` on an interface (#626): the MSS a TCP handshake crossing it
#: is lowered to, both ways. The range is the pool's, for the same reasons.
IFACE_MSS_MIN, IFACE_MSS_MAX = 536, 9000
#: An IPv6 header is 20 bytes longer than IPv4's, so a segment of the same
#: size on the wire carries 20 bytes less: the IPv6 clamp is the IPv4 one
#: less 20.
IFACE_MSS_V6_LESS = 20


def tcp_mss_error(value: str):
    """Why `tcp-mss <value>` cannot be a statement, or None."""
    if not is_number(value) or not IFACE_MSS_MIN <= int(value) <= IFACE_MSS_MAX:
        return f"expected: tcp-mss <{IFACE_MSS_MIN}-{IFACE_MSS_MAX}>"
    return None


def _is_lcp_tap(name: str) -> bool:
    """
    Is this the LINUX end of a linux_cp pair, as VPP names it?

    `tap4096`, `tap4097`. The pair prints as

        itf-pair: [0] host-veth-vpp tap4096 vppwan0 5 type tap

    and the middle name is an interface in VPP's own list, with a MAC, an MTU
    and an admin state of its own. Nobody configures it: it is created by
    `lcp_itf_pair_add_del` and destroyed with the pair.

    Matched on the shape, which is VPP's naming convention for an lcp TAP and
    not something this VTY can ask for. If that convention ever changes the
    worst outcome is the TAP coming back into the running configuration, which
    is the state this replaces - visible, not silent.

    AND THE TAP'S SUB-INTERFACES, `tap4096.100`. `lcp-auto-subint` is on, so
    VPP creates one of those for every VLAN sub-interface an operator makes on
    a paired card - and this said no to it, because "4096.100" is not a run of
    digits. Measured on the maintainer's box (#403): one `interface ens18.100`
    put `interface tap4096.100 / vlan 100` into the running configuration,
    which is saved, replayed at boot, and an attempt to configure the half of a
    pair that linux_cp creates and destroys by itself.
    """
    # AND THE DATAPLANE END OF A TUN PAIR (#626), which a tunnel is paired
    # with: `itf-pair: [0] tun3 tun4096 tun3 2 type tun`, measured on VPP
    # 26.06. From TUNNEL_LCP_BASE up only, since `tun3` is the operator's.
    if name.startswith("tun") and is_number(name[3:]):
        return int(name[3:]) >= TUNNEL_LCP_BASE
    if not name.startswith("tap") or len(name) <= 3:
        return False
    rest = name[3:]
    if "." in rest:
        base, _, sub = rest.partition(".")
        return is_number(base) and is_number(sub)
    return is_number(rest)


#: A physical port's name, as Linux names one (enp1s0, ens19, eth0, enx...)
#: or as VPP names a card it took through DPDK (TenGigabitEthernet0/8/0).
_CARD_NAME = re.compile(
    r"^((en|eth|ib)[a-z0-9]+|[A-Za-z]+Ethernet[0-9a-f]+(/[0-9a-f]+)*)$")


def is_card_name(name: str) -> bool:
    """
    Is `name` shaped like a physical port (#575)? A missing card is what
    `--load` leaves out and applies later; a name of no card's shape - a typo
    such as `Ten0` - is a statement the file is wrong about, and is still
    refused whole, as every line this VTY cannot hold is.
    """
    return bool(_CARD_NAME.match(name))


class Config:
    """A complete device configuration."""

    def __init__(self):
        # Lines the model did not understand, as (line number, text, why).
        # Never discarded: a configuration that is accepted and silently
        # trimmed is a configuration that lies about the running box.
        self.unknown: list[tuple[int, str, str]] = []
        self.pools: dict[str, Pool] = {}
        self.interfaces: dict[str, str] = {}   # name -> inside|outside
        # MTU is deliberately its own map, not a field of the CGNAT interface
        # entry: an interface can need an explicit MTU without carrying CGNAT
        # at all. docs/routing.md records why it must never be inherited - an
        # unaligned MTU stalls OSPF in Exchange with no log saying why.
        self.mtus: dict[str, int] = {}         # name -> MTU
        # Unicast RPF, per interface: name -> "strict" | "loose". Absent means
        # off, which is the default and deliberately so - turning it on where
        # the topology is asymmetric drops traffic that was being forwarded a
        # moment ago, and it does so silently. docs/architecture.md says what
        # it protects and, just as important, what it does not.
        self.urpf: dict[str, str] = {}
        # What the interface is for, and whether it is administratively up.
        #
        # The description lives in the DATAPLANE, as a VPP interface tag, and
        # is read back from there like everything else here - not remembered by
        # this VTY. A description only the VTY knows is one that disagrees with
        # every other tool on the box.
        self.descriptions: dict[str, str] = {}   # name -> text
        # A static route's description, keyed by static_route_key(): FRR has
        # no field for one, so this box keeps it (#436).
        self.static_descriptions: dict[str, str] = {}
        # A prefix-list entry's description, keyed by list_entry_key(): FRR
        # has no field for one either (#589).
        self.list_descriptions: dict[str, str] = {}
        # Addresses per interface, in the order written. A list and not a set:
        # more than one address per family is ordinary on a router, and the
        # order is what an operator reads back to check their own work.
        self.addresses: dict[str, list] = {}     # name -> ["a.b.c.d/n", ...]
        # Sub-interfaces: name -> {"outer": int, "inner": int|None}.
        #
        # Kept apart from the other maps because this one CREATES the
        # interface rather than configuring one that exists, which changes
        # what has to happen first at commit and what the existence check may
        # refuse.
        self.vlans: dict[str, dict] = {}
        # The routing table an interface's addresses live in. Numeric, the
        # same way a pool's `vrf` is numeric: two ways to name the same table
        # would be two things to keep in step, and they would disagree.
        # Absent means table 0, which is the default and needs no statement.
        self.vrfs: dict[str, int] = {}
        # The MAC the interface answers to, when it is not the one the card
        # came with. Read back from the dataplane, so a box that was never
        # told carries nothing here.
        self.macs: dict[str, str] = {}
        # The Linux-side name of each interface's linux_cp pair.
        #
        # Nothing in this product created a pair at all until #182: the
        # dataplane owned the NIC, FRR saw no interface for it, and every
        # routing protocol was configurable and inert on an installed box.
        # The labs created the pair by hand, so they proved a box nobody
        # received - the same shape as #99 and #168.
        #
        # Read back from `show lcp`, not remembered. #161 was exactly the
        # defect of a state that could be set and never read: the operator
        # could not turn it off and the running configuration did not admit
        # it was on.
        self.linux_names: dict[str, str] = {}
        # Interfaces whose block holds nothing a dictionary above carries
        # (#461): since the same-name pair is not written, `interface ens19`
        # with nothing under it is what a file says for a card that is only
        # paired. Kept, so the block survives a save and the pair a commit.
        self.declared: set[str] = set()
        # Which of linux_names the box decided on its own, best-effort
        # (#461); never rendered. On the Config and not the Shell, because a
        # commit applies the same target twice - a check, then the change -
        # and the first pass has already written the name the second reads.
        self.soft_pairs: set[str] = set()
        # Loopbacks this configuration says should exist. A loopback is
        # CREATED by naming it, the way a sub-interface is, because there is
        # nothing else to create it from - and an ISP router needs one for a
        # router-id and an update-source that do not disappear with a port.
        self.loopbacks: set = set()
        # LACP bundles (#455), {ae<n>: {"members": [...], "lacp", "rate",
        # "hash"}}. Created by being named, like a loopback.
        self.bundles: dict = {}
        # Tunnels (#626), {tun<n>: new_tunnel()'s shape}. Created by being
        # named, like a loopback; mode, ends and underlay table are the
        # tunnel's own statements, everything else is any interface's.
        self.tunnels: dict = {}
        # `tcp-mss <n>` (#626): the MSS handshakes crossing the interface
        # are lowered to. Read back from the dataplane's clamp.
        self.tcp_mss: dict[str, int] = {}
        # `ipv4 address dhcp` (#631): the interfaces whose IPv4 address,
        # default route and resolvers come from a DHCP lease, each with the
        # distance its `dhcp default-route distance` gives the lease's
        # default route - 0 for none said, which is DHCP_DISTANCE_DEFAULT.
        # Read back from the dataplane's DHCP clients and, for the distance,
        # from WAN_PATH: VPP's client has no distance.
        self.dhcp: dict[str, int] = {}
        # `ipv4 address pppoe` and `pppoe ...` on an interface (#643): the
        # WANs that dial their address by PPPoE, {interface:
        # new_pppoe_client()'s shape}. Read back from the dataplane's
        # clients (bpa_pppoe_client_dump) and, for what it does not hold -
        # the credentials, the service and the distance - from what the
        # commit kept (pppoeclient.CONF_PATH).
        self.pppoe_client: dict[str, dict] = {}
        # A tunnel's quality statements (#630), {tun<n>:
        # quality.new_quality()'s shape}: how the path is probed and when
        # it is demoted. Not the dataplane's: written for the prober at
        # commit (quality.CONF_PATH) and read back from there.
        self.quality: dict[str, dict] = {}
        # Virtual routers on an interface: name -> {vrid -> vr}, where a vr
        # is {"addresses": [...], "priority": int, "track": {ifname: dec}}.
        #
        # THE VIRTUAL ROUTER IS THE DATAPLANE'S, and that is the whole of #7.
        # FRR ships VRRP and would run it on the linux_cp TAP, which is not
        # where the packets are: an implementation built that way moves an
        # address in Linux and leaves the VPP FIB - and the CGNAT feature arcs
        # - on the box that died. The dataplane already ships the other half,
        # `vrrp_plugin.so`, RFC 5798, loaded on every box with no virtual
        # router on it because nothing asked for one. This is what asks.
        self.vrrp: dict[str, dict] = {}
        # Interfaces where router advertisements are ENABLED.
        #
        # The default is suppressed, which is the opposite of VPP's. Measured:
        # VPP advertises every 200 seconds on any interface holding an IPv6
        # address, and on a subscriber-facing port that makes the box a second
        # default gateway for everybody who gets their prefix by DHCPv6-PD.
        #
        # Stored as the EXCEPTION rather than the rule, so a box nobody
        # configured carries no statement: recording the default on every
        # interface would put a line under every port on every box, and the
        # configuration would stop being readable.
        self.ra_enabled: set = set()
        # PREF64 (RFC 8781) in this interface's router advertisements, the
        # NAT64 prefixes a subscriber's CLAT learns (#485, phase 6), in the
        # order typed, each in RFC 5952 form. VPP's own advertisements carry
        # no such option, so an interface with one is advertised by FRR
        # instead - see pref64_frr_lines().
        self.pref64: dict[str, list] = {}
        # Present means shut down. Absent means up, which is the default and
        # the state of every interface nobody has touched, so recording the
        # absence would make every box look configured.
        self.admin_down: set = set()
        # MPLS on an interface (#733). Present means the dataplane forwards
        # labelled packets arriving on it AND the kernel accepts them on its
        # pair (net.mpls.conf.<tap>.input): one without the other is a port
        # that passes half of a test and drops the rest. Absent is off, the
        # state of every interface nobody touched.
        self.mpls: set = set()
        # The box's own configuration: the SSH daemon and the accounts that
        # may log in. Not CGNAT and not routing, but committed and rolled back
        # with both - it used to be the only configuration on the appliance
        # that `commit` did not cover, which made it the one change nobody
        # could undo cleanly.
        self.ssh: dict = dict(SSH_DEFAULTS)
        # The resolvers `dns server` set, in order (#437). Empty when the
        # VTY does not own /etc/resolv.conf - DHCP or the installer does.
        self.dns_servers: list = []
        # The box's name (#516): Linux's, FRR's and sysName. "" is no
        # statement - a file saved before there was one - which changes
        # nothing; `no hostname` is the installer's default, stated.
        self.hostname: str = ""
        # The Linux VRF devices (#540), {name: table}: `vrf <name> table
        # <id>`. Read back from the host's devices, the box's own excepted.
        self.vrf_devices: dict[str, int] = {}
        self.users: dict = {}
        self.snmp: dict = dict(SNMP_DEFAULTS)
        # The management API's listener (#532): read back from api.env.
        self.api: dict = dict(API_DEFAULTS)
        self.snmp_communities: list = []
        self.snmp_users: dict = {}
        # (address, community, kind) per notification destination (#507)
        self.snmp_trap_hosts: list = []
        # Whether the SNMP settings above were READ off the box (#525): "" when
        # they were, "saved" when this session could not read snmpd.conf and
        # they are the last saved file's, "none" when it could read neither.
        # Not configuration: never written, never compared.
        self.snmp_unread: str = ""
        # The card the DATAPLANE forwards on, by the name LINUX gives it.
        #
        # Not one of the interfaces above, and the difference is the whole
        # reason this exists. Those are interfaces VPP already has; this one
        # names the card VPP is to be GIVEN, and until it has been given one
        # VPP has nothing at all - so the setting that fixes an appliance with
        # no dataplane interface cannot be expressed in the words that
        # describe interfaces the dataplane has.
        #
        # A Linux name and not a VPP name for the same reason: before the
        # handover the card exists only to Linux, and Linux's name is the one
        # written on every other screen the operator can reach.
        #
        # Empty means no card is claimed, which is what a fresh appliance
        # ships as and is deliberate: with nothing named VPP probes and takes
        # whatever NIC it finds, and on a single-NIC box that is the
        # management port.
        self.dataplane_if: str = ""
        # The memory given to the CGNAT, in GB (#454): 0 is unset, and the
        # tuner then sizes it from the subscriber target. A box setting like
        # dataplane_if - it goes to tune.env and takes effect at the next
        # boot, not to the dataplane - though it is written in the cgnat
        # block, because that is what an operator looks for it under.
        self.cgnat_memory_gb: int = 0
        # The routing policy, Junos-style (#458): the model's flat
        # `policy-options ...` lines, compiled to FRR route-maps at apply by
        # policy.py. FRR hands back only the compiled text, so the source is
        # kept here and, on the box, in a file beside the configuration.
        self.policy: list[str] = []
        # The cores by role (#466), {statement: value} as typed under
        # `system` > `cpu`. A box setting like the two above: written to
        # tune.env, in effect from the next boot.
        self.cpu: dict[str, str] = {}
        # The memory by role (#466), the same kind of setting under
        # `system` > `memory`.
        self.memory: dict[str, str] = {}
        # The card drivers' settings (#574), the same kind under `system` >
        # `hardware`: in effect from the next boot, on the kernel command line.
        self.hardware: dict[str, str] = {}
        # The remote syslog destinations of the box's record of events (#588
        # phase 3), under `system` > `logging`: eventfwd.parse_host()'s
        # dicts, in the order they were typed. Read back from logging.conf.
        self.logging_hosts: list = []
        # Management in a VRF of its own (#580), the same kind under
        # `system` > `management`: in effect at the commit, and at every boot
        # from tune.env.
        self.management: dict[str, str] = {}
        # PPPoE termination (#597): pppoe.empty()'s shape, read back from
        # pppoe.conf - the model the commit wrote, never the files generated
        # from it for the prisma-bng container.
        self.pppoe: dict = pppoe_mod.empty()
        # RADIUS (#607): aaa.empty()'s shape, the `aaa` > `radius` block,
        # read back from aaa.conf. PPPoE authenticates against it.
        self.aaa: dict = aaa_mod.empty()
        # Steering by prefix and DSCP (#642): steering.empty()'s shape, the
        # `traffic-steering` block, read back from what the commit wrote
        # (steering.CONF_PATH) while the dataplane holds it.
        self.steering: dict = steering_mod.empty()
        self.te: dict = te_mod.empty()
        self.segments: dict = seg_mod.empty()
        self.flowspec: dict = fs_mod.empty_conf()
        # 0.154.0's `pppoe radius ...` lines a file held, read into `aaa`
        # (#607): (lineno, the line, what it is now). Said at load, like
        # `dropped`, and the next `save` writes the new block.
        self.moved: list[tuple[int, str, str]] = []
        # Lines this VTY once held and no longer does, dropped from the file
        # on purpose rather than refused with it: (lineno, text, why). One
        # statement is in here today, `dataplane management`, which #303
        # wrote beside the card on a one-card box and #385 removed because
        # the box computes that record for itself on every boot. A box that
        # saved such a file in 0.74.x through 0.76.1 replays it at every
        # boot, and a refusal there would be a box coming up with no pools on
        # it, read by nobody, over a line that was already doing nothing.
        # Whoever loads the file says what was dropped; the next `save`
        # writes the file without it.
        self.dropped: list[tuple[int, str, str]] = []
        self.globals: list[str] = []           # other cgnat statements
        self.routing: list[str] = []           # verbatim FRR statements
        # How many statements the text actually held. Counted rather than
        # inferred from the fields: ssh and snmp start as copies of their
        # defaults, so a file that sets one of them to its default value would
        # look identical to a file that said nothing - and "said nothing" is
        # the case this number exists to identify. See is_empty().
        self.n_statements: int = 0

    def ra_by_dataplane(self, read=True) -> set:
        """
        The interfaces VPP itself advertises on: every one with `no ipv6 nd
        suppress-ra` except those with `ipv6 nd nat64`, which FRR advertises
        (with_pref64). A running configuration carries what VPP was READ to
        be doing, `ra_dataplane`, so a VPP left advertising beside FRR is a
        difference to undo, not one hidden by the rule.
        """
        seen = getattr(self, "ra_dataplane", None) if read else None
        if seen is not None:
            return set(seen)
        return set(self.ra_enabled) - set(self.pref64)

    def is_empty(self) -> bool:
        """
        True when the file held no statements at all - only comments, or
        nothing.

        An empty file is not a configuration that removes everything; it is a
        configuration nobody has written yet. The installer ships exactly such
        a file - "!\n! Prisma Routing\n!" - and reading it as removal made
        `prismash --load` refuse it at the first boot of every fresh install:
        the box had SSH access from the installer and the file did not mention
        SSH, so the lockout check saw a change that took the access away.
        https://github.com/andrediashexa/hexarouting/issues/121

        This asks whether the text held any statement, NOT whether the result
        differs from the defaults. A file saying `ssh password-authentication
        yes` states something, even though that is the default value, and a
        configuration that states something MUST be applied and checked like
        any other. Comparing against the defaults instead would silently skip
        it.
        """
        return self.n_statements == 0

    # ------------------------------------------------------------ text

    def interface_lines(self, ifname: str) -> list:
        """
        What this configuration holds for one interface, without its header.

        Split out of `text()` because `show this` inside an interface needs
        the same answer and had its own shorter list - it knew about `mtu` and
        `urpf` and about none of the other nine, so an operator who had just
        typed a description was told the block did not have one (#180). Two
        lists of the fields an interface has is two answers to the same
        question, and the one nobody is looking at is the one that goes stale.
        """
        out = []
        # Description first: it is what the interface IS, and a reader
        # scanning a long configuration for one port finds it by name.
        # ONLY WHEN IT IS NOT THE INTERFACE'S OWN NAME (#461). The box pairs a
        # card and a loopback under their own names by itself (#389, #404),
        # and every configuration carried `linux-name ens19` under `interface
        # ens19` saying so. A different name - one VPP invented with a '/' in
        # it, or one an operator chose - is still a statement, and shown.
        if self.linux_names.get(ifname, ifname) != ifname:
            out.append(f" linux-name {self.linux_names[ifname]}")
        # A bundle's members and its LACP settings (#455), first after the
        # MAC: what the interface IS before what is configured on it. A
        # setting at its default is not written, as everywhere here.
        if ifname in self.bundles:
            b = self.bundles[ifname]
            out += [f" member {m}" for m in b["members"]]
            for key, word in (("lacp", "lacp mode"), ("rate", "lacp rate"),
                              ("hash", "load-balance")):
                if b[key] != BUNDLE_DEFAULTS[key]:
                    out.append(f" {word} {b[key]}")
        # A tunnel's kind, ends and underlay table (#626), in the same place
        # and for the same reason: what the interface IS comes first.
        if ifname in self.tunnels:
            out += tunnel_lines(self.tunnels[ifname])
        if ifname in self.macs:
            out.append(f" mac-address {self.macs[ifname]}")
        if ifname in self.ra_enabled:
            out.append(" no ipv6 nd suppress-ra")
        for p in self.pref64.get(ifname, []):
            out.append(f" ipv6 nd nat64 {p}")
        if ifname in self.vrfs:
            out.append(f" vrf {self.vrfs[ifname]}")
        if ifname in self.vlans:
            t = self.vlans[ifname]
            out.append(f" vlan {t['outer']}" +
                       (f" inner {t['inner']}" if t["inner"] else ""))
        if ifname in self.descriptions:
            out.append(f" description {self.descriptions[ifname]}")
        for a in self.addresses.get(ifname, []):
            out.append(f" ipv{'6' if ':' in a else '4'} address {a}")
        # Beside the addresses it stands for (#631), and never the leased
        # address itself: that is the lease's, read back off the box, and
        # saved it would pin one lease's answer into the file.
        out += dhcp_lines(self.dhcp, ifname)
        out += pppoe_client_lines(self.pppoe_client, ifname)
        if ifname in self.admin_down:
            out.append(" shutdown")
        if ifname in self.mpls:
            out.append(" mpls")
        if ifname in self.mtus:
            out.append(f" mtu {self.mtus[ifname]}")
        if ifname in self.tcp_mss:
            out.append(f" tcp-mss {self.tcp_mss[ifname]}")
        if ifname in self.quality:
            import quality as quality_mod
            out += quality_mod.quality_lines(self.quality[ifname])
        if ifname in self.urpf:
            out.append(f" urpf {self.urpf[ifname]}")
        # The CGNAT role, on the interface it is a property of (#465). It sat
        # under `nat cgnat` as `interface <name> inside`, a list of names
        # somewhere else in the file; an operator reading a port could not
        # see from its block that subscribers arrive on it.
        if ifname in self.interfaces:
            out.append(f" cgnat {self.interfaces[ifname]}")
        # Last, and each virtual router's statements together: an operator
        # reading a port wants to know what it IS before being told which
        # service address it may take over.
        for vrid in sorted(self.vrrp.get(ifname, {})):
            vr = self.vrrp[ifname][vrid]
            for a in vr["addresses"]:
                out.append(f" vrrp {vrid} address {a}")
            if vr["priority"] != VRRP_PRIORITY_DEFAULT:
                out.append(f" vrrp {vrid} priority {vr['priority']}")
            for tracked in sorted(vr["track"]):
                out.append(f" vrrp {vrid} track {tracked} "
                           f"decrement {vr['track'][tracked]}")
        return out

    def cgnat_block(self, effective=False) -> list[str]:
        """
        Every CGNAT statement, as the `nat` > `cgnat` block an operator types
        (#446): pools, then the globals. The interfaces' roles are in their
        own blocks since #465. Nothing at all when there is no CGNAT
        configuration, so an empty box does not carry an empty block.

        ONE BLOCK, where there used to be three groups of one-line statements
        - and the third of those, the globals, sat at the bottom of the file
        under the SNMP settings, far from the pools they are about.
        """
        flat = []
        for name in sorted(self.pools):
            flat += self.pools[name].lines(effective=effective)
        # No interface lines: the role is written in the interface's own
        # block since #465.
        if self.cgnat_memory_gb:
            flat.append(f"{CGNAT_LEVEL} memory {self.cgnat_memory_gb}")
        flat += ordered_globals(self.globals)
        return nest_cgnat(flat)

    def text(self, effective=False) -> str:
        """
        The whole configuration, as saved and shown. `effective` is
        compare()'s: each pool's prefix-lists with what they resolved to
        under them (#589), lines no file carries.
        """
        out = [CGNAT_HEADER]
        out += self.cgnat_block(effective)
        out += self._sector(SECTOR_INTERFACES, self._interface_sector())
        out += self._sector(SECTOR_SYSTEM, nest_system(
            self.dataplane_if, self.cpu, self.memory, self.hardware,
            self.logging_hosts, self.management))
        out += self._sector(SECTOR_SERVICES, policy_mod.nest(self.policy)
                            + aaa_mod.nest(self.aaa)
                            + pppoe_mod.nest(self.pppoe)
                            + steering_mod.nest(self.steering)
                            + te_mod.lines(self.te)
                            + seg_mod.lines(self.segments)
                            + fs_mod.lines(self.flowspec))
        out += self._sector(SECTOR_ACCESS, self._access_sector())
        out += self._sector(SECTOR_SNMP, self._snmp_sector())
        out.append(ROUTING_HEADER)
        out += with_list_descriptions(
            group_static(self.routing, self.static_descriptions),
            self.list_descriptions)
        return "\n".join(out) + "\n"

    @staticmethod
    def _sector(header, lines):
        """A sector's lines under its header; nothing at all when it is empty."""
        return [header] + list(lines) if lines else []

    def _interface_sector(self):
        """The VRF tables, then every interface block; the tables come first
        because the interfaces' `vrf <n>` names them (#540)."""
        out = [f"vrf {name} table {self.vrf_devices[name]}"
               for name in sorted(self.vrf_devices)]
        for ifname in sorted(self.interface_names()):
            out.append(f"interface {ifname}")
            out += self.interface_lines(ifname)
            out.append(" exit")
        return out

    def _access_sector(self):
        """The name, SSH, DNS, accounts and the API: how the box is reached."""
        out = []
        if self.hostname:
            out.append(f"hostname {self.hostname}")
        for k in SSH_FIELDS:
            out.append(f"ssh {k} {self.ssh.get(k, SSH_DEFAULTS[k])}")
        out += [f"dns server {a}" for a in self.dns_servers]
        for name in sorted(self.users):
            out += self.users[name].lines()
        # Only what differs from the default (#532): a box that never turned
        # the API on carries no `api` line, and its saved file stays the file
        # it was.
        for k in API_FIELDS:
            v = self.api.get(k, API_DEFAULTS[k])
            if v != API_DEFAULTS[k]:
                out.append(f"api {k} {v}")
        return out

    def _snmp_sector(self):
        """The SNMP agent, its communities, trap hosts and users."""
        out = []
        for k in SNMP_FIELDS:
            v = self.snmp.get(k, SNMP_DEFAULTS[k])
            # The product's number is not written (#508): a saved file that
            # named it would pin the provisional one on every box the day the
            # product's own replaces it.
            if k == "enterprise-number" and v == SNMP_DEFAULTS[k]:
                continue
            if v != "":
                out.append(f"snmp {k} {v}")
        for c in self.snmp_communities:
            out.append(f"snmp community {c}")
        for a, c, kind in self.snmp_trap_hosts:
            out.append(f"snmp trap-host {a} community {c}"
                       + (" inform" if kind == "inform" else ""))
        for name in sorted(self.snmp_users):
            out += self.snmp_users[name].lines()
        return out

    def frr_interface_names(self) -> list:
        """
        The interfaces the routing section opens a stanza for, in order.

        Every `interface <name>` typed at the VTY is staged as an FRR stanza
        whether or not anything FRR needs follows it, so this is the list of
        names FRR is handed - which is where a name FRR cannot take is
        refused (#389). Read the way the interface-existence check reads
        them: a column-0 `interface` line with one word after it.
        """
        out = []
        for path, line in zip(block_paths(self.routing), self.routing):
            w = line.split()
            if path == [] and len(w) == 2 and w[0] == "interface":
                out.append(w[1])
        return out

    def drop_frr_interface_blocks(self, names) -> list:
        """
        Take the FRR stanzas for `names` out of the routing section: the
        header, what was typed inside it, and its own `exit`. Returns the
        names dropped, in order.

        For `prismash --load` alone (#389). FRR refuses a stanza whose name is
        over FRR_IFNAME_MAX characters, so a saved file carrying one never
        had that stanza in FRR on any version; replaying the file minus the
        stanza is replaying the configuration the box had, and refusing the
        file whole would be a box coming up with no pool on it over a block
        FRR was never holding. The dataplane half of the interface - the
        addresses, the MTU, the CGNAT attachment - is not in here and stays.

        Walked with block_paths() because `routing` arrives in two shapes,
        indented from FRR and flat from the prompt, and both are read there.
        """
        drop = set(names)
        out, dropped, inside = [], [], None
        for path, line in zip(block_paths(self.routing), self.routing):
            stmt = line.strip()
            w = stmt.split()
            if (path == [] and len(w) == 2 and w[0] == "interface"
                    and w[1] in drop):
                inside, dropped = stmt, dropped + [w[1]]
                continue
            if inside is not None:
                if path is not None and path[:1] == [inside]:
                    continue                    # a statement of the block
                if path is None and stmt in FRR_BLOCK_CLOSERS:
                    inside = None               # the block's own exit
                    continue
                inside = None                   # closed by what follows
            out.append(line)
        self.routing = out
        return dropped

    def interface_names(self) -> set:
        """
        Every interface this configuration has an `interface` block for.

        The same union the renderer walks, so the two cannot disagree about
        which interfaces a file names.
        """
        return (set(self.mtus) | set(self.urpf) | set(self.descriptions)
                | set(self.admin_down) | set(self.mpls) | set(self.addresses)
                | set(self.vlans)
                | set(self.vrfs) | set(self.macs) | set(self.linux_names)
                | set(self.loopbacks) | set(self.bundles)
                | set(self.tunnels) | set(self.tcp_mss) | set(self.dhcp) | set(self.quality)
                | set(self.pppoe_client)
                | set(self.ra_enabled) | set(self.pref64)
                | set(self.vrrp) | set(self.interfaces) | self.declared)

    def beyond_vrf(self, ifname: str) -> list:
        """
        What this configuration holds for `ifname` besides its `vrf`, as the
        statements read (#613): every row of its block but that one, and the
        routing daemons' `interface` block when there is one. A Linux-only
        interface - one Linux has and the dataplane does not - takes `vrf`
        alone, since everything else here is applied to the dataplane.
        """
        out = [r.strip() for r in self.interface_lines(ifname)
               if not r.startswith(" vrf ")]
        if ifname in self.frr_interface_names():
            out.append(f"interface {ifname} (routing)")
        return out

    def linux_mirrors(self) -> int:
        """
        How many interfaces the dataplane holds for this file's Linux ends.

        The Linux end of a linux_cp pair is an interface in VPP's own list -
        `tap4096`, with counters in the statistics segment like any other
        (see _is_lcp_tap) - and this file names none of them. Since #461 every
        interface with a block is paired under its own name when Linux can
        take it, and `lcp-auto-subint` mirrors every sub-interface of a paired
        card on its own (#403, measured on the maintainer's box: one
        `interface ens18.100` was `tap4096.100` too). So a box configured for
        20,000 sub-interfaces holds about 40,000 interfaces, and the tuner
        sized its statistics segment for half of them until #597.

        Counted as the pairing rule would pair them, plus every sub-interface
        of a card that is paired: on the side of more, because the pairing is
        best-effort (a pair the dataplane refuses is skipped) and the cost of
        counting one too many is a few kilobytes, where one too few is
        SIGABRT.
        """
        names = self.interface_names() | set(self.frr_interface_names())
        paired = {n for n in names
                  if n in self.linux_names or not linux_ifname_error(n)}
        for n in names - paired:
            parent = n.split(".", 1)[0]
            if "." in n and parent in paired:
                paired.add(n)
        return len(paired)

    def runtime_interfaces(self) -> int:
        """
        The most interfaces this configuration lets the box create WHILE IT
        RUNS, which no `interface` block names: zero, today.

        The seam for #597. A PPPoE session is an interface - one
        vnet_register_interface each, counters and all (docs/bng.md 2.1) - and
        the BNG's session ceiling is a statement in this file. Whatever that
        statement becomes returns its ceiling HERE, and
        appliance/prisma-routing-tune sizes the statistics segment for it on
        the next boot without a second reader of the grammar. A session the
        box accepts beyond what the segment was sized for is an abort of the
        whole dataplane, so a ceiling the BNG enforces belongs in this number
        and a number the BNG does not enforce does not.

        `pppoe` > `session-limit` is that statement (#597): accel-ppp refuses
        a session past it (`max-sessions`), so it is enforced, and it is the
        number. A `pppoe` block with no limit holds
        pppoe.SESSION_LIMIT_DEFAULT, enforced the same way. It used to hold
        none and add nothing here, and the box it described aborted between
        7,500 and 8,000 sessions (docs/bng.md 0.4 item 5).
        """
        return pppoe_mod.session_limit(self.pppoe)

    def dataplane_interfaces(self) -> int:
        """
        How many interfaces the dataplane will hold for this configuration,
        at most: the ones it names, their Linux ends, and the ones it lets
        the box create while running. What prisma-routing-tune sizes the
        statistics segment for.
        """
        return (len(self.interface_names()) + self.linux_mirrors()
                + self.runtime_interfaces())

    def connected_prefixes(self) -> dict:
        """
        {table: [prefix]} - what this configuration MAKES connected.

        The other half of routes.connected_from_fib(), and the reason it is
        needed is #294: the next-hop check read the live FIB, and at
        `prismash --load` the FIB is mid-construction. A box was refusing its
        ENTIRE saved configuration over a static route whose next hop is made
        reachable by an interface address three lines above it in the same
        file, because at the moment the route was read the dataplane had
        nothing on it and FRR - on the path that lost its own frr.conf - held
        nothing either.

        Keyed by TABLE, because that is the question routes.py asks and the one
        #255 was filed for: an address in `vrf 10` connects nothing in table 0.
        `vrfs` is already the numeric table id, which is why it is numeric.

        IPv4 only, like the whole of routes.py: the next-hop check is IPv4, and
        an IPv6 address offered to it would be silently unable to cover
        anything, which is a check that looks as though it ran.

        A table with no IPv4 address in this file is NOT a key here, and that
        is the difference from connected_from_fib(), which keeps its empty
        tables. The caller unions the two, and in routes.unreachable_next_hops
        a table that is present with an empty list is a REFUSAL while a table
        that is absent is a note saying the check could not be made. Adding a
        key for a VRF this file only puts an IPv6 address in would turn that
        note into a refusal of a configuration this VTY cannot see, which is
        the harm #208 was filed for. This half may only ever ADD prefixes.

        The address is NOT masked down to its network here. routes._covers()
        masks the prefix it is given, so 200.150.0.1/24 already answers for
        200.150.0.2, and doing the arithmetic twice would be a second
        implementation of it to keep in step.
        """
        out: dict = {}
        for name, addr in self.interface_addresses_v4():
            out.setdefault(self.vrfs.get(name, 0), []).append(addr)
        # The management address of a card being handed to the dataplane, for
        return out

    def interface_addresses_v4(self) -> list:
        """
        [(interface, address)] - every IPv4 address this file puts on a port.

        THE one reader of that question, and connected_prefixes() above is
        built on it rather than beside it. That is not tidiness, it is #296.

        Two checks now ask what addresses this box will have once a candidate
        is applied. The next-hop check asks it by TABLE, because an address in
        `vrf 10` connects nothing in table 0 (#255). The local-overlap check in
        Shell.apply() asks it by INTERFACE and ignores the table entirely,
        because the thing it is defending against does too: `bpa-out2in` sits
        on the ip4-unicast arc of whatever port the pool is attached to, ahead
        of ip4-lookup and therefore ahead of anything that knows about a VRF.
        Two questions, two shapes, and it would have been easy to write the
        second walk over self.addresses here and be done.

        That second walk is exactly the defect #296 is about, one layer up.
        The plugin's live walk and prismash's next-hop check were two readers of
        "what addresses does this box have" that disagreed about the moment
        being asked about, and a box loading its own file at four in the
        morning fell through the gap between them. Adding a third reader that
        could drift on the IPv6 filter, or on secondary addresses, or on a
        future kind of address statement, would rebuild that gap in this file.
        So both callers turn the same crank and differ only in what they do
        with the handle.

        IPv4 only, and the filter lives here for the same reason. routes.py is
        IPv4 throughout and a CGNAT pool's public set is IPv4 by construction,
        so an IPv6 address offered to either caller could not match anything -
        which is a check that looks as though it ran.

        NOT masked down to the network. Both callers want it that way and for
        opposite reasons: routes._covers() masks the prefix it is given, and
        the local-overlap check wants the HOST address, which is the one the
        box answers BGP on. Doing the arithmetic here would take that away
        from the second caller to save the first a line.
        """
        return [(name, a) for name, addrs in self.addresses.items()
                for a in addrs if ":" not in a]

    def card_dependents(self, cards) -> set:
        """
        Every interface name in this configuration that exists only through
        one of `cards`: the cards themselves, a sub-interface of one (its
        name is `<card>.<n>`, and a sub-interface of that is one too), and a
        bundle left with no member once the missing ones are taken out
        (#575). A bundle that keeps a member is NOT one: it forwards on what
        it has, and only the absent member leaves it.
        """
        cards = set(cards or ())
        dep = set()
        for name in self.interface_names() | set(self.vlans):
            if name in cards:
                dep.add(name)
        for b, spec in self.bundles.items():
            left = [m for m in spec["members"] if m not in cards]
            if spec["members"] and not left:
                dep.add(b)
        # A sub-interface of a card, or of a bundle that is gone, is gone
        # with it.
        for name in self.interface_names() | set(self.vlans):
            if name.split(".", 1)[0] in dep:
                dep.add(name)
        return dep

    def without_cards(self, cards):
        """
        This configuration minus everything that depends on `cards`, the
        physical ports the box does not have right now, and the statements
        that were left out (#575). Returns (config, left_out), where
        left_out is every line of this configuration's text() the returned
        one does not have, in order. Neither this object nor the file it was
        read from is touched.

        WHAT "DEPENDS ON A CARD" MEANS, and it is one rule per kind of
        statement, each the statement that would be refused or would fail on
        a box without the card:

        * The card's own `interface` block - addresses, MTU, description,
          shutdown, uRPF, MAC, VRF, linux-name, IPv6 RA and PREF64, VRRP,
          and its CGNAT side - and the same for every sub-interface of it
          and every bundle left with no member (card_dependents()).
        * A bundle that keeps a member loses only the absent member.
        * A virtual router elsewhere that TRACKS a dependent interface loses
          that track, and keeps the rest of itself.
        * In the routing section: the FRR `interface` stanza of a dependent
          interface, whole; and any other statement that names one as a
          word - `ip route <p> <card>`, a static route's `next-hop <card>`,
          `neighbor X update-source <card>` - is left out on its own, the
          block it sits in (`router bgp`, `router static`) staying.

        What is NOT left out: a pool, which names prefixes rather than ports;
        a route via an ADDRESS, even one the card would have reached, because
        the box cannot know which port an address resolves through until it
        does; and every statement about anything else. Management first: the
        port the box is reached through is a card like any other, and when it
        is present nothing here touches it.

        Why the text and not a list kept as the attributes are pruned: the
        text is what the box would have applied, so the difference between
        the two texts is exactly what it did not apply - one reader of the
        question, not two that can drift (#296's argument).
        """
        import copy
        import difflib
        dep = self.card_dependents(cards)
        cards = set(cards or ())
        out = copy.deepcopy(self)
        for d in (out.mtus, out.urpf, out.descriptions, out.addresses,
                  out.vlans, out.vrfs, out.macs, out.linux_names, out.pref64,
                  out.vrrp, out.interfaces, out.tcp_mss, out.dhcp,
                  out.quality, out.pppoe_client):
            for name in [n for n in d if n in dep]:
                del d[name]
        out.admin_down -= dep
        out.mpls -= dep
        out.ra_enabled -= dep
        out.declared -= dep
        out.loopbacks -= dep
        if hasattr(out, "soft_pairs"):
            out.soft_pairs -= dep
        for b in [b for b in out.bundles if b in dep]:
            del out.bundles[b]
        for spec in out.bundles.values():
            spec["members"] = [m for m in spec["members"] if m not in cards]
        for vrs in out.vrrp.values():
            for vr in vrs.values():
                for t in [t for t in vr["track"] if t in dep]:
                    del vr["track"][t]
        out.drop_frr_interface_blocks(sorted(dep))
        out.routing = [l for l in out.routing
                       if not (set(l.split()) & dep)
                       or l.strip().split()[:1] == ["interface"]]
        before = self.text().splitlines()
        after = out.text().splitlines()
        # The runs of `before` that `after` does not have. Not ndiff: with
        # a configuration's many identical ` exit` rows it aligned one block's
        # `exit` with another's and printed `exit` ahead of the `interface` it
        # closes (lab/missing-card.sh). Line-level matching keeps each block
        # whole and in order.
        # Each row compared with the block it is in, so two blocks' identical
        # ` exit` rows are different rows.
        # not a unit: a closure inside without_cards, read through it by
        # test_prismash_config.py's block-order case.
        def keyed(lines):
            hdr, out_ = None, []
            for l in lines:
                if l[:1] not in (" ", "") and l not in ("exit", "!"):
                    hdr = l
                out_.append((hdr, l))
            return out_
        kb, ka = keyed(before), keyed(after)
        sm = difflib.SequenceMatcher(None, kb, ka, autojunk=False)
        left = []
        for op, i1, i2, _j1, _j2 in sm.get_opcodes():
            if op in ("delete", "replace"):
                left += before[i1:i2]
        return out, left

    def drop_lcp_taps(self, taps):
        """
        Take the named linux_cp TAPs out of this configuration.

        MEASURED, and what it prevents is a box that does not come up.
        `device_macs` and `device_mtus` report every interface the dataplane
        has, and after #182 gave the product a way to MAKE a pair the
        dataplane has one more: the pair's own TAP. So `save` wrote

            interface tap4097
             mac-address de:ad:00:00:00:07

        into /etc/prisma-routing/prisma-routing.conf. prisma-routing.service hands that
        file straight back to `prismash --load` at every boot, against a VPP
        that has just started and has no pairs yet - so tap4097 does not
        exist, and the interface-existence check refuses the file whole:

            error: interface tap4097: this box has no such interface
                it has: host-veth-vpp, local0, loop7, tap4096, vppctl0
            error: refusing to load, the check above says why

        The box then comes up with no pools, no addresses and no pair at all,
        which is the very symptom #182 was opened about, reached through a
        different door. Found by asking the boot half of #182's first
        requirement out loud in lab/lcp.sh: take a pair down, hand the box the
        file it saved, and watch it refuse its own configuration.

        Takes the names to drop rather than deciding from the name's SHAPE,
        and that is not fussiness. `tap<n>` is also what VPP calls a TAP an
        operator made themselves - `vppctl create tap id 0 host-if-name
        vppwan` produces `tap0`, and lab/hw-vpp.sh puts an address, a default
        route and a CGNAT attachment on exactly that. Dropping it by shape
        would take a real interface's configuration out of the running
        configuration, and the NEXT commit would then remove it from the
        device. That is #47 in one sentence, and it is the reason both callers
        ask the box which TAPs are actually part of a pair.

        `interfaces` - the CGNAT attachments - is deliberately left alone even
        for a name in `taps`. It is a top-level `cgnat interface <name>
        <inside|outside>` statement read back from `show bpa config`, so it is
        only ever populated by something the dataplane really has attached,
        and #47 applies to it with more force than to anything else here.
        """
        taps = set(taps or ())
        if not taps:
            return
        # Everything that renders as a statement INSIDE an `interface` block,
        # which is what the file names an interface in.
        for d in (self.mtus, self.urpf, self.descriptions, self.addresses,
                  self.vlans, self.vrfs, self.macs, self.linux_names,
                  self.tcp_mss):
            for name in [n for n in d if n in taps]:
                del d[name]
        self.admin_down -= taps
        self.mpls -= taps
        self.ra_enabled -= taps
        for name in [n for n in self.pref64 if n in taps]:
            del self.pref64[name]
        self.declared -= taps

    def drop_pppoe_sessions(self, taps=()):
        """
        Take PPPoE's runtime interfaces out of this configuration (#597): every
        `pppoe_sessionN`, and the control-plane TAP the prisma-bng container
        made (named in `taps`, read off the box like drop_lcp_taps' pairs).

        A SESSION IS NOT CONFIGURATION. VPP's pppoe plugin makes one interface
        per subscriber when the subscriber dials, and the session hook attaches
        the CGNAT to it - so `show bpa config` answers `cgnat interface
        pppoe_session4711 inside`, and the interface reads report its MTU.
        Read back as configuration, the candidate would carry them, `save`
        would write them, the boot would refuse a file naming interfaces that
        do not exist yet - and a commit made after the subscriber hung up would
        try to detach an interface the plugin had already hidden.

        By the NAME'S SHAPE for the sessions, and that is safe where it was
        not for drop_lcp_taps: `pppoe_session<n>` is the plugin's name for its
        own device class and nothing an operator can create is called that.
        The attachments ARE dropped here, unlike there: they are the session
        hook's, made for a subscriber, never typed.

        Through forget_interface(), every statement ON an interface, and not
        a list of its own (#634). This one had its own and #626 (0.156.10)
        added tcp_mss without it: the session hook clamps each session's MSS,
        `show interface tcp-mss-clamp` lists it, and lab/pppoe.sh on 0.156.13
        found `interface pppoe_session0` with its tcp-mss in the running
        configuration - and still there after `no pppoe`, since the plugin
        hides a freed session's interface with its clamp, for the next one.

        Answers the names it dropped, sorted - `--load` says them.
        """
        gone = {n for n in self.interface_names() | set(self.interfaces)
                if re.fullmatch(r"pppoe_session\d+", n)
                or seg_mod.is_tunnel_name(n)} | set(taps or ())
        gone &= self.interface_names() | set(self.interfaces)
        for name in gone:
            self.forget_interface(name)
            self.vlans.pop(name, None)
        return sorted(gone)

    @classmethod
    def parse(cls, text: str, dataplane: bool = False) -> "Config":
        """
        A configuration from text: a saved file, a rollback revision, the
        peer's file - or, with `dataplane=True`, what the plugin answers to
        `show bpa config`.

        THE TWO ARE DIFFERENT FORMATS SINCE #446. A file holds the `nat` >
        `cgnat` block an operator types; the plugin speaks the flat
        statements the model holds (`cgnat pool p`), which is the form the
        file no longer takes. Read as a file, every box's own dataplane was
        the one-line form, refused - so the plugin's text is read as the
        model's, and only a file is taken through denest_nat().
        """
        cfg = cls()
        headers = []           # every `interface` block the file opens
        section = "cgnat"
        routing_lines = []     # the file's line number of each routing line
        pool = None
        pool_at = {}           # each pool's header line, for its refusals
        iface = None
        user = None
        snmp_user = None
        numbered = list(enumerate(text.splitlines(), 1))
        if not dataplane:
            numbered, refused = denest_nat(numbered)
            cfg.unknown += refused
            cfg.n_statements += len(refused)
            numbered, refused = denest_system(numbered)
            cfg.unknown += refused
            cfg.n_statements += len(refused)
            numbered, refused = policy_mod.unnest(numbered)
            cfg.unknown += refused
            cfg.n_statements += len(refused)
            numbered, refused = denest_aaa(numbered)
            cfg.unknown += refused
            cfg.n_statements += len(refused)
            numbered, refused = denest_pppoe(numbered)
            cfg.unknown += refused
            cfg.n_statements += len(refused)
            numbered, refused = steering_mod.denest(numbered)
            cfg.unknown += refused
            cfg.n_statements += len(refused)
        for lineno, raw in numbered:
            line = raw.rstrip()
            # A configuration display marks routing statements this VTY did
            # not verify, and closes with a sentence saying how many. Both are
            # display transforms - but an operator copies what is on their
            # screen into a file, and this file is what the box reads back at
            # boot: a marker read back as configuration would be appended to a
            # statement handed to FRR, and the sentence would BE one. Taken
            # off here so the screen and the file agree.
            if line.endswith(UNCHECKED_MARK):
                line = line[:-len(UNCHECKED_MARK)].rstrip()
            if line.strip().startswith(UNCHECKED_NOTE):
                continue
            if not line.strip():
                continue
            if line.strip() == ROUTING_HEADER:
                section = "routing"
                continue
            if line.strip() == CGNAT_HEADER:
                section = "cgnat"
                continue
            if section == "routing":
                cfg.n_statements += 1
                # FRR's `hostname` follows the box's since #516, and is not
                # routing anybody typed. Every file saved before then carries
                # FRR's own here - "hostname prisma-routing", from the image,
                # whatever the installer named the box - so it is dropped and
                # NOT adopted: taken as the box's name, it would rename every
                # upgraded box to the image's at its next boot.
                if line.startswith("hostname ") or line == "hostname":
                    continue
                cfg.routing.append(line)
                routing_lines.append(lineno)
                continue

            # `!` is the comment marker in this file format - the same one FRR
            # and every configuration written in this style use. The two
            # section headers above are the only `!` lines that mean anything;
            # the rest are comments and MUST be ignored.
            #
            # They were not, and install.sh writes "!\n! Prisma Routing\n!\n" as
            # the default configuration. So prismash --load refused to load it -
            # "these lines are not understood" - and exited non-zero, which
            # made prisma-routing.service FAIL ON THE FIRST BOOT OF EVERY INSTALL
            # (#94). The banner this project ships was a syntax error to the
            # parser this project ships.
            #
            # Routing keeps its own `!` lines: the branch above returns first,
            # because FRR uses them as separators and frr-reload is given the
            # section verbatim.
            if line.lstrip().startswith("!"):
                continue

            cfg.n_statements += 1
            s = line.strip()
            if s.startswith("snmp-user "):
                w = s.split()
                if len(w) < 2:
                    cfg.unknown.append((lineno, s, "an snmp user needs a name"))
                    continue
                snmp_user = SnmpUser(w[1])
                cfg.snmp_users[snmp_user.name] = snmp_user
                pool = iface = user = None
                continue
            if snmp_user is not None and line.startswith(" "):
                w = s.split()
                if s == "exit":
                    snmp_user = None
                elif w[0] in ("auth", "priv") and len(w) > 2:
                    setattr(snmp_user, w[0], " ".join(w[1:]))
                else:
                    cfg.unknown.append(
                        (lineno, s, "an snmp user understands 'auth <proto> "
                                    "<passphrase>' and 'priv <proto> "
                                    "<passphrase>'"))
                continue
            if s.startswith("snmp trap-host "):
                w = s.split()
                kind = "inform" if w[-1:] == ["inform"] else "trap"
                ok = len(w) in (5, 6) and w[3] == "community"
                why = (validate_trap_host(w[2], w[4], kind) if ok
                       else "expected: snmp trap-host <address> community "
                            "<string> [inform]")
                if why:
                    cfg.unknown.append((lineno, s, why))
                elif w[2] not in [t[0] for t in cfg.snmp_trap_hosts]:
                    cfg.snmp_trap_hosts.append((w[2], w[4], kind))
                continue
            if s.startswith("snmp community "):
                w = s.split()
                if len(w) < 3:
                    cfg.unknown.append((lineno, s, "expected: snmp community <name>"))
                elif w[2] not in cfg.snmp_communities:
                    cfg.snmp_communities.append(w[2])
                continue
            if s.startswith("api "):
                # The prompt's predicate, so the file refuses what the prompt
                # refuses (#532).
                w = s.split(None, 2)
                if len(w) < 3:
                    cfg.unknown.append((lineno, s, "expected: api <setting> <value>"))
                else:
                    why = validate_api({w[1]: w[2]})
                    if why:
                        cfg.unknown.append((lineno, s, why))
                    else:
                        cfg.api[w[1]] = w[2]
                continue
            if s.startswith("snmp "):
                w = s.split(None, 2)
                if len(w) < 3:
                    cfg.unknown.append((lineno, s, "expected: snmp <setting> <value>"))
                else:
                    why = validate_snmp({w[1]: w[2]})
                    if why:
                        cfg.unknown.append((lineno, s, why))
                    else:
                        cfg.snmp[w[1]] = w[2]
                continue
            if s == "hostname" or s.startswith("hostname "):
                # The prompt's predicate, so the file refuses what the prompt
                # refuses (#516).
                w = s.split()
                if len(w) != 2:
                    cfg.unknown.append((lineno, s, "expected: hostname <name>"))
                elif hostname_error(w[1]):
                    cfg.unknown.append((lineno, s,
                                        " - ".join(hostname_error(w[1]))))
                else:
                    cfg.hostname = w[1]
                continue
            if s.startswith("vrf ") and line == s:
                # A Linux VRF device (#540). Column 0 and in this half: an
                # interface's ` vrf <n>` is indented, and FRR's `vrf <name>`
                # block is under the routing header.
                w = s.split()
                why = (vrf_device_error(w[1], w[3])
                       if len(w) == 4 and w[2] == "table"
                       else ("expected: vrf <name> table <id>", ""))
                why = why or vrf_table_taken(cfg.vrf_devices, w[1], w[3])
                if why:
                    cfg.unknown.append((lineno, s,
                                        " - ".join(x for x in why if x)))
                else:
                    cfg.vrf_devices[w[1]] = int(w[3])
                continue
            if s.startswith("ssh "):
                w = s.split(None, 2)
                if len(w) < 3:
                    cfg.unknown.append((lineno, s, "expected: ssh <setting> <value>"))
                else:
                    # Held as validate_ssh spells it (#593), as at the prompt.
                    setting = {w[1]: w[2]}
                    why = validate_ssh(setting)
                    if why:
                        cfg.unknown.append((lineno, s, why))
                    else:
                        cfg.ssh[w[1]] = setting[w[1]]
                continue
            if s.startswith("dns "):
                # The prompt's predicate and the prompt's limit, so the file
                # refuses what `dns server` refuses at the prompt (#437).
                w = s.split()
                if len(w) != 3 or w[1] != "server":
                    cfg.unknown.append((lineno, s, "expected: dns server "
                                                   "<address>"))
                elif dns_error(w[2]):
                    cfg.unknown.append((lineno, s, " - ".join(dns_error(w[2]))))
                elif w[2] in cfg.dns_servers:
                    pass
                elif len(cfg.dns_servers) >= DNS_MAX:
                    cfg.unknown.append((lineno, s, f"a box reads {DNS_MAX} "
                                       f"resolvers and ignores the rest"))
                else:
                    cfg.dns_servers.append(w[2])
                continue
            if s == "no dataplane interface":
                cfg.dataplane_if = ""
                continue
            if s.startswith(f"{aaa_mod.AAA_HIERARCHY} ") or \
                    s == f"no {aaa_mod.AAA_HIERARCHY}" or \
                    s.startswith(f"no {aaa_mod.AAA_HIERARCHY} "):
                # The `aaa` block (#607), by the prompt's rule.
                why = aaa_mod.stage(cfg.aaa, s.split())
                if why:
                    cfg.unknown.append((lineno, s, why))
                continue
            if s.split()[:2] == te_mod.HIERARCHY.split() or \
                    s.split()[:3] == ["no"] + te_mod.HIERARCHY.split():
                # `mpls traffic-eng` (#740), by the prompt's rule.
                why = te_mod.stage(cfg.te, s.split())
                if why:
                    cfg.unknown.append((lineno, s, why))
                continue
            if s.split()[:1] == [seg_mod.HIERARCHY] or \
                    s.split()[:2] == ["no", seg_mod.HIERARCHY]:
                # `segment` (#758), by the prompt's rule.
                why = seg_mod.stage(cfg.segments, s.split())
                if why:
                    cfg.unknown.append((lineno, s, why))
                continue
            if s.split()[:1] == [fs_mod.HIERARCHY] or \
                    s.split()[:2] == ["no", fs_mod.HIERARCHY]:
                # `flowspec` (#730), by the prompt's rule.
                why = fs_mod.stage(cfg.flowspec, s.split())
                if why:
                    cfg.unknown.append((lineno, s, why))
                continue
            if s.split()[:1] == [steering_mod.HIERARCHY] or \
                    s.split()[:2] == ["no", steering_mod.HIERARCHY]:
                # The `traffic-steering` block (#642), by the prompt's rule.
                why = steering_mod.stage(cfg.steering, s.split())
                if why:
                    cfg.unknown.append((lineno, s, why))
                continue
            # An interface's own `pppoe ...` (#643) is the PPPoE client's,
            # read with the interface's statements below - not the BNG's.
            in_iface = iface is not None and line.startswith(" ")
            if s.startswith(f"{pppoe_mod.PPPOE_HIERARCHY} radius ") \
                    and not in_iface:
                # 0.154.0's RADIUS, inside `pppoe` (#597): the same
                # statement under `aaa radius` now (#607), secret and all.
                # Read, never refused - a box replays its file at boot where
                # nobody is told anything, and a refusal there is a box with
                # no subscribers.
                now = aaa_mod.migrate_pppoe(cfg.aaa, s.split()[1:])
                if now:
                    cfg.moved.append((lineno, s, now))
                else:
                    cfg.unknown.append((lineno, s, "not a statement 0.154.0 "
                                        "wrote: " + aaa_mod.MOVED_SAYS))
                continue
            if (s.startswith(f"{pppoe_mod.PPPOE_HIERARCHY} ") or
                    s.startswith(f"no {pppoe_mod.PPPOE_HIERARCHY}")) \
                    and not in_iface:
                # The `pppoe` block (#597), by the prompt's rule.
                why = pppoe_mod.stage(cfg.pppoe, s.split())
                if why:
                    cfg.unknown.append((lineno, s, why))
                continue
            if s.startswith(f"{LOGGING_LEVEL} ") or \
                    s.startswith(f"no {LOGGING_LEVEL} "):
                # `system` > `logging` (#588 phase 3), by the prompt's rule.
                why = stage_logging(cfg.logging_hosts, s.split())
                if why:
                    cfg.unknown.append((lineno, s, why))
                continue
            _lvl = s.split()[1] if s.startswith("no ") and len(s.split()) > 1 \
                else s.split()[0]
            if _lvl in SYSTEM_SETTINGS:
                w = s.split()
                keys, error = SYSTEM_SETTINGS[_lvl]
                held = getattr(cfg, _lvl)
                if w[0] == "no":
                    if len(w) == 3 and w[2] in keys:
                        held.pop(w[2], None)
                    else:
                        cfg.unknown.append((lineno, s, error("", "")))
                    continue
                why = (error(w[1], w[2]) if len(w) == 3
                       else error(w[1] if len(w) > 1 else "", ""))
                if why:
                    cfg.unknown.append((lineno, s, why))
                else:
                    held[w[1]] = w[2]
                continue
            if s.startswith("dataplane management"):
                # DROPPED, NOT REFUSED (#385). This VTY wrote this line on a
                # one-card box from 0.74.x to 0.76.1, so saved files carry it,
                # and prisma-routing.service replays the saved file at every
                # boot. Whatever shape the line has, the box no longer reads
                # it: the way back is computed off the live card on the boot
                # that claims it. Refusing the file over it would be a box
                # coming up with no configuration, read by nobody, over a line
                # that was already doing nothing.
                cfg.dropped.append(
                    (lineno, s, "dataplane management is no longer a "
                                "statement: the box computes the way back "
                                "for itself on the boot that claims the "
                                "card, so this line is dropped and the next "
                                "'save' writes the file without it"))
                continue
            if s.startswith("dataplane"):
                w = s.split()
                # Shape only. WHETHER the box has this card, and whether it is
                # the one carrying the default route, is not decided here: a
                # file is parsed where no box can be asked - `prismash --load`
                # runs before anything has been reached - and a parser that
                # answered those questions would answer them wrongly. The
                # Shell checks them where the box is in reach, which is at the
                # prompt and again at commit.
                if w[1:2] != ["interface"] or len(w) != 3:
                    cfg.unknown.append(
                        (lineno, s, "expected: dataplane interface <name>"))
                else:
                    cfg.dataplane_if = w[2]
                continue
            if s.startswith("user "):
                w = s.split()
                if len(w) < 2:
                    cfg.unknown.append((lineno, s, "a user needs a name"))
                    continue
                why = text_error("user", w[1])
                if why:
                    cfg.unknown.append((lineno, s, text_why(why)))
                    continue
                user = User(w[1])
                cfg.users[user.name] = user
                pool = iface = None
                continue
            if user is not None and line.startswith(" "):
                why = cfg._user_line(user, s)
                if why:
                    cfg.unknown.append((lineno, s, why))
                if s == "exit":
                    user = None
                continue
            if s.startswith("cgnat pool") or s.startswith(
                    f"{NAT64_LEVEL} pool"):
                w = s.split()
                if len(w) < 3:
                    cfg.unknown.append((lineno, s, "a pool needs a name"))
                    continue
                why = text_error("cgnat pool", w[2])
                if why:
                    cfg.unknown.append((lineno, s, text_why(why)))
                    continue
                # ONE NAMESPACE FOR BOTH LEVELS (#572): the dataplane holds
                # one pool table keyed by name (bpa_pool_add_del), and the
                # log, the trail and `clear` name a pool by it. A name under
                # both levels would be two pools the dataplane cannot tell
                # apart, so the second is refused.
                held = cfg.pools.get(w[2])
                if held is not None and held.level != w[0]:
                    cfg.unknown.append(
                        (lineno, s, f"pool '{w[2]}' is already a pool under "
                                    f"'{held.level}'; one name, one pool"))
                    # Its body is read into a pool nothing keeps, so the
                    # refusal is one line and not one per statement.
                    pool = Pool(w[2], w[0])
                    continue
                pool = Pool(w[2], w[0])
                cfg.pools[pool.name] = pool
                pool_at[pool.name] = lineno
            elif pool is not None and line.startswith(" "):
                why = cfg._pool_line(pool, s, dataplane)
                if why:
                    cfg.unknown.append((lineno, s, why))
                if s == "exit":
                    pool = None
            elif s.startswith("cgnat interface "):
                w = s.split()
                if len(w) < 4:
                    cfg.unknown.append(
                        (lineno, s, "expected: cgnat interface <name> "
                                    "<inside|outside>"))
                elif w[3] not in ("inside", "outside"):
                    cfg.unknown.append(
                        (lineno, s, f"'{w[3]}': expected inside or outside"))
                else:
                    cfg.interfaces[w[2]] = w[3]
            elif s.startswith("no interface "):
                # Removing a sub-interface removes everything on it: the
                # interface is going away, and leaving its address or MTU
                # behind would describe a port that does not exist.
                gone = s.split()[2]
                cfg.forget_interface(gone)
                cfg.vlans.pop(gone, None)
                cfg.loopbacks.discard(gone)
                cfg.bundles.pop(gone, None)
                cfg.tunnels.pop(gone, None)
            elif s.startswith("interface "):
                iface = s.split()[1]
                headers.append(iface)
                # A loopback is created by being named, the way a
                # sub-interface is: there is nothing else on the box to
                # create it from. `loop<n>` is VPP's own spelling, so the
                # configuration and `show interface` agree about what the
                # thing is called.
                if _is_loopback(iface):
                    cfg.loopbacks.add(iface)
                if _is_bundle(iface):
                    cfg.bundles.setdefault(iface, new_bundle())
                if _is_tunnel(iface):
                    cfg.tunnels.setdefault(iface, new_tunnel())
            elif iface is not None and line.startswith(" "):
                w = s.split()
                _bw = w[1:] if w[:1] == ["no"] else w
                if s == "exit":
                    iface = None
                elif _bw[:1] and _bw[0] in ("member", "lacp", "load-balance"):
                    # A bundle's own statements (#455); on any other
                    # interface they are refused rather than dropped.
                    if not _is_bundle(iface):
                        cfg.unknown.append(
                            (lineno, s, "only an ae<n> bundle takes members, "
                                        "lacp and load-balance"))
                    else:
                        why = bundle_statement(
                            cfg.bundles.setdefault(iface, new_bundle()), w)
                        if why:
                            cfg.unknown.append((lineno, s, why))
                elif _bw[:1] == ["tunnel"]:
                    # A tunnel's own statements (#626), refused on any other
                    # interface for the reason a bundle's are.
                    if not _is_tunnel(iface):
                        cfg.unknown.append(
                            (lineno, s, "only a tun<n> tunnel takes tunnel "
                                        "statements"))
                    else:
                        why = tunnel_statement(
                            cfg.tunnels.setdefault(iface, new_tunnel()), w)
                        if why:
                            cfg.unknown.append((lineno, s, why))
                elif _bw[:1] == ["quality"]:
                    # A tunnel's path quality (#630), refused on any other
                    # interface for the reason a tunnel's statements are.
                    import quality as quality_mod
                    if not _is_tunnel(iface):
                        cfg.unknown.append(
                            (lineno, s, "only a tun<n> tunnel takes quality "
                                        "statements"))
                    else:
                        why = quality_mod.quality_statement(
                            cfg.quality.setdefault(
                                iface, quality_mod.new_quality()),
                            _bw, neg=w[:1] == ["no"])
                        if why:
                            cfg.unknown.append((lineno, s, why))
                        if not quality_mod.said(cfg.quality[iface]):
                            cfg.quality.pop(iface, None)
                elif w[0] == "tcp-mss" and len(w) == 2:
                    why = tcp_mss_error(w[1])
                    if why:
                        cfg.unknown.append((lineno, s, why))
                    else:
                        cfg.tcp_mss[iface] = int(w[1])
                elif s == "no tcp-mss":
                    cfg.tcp_mss.pop(iface, None)
                elif w[0] == "mtu" and len(w) > 1 and is_number(w[1]):
                    # BOUNDED HERE TOO, unlike a pool's numbers, and the
                    # difference is which reader this is. A pool's are read
                    # back out of the dataplane through _pool_line, so a
                    # bound there refuses a running box's own facts (#357).
                    # An interface's MTU never comes through this function:
                    # `running_config` fills `cfg.mtus` from `device_mtus()`
                    # directly. So this parser sees only a saved file, and a
                    # file is a request like anything an operator types.
                    # NOT BOUNDED HERE, and #417 had this wrong. The
                    # argument then was that `running_config` fills
                    # `cfg.mtus` from `device_mtus()` directly, so this
                    # parser only ever sees a saved file - and a file is a
                    # request. The second half does not follow: a saved file
                    # is WRITTEN FROM the readback, so it carries facts. An
                    # MTU outside the range the prompt offers, on a box that
                    # really has one, would be written by `save` and refuse
                    # the whole file at the next boot (#419).
                    cfg.mtus[iface] = int(w[1])
                elif w[0] == "linux-name" and len(w) > 1:
                    # Refused here rather than at commit, because the message
                    # an operator gets from the dataplane for this is a bare
                    # retval. The limit and the sentence are
                    # linux_ifname_error()'s, not a second copy.
                    why = linux_ifname_error(w[1])
                    if why:
                        cfg.unknown.append((lineno, s, why))
                    else:
                        cfg.linux_names[iface] = w[1]
                elif s == "no linux-name":
                    cfg.linux_names.pop(iface, None)
                elif w[0] == "cgnat":
                    # The interface's CGNAT role, where it now lives (#465).
                    # The form under `nat cgnat` is still read below, so a
                    # file saved by an older box keeps its CGNAT; the next
                    # save writes it here.
                    if len(w) != 2 or w[1] not in ("inside", "outside"):
                        cfg.unknown.append(
                            (lineno, s, "expected: cgnat <inside|outside>"))
                    else:
                        cfg.interfaces[iface] = w[1]
                elif s == "no cgnat":
                    cfg.interfaces.pop(iface, None)
                elif w[0] == "mac-address" and len(w) > 1:
                    why = mac_error(w[1], request=False)
                    if why:
                        cfg.unknown.append((lineno, s, mac_why(why)))
                    else:
                        cfg.macs[iface] = mac_normal(w[1])
                elif s == "no mac-address":
                    cfg.macs.pop(iface, None)
                elif s == "ipv6 nd suppress-ra":
                    # The default. Accepted because an operator may write it
                    # to say so out loud, and because a configuration saved
                    # from an older box carries it.
                    cfg.ra_enabled.discard(iface)
                elif s == "no ipv6 nd suppress-ra":
                    cfg.ra_enabled.add(iface)
                elif w[:3] == ["ipv6", "nd", "nat64"]:
                    why, p = pref64_value(w[3:])
                    if why:
                        cfg.unknown.append((lineno, s, why[0]))
                    else:
                        cfg.pref64[iface] = pref64_sorted(
                            cfg.pref64.get(iface, []) + [p])
                elif w[:4] == ["no", "ipv6", "nd", "nat64"]:
                    pref64_remove(cfg.pref64, iface, w[4:])
                elif w[0] == "vrf" and len(w) > 1 and is_number(w[1]):
                    # Bounded here for the reason `mtu` above is: an
                    # interface's VRF is filled from `device_vrfs()` and not
                    # from this parser, so a file is the only thing it reads.
                    # Not bounded here either, for the reason above.
                    if int(w[1]):
                        cfg.vrfs[iface] = int(w[1])
                    else:
                        cfg.vrfs.pop(iface, None)
                elif s == "no vrf":
                    cfg.vrfs.pop(iface, None)
                elif w[0] == "vlan" and len(w) > 1 and is_number(w[1]):
                    # The tag is bounded HERE as well as at the prompt. A file
                    # is the other way a statement arrives, and a range checked
                    # only where it is typed is a range an operator gets past
                    # by saving the line and loading it back - which is the
                    # defect the `forward` comment in do_pool warns about, one
                    # statement meaning two different things depending on how
                    # it got here.
                    why = vlan_tag_error(w[1])
                    if why:
                        cfg.unknown.append((lineno, s, why))
                        continue
                    tag = {"outer": int(w[1]), "inner": None}
                    if len(w) >= 4 and w[2] == "inner" and is_number(w[3]):
                        why = vlan_tag_error(w[3], "inner")
                        if why:
                            cfg.unknown.append((lineno, s, why))
                            continue
                        tag["inner"] = int(w[3])
                    elif len(w) != 2:
                        cfg.unknown.append(
                            (lineno, s, "expected: vlan <id> [inner <id>]"))
                        continue
                    if "." not in iface:
                        cfg.unknown.append(
                            (lineno, s, f"'{iface}' is not a sub-interface; "
                                        "a VLAN tag belongs to one, named "
                                        "<parent>.<n>"))
                    else:
                        cfg.vlans[iface] = tag
                elif is_pppoe_client_statement(w):
                    # #643: the prompt's reader too (Shell.do_config).
                    why = pppoe_client_statement(cfg.pppoe_client, iface, w)
                    if why:
                        cfg.unknown.append((lineno, s, why))
                elif is_dhcp_statement(w):
                    # #631: the prompt's reader too (Shell.do_config).
                    why = dhcp_statement(cfg.dhcp, iface, w)
                    if why:
                        cfg.unknown.append((lineno, s, why))
                elif w[0] in ("ipv4", "ipv6") and w[1:2] == ["address"] \
                        and len(w) > 2:
                    why = _address_family_error(w[0], w[2])
                    if why:
                        cfg.unknown.append((lineno, s, why))
                    else:
                        cfg.addresses.setdefault(iface, [])
                        if w[2] not in cfg.addresses[iface]:
                            cfg.addresses[iface].append(w[2])
                elif w[:2] in (["no", "ipv4"], ["no", "ipv6"]) \
                        and w[2:3] == ["address"] and len(w) > 3:
                    if iface in cfg.addresses and w[3] in cfg.addresses[iface]:
                        cfg.addresses[iface].remove(w[3])
                elif w[0] == "description" and len(w) > 1:
                    # Everything after the keyword, spaces included. Splitting
                    # on words would turn "uplink para o transito" into
                    # "uplink" and lose the rest without saying so.
                    text = s.split(None, 1)[1]
                    why = text_error("description", text,
                                     request=False)
                    if why:
                        cfg.unknown.append((lineno, s, text_why(why)))
                    else:
                        cfg.descriptions[iface] = text
                elif s == "no description":
                    cfg.descriptions.pop(iface, None)
                elif s == "shutdown":
                    cfg.admin_down.add(iface)
                elif s == "no shutdown":
                    cfg.admin_down.discard(iface)
                elif s == "mpls":
                    cfg.mpls.add(iface)
                elif s == "no mpls":
                    cfg.mpls.discard(iface)
                elif w[0] == "vrrp":
                    why = vrrp_statement(cfg.vrrp, iface, w)
                    if why:
                        cfg.unknown.append((lineno, s, vrrp_why(why)))
                elif w[:1] == ["no"] and w[1:2] == ["vrrp"]:
                    why = vrrp_remove(cfg.vrrp, iface, w[1:])
                    if why:
                        cfg.unknown.append((lineno, s, vrrp_why(why)))
                elif w[0] == "urpf" and len(w) > 1:
                    if w[1] not in URPF_MODES:
                        cfg.unknown.append(
                            (lineno, s, f"urpf '{w[1]}': expected one of "
                                        + ", ".join(URPF_MODES)))
                    elif w[1] == "off":
                        cfg.urpf.pop(iface, None)
                    else:
                        cfg.urpf[iface] = w[1]
                else:
                    # AND A SAVED FILE GOES ON REFUSING AN ABBREVIATION,
                    # which the prompt now resolves (#393). Decided rather
                    # than left to fall out: this branch is what a hand-edited
                    # file meets, and it is the only case, because `save`
                    # writes what the candidate holds and the candidate has
                    # held nothing but full spellings since the resolution
                    # moved in front of the handlers.
                    #
                    # Two reasons, and the second is the one that settles it.
                    # A file is read by `prismash --load` at every boot, on a
                    # machine nobody is watching, where there is no operator
                    # to be told that a word began two statements - so a
                    # resolution there is a guess made at the one moment
                    # nothing can correct it. And a file is the box's record
                    # of its own configuration: `shut` resolving today
                    # because one statement begins with those letters would
                    # mean something else the day a second one is added, so a
                    # file that has not changed would come back a different
                    # configuration. Refusing keeps its meaning fixed, and
                    # the sentence below already names the full spellings a
                    # hand-editor should write.
                    cfg.unknown.append(
                        (lineno, s, "an interface understands 'description "
                                    "<text>', 'shutdown', 'mtu <n>', "
                                    "'urpf <strict|loose|off>' and "
                                    "'" + VRRP_USAGE + "'"))
            elif s.split()[:2] == ["cgnat", "memory"]:
                w = s.split()
                if len(w) == 3 and is_number(w[2]) \
                        and 1 <= int(w[2]) <= CGNAT_MEMORY_MAX_GB:
                    cfg.cgnat_memory_gb = int(w[2])
                else:
                    cfg.unknown.append(
                        (lineno, s, f"expected: memory <GB>, whole GB from 1 "
                                    f"to {CGNAT_MEMORY_MAX_GB}"))
            elif s.startswith("policy-options "):
                _, why = policy_mod.parse([s])
                if why:
                    cfg.unknown.append((lineno, s, why[0][1]))
                else:
                    cfg.policy.append(s)
            elif s.startswith("cgnat "):
                cfg.globals.append(s)
            else:
                cfg.unknown.append((lineno, s, "not a CGNAT statement"))
        # `router static` back into the top-level `ip route` statements FRR
        # takes. Done after the loop rather than in it, because the block is
        # only recognisable as one from its own `exit`.
        #
        # A prefix-list entry's description comes off the line FRR is handed
        # first, into the box's own keeping (#589). Line for line - a refused
        # description leaves its entry behind, and the line is named - so the
        # indices `refused` counts in below still match the file's.
        for idx, line in enumerate(cfg.routing):
            entry, text, why = split_list_description(line)
            if why:
                cfg.unknown.append((routing_lines[idx], line.strip(),
                                    text_why(why)))
            elif text:
                cfg.list_descriptions[list_entry_key(entry)] = text
            cfg.routing[idx] = entry
        refused = []
        cfg.routing = ungroup_static(cfg.routing, cfg.static_descriptions,
                                     refused)
        for idx, text, why in refused:
            cfg.unknown.append((routing_lines[idx], text, why))
        # NOT dropping linux_cp TAPs here. A file is parsed with no dataplane
        # in reach - `prismash --load` runs before anything asks VPP anything -
        # so this is the one place that cannot tell a pair's TAP from a TAP an
        # operator made. Shell.load does it, where the box can be asked.
        #
        # A BLOCK WITH NOTHING ELSE IN IT IS THE SAME-NAME PAIR (#461). The
        # Linux end of an interface takes the interface's own name, and that
        # name is not written - it is what `linux-name <the same name>` said,
        # and the maintainer called the line useless. The block stays, so the
        # interface does, and reading it back gives the pair its name again:
        # without this a card whose only statement was its pair would drop
        # out of the file at the next save and lose the pair at the commit
        # after.
        #
        # DECLARED, NOT PAIRED, and that difference was measured: a pair
        # invented here is one a commit insists on, and lab/bypass.sh's pg-1
        # - an interface VPP will not pair - then failed every commit. The
        # block is kept; whether it gets a pair is Shell.pair_cards()'s to
        # decide, where the box can be asked.
        #
        # The union is taken ONCE. Rebuilt per header it made a parse
        # quadratic in the interfaces: 5,000 took 8 s and appliance/
        # test_tune.py's 20,000 took 2 min 44 s, in the tuner at boot.
        named = cfg.interface_names()
        cfg.declared.update(i for i in headers if i not in named)
        # The plugin knows one `cgnat pool` for both families (#572): what it
        # answers is NAT64 by its inside, and is written under `nat64` like
        # the candidate it is compared with.
        if dataplane:
            for p in cfg.pools.values():
                if p.is_nat64:
                    p.level = NAT64_LEVEL
                # A side given by a prefix-list is read back as the list's
                # name AND the prefixes the dataplane was handed (#589). Those
                # are what the list resolved to, not prefixes anybody typed:
                # left in `inside`, the next commit would find the pool with
                # both on one side and refuse it.
                if p.inside_list:
                    p.list_inside, p.inside = p.inside, []
                if p.outside_list:
                    p.list_outside, p.outside = p.outside, []
        else:
            # A FILE IN THE OLD FORM IS REFUSED (#572), as #446 refused the
            # one-line form: the maintainer chose no automatic move on
            # 2026-10-05. Every level refusal nat64_fits() makes is one the
            # file is refused for at load, with the same words.
            for p in cfg.pools.values():
                why = p.nat64_fits()
                if why and why[0].endswith(("NAT64 is not written under "
                                            "'cgnat'",
                                            "an IPv4 inside is not NAT64")):
                    cfg.unknown.append((pool_at.get(p.name, 0),
                                        f"{p.level} pool {p.name}",
                                        f"{why[0]}: {why[1]}"))
        return cfg

    @staticmethod
    def _user_line(user: User, s: str):
        """One line of a user block. Returns None, or why it was refused."""
        w = s.split(None, 1)
        if not w:
            return None
        if w[0] == "ssh-key" and len(w) > 1:
            # Not parsed further on purpose: an authorized_keys line has
            # options, comments and key types this VTY has no business
            # having an opinion about. sshd is the thing that validates it.
            user.keys.append(w[1].strip())
        elif w[0] == "password" and len(w) > 1:
            h = w[1].strip()
            # A crypt(3) hash, never a plaintext password. Storing plaintext
            # in /etc/shadow does not fail loudly - it produces an account
            # whose password simply never matches.
            if not h.startswith("$") or h.count("$") < 3:
                return ("password: expected a crypt hash such as "
                        "$y$... or $6$... (openssl passwd -6), not a plaintext "
                        "password")
            user.password = h
        elif w[0] == "role" and len(w) > 1:
            role = w[1].strip()
            why = validate_role(user.name, role)
            if why:
                # Joined, because an `unknown` entry is one line of prose. The
                # rows exist for the prompt, where they are wrapped (#355).
                return ": ".join(why)
            user.role = role
        elif w[0] == "operator" and len(w) == 1:
            why = validate_operator(user.name)
            if why:
                return ": ".join(why)
            user.operator = True
        elif w[0] == "exit":
            pass
        else:
            return f"'{s}' is not something a user block understands"
        return None

    @staticmethod
    def _pool_line(pool: Pool, s: str, dataplane: bool = False):
        """
        Apply one line of a pool block. Returns None, or why it was refused.

        Every branch that does not match falls through to a refusal. It used to
        fall through to nothing at all: `filter`, `max-blocks`, the per-pool
        timeouts and the ALG switches were accepted at the prompt, accepted at
        commit, and never reached the dataplane - four merged features that did
        not exist through the interface an operator actually uses (issue #47).
        """
        w = s.split()
        if not w:
            return None
        side = POOL_PREFIX_WORDS.get(w[0])
        if side and len(w) > 1:
            # An IPv6 inside is a NAT64 pool (#485); an outside is IPv4 always.
            if side == "inside" and ":" in w[1]:
                why = prefix6_error(f"prefix-{side}", w[1])
            else:
                why = prefix_error(f"prefix-{side}", w[1])
            if why:
                return prefix_why(why)
            (pool.inside if side == "inside" else pool.outside).append(
                canonical_prefix(w[1]))
        elif w[0] in POOL_LIST_WORDS and len(w) == 2:
            # A name, and only its length and its characters are this line's
            # to judge (#589): whether the list exists, and what it holds, is
            # the routing half's, asked of the finished candidate at commit -
            # the list may be typed after the pool.
            why = text_error("prefix-list", w[1])
            if why:
                return text_why(why)
            if POOL_LIST_WORDS[w[0]] == "inside":
                pool.inside_list = w[1]
            else:
                pool.outside_list = w[1]
        elif w[0] in ("untranslated", "outside-excluded") and len(w) > 1 \
                and dataplane:
            # What the dataplane holds of a list it was given (#589), read
            # back as the fact it is. Never a statement: typed, or in a file,
            # it is refused below like any other word - it is what a
            # prefix-list resolved to, and only the list may say it.
            (pool.untranslated if w[0] == "untranslated"
             else pool.outside_excluded).append(w[1])
        elif w[0] == "subscriber-length" and len(w) > 1:
            why = Pool.check_number("subscriber-length", w[1])
            if why:
                return why
            pool.subscriber_length = int(w[1])
        elif w[0] == "nat64-prefix" and len(w) > 1:
            why = nat64_prefix_error(w[1])
            if why:
                return prefix_why(why)
            pool.nat64_prefix = canonical_prefix(w[1])
        elif w[0] == "block-size" and len(w) > 1:
            # NOT BOUNDED HERE, and that is the whole of #357. This function
            # is the reader for THREE things: a statement typed at the prompt,
            # a saved file, and the configuration read back out of the running
            # dataplane by `show bpa config`. The first is a request and the
            # last two are facts.
            #
            # The bound was added here with #352 and it broke the third: a
            # pool built with `block-size 4` - which the dataplane accepts and
            # builds, and lab/detreserve.sh uses to keep a block cheap - came
            # back unmodellable, so `running_config()` said "committing would
            # REMOVE it" and `commit` then refused every change on that box.
            # An operator with a small block could no longer configure
            # anything at all.
            #
            # The request is bounded where the request is made:
            # Shell.pool_range() in do_pool, which is what an operator types
            # at and the only place a number can still be argued with.
            why = Pool.check_number("block-size", w[1])
            if why:
                return why
            pool.block_size = w[1]
        elif w[0] == "ports" and len(w) > 2:
            # Both halves, each named, for the reason check_range's `what`
            # exists: one statement carrying two numbers has to say WHICH of
            # them was not one.
            for value, half in ((w[1], "min"), (w[2], "max")):
                why = Pool.check_number("ports", value, half)
                if why:
                    return why
            pool.ports = f"{w[1]} {w[2]}"
        elif w[0] == "policy" and len(w) > 1:
            if w[1] not in ("interleaved", "blocked"):
                return f"policy '{w[1]}': expected interleaved or blocked"
            pool.policy = w[1]
        elif w[0] in ("vrf", "outside-vrf") and len(w) > 1:
            # A pool's VRF reaches `int()` in api_args, not here, so an
            # unguarded word crashed the COMMIT rather than the parse - one
            # step further from the operator than the seven below, and the
            # same defect.
            why = Pool.check_number(w[0], w[1])
            if why:
                return why
            if w[0] == "vrf":
                pool.vrf = w[1]
            else:
                pool.outside_vrf = w[1]
        elif w[0] == "mode" and len(w) > 1:
            if w[1] in Pool.MODE_WORDS:
                pool.mode = Pool.MODE_WORDS[w[1]]
            elif w[1] == "dynamic":
                # The word of every file saved before #573, and the one the
                # dataplane's own `show bpa config` still prints. Read, and
                # remembered, so that a FILE that says it is migrated - said
                # and saved by Shell.load - rather than refused: 10.95.200.198
                # carries one, and a box upgraded to this release must come
                # up with its pools. The prompt refuses the word (Shell).
                pool.mode = "dynamic"
                pool._mode_was_dynamic = True
            else:
                return f"mode '{w[1]}': expected deterministic or bpa"
        elif w[0] == "timeout" and len(w) > 2:
            if w[1] not in Pool.TIMEOUTS:
                return (f"timeout '{w[1]}': expected one of "
                        + ", ".join(Pool.TIMEOUTS))
            why = Pool.check_number("timeout", w[2], w[1])
            if why:
                return why
            pool.timeouts[w[1]] = int(w[2])
        elif w[0] == "max-blocks" and len(w) > 1:
            # The TOP as well as the bottom, and the top is where this was
            # wrong: `max-blocks 256` was taken here, written to the file,
            # sent to a u8 field and arrived as 1 (#351).
            why = Pool.check_number("max-blocks", w[1])
            if why:
                return why
            pool.max_blocks = int(w[1])
        elif w[0] == "initial-allocation" and len(w) > 1:
            why = Pool.check_number("initial-allocation", w[1])
            if why:
                return why
            pool.initial_ports = int(w[1])
        elif w[0] == "initial-blocks" and len(w) > 1:
            # The plugin's word, which `show bpa config` prints: read back
            # into ports against the block size it printed above it (#462).
            why = Pool.check_number("initial-blocks", w[1])
            if why:
                return why
            pool.initial_ports = int(w[1]) * int(pool.block_size)
        elif w[0] == "block-stride" and len(w) > 1:
            why = Pool.check_number("block-stride", w[1])
            if why:
                return why
            pool.block_stride = int(w[1])
        elif w[0] == "reserve" and len(w) > 1:
            why = Pool.check_number("reserve", w[1])
            if why:
                return why
            pool.block_reserve = int(w[1])
        elif w[0] == "bypass" and len(w) > 2:
            if w[1] not in ("source", "destination"):
                return f"bypass '{w[1]}': expected source or destination"
            why = prefix_error(f"bypass {w[1]}", w[2])
            if why:
                return prefix_why(why)
            lst = pool.bypass_dst if w[1] == "destination" else pool.bypass_src
            if w[2] not in lst:
                lst.append(w[2])
        elif w[0] == "utilisation-alarm" and len(w) > 1:
            # Through Pool.RANGES like the rest, and the sentence changed with
            # it: "between 1 and 100" spelled out in words the two numbers `?`
            # quotes as `<1-100>`, so an operator comparing the screen to the
            # hint was comparing two spellings of one range - and nothing
            # could compare them either (#351).
            why = Pool.check_number("utilisation-alarm", w[1])
            if why:
                return why
            pool.util_alarm = int(w[1])
        elif w[0] in ("max-sessions", "max-session-rate") and len(w) > 1:
            why = Pool.check_number(w[0], w[1])
            if why:
                return why
            if w[0] == "max-sessions":
                pool.max_sessions = int(w[1])
            else:
                pool.max_rate = int(w[1])
        elif w[0] == "tcp-mss" and len(w) > 1:
            why = Pool.check_mss(w[1])
            if why:
                return why
            pool.tcp_mss = w[1]
        elif w[0] == "filter" and len(w) > 1:
            if w[1] not in Pool.FILTERS:
                return (f"filter '{w[1]}': expected one of "
                        + ", ".join(Pool.FILTERS))
            pool.filter = w[1]
        elif w[0] == "alg" and len(w) > 2:
            if w[1] not in Pool.ALG_BITS:
                return (f"alg '{w[1]}': expected one of "
                        + ", ".join(Pool.ALG_BITS))
            if w[2] not in ("on", "off", "enable", "disable"):
                return f"alg {w[1]} '{w[2]}': expected on or off"
            pool.algs[w[1]] = w[2] in ("on", "enable")
        elif w[0] == "forward":
            # forward <tcp|udp> <public-port> to <private-ip> <private-port>
            if len(w) != 6 or w[3] != "to":
                return ("forward: expected 'forward <tcp|udp> <public-port> "
                        "to <private-ip> <private-port>'")
            if w[1] not in Pool.FWD_PROTOS:
                return (f"forward '{w[1]}': expected one of "
                        + ", ".join(Pool.FWD_PROTOS))
            for p in (w[2], w[5]):
                if not is_number(p) or not 1 <= int(p) <= 65535:
                    return f"forward: '{p}' is not a port"
            # The device decides whether the address is a subscriber of this
            # pool and whether the port is in its block; it is the only thing
            # that knows the pool arithmetic. Refusing a malformed address
            # here is not that check - it is the one the device would report
            # as a parse error a commit later.
            # Either family: a NAT64 pool's forward names an IPv6 host
            # (#485), written in RFC 5952's form because that is how the
            # dataplane prints it back. Whether the family is the POOL's is
            # asked of the finished pool, Pool.nat64_fits(): the forward may
            # be typed before prefix-inside.
            if ":" in w[4]:
                try:
                    w[4] = str(ipaddress.IPv6Address(w[4]))
                except ValueError:
                    return f"forward: '{w[4]}' is not an IPv6 address"
            else:
                octets = w[4].split(".")
                if len(octets) != 4 or not all(
                        is_number(o) and int(o) < 256 for o in octets):
                    return f"forward: '{w[4]}' is not an IPv4 address"
            # Refused rather than deduplicated. Silently dropping the second
            # line leaves a configuration whose text does not round-trip, and
            # the device refuses it for the same reason: one public socket
            # serves one subscriber socket.
            #
            # The socket is the public ADDRESS and the port, and the address
            # is the subscriber's own - which only the device can work out.
            # So what is refused here is the same port for the same
            # subscriber, which is a collision whatever the arithmetic says.
            # The same port for a DIFFERENT subscriber is left to the device:
            # on a pool with several public addresses those are two sockets,
            # and refusing them here made a port sellable once per pool
            # instead of once per address (issue #214).
            if any(f[0] == w[1] and f[1] == int(w[2]) and f[2] == w[4]
                   for f in pool.forwards):
                return (f"forward {w[1]} {w[2]}: this pool already forwards "
                        f"that port for {w[4]}")
            pool.forwards.append((w[1], int(w[2]), w[4], int(w[5])))
        elif w[0] == "exit":
            pass
        else:
            return f"'{s}' is not something a pool understands"
        return None

    # ------------------------------------------------------------ diff

    def compare(self, other: "Config") -> str:
        """
        Unified diff from `self` (running) to `other` (candidate).

        With what each pool's prefix-lists resolve to (#589): a list edited
        in the routing half changes no line of the pools that use it, and
        `show | compare` MUST show those pools too. The candidate is resolved
        on a copy, against its own lists; the running side is what the
        dataplane holds, resolved only when nothing has been - a file read
        with no dataplane behind it.
        """
        sides = []
        for cfg in (self, other):
            if any((p.inside_list and not p.list_inside)
                   or (p.outside_list and not p.list_outside)
                   for p in cfg.pools.values()) or cfg is other:
                cfg = copy.deepcopy(cfg)
                cfg.resolve_pool_lists()
            sides.append(cfg.text(effective=True))
        a = sides[0].splitlines(keepends=True)
        b = sides[1].splitlines(keepends=True)
        d = list(difflib.unified_diff(a, b, fromfile="running", tofile="candidate",
                                      n=1))
        return "".join(d)

    def is_same(self, other: "Config") -> bool:
        return self.text() == other.text()

    # -------------------------------------------------- mapping equality

    def mapping_lines(self) -> list[str]:
        """
        Every line two boxes must agree on, and no line they need not.

        DERIVED, not listed. The text is `Pool.lines(in_place=False)`, which is
        already the product's own answer to "does this change re-map
        subscribers": `delta_to` rebuilds a pool exactly when that text moves,
        and `test/test_prismash_config.py` asserts field by field that the
        classification is right AND that every field a pool has is classified.
        A second table of "the fields two peers must agree on" would be a
        second copy of that decision, and the two would disagree the first time
        a field was added to one of them - which is the defect this repository
        keeps finding. There is ONE text and one digest over it, for the same
        reason.

        The pools in name order, each as `lines(in_place=False)`. Order is
        fixed here rather than taken from the file, because the same pools
        typed in a different order are the same mapping, and a digest that
        said otherwise would report a divergence on two boxes that map every
        subscriber identically - the refusal on a correct configuration is the
        harm, not the absence of one.
        """
        # A configuration read from a file - the peer's copy, above all -
        # names its prefix-lists and has not resolved them (#589): its
        # mapping is what they resolve to, against its own routing half, or
        # two boxes whose lists give the same addresses would read as two
        # mappings.
        cfg = self
        if any((p.inside_list and not p.list_inside)
               or (p.outside_list and not p.list_outside)
               for p in self.pools.values()):
            cfg = copy.deepcopy(self)
            cfg.resolve_pool_lists()
        out = []
        for _, pool in sorted(cfg.pools.items()):
            out += pool.lines(in_place=False)
        return out

    def mapping_fingerprint(self) -> str:
        """This box's whole mapping, as one digest. See `mapping_lines`."""
        return mapping_digest(self.mapping_lines())

    def mapping_diff_to(self, other: "Config") -> list[tuple[str, str, str]]:
        """
        Which pools the two boxes would map differently, and how.

        `(pool, here, there)` per finding, with `here` or `there` empty when
        only one box has the pool at all. An empty list means every subscriber
        lands on the same public address and port block on both boxes.

        WHY this is not `is_same`. `is_same` compares the whole configuration
        text, so it reports a divergence when the two boxes differ on a TCP
        clamp, an ALG or a session limit - settings the dataplane changes on a
        pool that is carrying traffic, which move no subscriber anywhere. A
        check built on it would fire on a pair that is correctly configured,
        and an operator who is warned about a pair that is fine learns to skip
        the warning that means their subscribers are about to move.

        And it is not a list of field names either. The fields compared are
        whatever `lines(in_place=False)` emits, which is the same text
        `delta_to` uses to decide a pool must be rebuilt - one decision, in one
        place.
        """
        findings = []
        for name in sorted(set(self.pools) | set(other.pools)):
            mine = self.pools.get(name)
            theirs = other.pools.get(name)
            # Named as the path to it in the file both boxes write (#446),
            # which is what an operator greps `show configuration` for.
            path = f"{NAT_HIERARCHY} / {CGNAT_LEVEL} / pool {name}"
            if mine is None:
                findings.append((name, "", path))
                continue
            if theirs is None:
                findings.append((name, path, ""))
                continue
            a = mine.lines(in_place=False)
            b = theirs.lines(in_place=False)
            if a == b:
                continue
            # The differing STATEMENTS, not the field names. A pool with two
            # `outside` prefixes has two lines with the same first word, and
            # naming the field would report "outside differs" while leaving
            # the operator to work out which prefix. Matched by first word so
            # that a changed value pairs with its opposite number instead of
            # appearing twice as an addition and a removal.
            seen = set()
            for line in a + b:
                key = line.split()[0] if line.split() else ""
                if key in seen:
                    continue
                seen.add(key)
                mine_rows = [l for l in a if l.split()[:1] == [key]]
                their_rows = [l for l in b if l.split()[:1] == [key]]
                if mine_rows == their_rows:
                    continue
                findings.append(
                    (name, "; ".join(l.strip() for l in mine_rows),
                     "; ".join(l.strip() for l in their_rows)))
        return findings

    # ------------------------------------------------------- prefix-lists

    def resolve_pool_lists(self) -> list:
        """
        Every pool that names a prefix-list given what the list says now, in
        this configuration's own routing half (#589), and the refusals: each
        a tuple of a verdict row and its prose, the shape err_prose prints.

        Resolved, not remembered: a list is edited where it is written, and a
        pool that kept what its list said at the last commit would be a pool
        a list change did not reach - which the issue requires it does. The
        sets land on the pool (list_inside, list_outside, untranslated,
        outside_excluded), so delta_to() rebuilds a pool whose mapping moved
        and re-sends the lists of one whose did not.

        A refused pool keeps the sets that could be worked out; the commit
        that asked is refused, so none of them reaches the dataplane.
        """
        out = []
        for name in sorted(self.pools):
            p = self.pools[name]
            n = f"pool '{name}'"
            for side, typed, listed in (("inside", p.inside, p.inside_list),
                                        ("outside", p.outside,
                                         p.outside_list)):
                if typed and listed:
                    out.append((f"{n}: prefix-{side} and prefix-list-{side} "
                                "both given",
                                f"a side is given by its prefixes or by its "
                                f"prefix-list, never both: remove "
                                f"'prefix-{side}' or 'prefix-list-{side} "
                                f"{listed}'"))
            # What a side no longer given by a list resolved to goes with
            # the list: otherwise a pool taken back to typed prefixes would
            # keep sending the old list's untranslated sources.
            if not p.inside_list:
                p.list_inside, p.untranslated = [], []
            if not p.outside_list:
                p.list_outside, p.outside_excluded = [], []
            if not (p.inside_list or p.outside_list) or p.is_nat64 \
                    or p.level == NAT64_LEVEL:
                continue
            spans = {}
            for side, listed in (("inside", p.inside_list),
                                 ("outside", p.outside_list)):
                if not listed:
                    continue
                entries = prefix_list_entries(self.routing, listed)
                if entries is None:
                    has = any(l.strip().split()[:3] == ["ip", "prefix-list",
                                                        listed]
                              for l in self.routing)
                    out.append((f"{n}: prefix-list-{side} {listed} "
                                + ("has no entry" if has
                                   else "does not exist"),
                                "the pool's addresses come from an 'ip "
                                "prefix-list' with at least one permit; "
                                "write it, or name another"))
                    continue
                permit, deny, cover, inert = prefix_list_spans(entries)
                for e in inert:
                    out.append((f"{n}: prefix-list {listed} "
                                f"{prefix_entry_text(e)} matches no address",
                                "a pool reads a list as addresses: an entry "
                                "covers its whole prefix, and with ge or le "
                                "an address counts as a /32, which this "
                                "entry's window leaves out. Where BGP or a "
                                "route-map uses the list, FRR's route rule "
                                "holds as before"))
                spans[side] = (permit, deny, cover)
            if "inside" in spans:
                permit, deny, _ = spans["inside"]
                p.list_inside = spans_as_prefixes(permit)
                p.untranslated = spans_as_prefixes(deny)
                if not permit:
                    out.append((f"{n}: prefix-list-inside {p.inside_list} "
                                "translates nothing",
                                "no address's first matching entry is a "
                                "permit; a source matching a deny leaves "
                                "untranslated, and one matching nothing is "
                                "not this pool's"))
            if "outside" in spans:
                permit, deny, cover = spans["outside"]
                p.list_outside = spans_as_prefixes(permit)
                taken = []
                for a, b in deny:
                    for c, d in cover:
                        if a <= d and c <= b:
                            taken.append((max(a, c), min(b, d)))
                p.outside_excluded = spans_as_prefixes(taken)
                if not permit:
                    out.append((f"{n}: prefix-list-outside "
                                f"{p.outside_list} leaves no public address",
                                "its denies take out every address its "
                                "permits give, and a pool translates to at "
                                "least one; remove a deny or add a permit"))
            for what, count in (
                    ("its inside and outside",
                     len(p.eff_inside) + len(p.eff_outside)),
                    ("what its lists leave out",
                     len(p.untranslated) + len(p.outside_excluded))):
                if count > POOL_MESSAGE_PREFIXES:
                    out.append((f"{n}: {what} take {count} prefixes",
                                f"the dataplane takes at most "
                                f"{POOL_MESSAGE_PREFIXES} in one message; "
                                "align the list's entries on fewer, larger "
                                "prefixes"))
        # An untranslated source another pool translates (#589). The
        # dataplane would translate it - a pool's inside is asked first, and
        # the untranslated sets only when no pool claims a source - so the
        # deny would say one thing and the box do another. Pools bound to two
        # different VRFs serve two tenants and may share addresses.
        for name in sorted(self.pools):
            p = self.pools[name]
            if not p.untranslated:
                continue
            mine = [ipaddress.IPv4Network(x) for x in p.untranslated]
            for other in sorted(self.pools):
                q = self.pools[other]
                if other == name or q.is_nat64 or (
                        p.vrf != "" and q.vrf != "" and p.vrf != q.vrf):
                    continue
                hit = next((f"{a}" for a in mine for b in q.eff_inside
                            if ":" not in b
                            and a.overlaps(ipaddress.IPv4Network(b))), None)
                if hit:
                    out.append((f"pool '{name}': prefix-list-inside "
                                f"{p.inside_list} denies {hit}",
                                f"a deny leaves a source untranslated, and "
                                f"pool '{other}' translates it; a source "
                                "is one pool's or untranslated, not both"))
        return out

    # ------------------------------------------------------------ delta

    def forget_interface(self, name: str):
        """
        Everything this configuration says ON interface `name`, taken out:
        what `no interface <name>` removes, less what the interface IS - its
        tag, or its being a loopback, a bundle or a tunnel - which the caller
        takes out or keeps. One list, so a statement added to an interface
        later is forgotten by both callers or by neither.
        """
        for d in (self.addresses, self.mtus, self.urpf, self.descriptions,
                  self.interfaces, self.linux_names, self.tcp_mss, self.macs,
                  self.vrfs, self.pref64, self.vrrp, self.dhcp,
                  self.quality, self.pppoe_client):
            d.pop(name, None)
        for st in (self.admin_down, self.mpls, self.ra_enabled, self.declared,
                   self.soft_pairs):
            st.discard(name)

    def tunnels_rebuilt(self, other: "Config") -> list:
        """
        The tunnels both configurations have whose mode, ends or underlay
        table differ (#626). The dataplane changes none of the four in place
        - ipip_add_tunnel and gre_tunnel_add_del take them at creation and
        have no update - so such a tunnel is deleted and created again.
        """
        # What the dataplane holds of each (#628): an IPsec statement
        # changed is strongSwan's configuration, not a rebuilt interface.
        return sorted(k for k, v in other.tunnels.items()
                      if k in self.tunnels and
                      tunnel_dataplane(self.tunnels[k])
                      != tunnel_dataplane(v))

    def delta_to(self, other: "Config", rebuilt=None) -> dict:
        """
        What has to change on the device to turn `self` into `other`.

        Pools are replaced whole rather than edited in place: the device takes
        a pool definition in one command, and a partial edit would leave an
        invalid pool between the two halves of the change.

        A TUNNEL REBUILT (#626) comes back with nothing on it - deleting it
        took its addresses, its pair, its MTU and its clamp - so the delta is
        taken from a `self` that never had any of them on it, and everything
        the tunnel should carry is in the delta as an addition. `rebuilt` is
        that list, passed on to the second call so it is not asked twice.
        """
        if rebuilt is None:
            rebuilt = self.tunnels_rebuilt(other)
            if rebuilt:
                base = copy.deepcopy(self)
                for name in rebuilt:
                    base.forget_interface(name)
                return base.delta_to(other, rebuilt)
        add, remove, replace = [], [], []
        for name, pool in other.pools.items():
            if name not in self.pools:
                add.append(pool)
            elif self.pools[name].lines(in_place=False) != pool.lines(
                    in_place=False):
                replace.append(pool)
        for name in self.pools:
            if name not in other.pools:
                remove.append(name)

        # Forwards are applied on top of the pool, not inside it. A pool that
        # is being created or recreated arrives with none, so everything the
        # candidate asks for is an addition; a pool that stays gets only the
        # difference, and its sessions survive.
        recreated = {p.name for p in add} | {p.name for p in replace}
        # A pool being created or recreated arrives with both bounds at zero,
        # so anything the candidate asks for is a change.
        # Settings the dataplane can change in place. A pool being created or
        # recreated already carries them, so only a pool that stays needs the
        # separate call.
        settings_set = {}
        for name, pool in other.pools.items():
            if name in recreated:
                continue
            if self.pools[name].settings_api_args() != pool.settings_api_args():
                settings_set[name] = pool

        # Each list is replaced entire, so the delta is "these two lists
        # differ" rather than a set of additions and removals.
        bypass_set = []
        for name, pool in other.pools.items():
            have_s, have_d = (([], []) if name in recreated
                              else (self.pools[name].bypass_src,
                                    self.pools[name].bypass_dst))
            if sorted(have_s) != sorted(pool.bypass_src):
                bypass_set.append((pool, False))
            if sorted(have_d) != sorted(pool.bypass_dst):
                bypass_set.append((pool, True))

        # A pool's prefix-lists (#589): the two names and what the lists
        # leave out, replaced whole like a bypass list. In place - none of
        # them is the mapping, which is list_inside and list_outside and
        # rebuilds the pool through lines(in_place=False) above. A pool being
        # created or recreated arrives with none, so anything is a change.
        lists_set = {}
        for name, pool in other.pools.items():
            have = (Pool(name).lists_api_args() if name in recreated
                    else self.pools[name].lists_api_args())
            if have != pool.lists_api_args():
                lists_set[name] = pool

        limits_set = {}
        for name, pool in other.pools.items():
            have = ((0, 0) if name in recreated
                    else (self.pools[name].max_sessions,
                          self.pools[name].max_rate))
            if have != (pool.max_sessions, pool.max_rate):
                limits_set[name] = pool
        fwd_add, fwd_del = [], []
        for name, pool in other.pools.items():
            have = (set() if name in recreated
                    else set(self.pools[name].forwards))
            want = set(pool.forwards)
            fwd_del += [(pool, f) for f in sorted(have - want,
                                                  key=Pool._fwd_key)]
            fwd_add += [(pool, f) for f in sorted(want - have,
                                                  key=Pool._fwd_key)]

        if_add = {k: v for k, v in other.interfaces.items()
                  if self.interfaces.get(k) != v}
        if_del = [k for k in self.interfaces if k not in other.interfaces]
        # An interface whose VRF changes has its addresses re-applied as part
        # of the move, so it is kept OUT of the ordinary address delta below.
        # VPP refuses to move an interface that still holds addresses - retval
        # -114 - so the sequence is remove, move, add, and treating it as two
        # independent deltas would produce exactly the refusal.
        vrf_set = {}
        for k in set(self.vrfs) | set(other.vrfs):
            if self.vrfs.get(k, 0) != other.vrfs.get(k, 0):
                vrf_set[k] = (other.vrfs.get(k, 0),
                              list(self.addresses.get(k, [])),
                              list(other.addresses.get(k, [])))

        # Sub-interfaces are created and destroyed, not merely configured, so
        # they are their own part of the delta and are applied around
        # everything else: created before anything can be put on them, and
        # destroyed after everything has been taken off.
        subif_add = {k: v for k, v in other.vlans.items()
                     if self.vlans.get(k) != v}
        subif_del = [k for k in self.vlans if k not in other.vlans]

        # Addresses compared per interface, as sets, so that adding one does
        # not re-apply the others: re-applying an address VPP already has is
        # not free - it briefly removes it, and on the interface carrying the
        # session that is a disconnection nobody asked for.
        addr_add, addr_del = {}, {}
        for k in (set(self.addresses) | set(other.addresses)) - set(vrf_set):
            have = set(self.addresses.get(k, []))
            want = set(other.addresses.get(k, []))
            if want - have:
                addr_add[k] = [a for a in other.addresses.get(k, [])
                               if a not in have]
            if have - want:
                addr_del[k] = sorted(have - want)
        mac_set = {k: v for k, v in other.macs.items()
                   if self.macs.get(k) != v}
        # A loopback is created and destroyed, not merely configured, so both
        # directions are here: a rollback that could create one and not remove
        # it would leave an interface the configuration no longer mentions.
        loopback_add = sorted(other.loopbacks - self.loopbacks)
        loopback_del = sorted(self.loopbacks - other.loopbacks)
        # A bundle is created and destroyed too (#455). One whose mode, rate
        # or hash changed is rebuilt: the hash is fixed at creation and the
        # mode and rate at each member's joining, so a rebuild is the change,
        # and it is listed as one so the commit can say it drops the bundle.
        bundle_add = {k: v for k, v in other.bundles.items()
                      if k not in self.bundles
                      or {x: self.bundles[k][x] for x in BUNDLE_DEFAULTS}
                      != {x: v[x] for x in BUNDLE_DEFAULTS}}
        bundle_del = sorted(k for k in self.bundles
                            if k not in other.bundles or k in bundle_add)
        member_add = {k: [m for m in v["members"]
                          if m not in self.bundles[k]["members"]]
                      for k, v in other.bundles.items()
                      if k in self.bundles and k not in bundle_add}
        member_add = {k: v for k, v in member_add.items() if v}
        member_del = {k: [m for m in self.bundles[k]["members"]
                          if m not in v["members"]]
                      for k, v in other.bundles.items()
                      if k in self.bundles and k not in bundle_add}
        member_del = {k: v for k, v in member_del.items() if v}
        # Tunnels (#626): created, deleted, and rebuilt as both. The delete
        # carries the RUNNING tunnel, because a GRE tunnel is deleted by its
        # ends and table, not by its index.
        tunnel_add = {k: v for k, v in other.tunnels.items()
                      if k not in self.tunnels or k in rebuilt}
        tunnel_del = {k: v for k, v in self.tunnels.items()
                      if k not in other.tunnels or k in rebuilt}
        # DHCP clients (#631): added and removed. One whose interface moves
        # between tables is removed before the move and added after it: the
        # dataplane refuses to move an interface holding an address (-114),
        # and the lease's is one.
        dhcp_add = {k: v for k, v in other.dhcp.items()
                    if k not in self.dhcp or k in vrf_set}
        # PPPoE clients (#643): the session's interface made or removed; a
        # changed username, password or service is pppd's alone, and the
        # interface stays. A distance is FRR's route, as a lease's is.
        pppoe_add = sorted(k for k in other.pppoe_client
                           if k not in self.pppoe_client)
        pppoe_del = sorted(k for k in self.pppoe_client
                           if k not in other.pppoe_client)
        dhcp_del = sorted(k for k in self.dhcp
                          if k not in other.dhcp or k in vrf_set)
        mss_set = {k: v for k, v in other.tcp_mss.items()
                   if self.tcp_mss.get(k) != v}
        mss_del = sorted(k for k in self.tcp_mss if k not in other.tcp_mss)
        lcp_set = {k: v for k, v in other.linux_names.items()
                   if self.linux_names.get(k) != v}
        lcp_del = [k for k in self.linux_names if k not in other.linux_names]
        # ra_on: start advertising. ra_off: stop. Named for what happens to
        # the advertisements, not for which flag moves, because the flag is
        # "suppress" and reading `ra_on` as "suppression on" is exactly the
        # confusion that inverting this default invites.
        ra_on = sorted(other.ra_by_dataplane(read=False)
                       - self.ra_by_dataplane())
        ra_off = sorted(self.ra_by_dataplane()
                        - other.ra_by_dataplane(read=False))
        desc_set = {k: v for k, v in other.descriptions.items()
                    if self.descriptions.get(k) != v}
        desc_del = [k for k in self.descriptions if k not in other.descriptions]
        # Both directions, and both are changes. Shutting a port and bringing
        # one back are equally consequential, and a delta that only carried one
        # of them would make rollback able to shut interfaces and not reopen
        # them.
        admin_down = sorted(other.admin_down - self.admin_down)
        admin_up = sorted(self.admin_down - other.admin_down)
        # Both directions, for the reason admin_down has: a delta that could
        # turn MPLS on and not off would make a rollback leave labels flowing
        # through a port the operator had just taken them off.
        mpls_on = sorted(other.mpls - self.mpls)
        mpls_off = sorted(self.mpls - other.mpls)
        mtu_set = {k: v for k, v in other.mtus.items() if self.mtus.get(k) != v}
        urpf_set = {k: v for k, v in other.urpf.items()
                    if self.urpf.get(k) != v}
        # Removing the statement has to turn uRPF off on the device, not leave
        # the last committed mode running. A rollback that cannot undo is not a
        # rollback - the same reason mtu_del exists.
        urpf_del = [k for k in self.urpf if k not in other.urpf]
        # A virtual router is replaced whole rather than field by field. VPP's
        # own message says why: `vrrp_vr_update` takes the addresses, the
        # priority and the flags together, and an election in progress is not
        # a thing to walk through three states of.
        vrrp_set = {k: v for k, v in other.vrrp.items()
                    if self.vrrp.get(k) != v}
        # Both directions, for the reason uRPF's removal exists: a rollback
        # that cannot take a virtual router off an interface is a box still
        # standing for a service address the operator withdrew it from.
        vrrp_del = {k: sorted(v) for k, v in self.vrrp.items()
                    if k not in other.vrrp}
        for k, v in self.vrrp.items():
            gone = sorted(set(v) - set(other.vrrp.get(k, {})))
            if gone and k in other.vrrp:
                vrrp_del[k] = gone
        # Removing the statement has to put the interface back to the driver
        # default, not leave the last committed value behind. A rollback that
        # cannot undo is not a rollback.
        mtu_del = [k for k in self.mtus if k not in other.mtus]

        # Reported as one flag rather than a delta: the SSH daemon takes its
        # configuration whole, and an account is created or it is not.
        ssh_changed = self.ssh != other.ssh
        snmp_changed = (self.snmp != other.snmp
                        or self.snmp_communities != other.snmp_communities
                        or self.snmp_trap_hosts != other.snmp_trap_hosts
                        or sorted(self.snmp_users) != sorted(other.snmp_users)
                        or any(self.snmp_users[k] != other.snmp_users[k]
                               for k in self.snmp_users
                               if k in other.snmp_users))
        users_changed = (sorted(self.users) != sorted(other.users)
                         or any(self.users[k] != other.users[k]
                                for k in self.users if k in other.users))

        return {
            # One flag, like ssh: the tuner takes the whole setting and either
            # the box has been given a card or it has not. Both directions are
            # a change - removing the statement has to make the box stop
            # claiming the card, or a rollback could hand one over and never
            # take it back.
            "dataplane_if_changed": self.dataplane_if != other.dataplane_if,
            "policy_changed": self.policy != other.policy,
            "cpu_changed": self.cpu != other.cpu,
            "memory_changed": self.memory != other.memory,
            "hardware_changed": self.hardware != other.hardware,
            # One flag: logging.conf is written whole (#588 phase 3).
            "logging_changed": self.logging_hosts != other.logging_hosts,
            # One flag: the container's files are generated whole (#597).
            "pppoe_changed": self.pppoe != other.pppoe,
            # And RADIUS's (#607): the same files, and aaa.conf.
            "aaa_changed": self.aaa != other.aaa,
            # RSVP-TE (#740): rsvp.json is written whole.
            "te_changed": self.te != other.te,
            "segments_changed": self.segments != other.segments,
            "flowspec_changed": self.flowspec != other.flowspec,
            # Steering (#642), rebuilt whole when the plan moved - the
            # statements, or the box's own prefixes and the tunnels' ends it
            # is made of - or a tunnel it steers over was made again, which
            # takes every path over the old one with it.
            "steering_changed": (self.steering != other.steering
                                 or steering_mod.plan(self.steering, self)
                                 != steering_mod.plan(other.steering, other)
                                 or bool(set(tunnel_add) & set(
                                     steering_mod.plan(other.steering, other)
                                     ["tunnels"]))),
            # The VRF's table is part of the setting: `vrf mgmt table 101`
            # over 100 moves the box's own traffic to another table.
            "management_changed": (self.management != other.management
                                   or management_table(self)
                                   != management_table(other)),
            "cgnat_memory_changed":
                self.cgnat_memory_gb != other.cgnat_memory_gb,
            "snmp_changed": snmp_changed,
            "api_changed": self.api != other.api,
            "ssh_changed": ssh_changed,
            "dns_changed": self.dns_servers != other.dns_servers,
            # Only a name that is stated: a file with none leaves the box's.
            "hostname_changed": bool(other.hostname)
            and other.hostname != self.hostname,
            # A device's table is fixed when it is made, so a new table is
            # the device removed and made again (#540).
            "vrfdev_add": {k: v for k, v in other.vrf_devices.items()
                           if self.vrf_devices.get(k) != v},
            "vrfdev_del": sorted(k for k, v in self.vrf_devices.items()
                                 if other.vrf_devices.get(k) != v),
            "users_changed": users_changed,
            "pool_add": add,
            "pool_remove": remove,
            "pool_replace": replace,
            "fwd_add": fwd_add,
            "fwd_del": fwd_del,
            "limits_set": limits_set,
            "settings_set": settings_set,
            "bypass_set": bypass_set,
            "lists_set": lists_set,
            "if_add": if_add,
            "if_remove": if_del,
            "mac_set": mac_set,
            "ra_on": ra_on,
            "ra_off": ra_off,
            "vrf_set": vrf_set,
            "loopback_add": loopback_add,
            "loopback_del": loopback_del,
            "bundle_add": bundle_add,
            "bundle_del": bundle_del,
            "member_add": member_add,
            "member_del": member_del,
            "tunnel_add": tunnel_add,
            "tunnel_del": tunnel_del,
            # IPsec (#628): strongSwan's configuration, written whole when
            # what it is generated from changed.
            "ipsec_changed": _ipsec_conf(self.tunnels)
            != _ipsec_conf(other.tunnels),
            "mss_set": mss_set,
            "mss_del": mss_del,
            "dhcp_add": dhcp_add,
            "dhcp_del": dhcp_del,
            # A distance is FRR's route, not the client: one flag, and the
            # routes are handed over again (Shell.wan_sync).
            "dhcp_changed": self.dhcp != other.dhcp,
            "pppoe_client_add": pppoe_add,
            "pppoe_client_del": pppoe_del,
            "pppoe_client_changed": self.pppoe_client != other.pppoe_client,
            # Where each tunnel's source follows (#631), written whole -
            # and its far end, pinned to that WAN (#646).
            "tunnel_sources_changed": (tunnel_sources(self.tunnels),
                                       tunnel_destinations(self.tunnels))
            != (tunnel_sources(other.tunnels),
                tunnel_destinations(other.tunnels)),
            # A tunnel's quality statements (#630): the prober's file,
            # written whole when they changed or a tunnel came or went.
            "quality_changed": (self.quality != other.quality
                                or set(self.tunnels) != set(other.tunnels)
                                or {k: self.addresses.get(k) for k in
                                    other.quality}
                                != {k: other.addresses.get(k) for k in
                                    other.quality}),
            "lcp_set": lcp_set,
            "lcp_del": lcp_del,
            "subif_add": subif_add,
            "subif_del": subif_del,
            "addr_add": addr_add,
            "addr_del": addr_del,
            "desc_set": desc_set,
            "desc_del": desc_del,
            "admin_down": admin_down,
            "admin_up": admin_up,
            "mtu_set": mtu_set,
            "mtu_del": mtu_del,
            "mpls_on": mpls_on,
            "mpls_off": mpls_off,
            "urpf_set": urpf_set,
            "urpf_del": urpf_del,
            "vrrp_set": vrrp_set,
            "vrrp_del": vrrp_del,
            "globals": ([g for g in other.globals if g not in self.globals]
                        + globals_defaulted(self.globals, other.globals)),
            # A policy is routing: it is compiled into what FRR is handed,
            # so a change to it is a reload like any other (#458).
            "routing_changed": (self.routing != other.routing
                                or self.policy != other.policy
                                # The PQ-IN hook in every import map (#630)
                                # is there exactly while a path is measured.
                                or quality_on(self) != quality_on(other)
                                or with_pref64([], self)
                                != with_pref64([], other)),
            "route_desc_changed": (self.static_descriptions
                                   != other.static_descriptions),
            "list_desc_changed": (self.list_descriptions
                                  != other.list_descriptions),
        }

# ------------------------------------------------------------------ probes
# ping, traceroute and mtr (#395). Here and not in prismash.py because the
# host's doors check the same things when the VTY runs in the management
# plane (#448): one owner for what a probe may be given.

#: The most probes, or hops, one statement may ask for.
PROBE_COUNT_MAX = 100
# The wall clock each probe gets, whatever it was asked for. A tool that hangs
# - a DNS server that never answers, an mtr against a host that black-holes
# every cycle - must not take the VTY with it.
PROBE_DEADLINE = 300


def probe_host_ok(host):
    """
    Is `host` something this VTY will hand to a reachability tool (#395)?

    An address of either family, or a hostname in the letters RFC 1123 allows:
    labels of letters, digits and hyphens, none of them empty, none longer
    than 63, and 253 characters in all. Nothing else - and in particular
    nothing carrying a space, a slash, a quote or a shell's punctuation.

    THE VALIDATION IS NOT WHAT KEEPS A SHELL OUT. There is no shell in the
    path at all: the argument vector goes to execve as it is built. This is
    the second wall, and it is here for the operator rather than for the
    attacker - a typo reaching `ping` becomes that tool's own error message
    about a name it could not resolve, where a refusal at the prompt says
    which word this box could not read.
    """
    if not host or len(host) > 253:
        return False
    try:
        ipaddress.ip_address(host)
        return True
    except ValueError:
        pass
    # A trailing dot is a fully qualified name and resolvers take it.
    name = host[:-1] if host.endswith(".") else host
    if not name:
        return False
    for label in name.split("."):
        if not label or len(label) > 63:
            return False
        if label.startswith("-") or label.endswith("-"):
            return False
        for ch in label:
            if not (ch.isascii() and (ch.isalnum() or ch == "-")):
                return False
    return True


def probe_source_ok(addr):
    """
    Is `addr` an address a probe may be sent FROM?

    An address and not a prefix, and not a hostname either: this is what goes
    into the packet's source field, and a name that resolves to two addresses
    would leave the operator reading a reply about whichever one was picked.
    """
    try:
        ipaddress.ip_address(addr)
        return True
    except ValueError:
        return False
