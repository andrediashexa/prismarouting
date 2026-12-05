#!/usr/bin/env python3
"""
A WAN that dials its address by PPPoE (#643): the pure half of the VTY's
and the host watcher's work. Text in, text out; prismash.py does the
reading and the writing, and test/test_pppoeclient.py drives everything
here with readings built by hand.

THE SHAPE, MEASURED FIRST (lab/wan-pppoe-client-study.sh, docs/sdwan.md
2.5). pppd with rp-pppoe runs on the WAN's Linux pair - on a DPDK card the
only way to Linux there is - in the pppoe-client container (the prisma-ike
image, src/ike/pppoed.py). The dataplane's PPPoE guard hands it the
discovery and every control frame of the WAN and sends back out of the WAN
what pppd sends on the pair; once pppd's IPCP has agreed a session, the
dataplane is given it (bpa_pppoe_client_session_set) and carries the
session's IP itself, on pppoe-client<n> - an interface of the bpa plugin's
whose rewrite is the session's Ethernet and PPPoE headers
(bpa_pppoe_client.c). Linux's own ppp0 keeps the link (LCP) and loses its
address: what routes is the dataplane.

WHO DOES WHAT:

  * the commit (prismash.Shell.apply_pppoe_client) makes pppoe-client<n>,
    pairs it into Linux as a TUN so FRR and the box's own traffic route
    through it, writes pppd's options and secrets for the container, and
    asks the host to start it;
  * the container (src/ike/pppoed.py) runs one pppd per WAN and writes what
    each says into STATE_DIR: <wan>.state (dialling, the session, the
    concentrator, the last failure) and <wan>.ipcp (the addresses and the
    resolvers, from pppd's ip-up; down from its ip-down);
  * the host's watcher (Shell.wan_tick) reads those files every second and,
    when they move, runs `prismash --pppoe-sync`: the session given to the
    dataplane or taken from it, the address put on pppoe-client<n>, FRR's
    default route through it at the interface's distance - a DHCP lease's
    arrangement (#631, wan.py) - the resolvers, and the tunnels whose source
    follows the WAN.
"""
import ipaddress
import json
import os
import re

from system import is_number

#: What the commit writes for the container, which mounts it read-only:
#: <wan>.options, pppd's options for each WAN, and `secrets`, the
#: credentials pppd reads (mode 0600, never on a command line).
CONF_DIR = os.environ.get("PRISMA_PPPOE_CLIENT_DIR",
                          "/etc/prisma-routing/pppoe-client")
#: What the commit kept of each WAN's statements, which the dataplane does
#: not hold - the credentials, the service and the distance - and which
#: the running configuration reads back. Beside the configuration, under
#: its umask: the password is in the saved configuration as an IPsec
#: preshared key is, and on no screen.
RECORD_PATH = os.environ.get("PRISMA_PPPOE_CLIENT_RECORD",
                             "/etc/prisma-routing/pppoe-client.json")
#: Where the container says what each pppd is doing.
STATE_DIR = os.environ.get("PRISMA_PPPOE_STATE", "/run/prisma-routing/pppoe")
#: pppd's own words, one file per WAN, each line under the time it came.
LOG_DIR = os.environ.get("PRISMA_PPPOE_LOG",
                         "/var/log/prisma-routing/pppoe-client")
#: The host's lifecycle script, which the doors run.
CTL_HOST = "/usr/lib/prisma-routing/prisma-pppoe-client"
CTL = os.environ.get("PRISMA_PPPOE_CLIENT_CTL", CTL_HOST)
#: The secrets file's name in CONF_DIR.
SECRETS = "secrets"

#: The session interface's MTU (RFC 2516: 1500 less the 8 bytes PPPoE
#: adds), which the plugin gives it, and the MSS a handshake through it is
#: clamped to - 1492 less 40 for IPv4, 60 for IPv6.
MTU = 1492
MSS = MTU - 40

#: The prefix of the session interfaces' names, the plugin's.
IFNAME_PREFIX = "pppoe-client"

#: A state older than this, from a container that stopped writing it, is
#: not believed (the daemon writes every DAEMON_TICK, src/ike/pppoed.py).
STALE = 30


def is_session_ifname(name: str) -> bool:
    """Is `name` one of the plugin's session interfaces, pppoe-client<n>?"""
    return name.startswith(IFNAME_PREFIX) \
        and is_number(name[len(IFNAME_PREFIX):])


def options_text(wan: str, linux_dev: str, held: dict) -> str:
    """
    pppd's options for `wan`, dialling on `linux_dev` (the WAN's Linux
    pair) as `held` (config.new_pppoe_client()'s shape) says. No password:
    pppd reads it from the secrets file (secrets_text).

    Every choice a measurement or a rule: no default route and no address
    of pppd's own (the dataplane routes, the host's watcher hands FRR the
    route); the peer's resolvers asked for; never give up (`persist`,
    `maxfail 0`) and wait 5 s between attempts; LCP echoes every 10 s, three
    missed and the link is down - pppd's own way of seeing a concentrator
    that went away without a PADT; the MRU and MTU of RFC 2516; and none of
    the compressions a concentrator would have to undo per packet, which the
    dataplane does not do.
    """
    out = ["# Written by Prisma Routing from the configuration; a hand edit",
           "# is overwritten at the next commit.",
           "plugin rp-pppoe.so",
           f"nic-{linux_dev}",
           f"user \"{held.get('user', '')}\""]
    if held.get("service"):
        out.append(f"rp_pppoe_service {held['service']}")
    out += ["noauth", "nodefaultroute", "noipdefault", "usepeerdns",
            "persist", "maxfail 0", "holdoff 5",
            "lcp-echo-interval 10", "lcp-echo-failure 3",
            f"mtu {MTU}", f"mru {MTU}",
            "noaccomp", "nopcomp", "novj", "novjccomp", "nodeflate",
            "nobsdcomp", "noccp"]
    return "\n".join(out) + "\n"


def config_names(path=None) -> list:
    """The client's configuration directory's listing, [] when it is not
    there - a box that never dialled has none."""
    try:
        return sorted(os.listdir(path or CONF_DIR))
    except OSError:
        return []


def files_disagree(names, wans) -> bool:
    """
    Do the client's files (`names`, the configuration directory's listing)
    disagree with the WANs the loaded configuration dials (`wans`) (#645)?
    Read at boot: the files are the last commit's, and a commit never saved
    left them behind a box that rebooted without it - its container
    redialling an interface the box no longer had, every 5 s.
    """
    have = {n[:-len(".options")] for n in names or []
            if n.endswith(".options") and not n.startswith(".")}
    return have != set(wans or ())


def secrets_text(clients: dict) -> str:
    """The secrets pppd authenticates with (pap-secrets' and chap-secrets'
    shape, one line per WAN's username): quoted, as config.pppoe_value_error
    keeps quotes and spaces out of both."""
    lines = ["# Written by Prisma Routing; mode 0600."]
    seen = set()
    for wan in sorted(clients):
        u, p = clients[wan].get("user"), clients[wan].get("password")
        if u and p and u not in seen:
            seen.add(u)
            lines.append(f'"{u}" * "{p}" *')
    return "\n".join(lines) + "\n"


def record_text(clients: dict) -> str:
    """What RECORD_PATH holds: each dialling WAN's statements."""
    return json.dumps({w: dict(sorted(v.items()))
                       for w, v in sorted(clients.items())},
                      indent=1, sort_keys=True) + "\n"


def read_record(path=None) -> dict:
    """RECORD_PATH as {wan: {"user", "password", "service", "distance"}};
    {} when there is none or it cannot be read."""
    try:
        with open(path or RECORD_PATH) as f:
            data = json.load(f)
    except (OSError, ValueError):
        return {}
    if not isinstance(data, dict):
        return {}
    out = {}
    for wan, v in data.items():
        if not isinstance(v, dict):
            continue
        out[wan] = {"user": str(v.get("user") or ""),
                    "password": str(v.get("password") or ""),
                    "service": str(v.get("service") or ""),
                    "distance": int(v.get("distance") or 0)
                    if is_number(str(v.get("distance") or "0")) else 0}
    return out


_SHOW_ROW = re.compile(r"^(pppoe-client\d+) wan (\S+) pair (\S+) (up|down)$")
_SHOW_SESSION = re.compile(r"^session (\d+) peer ([0-9a-f:]{17})$")


def parse_show(text: str) -> dict:
    """
    The plugin's `show bpa pppoe-client` as {wan: {"ifname", "pair", "up",
    "session", "peer"}}. Measured in lab/wan-pppoe-client-study.sh:

        pppoe-client0 wan host-w pair tap1 up
          session 1 peer 02:fe:4c:1a:2b:3c
    """
    out, cur = {}, None
    for raw in (text or "").splitlines():
        line = raw.strip()
        m = _SHOW_ROW.match(line)
        if m:
            cur = m.group(2)
            out[cur] = {"ifname": m.group(1), "pair": m.group(3),
                        "up": m.group(4) == "up", "session": 0, "peer": ""}
            continue
        m = _SHOW_SESSION.match(line)
        if m and cur is not None:
            out[cur].update(session=int(m.group(1)), peer=m.group(2))
    return out


def merge_state(state: dict, ipcp: dict, now: float) -> dict:
    """
    One WAN's link as the container says it: {"phase", "session",
    "concentrator", "local", "remote", "dns", "ifname", "since", "reason",
    "reason_at", "pid"}. `state` is the daemon's <wan>.state, `ipcp` the
    hook's <wan>.ipcp. The phase is "up" only when the hook said up for the
    pppd the daemon runs now (a pppd killed with -9 runs no ip-down, and the
    next one's state is the truth) and the state is fresh; "dialling" when
    a pppd runs and has not; "failed" when the last thing it said was a
    failure; "stopped" when no pppd runs; "unknown" with no fresh state - a
    container that is not there.
    """
    out = {"phase": "unknown", "session": 0, "concentrator": "",
           "local": "", "remote": "", "dns": [], "ifname": "",
           "since": 0.0, "reason": "", "reason_at": 0.0, "pid": 0}
    if not state:
        return out
    try:
        at = float(state.get("written") or 0)
    except (TypeError, ValueError):
        at = 0.0
    out["reason"] = str(state.get("reason") or "")
    try:
        out["reason_at"] = float(state.get("reason_at") or 0)
    except (TypeError, ValueError):
        out["reason_at"] = 0.0
    if at <= 0 or now - at > STALE:
        return out
    pid = int(state.get("pid") or 0)
    out["pid"] = pid
    if not pid:
        out["phase"] = "stopped"
        return out
    out["phase"] = "failed" if state.get("phase") == "failed" else "dialling"
    # Up only with the session's id known: the daemon writes its state each
    # second and pppd's ip-up writes at once, and a dial that took under a
    # second was read up with session 0 - and then "dialled again" with 1
    # (measured in lab/pppoe-client.sh).
    if ipcp and ipcp.get("up") and int(ipcp.get("pid") or 0) == pid \
            and _host(ipcp.get("local")) and int(state.get("session") or 0):
        out.update(phase="up",
                   session=int(state.get("session") or 0),
                   concentrator=str(state.get("concentrator")
                                    or ipcp.get("peer_mac") or "").lower(),
                   local=ipcp["local"], remote=str(ipcp.get("remote") or ""),
                   dns=[d for d in ipcp.get("dns") or [] if _host(d)],
                   ifname=str(ipcp.get("ifname") or ""),
                   since=float(ipcp.get("at") or 0))
    return out


def _host(text) -> bool:
    """Is `text` a unicast IPv4 address?"""
    try:
        ip = ipaddress.IPv4Address(str(text))
    except ValueError:
        return False
    return not (ip.is_unspecified or ip.is_multicast)


def sync_actions(wans, links: dict, dp: dict, addrs: dict) -> list:
    """
    What makes the dataplane hold what the container says (#643), as
    [(verb, wan, ...)] in the order they are done:

      ("admin", wan, ifname, True|False)           the interface up or down
      ("up", wan, ifname, session, concentrator)   bpa_pppoe_client_session_set
      ("down", wan, ifname)                        the same, taken away
      ("addr_del", wan, ifname, "a/len")
      ("addr_add", wan, ifname, "a/32")

    THE INTERFACE GOES DOWN WITH THE SESSION, and up before the next one:
    `show interface` says what the link is, and nothing of the box's own
    is sent into a session that is not there. The routes through it the
    plugin has taken out of the FIB as the session ended - Linux deletes
    its own on the way down and says nothing to linux_nl, which kept the
    session's path in the dataplane's default beside WAN2's, ATTACHED, and
    a tunnel's destination resolved as on-link on WAN2 (measured in
    lab/pppoe-client.sh; route_lines() has the other shape that was tried).

    `wans` are the WANs configured to dial, `links` merge_state()'s per WAN,
    `dp` parse_show()'s and `addrs` the dataplane's addresses per interface.
    A WAN the dataplane has no interface for yet is left: the commit makes
    it. A session given again with another id or concentrator - a redial
    the watcher did not see go down - is given again; an address that
    moved is taken off before the new one goes on.
    """
    out = []
    for wan in sorted(wans):
        d = dp.get(wan)
        if d is None:
            continue
        ifname = d["ifname"]
        link = links.get(wan) or {}
        have = [a for a in addrs.get(ifname, []) if ":" not in a]
        if link.get("phase") == "up" and link.get("session") \
                and link.get("concentrator"):
            want = f"{link['local']}/32"
            if not d["up"] or d["session"] != link["session"] \
                    or d["peer"] != link["concentrator"]:
                out.append(("admin", wan, ifname, True))
                out.append(("up", wan, ifname, link["session"],
                            link["concentrator"]))
            for a in have:
                if a != want:
                    out.append(("addr_del", wan, ifname, a))
            if want not in have:
                out.append(("addr_add", wan, ifname, want))
            continue
        if d["up"]:
            # The session first: the plugin takes the linux_cp routes
            # through the interface out of the FIB as it ends it
            # (bpa_pppoe_client_flush_routes), before Linux - told nothing
            # by its own kernel when the interface goes down - hands
            # zebra's next default to linux_nl. Measured in
            # lab/pppoe-client.sh both ways round without that flush: the
            # dataplane's default kept the session's path beside WAN2's,
            # and its ATTACHED flag.
            out.append(("down", wan, ifname))
            out.append(("admin", wan, ifname, False))
        for a in have:
            out.append(("addr_del", wan, ifname, a))
    return out


def route_lines(dp: dict, addrs: dict, distances: dict, linux_names: dict,
                tag: int, default_distance: int, peers: dict) -> dict:
    """
    The default routes the sessions give, as FRR's statements in
    wan.route_lines()' shape: {"": [`ip route 0.0.0.0/0 <the concentrator's
    address> <the session interface's Linux end> tag <tag> <distance>
    onlink`]}. Only for a WAN still configured to dial (`distances`,
    {wan: distance, 0 for the default}) whose session the dataplane carries,
    whose interface holds the session's address, and whose concentrator's
    address IPCP gave (`peers`, {wan: address}).

    THROUGH THE PEER, ONLINK (#645). An interface route - `ip route 0.0.0.0/0
    <interface>`, which 0.157.5 installed - reaches the dataplane as an
    ATTACHED default, and on an installed box VPP 26.06 put an exclusive
    drop at preference 0 beside its path: the default forwarded nothing
    (measured against RouterOS 7.24.5, `show ip fib 0.0.0.0/0`), while the
    box's own pings, which leave by the Linux pair, went through. The same
    interface route to any other prefix, and the default through the peer
    onlink, forwarded. The peer form was set aside once because a session's
    end left its path beside WAN2's; the plugin now takes every linux_cp
    path through the interface out as the session ends
    (bpa_pppoe_client_flush_routes), gateway paths with the rest.
    """
    lines = []
    for wan in sorted(distances):
        d = dp.get(wan)
        if not d or not d["up"]:
            continue
        ifname = d["ifname"]
        peer = (peers or {}).get(wan)
        if not [a for a in addrs.get(ifname, []) if ":" not in a] \
                or ifname not in linux_names or not _host(peer):
            continue
        dist = int(distances.get(wan) or default_distance)
        # In FRR's own order, `onlink` last: the watcher compares these
        # lines with the running configuration's, and FRR 10.7 prints
        # `ip route 0.0.0.0/0 <peer> <dev> tag <tag> <distance> onlink`.
        lines.append(f"ip route 0.0.0.0/0 {peer} {linux_names[ifname]} "
                     f"tag {tag} {dist} onlink")
    return {"": lines} if lines else {}


def resolvers(links: dict, distances: dict, default_distance: int) -> list:
    """[(distance, wan, [resolvers])] for each WAN whose session is up and
    gave resolvers - wan.dns_servers()' candidates, for the box to pick the
    preferred among those and the leases'."""
    out = []
    for wan in sorted(distances):
        link = links.get(wan) or {}
        if link.get("phase") == "up" and link.get("dns"):
            out.append((int(distances.get(wan) or default_distance), wan,
                        list(link["dns"])[:3]))
    return out


#: pppd's words for a dial refused, as opposed to a session that ended.
DIAL_REFUSALS = ("PAP authentication failed", "CHAP authentication failed",
                 "Timeout waiting for PAD", "Unable to complete PPPoE",
                 "PADO: Service-Name-Error", "PADS: Service-Name-Error",
                 "Peer refused")


def link_events(before: dict, after: dict) -> list:
    """
    What changed between two readings of the links (merge_state() per
    WAN), as [{"what": "up" | "down" | "failed" | "changed", "wan", ...}]:
    a session up (and with what), one ended, a dial refused with the reason
    pppd gave - said once per reason, so a password that is wrong is one
    line and not one every five seconds, and not again for the session
    that just ended - and an address that changed across a redial the
    reading did not see go down.
    """
    out = []
    for wan in sorted(set(before) & set(after)):
        a, b = before[wan], after[wan]
        if b.get("phase") == "up" and (a.get("phase") != "up"
                                       or a.get("local") != b.get("local")
                                       or a.get("session") != b.get("session")):
            what = "up" if a.get("phase") != "up" else "changed"
            out.append({"what": what, "wan": wan, "local": b.get("local"),
                        "old": a.get("local", ""),
                        "remote": b.get("remote"),
                        "session": b.get("session"),
                        "concentrator": b.get("concentrator")})
        elif a.get("phase") == "up" and b.get("phase") != "up":
            out.append({"what": "down", "wan": wan, "local": a.get("local"),
                        "reason": b.get("reason", "")})
        # A refusal while dialling. A session that ended is said by its
        # "down", with the reason when pppd gave it in time - unless that
        # reason is a dial refused (a password changed to a wrong one ends
        # the session and is refused in the same reading: measured).
        if b.get("reason") and (b.get("reason"), b.get("reason_at")) != \
                (a.get("reason"), a.get("reason_at")) \
                and b.get("phase") != "up" \
                and (a.get("phase") != "up"
                     or b["reason"].startswith(DIAL_REFUSALS)):
            out.append({"what": "failed", "wan": wan,
                        "reason": b["reason"]})
    return out


def event_text(ev):
    """(severity, sentence) of one link event, for `show log` (kind
    pppoe-client)."""
    if ev["what"] == "up":
        return ("info", f"PPPoE: {ev['wan']} dialled session "
                f"{ev['session']} with {ev['concentrator']}, address "
                f"{ev['local']}, peer {ev['remote'] or '-'}")
    if ev["what"] == "changed":
        return ("notice", f"PPPoE: {ev['wan']} dialled again, session "
                f"{ev['session']}, address {ev['old'] or '-'} to "
                f"{ev['local']}")
    if ev["what"] == "down":
        why = f": {ev['reason']}" if ev.get("reason") else ""
        return ("warning", f"PPPoE: {ev['wan']} lost its session on "
                f"{ev['local']}; its default route is gone{why}")
    return ("warning", f"PPPoE: {ev['wan']} could not dial: {ev['reason']}")


def uptime_text(seconds) -> str:
    """`3 s`, `4 min 12 s`, `2 h 5 min`, `3 d 4 h`."""
    s = max(0, int(seconds))
    if s < 60:
        return f"{s} s"
    if s < 3600:
        return f"{s // 60} min {s % 60} s"
    if s < 86400:
        return f"{s // 3600} h {s % 3600 // 60} min"
    return f"{s // 86400} d {s % 86400 // 3600} h"


#: How show pppoe client says a phase.
PHASE_WORDS = {"up": "up", "dialling": "dialling: no session yet",
               "failed": "dialling: refused", "stopped": "not dialling",
               "unknown": "not running: the pppoe-client container says "
                          "nothing"}


def client_rows(r: dict) -> list:
    """`show pppoe client`'s rows for one WAN, from a Shell.pppoe_client_data()
    row: the link, what it was given, and why it is not up when it is not."""
    out = [f"  {r['interface']}  {PHASE_WORDS.get(r['state'], r['state'])}"]
    if r["state"] == "up":
        out += [f"    session       {r['session_id']}, concentrator "
                f"{r['concentrator'] or '-'}",
                f"    address       {r['address']}, peer {r['peer'] or '-'}"]
    out.append(f"    interface     {r['session_interface'] or '-'}, default "
               f"route at distance {r['distance']}"
               + (", preferred" if r["preferred"] else ""))
    if r["state"] == "up":
        out.append(f"    resolvers     {', '.join(r['dns']) or '-'}")
        out.append(f"    up for        {uptime_text(r['uptime_seconds'])}")
    out.append(f"    username      {r['username'] or '-'}"
               + (f", service {r['service']}" if r["service"] else ""))
    if r["last_failure"]:
        out.append(f"    last failure  {r['last_failure']}"
                   + (f", {uptime_text(r['last_failure_seconds'])} ago"
                      if r["last_failure_seconds"] >= 0 else ""))
    if r["followed_by"]:
        out.append(f"    followed by   {', '.join(r['followed_by'])}")
    return out
