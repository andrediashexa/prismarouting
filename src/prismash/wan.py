#!/usr/bin/env python3
"""
A branch's WAN links (#631): the DHCP lease on a dataplane interface, the
default route it gives at the distance the configuration says, its
resolvers, and the tunnels whose source follows the address it leases.

THE DATAPLANE TAKES THE LEASE; THIS FILE DECIDES WHAT FOLLOWS FROM IT.
Measured on VPP 26.06 with linux_cp (lab/branch-wan.sh, docs/sdwan.md 2.3):
VPP's `dhcp` client, enabled on an interface with `dhcp_client_config`,
gets the lease, puts the address on the interface - and lcp-sync puts it on
the Linux end of the pair, so FRR sees it as connected - and on a lease that
changes it takes the old address off both and puts the new one on. What it
does NOT do is anything this product can rank: it installs the lease's
default route straight into the FIB as source DHCP, and two leases there
were two equal paths (`pref=0` each) with no way to prefer one. So the
default route an operator ranks is a static route this box hands FRR, at the
interface's distance and tagged DHCP_ROUTE_TAG so that it is told from the
operator's own; zebra installs the best one into Linux and linux_nl into
the FIB as source lcp-rt-dynamic, which outranks DHCP (0x11 against 0xb0 in
fib_source.h and lcp_router.c) - measured: that path forwarded and the DHCP
paths stood behind it. A lease lost takes its address away, FRR's route
through it goes inactive with the connected prefix, and the next one
forwards.

THIS FILE IS THE PURE HALF. Shell.wan_sync() and Shell.wan_tick()
(prismash.py) read the dataplane, FRR and the files and hand them here;
everything that decides - what a lease is, which routes are wanted, which
resolvers, what is said in `show log`, which tunnel has to follow its source
- is here and is driven by test/test_wan.py with readings built by hand.
"""
import ipaddress
import json
import os
import re

#: What a commit keeps beside the configuration that the dataplane does not
#: hold: each DHCP interface's distance (VPP's client has none) and the
#: interface each tunnel's source follows (the dataplane holds the address
#: it resolved to). Read back by the running configuration and by the
#: host's watcher, as the WireGuard endpoints file is.
WAN_PATH = os.environ.get("PRISMA_WAN", "/etc/prisma-routing/wan.json")

#: The tag on every default route a lease gave, in FRR. A number no
#: operator's route is likely to carry, so FRR's configuration can be read
#: back without them (Frr.running) and carried through a reload
#: (Frr.reload): they are the box's, as `agentx` is. `commit check` refuses
#: an operator's route with it (route_tag_refusal).
DHCP_ROUTE_TAG = 3631631631

#: glibc asks three resolvers (MAXNS), as system.DNS_MAX says.
DNS_MAX = 3

#: The first line of a resolv.conf a lease wrote. Not system.DNS_OWNED:
#: that one says `dns server` owns the file, which the running configuration
#: reads back as statements, and a lease's resolvers are not statements.
DNS_LEASED = "# Written by Prisma Routing from the DHCP lease on {iface}."
#: The same for a PPPoE session's resolvers (#643): the box's own line, so
#: that the file is still told from one `dns server` owns.
DNS_SESSION = "# Written by Prisma Routing from the PPPoE session on {iface}."

#: A follow that failed is run again after this many seconds, not in a
#: loop (follow_trigger).
FOLLOW_RETRY = 10

_HEAD = re.compile(r"^\[(\d+)\]\s+(\S+)\s+state\s+(\S+)\s+installed\s+(\d+)"
                   r"(.*)$")
_LEASE = re.compile(r"lifetime:(\d+)\s+renewal-interval:(\d+)\s+"
                    r"expires:([\d.]+)\s+\(now:([\d.]+)\)")


def parse_clients(text: str) -> dict:
    """
    VPP's `show dhcp client verbose` as {interface: lease}, where a lease is
    {"state", "address" ("a/len" or ""), "router", "server", "dns" [...],
    "lifetime", "renewal", "expires_in"} - the times in seconds, expires_in
    from the dataplane's own clock (`expires` less `now`), 0 with no lease.

    The CLI and not dhcp_client_dump: the dump's lease carries no lease
    time and no server, and those are what `show dhcp client` is asked for.
    Measured on VPP 26.06:

        [0] host-w1 state DHCP_BOUND installed 1 addr 192.0.2.200/24
            gw 192.0.2.1 server 192.0.2.1 dns 192.0.2.1
         lease: lifetime:120 renewal-interval:60 expires:189.91 (now:70.23)
        [1] host-w2 state DHCP_DISCOVER installed 0 no address
    """
    out, cur = {}, None
    for line in (text or "").splitlines():
        m = _HEAD.match(line.strip())
        if m:
            rest = m.group(5).split()
            lease = {"state": m.group(3).replace("DHCP_", "").lower(),
                     "installed": m.group(4) == "1", "address": "",
                     "router": "", "server": "", "dns": [],
                     "lifetime": 0, "renewal": 0, "expires_in": 0}
            i = 0
            while i < len(rest):
                w = rest[i]
                v = rest[i + 1] if i + 1 < len(rest) else ""
                if w == "addr":
                    lease["address"] = v
                elif w == "gw":
                    lease["router"] = "" if v == "0.0.0.0" else v
                elif w == "server":
                    lease["server"] = v
                elif w == "dns":
                    lease["dns"].append(v)
                else:
                    i += 1
                    continue
                i += 2
            if not lease["installed"]:
                lease["address"] = lease["router"] = ""
            cur = m.group(2)
            out[cur] = lease
            continue
        m = _LEASE.search(line)
        if m and cur is not None:
            life, ren = int(m.group(1)), int(m.group(2))
            left = float(m.group(3)) - float(m.group(4))
            out[cur].update(lifetime=life, renewal=ren,
                            expires_in=max(0, int(left))
                            if out[cur]["address"] else 0)
    return out


def bound(leases: dict) -> dict:
    """The leases of `leases` that hold an address now."""
    return {k: v for k, v in leases.items() if v.get("address")}


def route_lines(leases: dict, dhcp: dict, linux_names: dict, vrfs: dict,
                vrf_names: dict, default_distance: int) -> dict:
    """
    The default routes the leases give, as FRR's statements:
    {"": [lines of the default table], "<vrf name>": [lines]}, each
    `ip route 0.0.0.0/0 <router> <linux name> tag DHCP_ROUTE_TAG
    <distance>`.

    Only for an interface that is still configured for DHCP (`dhcp`,
    {interface: distance, 0 for the default}), holds a lease with a router,
    and has a Linux end (FRR knows interfaces by it): a route through an
    interface FRR cannot see is one it never installs. The interface named,
    not only the router: two WANs from two modems commonly both say
    192.168.1.1. An interface in a table with no VRF device has no VRF FRR
    knows it by, and gets none (wan_warnings says so).
    """
    out = {}
    for name in sorted(bound(leases)):
        lease = leases[name]
        if name not in dhcp or not lease.get("router") \
                or name not in linux_names:
            continue
        table = int(vrfs.get(name, 0) or 0)
        vrf = "" if table == 0 else vrf_names.get(table)
        if vrf is None:
            continue
        dist = int(dhcp.get(name) or default_distance)
        out.setdefault(vrf, []).append(
            f"ip route 0.0.0.0/0 {lease['router']} {linux_names[name]} "
            f"tag {DHCP_ROUTE_TAG} {dist}")
    return out


def pin_lines(sources: dict, destinations: dict, leases: dict, dhcp: dict,
              pppoe: dict, linux_names: dict, default_distance: int) -> list:
    """
    Each tunnel's far end, routed out of the WAN its `tunnel source` names
    (#646), as FRR's statements for the default table: `ip route <far
    end>/32 <the lease's router> <linux name> tag DHCP_ROUTE_TAG
    <distance>`, or `... <the session's peer> <pppoe-client Linux end> tag
    ... <distance> onlink` for a WAN that dials, in FRR's own word order.

    WHY. A tunnel's packets carry its WAN's address, and were routed by the
    default: on a branch with WAN1 by PPPoE and WAN2 by DHCP, WAN1 cut at
    its ISP, WAN2's tunnel went on leaving by WAN1 - still the default until
    the session's LCP echoes failed - and a 10/s ping between two branches
    lost 92% (EVE-NG, 0.157.6). With the far end pinned by hand on a branch
    of static WANs, the same cut cost 8 packets: BFD's. A dynamic WAN could
    not be pinned at all: the lease's router is no connected network at
    commit, and VPP's WireGuard has no underlay table.

    `sources` {tun: interface} and `destinations` {tun: address} as
    WAN_PATH keeps them; `leases` the dataplane's; `dhcp` and `pppoe`
    {interface: distance}, the latter's values (distance, peer, linux name)
    for a session that is up. A far end two tunnels share is pinned to the
    first one's WAN: two routes to one /32 would be ECMP across WANs.
    """
    from system import is_number
    out, seen = [], set()
    for tun in sorted(destinations, key=lambda n: int(n[3:])
                      if is_number(n[3:]) else 0):
        dst, wan = destinations[tun], sources.get(tun)
        if not wan or dst in seen:
            continue
        if wan in dhcp and wan in bound(leases or {}) \
                and (leases[wan].get("router")) and wan in linux_names:
            dist = int(dhcp.get(wan) or default_distance)
            out.append(f"ip route {dst}/32 {leases[wan]['router']} "
                       f"{linux_names[wan]} tag {DHCP_ROUTE_TAG} {dist}")
            seen.add(dst)
        elif wan in (pppoe or {}):
            dist, peer, ifname = pppoe[wan]
            if peer and ifname:
                out.append(f"ip route {dst}/32 {peer} {ifname} tag "
                           f"{DHCP_ROUTE_TAG} {dist} onlink")
                seen.add(dst)
    return out


def _is_lease_route(line: str) -> bool:
    """Is `line` one of FRR's statements this box put there for a lease?"""
    w = line.split()
    return (w[:2] == ["ip", "route"] and "tag" in w
            and w[w.index("tag") + 1:w.index("tag") + 2]
            == [str(DHCP_ROUTE_TAG)])


def lease_routes_in(frr_lines) -> dict:
    """
    The lease routes FRR's running configuration (`frr_lines`, as
    `show running-config` prints them) holds, in route_lines()' shape:
    top-level ones under "", those inside `vrf <name>` ... `exit-vrf` under
    the name.
    """
    out, vrf = {}, ""
    for raw in frr_lines or []:
        s = raw.strip()
        if raw.startswith("vrf ") and len(s.split()) == 2:
            vrf = s.split()[1]
            continue
        if s in ("exit-vrf", "!") and not raw.startswith(" "):
            vrf = "" if s == "exit-vrf" else vrf
            continue
        if _is_lease_route(s):
            out.setdefault(vrf, []).append(s)
    return out


def strip_lease_routes(frr_lines) -> list:
    """
    `frr_lines` without the lease routes - the operator's routing, which is
    what the running configuration reads back - and without a `vrf <name>`
    block they leave empty: one FRR printed only because a lease route was
    in it, read back, would be saved as an operator's block.
    """
    kept = [l for l in frr_lines or [] if not _is_lease_route(l.strip())]
    out, i = [], 0
    while i < len(kept):
        l = kept[i]
        if l.startswith("vrf ") and len(l.split()) == 2 \
                and i + 1 < len(kept) and kept[i + 1].strip() == "exit-vrf":
            i += 2
            continue
        out.append(l)
        i += 1
    return out


def carry(lines, routes: dict) -> list:
    """
    `lines` (a configuration handed to frr-reload) with `routes`
    (route_lines()' shape) carried in: the default table's at the end, and
    each VRF's inside that VRF's `vrf <name>` block when `lines` has one -
    a second block of the same name would be a second context of one key to
    frr-reload, whichever of the two it kept - else in a block of its own.
    """
    out = list(lines)
    for vrf in sorted(k for k in routes if k):
        body = [f" {l}" for l in routes[vrf]]
        at = next((i for i, l in enumerate(out) if l.strip() == f"vrf {vrf}"
                   and not l.startswith(" ")), None)
        end = None if at is None else next(
            (j for j in range(at + 1, len(out))
             if out[j].strip() == "exit-vrf"), None)
        if end is None:
            out += [f"vrf {vrf}"] + body + ["exit-vrf"]
        else:
            out[end:end] = body
    return out + list(routes.get("", []))


def route_changes(have: dict, want: dict) -> list:
    """
    The vtysh statements (each a list of `-c` arguments after `configure
    terminal`) that turn the lease routes FRR `have`s into those it should
    `want`: removals first, so a router that moved is never two routes.
    """
    out = []
    for sign in ("no", ""):
        for vrf in sorted(set(have) | set(want)):
            a, b = set(have.get(vrf, [])), set(want.get(vrf, []))
            todo = sorted(a - b) if sign == "no" else sorted(b - a)
            for line in todo:
                stmt = f"no {line}" if sign else line
                out.append([f"vrf {vrf}", stmt, "exit-vrf"] if vrf
                           else [stmt])
    return out


def dns_servers(leases: dict, dhcp: dict, default_distance: int):
    """
    (interface, [resolvers]) the box should ask: those of the bound lease
    whose default route is preferred - the lowest distance, the name
    breaking a tie - among those that handed any; ("", []) when none did.
    """
    return preferred_resolvers(lease_resolvers(leases, dhcp,
                                               default_distance))


def preferred_resolvers(candidates):
    """
    (interface, [resolvers]) of the preferred of `candidates` - [(distance,
    interface, [resolvers])], a lease's (dns_servers) and a PPPoE session's
    (#643) alike: the lowest distance, the name breaking a tie; ("", [])
    when none has any.
    """
    best = None
    for dist, name, servers in candidates:
        servers = [s for s in servers if _addr(s)]
        if not servers:
            continue
        key = (int(dist), name)
        if best is None or key < best[0]:
            best = (key, name, servers[:DNS_MAX])
    return ("", []) if best is None else (best[1], best[2])


def lease_resolvers(leases: dict, dhcp: dict, default_distance: int) -> list:
    """[(distance, interface, [resolvers])] of each bound lease of an
    interface still configured for DHCP: dns_servers()' candidates."""
    return [(int(dhcp.get(n) or default_distance), n,
             list(leases[n].get("dns", [])))
            for n in sorted(bound(leases)) if n in dhcp]


def _addr(text: str) -> bool:
    """Is `text` a unicast address a resolver can be at?"""
    try:
        ip = ipaddress.ip_address(text)
    except ValueError:
        return False
    return not (ip.is_unspecified or ip.is_multicast)


def resolv_text(iface: str, servers, session=False) -> str:
    """The resolv.conf a lease's resolvers make - or, `session`, a PPPoE
    session's (#643)."""
    head = (DNS_SESSION if session else DNS_LEASED).format(iface=iface)
    return "\n".join([head] + [f"nameserver {s}" for s in servers]) + "\n"


def lease_events(before: dict, after: dict) -> list:
    """
    What changed between two readings of the leases, as [{"what": "taken"
    | "changed" | "lost", "iface", "old", "new", "server", "router"}]. A
    client added or removed by a commit is the commit's event and says
    nothing here; a reading with no address in either is no news.
    """
    out = []
    for name in sorted(set(before) & set(after)):
        a, b = before[name].get("address", ""), after[name].get("address", "")
        if a == b:
            continue
        out.append({"what": "lost" if not b else ("taken" if not a
                                                  else "changed"),
                    "iface": name, "old": a, "new": b,
                    "server": after[name].get("server", ""),
                    "router": after[name].get("router", "")})
    return out


#: A lease lost is held this long (s) before it is said: VPP's client,
#: refused at renewal (a NAK), drops its address and asks again, and the
#: interface held the next address 3.1 s later in lab/branch-wan.sh - one
#: change of address, which said as a loss and a lease read as two faults.
LOSS_HOLD = 10


def settle_events(pending: dict, events: list, now: float):
    """
    (the events to say now, the losses still held): `events`
    (lease_events) with each loss held for LOSS_HOLD seconds in `pending`
    ({interface: [old address, when]}) - a lease taken on that interface
    within it is said as one change from the old address - and each loss
    held longer said as a loss.
    """
    pend = {k: list(v) for k, v in (pending or {}).items()}
    out = []
    for ev in events:
        held = pend.pop(ev["iface"], None)
        if ev["what"] == "lost":
            pend[ev["iface"]] = [ev["old"], now]
        elif ev["what"] == "taken" and held:
            out.append(dict(ev, what="changed", old=held[0]))
        else:
            out.append(ev)
    for iface in sorted(pend):
        if now - pend[iface][1] >= LOSS_HOLD:
            out.append({"what": "lost", "iface": iface, "old": pend[iface][0],
                        "new": "", "server": "", "router": ""})
            del pend[iface]
    return out, pend


def event_text(ev):
    """(severity, sentence) of one lease event, for `show log` (kind
    dhcp)."""
    if ev["what"] == "taken":
        return ("info", f"DHCP: {ev['iface']} leased {ev['new']} from "
                f"{ev['server'] or 'its server'}, router "
                f"{ev['router'] or 'none'}")
    if ev["what"] == "lost":
        return ("warning", f"DHCP: {ev['iface']} lost its lease on "
                f"{ev['old']}; its default route is gone")
    return ("notice", f"DHCP: {ev['iface']}'s address changed from "
            f"{ev['old']} to {ev['new']}")


def follow_needed(sources: dict, tunnels: dict, addresses: dict) -> dict:
    """
    {tun<n>: (interface, address)} for each tunnel whose source follows an
    interface (`sources`, {tun<n>: interface}) and holds another address in
    the dataplane than the one that interface has now (`tunnels`, the
    running tunnels by name; `addresses`, {interface: ["a/len"]}). A tunnel
    whose interface has no address waits where it is: making it again from
    nothing would take down what still carries traffic until the lease
    expires.
    """
    import config
    out = {}
    for tname, iface in sorted(sources.items()):
        t = tunnels.get(tname)
        if t is None:
            continue
        want = config.tunnel_source_address(t, addresses.get(iface, []))
        if want and want != t.get("source"):
            out[tname] = (iface, want)
    return out


def follow_trigger(state: dict, addrs: dict, sources: dict, now: float):
    """
    (go, new state): whether the host's watcher should run the follow now
    (`prismash --follow-wan`, Shell.follow_wan) - a process of its own, as
    `--reapply` is, so a resident watcher never holds a binary API
    connection across a dataplane restart - and the state to keep.

    Run when an interface a tunnel's source follows (`sources`, {tun<n>:
    interface}) holds other addresses than at the last reading (`addrs`,
    {interface: ["a/len"]} from `show interface addr`), at the watcher's
    first reading (a boot: a tunnel made before its lease came waits for
    it), and again FOLLOW_RETRY seconds after a run that failed. Not on
    every tick: the follow reads the whole running configuration, and an
    import of the VTY is 0.28-0.46 s of CPU (eventwatch's measurement).
    """
    want = {i: sorted(addrs.get(i, [])) for i in sorted(set(sources.values()))}
    out = dict(state)
    out["addrs"] = want
    if not sources:
        return False, out
    if state.get("addrs") != want:
        return True, out
    if state.get("failed") and now - float(state.get("at") or 0) \
            >= FOLLOW_RETRY:
        return True, out
    return False, out


def read_wan(path=None) -> dict:
    """
    WAN_PATH as {"dhcp": {interface: distance}, "sources": {tun<n>:
    interface}, "tables": {interface: table}, "vrf_names": {table: name}},
    each empty when there is none or it cannot be read. The tables are the
    DHCP interfaces' and the names the VRF devices', as committed: the
    watcher routes a lease in its VRF without asking the dataplane an API
    question per interface every pass.
    """
    try:
        with open(path or WAN_PATH) as f:
            data = json.load(f)
    except (OSError, ValueError):
        data = {}
    if not isinstance(data, dict):
        data = {}
    out = {}
    for k in ("dhcp", "sources", "tables", "vrf_names", "pppoe",
              "destinations"):
        v = data.get(k)
        out[k] = dict(v) if isinstance(v, dict) else {}
    from system import is_number
    out["tables"] = {k: int(v) for k, v in out["tables"].items()
                     if is_number(str(v))}
    out["vrf_names"] = {int(k): v for k, v in out["vrf_names"].items()
                        if is_number(str(k))}
    out["pppoe"] = {k: int(v) for k, v in out["pppoe"].items()
                    if is_number(str(v))}
    return out


def wan_text(dhcp: dict, sources: dict, tables=None, vrf_names=None,
             pppoe=None, destinations=None) -> str:
    """What WAN_PATH holds: `dhcp`, `sources`, the DHCP interfaces' `tables`
    (table 0 left out), the VRF devices' `vrf_names` ({table: name}) and
    the WANs that dial by PPPoE with their distances (`pppoe`, #643: the
    watcher reads which states to follow from here)."""
    tables = {k: int(v) for k, v in (tables or {}).items()
              if k in dhcp and int(v or 0)}
    names = {str(k): v for k, v in (vrf_names or {}).items()}
    return json.dumps({"dhcp": dict(sorted(dhcp.items())),
                       "sources": dict(sorted(sources.items())),
                       "tables": dict(sorted(tables.items())),
                       "vrf_names": dict(sorted(names.items())),
                       "pppoe": dict(sorted((pppoe or {}).items())),
                       "destinations": dict(sorted(
                           (destinations or {}).items()))},
                      indent=1, sort_keys=True) + "\n"


def route_tag_refusal(routing_lines):
    """
    (verdict, prose) when an operator's routing carries DHCP_ROUTE_TAG, or
    None: the running configuration reads every route with it as a lease's
    and leaves it out, so such a route would be applied and then vanish from
    every screen.
    """
    for line in routing_lines or []:
        if _is_lease_route(line.strip()):
            return (f"a route with tag {DHCP_ROUTE_TAG}",
                    "that tag marks the default routes a DHCP lease gives; "
                    "an operator's route with it would not read back")
    return None
