"""
Steering by prefix and DSCP (#642, docs/sdwan.md sections 2.4 and 6.2).

    traffic-steering
     interface ens20
     rule VOICE
      match dscp ef
      via tun1
      exit
     rule BRANCH-B
      match destination 203.0.113.0/24
      via tun1
      exit
     exit

Traffic that arrives on a listed interface and matches a rule's destination
prefix, its DSCP, or both, is sent over the rule's tunnel; when that tunnel
cannot carry it, it goes where the routing table sends it.

THE MECHANISM IS THE CLASSIFIER AND THE FIB, NOT abf, and docs/sdwan.md 2.4
has the measurement (lab/sdwan-steer-study.sh, VPP 26.06): abf cannot match
DSCP, overrides the classifier on a packet both match, ignores a path's
preference for IPv6 and drops with no fallback path. So, per family:

  * table A, on each listed interface's input, matches the DSCP bits of the
    FRAME - IPv4 0xfc at frame offset 15, IPv6 0x0fc0 over offsets 14-15, so
    ECN never matters (measured: a mask of the whole TOS byte missed EF with
    ECT(1)) - one session per DSCP a rule names, each sending the packet to
    that DSCP's policy table;
  * on a miss table A chains to table B, which matches the IP version nibble
    (every packet of the family: a mask of nothing is refused, -7) and sends
    it to the "any DSCP" policy table;
  * a rule's prefix is a route in the policy table of its DSCP, and a rule
    for any DSCP is a route in every policy table - so the most specific
    prefix decides between rules, as everywhere else on a router; a rule with
    no destination is its table's default route;
  * every steered path is followed by the same prefix "lookup in table <the
    interface's table>" at the next preference, and every table ends in a
    default that looks up the interface's table and holds the box's own and
    connected prefixes as lookups there (measured: without them a rule for
    any destination tunnelled a packet to the box's own LAN address).

A tunnel that goes down falls back by preference in the dataplane itself. A
tunnel DEMOTED by its measured quality (quality.py) or whose BFD session is
down is still up to the dataplane, so the path prober (Steerer, below, run
by `prismash --watch-quality`) takes its steered paths out of the policy
tables and puts them back when it recovers.

WHY THE FRAME AND NOT THE PACKET. The classifier reads from the start of the
buffer, the Ethernet header: its `l3` masks start 14 bytes in (measured: a
stream sent straight into ip4-input, with no Ethernet header, missed every
packet). A VLAN tag moves the IP header four bytes further, so a
sub-interface is refused rather than classified at the wrong byte - a case
the measurement did not cover. A tunnel and a loopback deliver no frame.

THIS FILE has the pure half - the statements, what commit check refuses, the
plan of tables, sessions and routes, the screens - then the dataplane half
over the binary API (build, teardown, read back), then the Steerer.
"""
import ipaddress
import json
import os
import re
import time

from system import is_number

#: The words, at the top of configuration mode and under it.
HIERARCHY = "traffic-steering"
RULE_LEVEL = "rule"

#: What the commit writes - the statements, the plan and what it applied -
#: for the prober and the read-back; and where the prober says what each
#: rule is doing, which the screens, the API and the SNMP agent read.
CONF_PATH = os.environ.get("PRISMA_STEERING_CONF",
                           "/etc/prisma-routing/steering.json")
STATE_PATH = os.environ.get("PRISMA_STEERING_STATE",
                            "/run/prisma-routing/steering.json")
#: A state older than this is a prober that stopped: nothing is served.
STALE = 10

#: THE POLICY TABLES' IDS: TABLE_BASE + the DSCP (0-63), and TABLE_ANY for
#: "any DSCP". A user VRF in TABLE_BASE..TABLE_LAST is refused at commit
#: check (reserved_vrfs): the policy tables share VPP's table space with the
#: VRFs, one per family. Under 2^31, measured: VPP 26.06's CLI reads a
#: table id as a signed int, and `show ip fib table 4294967046` printed every
#: table instead of that one - the screens and the lab read these tables by
#: id. So EF's IPv4 table reads 2147483046 on `show ip fib`.
TABLE_BASE = 2147483000
TABLE_ANY = TABLE_BASE + 64
TABLE_LAST = 2147483646

#: Bounded so a commit's rebuild stays a few hundred API messages.
RULES_MAX = 256
_NAME = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._-]{0,31}$")
_IFNAME = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._:/-]{0,63}$")

#: RFC 2474's class selectors and RFC 2597's and RFC 3246's code points.
DSCP_NAMES = {"default": 0, "ef": 46,
              **{f"cs{i}": i * 8 for i in range(8)},
              **{f"af{c}{p}": c * 8 + p * 2
                 for c in range(1, 5) for p in range(1, 4)}}

ANY = None
DSCP_SAYS = "<0-63> | ef | af11..af43 | cs0..cs7 | default"
SAYS = ("under 'traffic-steering': interface <name>, rule <name>; under a "
        "rule: match destination <prefix>, match dscp <value>, via <tunnel>")
RULE_SAYS = ("under a rule: match destination <prefix>, match dscp "
             f"{DSCP_SAYS}, via tun<n>")


# ------------------------------------------------------------ the statements

def empty() -> dict:
    """The block, nothing said."""
    return {"interfaces": [], "rules": {}}


def is_empty(held) -> bool:
    """Does `held` say nothing?"""
    return not held or (not held.get("interfaces") and not held.get("rules"))


def new_rule() -> dict:
    """A rule, nothing said: matches nothing yet, steers nowhere."""
    return {"destination": "", "dscp": "", "via": ""}


def dscp_value(word):
    """The DSCP `word` names (a number 0-63 or a name), or None."""
    w = str(word).lower()
    if w in DSCP_NAMES:
        return DSCP_NAMES[w]
    if is_number(w) and 0 <= int(w) <= 63 and str(int(w)) == w:
        return int(w)
    return None


def dscp_word(word) -> str:
    """`word` as written back: a name in lower case, a number as typed."""
    return str(word).lower()


def is_tunnel(name) -> bool:
    """tun0 to tun1023, the names a tunnel takes (config's _is_tunnel)."""
    return (str(name).startswith("tun") and is_number(name[3:])
            and str(int(name[3:])) == name[3:] and int(name[3:]) < 1024)


def prefix_error(text):
    """(network, None) for a prefix with its length and no host bits, or
    (None, why)."""
    try:
        iface = ipaddress.ip_interface(text)
    except ValueError:
        return None, f"{text}: not a prefix; <A.B.C.D/M> or <X:X::/M>"
    if "/" not in text:
        return None, f"{text}: a prefix carries its length"
    if iface.ip != iface.network.network_address:
        return None, f"{text}: host bits set; the network is {iface.network}"
    return iface.network, None


def stage(held, words):
    """
    One `traffic-steering ...` or `no traffic-steering ...` statement - the
    model's words for what is typed under `traffic-steering` and its rules -
    applied to `held`; None, or why not. The file's rule and the prompt's,
    so a saved file cannot hold what the prompt refuses.
    """
    w = list(words)
    neg = w[:1] == ["no"]
    if neg:
        w = w[1:]
    if w[:1] != [HIERARCHY]:
        return SAYS
    w = w[1:]
    if neg and not w:
        held.clear()
        held.update(empty())
        return None
    if not w:
        return SAYS
    kw, args = w[0], w[1:]
    if kw == "interface":
        if len(args) != 1 or not _IFNAME.match(args[0]):
            return "interface <name>: one interface of the dataplane"
        if neg:
            if args[0] not in held["interfaces"]:
                return f"no interface: {args[0]} is not listed here"
            held["interfaces"].remove(args[0])
        elif args[0] not in held["interfaces"]:
            held["interfaces"].append(args[0])
        return None
    if kw != RULE_LEVEL:
        return SAYS
    if not args or not _NAME.match(args[0]):
        return ("rule <name>: 1-32 letters, digits, '.', '_' or '-', "
                "beginning with a letter or a digit")
    name, rest = args[0], args[1:]
    rules = held["rules"]
    if not rest:
        if neg:
            if name not in rules:
                return f"no rule: {name} is not a rule here"
            del rules[name]
            return None
        if name not in rules:
            if len(rules) >= RULES_MAX:
                return f"at most {RULES_MAX} rules"
            rules[name] = new_rule()
        return None
    if name not in rules:
        if neg:
            return f"no rule: {name} is not a rule here"
        if len(rules) >= RULES_MAX:
            return f"at most {RULES_MAX} rules"
        rules[name] = new_rule()
    r = rules[name]
    if rest[:2] == ["match", "destination"]:
        if neg:
            r["destination"] = ""
            return None
        if len(rest) != 3:
            return "match destination <A.B.C.D/M | X:X::/M>"
        net, why = prefix_error(rest[2])
        if why:
            return why
        r["destination"] = str(net)
        return None
    if rest[:2] == ["match", "dscp"]:
        if neg:
            r["dscp"] = ""
            return None
        if len(rest) != 3 or dscp_value(rest[2]) is None:
            return f"match dscp {DSCP_SAYS}"
        r["dscp"] = dscp_word(rest[2])
        return None
    if rest[:1] == ["via"]:
        if neg:
            r["via"] = ""
            return None
        if len(rest) != 2 or not is_tunnel(rest[1]):
            return "via tun<n>: the tunnel this rule's traffic is sent over"
        r["via"] = rest[1]
        return None
    return RULE_SAYS


def rule_body(r) -> list:
    """A rule's statements, as written under it."""
    out = []
    if r.get("destination"):
        out.append(f"match destination {r['destination']}")
    if r.get("dscp") not in ("", None):
        out.append(f"match dscp {r['dscp']}")
    if r.get("via"):
        out.append(f"via {r['via']}")
    return out


def body(held) -> list:
    """The statements under `traffic-steering`, as written there."""
    out = [f"interface {i}" for i in held.get("interfaces", [])]
    for name in sorted(held.get("rules", {})):
        out.append(f"rule {name}")
        out += [f" {x}" for x in rule_body(held["rules"][name])]
        out.append(" exit")
    return out


def nest(held) -> list:
    """The `traffic-steering` block a file carries, or nothing."""
    if is_empty(held):
        return []
    return [HIERARCHY] + [f" {x}" for x in body(held)] + [" exit"]


def denest(numbered):
    """
    The `traffic-steering` block of a file as the statements the model
    holds: `via tun1` under `rule R` is `traffic-steering rule R via tun1`.
    Returns the rewritten [(lineno, line)] and [(lineno, statement, why)]
    for what cannot be read at its depth; the statements are checked by
    stage(), the prompt's rule. Lines after the routing header are FRR's.
    """
    out, bad = [], []
    depth, rule = 0, ""
    routing = False
    for n, raw in numbered:
        s = raw.strip()
        if routing or s == "! routing":
            routing = True
            out.append((n, raw))
            continue
        if depth == 0:
            if s == HIERARCHY:
                depth = 1
            elif s == f"no {HIERARCHY}":
                out.append((n, s))
            else:
                out.append((n, raw))
            continue
        if not s or s.startswith("!"):
            continue
        if s in ("exit", "quit", "end"):
            depth -= 1
            rule = ""
            continue
        w = s.split()
        neg = w[:1] == ["no"]
        if depth == 1:
            if w[:1] == [RULE_LEVEL] and len(w) == 2:
                depth, rule = 2, w[1]
                out.append((n, f"{HIERARCHY} {s}"))
            elif neg:
                out.append((n, f"no {HIERARCHY} {' '.join(w[1:])}"))
            else:
                out.append((n, f"{HIERARCHY} {s}"))
            continue
        if neg:
            out.append((n, f"no {HIERARCHY} {RULE_LEVEL} {rule} "
                           f"{' '.join(w[1:])}"))
        else:
            out.append((n, f"{HIERARCHY} {RULE_LEVEL} {rule} {s}"))
    if depth:
        bad.append((numbered[-1][0] if numbered else 0, HIERARCHY,
                    "the block does not end: every level closes with "
                    "'exit'"))
    return out, bad


# ------------------------------------------------------------ the facts

def _vrf(cfg, name) -> int:
    """The table interface `name` is in, in `cfg`."""
    v = (getattr(cfg, "vrfs", {}) or {}).get(name, 0)
    return int(v) if is_number(str(v)) else 0


def tunnel_far(addresses, family):
    """
    The far end of a tunnel's /30 or /31 (IPv6 /126 or /127) of `family`, or
    "" - the next hop a steered path names. An empty one is a path through
    the interface alone, which a point-to-point tunnel resolves by itself.
    """
    import quality
    for a in addresses or []:
        try:
            ip = ipaddress.ip_interface(a)
        except ValueError:
            continue
        if ip.version == family:
            return quality.far_end(a) or ""
    return ""


def families_of(rule, tunnel_addresses) -> list:
    """
    The families a rule steers: its destination's, or - with no destination -
    every family its tunnel holds an address of.
    """
    if rule.get("destination"):
        return [ipaddress.ip_network(rule["destination"]).version]
    fams = set()
    for a in tunnel_addresses or []:
        try:
            fams.add(ipaddress.ip_interface(a).version)
        except ValueError:
            pass
    return sorted(fams)


def own_prefixes(cfg, vrf, extra=None) -> dict:
    """
    {4: [...], 6: [...]} - the networks of every address this configuration
    (and `extra`, {interface: [address]} the dataplane holds beyond it, a
    lease's) puts in table `vrf`: looked up in that table from every policy
    table, so a rule never takes a packet for the box itself or for a subnet
    it is connected to.
    """
    out = {4: set(), 6: set()}
    addrs = dict(getattr(cfg, "addresses", {}) or {})
    for k, v in (extra or {}).items():
        addrs[k] = list(addrs.get(k, [])) + list(v)
    for name, lst in addrs.items():
        if _vrf(cfg, name) != vrf:
            continue
        for a in lst or []:
            try:
                net = ipaddress.ip_interface(a).network
            except ValueError:
                continue
            if net.is_link_local:
                continue
            out[net.version].add(net)
    return {f: [str(n) for n in sorted(out[f],
                                       key=lambda n: (int(n.network_address),
                                                      n.prefixlen))]
            for f in out}


def reserved_vrfs(cfg) -> list:
    """The tables `cfg` names that are the policy tables' (TABLE_BASE ..
    TABLE_LAST): an interface's `vrf`, a tunnel's underlay, a VRF device's
    table."""
    seen = set()
    for t in (getattr(cfg, "vrfs", {}) or {}).values():
        seen.add(t)
    for spec in (getattr(cfg, "tunnels", {}) or {}).values():
        seen.add(spec.get("underlay", 0))
    for t in (getattr(cfg, "vrf_devices", {}) or {}).values():
        seen.add(t)
    return sorted(int(t) for t in seen if is_number(str(t))
                  and TABLE_BASE <= int(t) <= TABLE_LAST)


def interface_kind_error(cfg, name):
    """Why `name` cannot be a steering interface, or None: a tunnel, a
    loopback and a sub-interface deliver no plain Ethernet frame."""
    if is_tunnel(name):
        return "a tunnel delivers no Ethernet frame for the classifier"
    if name in (getattr(cfg, "loopbacks", set()) or set()) or \
            re.match(r"^loop\d+$", name):
        return "a loopback receives no traffic from a LAN"
    if "." in name or name in (getattr(cfg, "vlans", {}) or {}):
        return ("a VLAN tag moves the IP header 4 bytes, and the classifier "
                "reads the frame at a fixed offset")
    return None


def check(held, cfg) -> list:
    """
    What makes the block one the dataplane cannot carry, as [(verdict,
    prose)]; empty when it can. Asked by `commit check`, with `cfg` the
    candidate. The verdict carries no operator word (#363); the prose does.
    """
    out = []
    rules = held.get("rules", {}) or {}
    ifaces = held.get("interfaces", []) or []
    tunnels = getattr(cfg, "tunnels", {}) or {}
    addresses = getattr(cfg, "addresses", {}) or {}
    for t in reserved_vrfs(cfg):
        out.append(("traffic-steering: a table of its own in use",
                    f"table {t} is in {TABLE_BASE}-{TABLE_LAST}, the policy "
                    "tables traffic-steering makes in the dataplane; give "
                    "that VRF another number"))
    if is_empty(held):
        return out
    if rules and not ifaces:
        out.append(("traffic-steering: rules and no interface",
                    "'interface <name>' under traffic-steering says where "
                    "the rules apply: the LAN the traffic arrives on"))
    if ifaces and not rules:
        out.append(("traffic-steering: an interface and no rule",
                    "'rule <name>' under traffic-steering, with a match and "
                    "'via tun<n>'"))
    cgnat = getattr(cfg, "interfaces", {}) or {}
    vrfs = set()
    for name in ifaces:
        why = interface_kind_error(cfg, name)
        if why:
            out.append(("traffic-steering: not a LAN interface",
                        f"{name}: {why}"))
        if name in cgnat:
            out.append(("traffic-steering: an interface with CGNAT",
                        f"{name} is a CGNAT {cgnat[name]} interface; the "
                        "classifier and the translation on one interface "
                        "were not measured together, so they are not "
                        "combined"))
        vrfs.add(_vrf(cfg, name))
    if len(vrfs) > 1:
        out.append(("traffic-steering: interfaces in two tables",
                    "every listed interface must be in one VRF: "
                    + ", ".join(f"{n} in {_vrf(cfg, n)}" for n in ifaces)))
    vrf = min(vrfs) if vrfs else 0
    own = own_prefixes(cfg, vrf)
    seen = {}
    for name in sorted(rules):
        r = rules[name]
        if not r.get("destination") and r.get("dscp") in ("", None):
            out.append(("traffic-steering: a rule with no match",
                        f"rule {name} matches neither a destination nor a "
                        "DSCP; 'match destination <prefix>' or 'match dscp "
                        "<value>', or both"))
        via = r.get("via")
        if not via:
            out.append(("traffic-steering: a rule with no tunnel",
                        f"rule {name}: 'via tun<n>' says where its traffic "
                        "goes"))
            continue
        if via not in tunnels:
            out.append(("traffic-steering: no such tunnel",
                        f"rule {name} is via {via}, and this configuration "
                        "has no such tunnel"))
            continue
        taddr = addresses.get(via, [])
        fams = families_of(r, taddr)
        tfams = set(families_of({"destination": ""}, taddr))
        if not fams or not set(fams) <= tfams:
            fam = fams[0] if fams else 4
            out.append(("traffic-steering: the tunnel has no such family",
                        f"rule {name} steers IPv{fam} and {via} has no "
                        f"IPv{fam} address to carry it"
                        if fams else
                        f"rule {name}: {via} has no address, so nothing can "
                        "be steered over it"))
        if _vrf(cfg, via) != vrf and ifaces:
            out.append(("traffic-steering: a tunnel in another table",
                        f"rule {name} is via {via}, in table "
                        f"{_vrf(cfg, via)}, and the interfaces are in table "
                        f"{vrf}: steering would carry traffic between "
                        "tables"))
        if r.get("destination"):
            net = ipaddress.ip_network(r["destination"])
            for p in own.get(net.version, []):
                pn = ipaddress.ip_network(p)
                if net.subnet_of(pn):
                    out.append(("traffic-steering: a rule for the box's own "
                                "subnet",
                                f"rule {name}: {net} is inside {p}, a subnet "
                                "this box is connected to; it stays "
                                "where the routing table sends it"))
                    break
        dv = dscp_value(r["dscp"]) if r.get("dscp") not in ("", None) \
            else ANY
        key = (r.get("destination") or "", dv)
        if key in seen and (r.get("destination") or dv is not ANY):
            out.append(("traffic-steering: two rules with one match",
                        f"rules {seen[key]} and {name} match the same "
                        "destination and DSCP; one of them would never be "
                        "used"))
        seen.setdefault(key, name)
    return out


# ------------------------------------------------------------ the plan

def table_of(dscp) -> int:
    """The policy table of `dscp` (ANY for "any DSCP")."""
    return TABLE_ANY if dscp is ANY else TABLE_BASE + int(dscp)


def _default(family) -> str:
    return "0.0.0.0/0" if family == 4 else "::/0"


def plan(held, cfg, extra=None) -> dict:
    """
    What the dataplane is given for `held` in `cfg` (the configuration as
    committed; `extra` the addresses the dataplane holds beyond it):
    {"vrf", "interfaces", "tunnels": {name: [networks]}, "families": {"4":
    {"tables": {"46": id, "any": id}, "sessions": [{"table": "A"|"B",
    "dscp", "to"}], "entries": [{"table", "prefix", "candidates": [{"rule",
    "tunnel", "nh"}]}], "local": [...]}}}. Pure, so the commit compares two
    plans to decide whether anything changed.
    """
    rules = held.get("rules", {}) or {}
    ifaces = list(held.get("interfaces", []) or [])
    addresses = getattr(cfg, "addresses", {}) or {}
    vrf = _vrf(cfg, ifaces[0]) if ifaces else 0
    own = own_prefixes(cfg, vrf, extra)
    out = {"vrf": vrf, "interfaces": ifaces, "tunnels": {}, "families": {}}
    for fam in (4, 6):
        mine = []
        for name in sorted(rules):
            r = rules[name]
            if not r.get("via") or (not r.get("destination")
                                    and r.get("dscp") in ("", None)):
                continue
            taddr = addresses.get(r["via"], [])
            if fam not in families_of(r, taddr):
                continue
            dv = dscp_value(r["dscp"]) if r.get("dscp") not in ("", None) \
                else ANY
            mine.append((name, r, dv, tunnel_far(taddr, fam)))
            nets = []
            for a in taddr:
                try:
                    nets.append(str(ipaddress.ip_interface(a).network))
                except ValueError:
                    pass
            out["tunnels"][r["via"]] = nets
        if not mine:
            continue
        dscps = sorted({dv for _, _, dv, _ in mine if dv is not ANY})
        tables = {str(d): table_of(d) for d in dscps}
        tables["any"] = TABLE_ANY
        entries = []
        for key in [str(d) for d in dscps] + ["any"]:
            d = ANY if key == "any" else int(key)
            by_prefix = {_default(fam): []}
            # The rules of this DSCP first, then those for any DSCP: in EF's
            # table an EF rule and an any-DSCP rule for one prefix are both
            # candidates, and the EF one is more specific.
            for spec in (True, False):
                for name, r, dv, nh in mine:
                    if (dv is not ANY) != spec:
                        continue
                    if dv is not ANY and dv != d:
                        continue
                    p = r.get("destination") or _default(fam)
                    cands = by_prefix.setdefault(p, [])
                    if all(c["tunnel"] != r["via"] for c in cands):
                        cands.append({"rule": name, "tunnel": r["via"],
                                      "nh": nh})
            for p in sorted(by_prefix, key=_prefix_key):
                entries.append({"table": tables[key], "prefix": p,
                                "candidates": by_prefix[p]})
        sessions = [{"table": "A", "dscp": d, "to": table_of(d)}
                    for d in dscps]
        sessions.append({"table": "B", "dscp": None, "to": TABLE_ANY})
        out["families"][str(fam)] = {
            "tables": tables, "sessions": sessions, "entries": entries,
            "local": own[fam]}
    return out


def _prefix_key(p):
    n = ipaddress.ip_network(p)
    return (n.prefixlen, int(n.network_address))


def suppressed_rules(conf_plan, suppressed) -> set:
    """The rules whose tunnel is in `suppressed` (a set of tunnel names)."""
    out = set()
    for f in (conf_plan.get("families") or {}).values():
        for e in f.get("entries", []):
            for c in e["candidates"]:
                if c["tunnel"] in suppressed:
                    out.add(c["rule"])
    return out


# ------------------------------------------------------------ the classifier

def mask_hex(family, what) -> str:
    """
    The 16 bytes a classifier table matches on, from the frame's start:
    "dscp" - IPv4's TOS byte at offset 15 less its ECN bits (0xfc), IPv6's
    traffic class over offsets 14-15 less ECN (0x0fc0); "version" - the IP
    version nibble at offset 14. docs/sdwan.md 2.4 measured each.
    """
    b = bytearray(16)
    if what == "dscp":
        if family == 4:
            b[15] = 0xFC
        else:
            b[14], b[15] = 0x0F, 0xC0
    else:
        b[14] = 0xF0
    return b.hex()


def match_hex(family, dscp) -> str:
    """The 16 bytes a session matches: `dscp` in its place, or - for None -
    the version nibble of `family`."""
    b = bytearray(16)
    if dscp is None:
        b[14] = 0x40 if family == 4 else 0x60
    elif family == 4:
        b[15] = (int(dscp) << 2) & 0xFC
    else:
        v = (int(dscp) << 6) & 0x0FC0
        b[14], b[15] = v >> 8, v & 0xFF
    return b.hex()


NOT_SET = 0xFFFFFFFF
_NO_LABELS = [{}] * 16


def lookup_path(family, table, preference) -> dict:
    """A path that looks the packet up again in `table` (VPP's deag)."""
    v6 = family == 6
    return {"sw_if_index": NOT_SET, "table_id": int(table), "weight": 1,
            "preference": int(preference), "proto": 1 if v6 else 0,
            "nh": {"address": {"ip6" if v6 else "ip4":
                               "::" if v6 else "0.0.0.0"}},
            "label_stack": _NO_LABELS}


def tunnel_path(family, index, nh, preference) -> dict:
    """A path over the tunnel at sw_if_index `index`, to `nh` or - with
    none - through the interface alone."""
    v6 = family == 6
    return {"sw_if_index": int(index), "table_id": 0, "weight": 1,
            "preference": int(preference), "proto": 1 if v6 else 0,
            "nh": {"address": {"ip6" if v6 else "ip4":
                               nh or ("::" if v6 else "0.0.0.0")}},
            "label_stack": _NO_LABELS}


def entry_paths(family, entry, vrf, index_of, suppressed=()) -> list:
    """
    The paths of one entry: candidate i at preference i - a tunnel the
    dataplane does not have, or one in `suppressed`, left out - then the
    lookup in the interfaces' table behind them all.
    """
    paths = []
    for i, c in enumerate(entry["candidates"]):
        idx = index_of.get(c["tunnel"])
        if idx is None or c["tunnel"] in suppressed:
            continue
        paths.append(tunnel_path(family, idx, c["nh"], i))
    paths.append(lookup_path(family, vrf, len(entry["candidates"])))
    return paths


def _ok(r) -> bool:
    return getattr(r, "state", "") == "ok"


def _route(api, table, prefix, paths, is_add=True, multipath=False):
    return api.call("ip_route_add_del", {
        "is_add": is_add, "is_multipath": multipath,
        "route": {"table_id": int(table), "prefix": prefix,
                  "n_paths": len(paths), "paths": paths}})


def index_map(api) -> dict:
    """{interface name: sw_if_index} from one dump; {} when it fails."""
    r = api.dump("sw_interface_dump", {"sw_if_index": NOT_SET,
                                       "name_filter_valid": False,
                                       "name_filter": ""})
    if not _ok(r):
        return {}
    return {row.get("interface_name"): row.get("sw_if_index")
            for row in r.fields.get("rows", [])}


def link_states(api) -> dict:
    """{interface name: (admin up, link up)} from one dump; {} on failure."""
    r = api.dump("sw_interface_dump", {"sw_if_index": NOT_SET,
                                       "name_filter_valid": False,
                                       "name_filter": ""})
    if not _ok(r):
        return {}
    out = {}
    for row in r.fields.get("rows", []):
        f = row.get("flags", 0)
        if isinstance(f, str):
            up = ("ADMIN_UP" in f, "LINK_UP" in f)
        elif isinstance(f, (list, tuple)):
            up = (any("ADMIN_UP" in str(x) for x in f),
                  any("LINK_UP" in str(x) for x in f))
        else:
            up = (bool(int(f) & 1), bool(int(f) & 2))
        out[row.get("interface_name")] = up
    return out


def teardown(api, applied, index_of) -> list:
    """
    Take out of the dataplane what `applied` (build()'s record) says was put
    there, and every route in a policy table (TABLE_BASE..TABLE_LAST): the
    input tables off each interface first - an interface keeps the table it
    was given until it is told otherwise - then the sessions, then the
    classifier tables, then the policy tables' routes.

    THE POLICY TABLES THEMSELVES ARE KEPT, empty, and that is measured: on
    VPP 26.06 a table deleted and made again forwarded nothing - the new
    table's mtrie held no leaf for its default route, `show ip fib` showed
    the route and every packet looked up there was dropped (lab/sdwan-
    steer.sh, a rule added while two others steered). A table kept and
    refilled forwards. They go when the dataplane restarts.

    Returns what failed, as prose; a dataplane that restarted has nothing
    to take out, and its refusals are not failures.
    """
    failed = []
    applied = applied or {}
    for name in applied.get("interfaces", []):
        idx = index_of.get(name)
        for fam, t in (applied.get("classify") or {}).items():
            if idx is None or t.get("A") is None:
                continue
            api.call("input_acl_set_interface", {
                "sw_if_index": idx, "is_add": False,
                "ip4_table_index": t["A"] if fam == "4" else NOT_SET,
                "ip6_table_index": t["A"] if fam == "6" else NOT_SET,
                "l2_table_index": NOT_SET})
    for fam, t in (applied.get("classify") or {}).items():
        for s in t.get("sessions", []):
            api.call("classify_add_del_session", {
                "is_add": False, "table_index": t[s["table"]],
                "match_len": 16, "match": bytes.fromhex(s["match"])})
        for k in ("A", "B"):
            if t.get(k) is not None:
                api.call("classify_add_del_table", {
                    "is_add": False, "del_chain": False, "table_index": t[k],
                    # A mask of one vector, though nothing reads it: VPP checks
                    # its length before is_add and refused the delete without
                    # one, -7 (#745: 4 tables left by `no traffic-steering`).
                    "match_n_vectors": 1, "mask_len": 16, "mask": bytes(16)})
    for tid, v6 in policy_tables(api):
        for prefix, paths in sorted((route_paths(api, tid, v6, every=True)
                                     or {}).items()):
            if not paths:
                continue
            r = _route(api, tid, prefix, [], is_add=False)
            if not _ok(r):
                failed.append(f"{prefix} in table {tid}: {r.reason}")
    return failed


def policy_tables(api) -> list:
    """[(table id, is IPv6)] of the policy tables the dataplane has."""
    r = api.dump("ip_table_dump", {})
    if not _ok(r):
        return []
    out = []
    for row in r.fields.get("rows", []):
        t = row.get("table") or {}
        tid = int(t.get("table_id", 0) or 0)
        if TABLE_BASE <= tid <= TABLE_LAST:
            out.append((tid, bool(t.get("is_ip6"))))
    return sorted(out)


def build(api, conf_plan, index_of, suppressed=()) -> tuple:
    """
    Put `conf_plan` (plan()) into the dataplane: per family the policy
    tables and their routes, classifier table B then A chained to it, the
    sessions, and table A on each listed interface's input. Paths over the
    tunnels in `suppressed` are left out - the prober's demotions and BFD
    failures, which a commit carries over rather than undoes. Returns
    (applied record, [failure prose]).
    """
    vrf = conf_plan.get("vrf", 0)
    applied = {"interfaces": [], "classify": {}}
    failed = []
    for fam_s, f in sorted((conf_plan.get("families") or {}).items()):
        fam = int(fam_s)
        v6 = fam == 6
        for key, tid in sorted(f["tables"].items()):
            r = api.call("ip_table_add_del", {
                "is_add": True, "table": {
                    "table_id": tid, "is_ip6": v6,
                    "name": f"steering-{'ip6' if v6 else 'ip4'}-{key}"}})
            if not _ok(r):
                failed.append(f"policy table {tid}: {r.reason}")
                return applied, failed
        for tid in sorted(set(f["tables"].values())):
            for p in f["local"]:
                r = _route(api, tid, p, [lookup_path(fam, vrf, 0)])
                if not _ok(r):
                    failed.append(f"{p} in table {tid}: {r.reason}")
        for e in f["entries"]:
            r = _route(api, e["table"], e["prefix"],
                       entry_paths(fam, e, vrf, index_of, suppressed))
            if not _ok(r):
                failed.append(f"{e['prefix']} in table {e['table']}: "
                              f"{r.reason}")
        rec = {"A": None, "B": None, "sessions": []}
        applied["classify"][fam_s] = rec
        for which, nxt in (("B", NOT_SET), ("A", None)):
            r = api.call("classify_add_del_table", {
                "is_add": True, "del_chain": False, "table_index": NOT_SET,
                "nbuckets": 32 if which == "A" else 2,
                "memory_size": 1 << 20, "skip_n_vectors": 0,
                "match_n_vectors": 1,
                "next_table_index": rec["B"] if nxt is None else nxt,
                "miss_next_index": NOT_SET, "mask_len": 16,
                "mask": bytes.fromhex(mask_hex(
                    fam, "dscp" if which == "A" else "version"))})
            if not _ok(r):
                failed.append(f"classifier table {which}: {r.reason}")
                return applied, failed
            rec[which] = r.fields.get("new_table_index")
        for s in f["sessions"]:
            m = match_hex(fam, s["dscp"])
            r = api.call("classify_add_del_session", {
                "is_add": True, "table_index": rec[s["table"]],
                "hit_next_index": NOT_SET, "opaque_index": NOT_SET,
                "advance": 0, "action": 2 if v6 else 1,
                "metadata": s["to"], "match_len": 16,
                "match": bytes.fromhex(m)})
            if not _ok(r):
                failed.append(f"classifier session {m}: {r.reason}")
            else:
                rec["sessions"].append({"table": s["table"], "match": m})
        for name in conf_plan.get("interfaces", []):
            idx = index_of.get(name)
            if idx is None:
                failed.append(f"{name}: the dataplane does not have it")
                continue
            # VPP answers "ok" to an add over a table and changes nothing (#744).
            r = api.call("classify_table_by_interface", {"sw_if_index": idx})
            field = "ip6_table_id" if v6 else "ip4_table_id"
            if _ok(r) and r.fields.get(field, NOT_SET) not in (NOT_SET, rec["A"]):
                failed.append(f"{name}: flowspec holds its input classifier")
                continue
            r = api.call("input_acl_set_interface", {
                "sw_if_index": idx, "is_add": True,
                "ip4_table_index": rec["A"] if not v6 else NOT_SET,
                "ip6_table_index": rec["A"] if v6 else NOT_SET,
                "l2_table_index": NOT_SET})
            if not _ok(r):
                failed.append(f"{name}: input table: {r.reason}")
            elif name not in applied["interfaces"]:
                applied["interfaces"].append(name)
    return applied, failed


def held_by_dataplane(api, conf, index_of) -> bool:
    """
    Does the dataplane hold what `conf` (read_conf()) says was applied: each
    interface's input table, and the policy tables? A dataplane that
    restarted holds none of it, and the running configuration then reads no
    `traffic-steering`, so the next commit - or the reapply - builds it.
    """
    applied = conf.get("applied") or {}
    fams = (conf.get("plan") or {}).get("families") or {}
    if not fams:
        return True
    for name in (conf.get("plan") or {}).get("interfaces", []):
        idx = index_of.get(name)
        if idx is None:
            return False
        r = api.call("classify_table_by_interface", {"sw_if_index": idx})
        if not _ok(r):
            return False
        for fam, rec in (applied.get("classify") or {}).items():
            got = r.fields.get("ip4_table_id" if fam == "4"
                               else "ip6_table_id")
            if got != rec.get("A"):
                return False
    r = api.dump("ip_table_dump", {})
    if not _ok(r):
        return False
    have = {(int((row.get("table") or {}).get("table_id", 0) or 0),
             bool((row.get("table") or {}).get("is_ip6")))
            for row in r.fields.get("rows", [])}
    for fam, f in fams.items():
        for tid in f["tables"].values():
            if (tid, fam == "6") not in have:
                return False
    return True


def route_paths(api, table, v6, every=False) -> dict:
    """{prefix: [tunnel sw_if_index of each path]} of policy table `table`;
    None when it cannot be read. `every`: {prefix: [every path]} of the
    routes this box put there (a NORMAL path: not VPP's own drop entries)."""
    r = api.dump("ip_route_dump", {"table": {"table_id": int(table),
                                             "is_ip6": bool(v6)}})
    if not _ok(r):
        return None
    out = {}
    for row in r.fields.get("rows", []):
        route = row.get("route") or {}
        p = route.get("prefix")
        if not isinstance(p, str):
            continue
        paths = route.get("paths", [])
        key = str(ipaddress.ip_network(p, strict=False))
        if every:
            out[key] = [x for x in paths if x.get("type", "FIB_API_PATH_TYPE_"
                                                  "NORMAL") in
                        ("FIB_API_PATH_TYPE_NORMAL", 0)]
        else:
            out[key] = [x.get("sw_if_index") for x in paths
                        if x.get("sw_if_index") not in (None, NOT_SET)]
    return out


def reconcile(api, conf_plan, index_of, suppressed) -> tuple:
    """
    The steered paths of `conf_plan` brought to what `suppressed` (tunnel
    names) says, read off the dataplane first: a path missing for a tunnel
    not suppressed is added, one present for a tunnel suppressed is taken
    out. Returns ([what was done, as text], read): `read` False when a table
    could not be read, so nothing was judged.
    """
    vrf = conf_plan.get("vrf", 0)
    done = []
    for fam_s, f in sorted((conf_plan.get("families") or {}).items()):
        fam = int(fam_s)
        have_by_table = {}
        for e in f["entries"]:
            t = e["table"]
            if t not in have_by_table:
                have_by_table[t] = route_paths(api, t, fam == 6)
                if have_by_table[t] is None:
                    return done, False
            have = have_by_table[t].get(e["prefix"], [])
            for i, c in enumerate(e["candidates"]):
                idx = index_of.get(c["tunnel"])
                if idx is None:
                    continue
                want = c["tunnel"] not in suppressed
                if want == (idx in have):
                    continue
                r = _route(api, t, e["prefix"],
                           [tunnel_path(fam, idx, c["nh"], i)],
                           is_add=want, multipath=True)
                if _ok(r):
                    done.append(f"{'added' if want else 'removed'} "
                                f"{e['prefix']} via {c['tunnel']} in table "
                                f"{t}")
            if not e["candidates"] and e["prefix"] not in have_by_table[t]:
                _route(api, t, e["prefix"],
                       entry_paths(fam, e, vrf, index_of, suppressed))
    return done, True


# ------------------------------------------------------------ the record

def conf_record(held, conf_plan, applied) -> dict:
    """What the commit writes (CONF_PATH): the statements, the plan and what
    build() put in the dataplane."""
    return {"held": {"interfaces": list(held.get("interfaces", [])),
                     "rules": {k: dict(v) for k, v in
                               sorted((held.get("rules") or {}).items())}},
            "plan": conf_plan, "applied": applied or {}}


def read_conf(path=None) -> dict:
    """CONF_PATH as conf_record() wrote it; an empty record when absent."""
    try:
        with open(path or CONF_PATH) as f:
            data = json.load(f)
    except (OSError, ValueError):
        return {"held": empty(), "plan": {}, "applied": {}}
    if not isinstance(data, dict):
        return {"held": empty(), "plan": {}, "applied": {}}
    held = data.get("held") or {}
    return {"held": {"interfaces": list(held.get("interfaces") or []),
                     "rules": dict(held.get("rules") or {})},
            "plan": data.get("plan") or {},
            "applied": data.get("applied") or {}}


def write_conf(record, path=None):
    """The record into CONF_PATH, whole and by a rename - an empty one too,
    so a block removed is a record that says so; (True, "") or (False,
    why). Under the caller's umask: the configuration's."""
    path = path or CONF_PATH
    try:
        tmp = path + ".new"
        with open(tmp, "w") as f:
            json.dump(record, f, indent=1, sort_keys=True)
        os.replace(tmp, path)
    except OSError as e:
        return False, f"could not write {e.filename}: {e.strerror}"
    return True, ""


def read_state(path=None, now=None):
    """(the prober's steering state, why it is unavailable or "")."""
    try:
        with open(path or STATE_PATH) as f:
            data = json.load(f)
    except (OSError, ValueError):
        return {}, ("no prober has written its state: it runs while the box "
                    "has a tunnel")
    if not isinstance(data, dict):
        return {}, "the prober's state is not readable"
    age = (time.time() if now is None else now) - float(data.get("at", 0))
    if age > STALE:
        return data, f"the prober's state is {int(age)} s old"
    return data, ""


def suppressed_now(state, why="") -> set:
    """The tunnels the prober has taken the steered paths off, from its
    state; none when the state is stale - a commit then builds every path,
    and a prober that comes back takes them off again."""
    if why or not state:
        return set()
    return set(state.get("suppressed") or {})


# ------------------------------------------------------------ BFD

def bfd_down(peers, networks) -> dict:
    """
    {tunnel: peer} for each tunnel in `networks` ({tunnel: [network]}) with
    a BFD session (`peers`, FRR's `show bfd peers json` parsed) to an
    address inside one of its networks that is not up. A tunnel with no BFD
    session is not in it: BFD not configured is not BFD down.
    """
    out = {}
    nets = {}
    for t, lst in (networks or {}).items():
        for n in lst:
            try:
                nets.setdefault(t, []).append(ipaddress.ip_network(n))
            except ValueError:
                pass
    for p in peers or []:
        if not isinstance(p, dict):
            continue
        try:
            ip = ipaddress.ip_address(str(p.get("peer", "")))
        except ValueError:
            continue
        for t, lst in nets.items():
            if any(ip.version == n.version and ip in n for n in lst):
                if str(p.get("status", "")).lower() != "up" and t not in out:
                    out[t] = str(ip)
    return out


# ------------------------------------------------------------ the Steerer

class Steerer:
    """
    The prober's half for steering (#642): each second, which tunnels the
    rules must not use - demoted by their measured quality, or with a BFD
    session down - and the policy tables brought to it; each rule's state,
    for the screens, and an event when a rule falls back or resumes. A
    tunnel down is the dataplane's own fallback (by preference) and is only
    said, not acted on.

    `vpp` is the binary API (call, dump), `frr` vtysh as the prober has it,
    `record` the box's record of events.
    """

    #: Seconds between two readings of the dataplane's tables when nothing
    #: changed: a commit rebuilds them, and a dataplane restarted with the
    #: VTY's reapply too, so a reading catches what either missed.
    RECHECK = 5

    def __init__(self, vpp, frr, record=None, conf_path=None,
                 state_path=None):
        self.vpp = vpp
        self.frr = frr
        self.record = record or (lambda ev: None)
        self.conf_path = conf_path or CONF_PATH
        self.state_path = state_path or STATE_PATH
        self.conf = {"held": empty(), "plan": {}, "applied": {}}
        self.mtime = None
        self.suppressed = {}     # tunnel -> why
        self.rules = {}          # rule -> {"status", "reason", "since"}
        self.last_check = 0.0
        self.changed = True
        self.last_done = []

    def load(self):
        """The conf, read again when it changed; True when it was."""
        try:
            m = os.stat(self.conf_path).st_mtime
        except OSError:
            m = None
        if m == self.mtime:
            return False
        self.mtime = m
        self.conf = read_conf(self.conf_path)
        self.changed = True
        return True

    def active(self) -> bool:
        """Is anything steered?"""
        return bool((self.conf.get("plan") or {}).get("families"))

    def judge(self, demoted, bfd) -> dict:
        """
        {tunnel: why its steered paths are off} from `demoted` ({tunnel:
        reason}, the quality prober's) and `bfd` (bfd_down()).
        """
        plan_ = self.conf.get("plan") or {}
        tunnels = set(plan_.get("tunnels") or {})
        sup = {}
        for t in sorted(tunnels):
            if t in demoted:
                sup[t] = f"{t} demoted: {demoted[t]}"
            elif t in bfd:
                sup[t] = f"{t}'s BFD session to {bfd[t]} is down"
        return sup

    def rule_states(self, sup, links, now) -> list:
        """Each rule's state from `sup` and `links`; the events of a rule
        that fell back or resumed, as (rule, status, text)."""
        held = (self.conf.get("held") or {}).get("rules") or {}
        tunnels = set((self.conf.get("plan") or {}).get("tunnels") or {})
        events = []
        for name in sorted(held):
            r = held[name]
            t = r.get("via", "")
            # A tunnel down first: it takes its BFD session with it, and
            # the cause is the tunnel.
            if t not in tunnels:
                status, why = "not applied", "the rule is not in the plan"
            elif t in links and not all(links[t]):
                status = "fallen back"
                why = f"{t} is {'down' if not links[t][0] else 'link down'}"
            elif links and t not in links:
                status, why = "fallen back", f"{t} is not in the dataplane"
            elif t in sup:
                status, why = "fallen back", sup[t]
            else:
                status, why = "steering", ""
            before = self.rules.get(name) or {}
            if before.get("status") != status or \
                    (status == "fallen back"
                     and before.get("reason") != why):
                if before and status == "fallen back":
                    events.append((name, status,
                                   f"rule {name} fell back to the routing "
                                   f"table: {why}"))
                elif before and status == "steering":
                    events.append((name, status,
                                   f"rule {name} steers over {t} again"))
                self.rules[name] = {"status": status, "reason": why,
                                    "since": now, "via": t}
            self.rules[name].update(destination=r.get("destination", ""),
                                    dscp=r.get("dscp", ""))
        for name in [n for n in self.rules if n not in held]:
            self.rules.pop(name)
        return events

    def say(self, events, now):
        """Each event into the box's record."""
        import events as ev_mod
        for name, status, text in events:
            self.record(ev_mod.make_event(
                "routing", "warning" if status == "fallen back" else "notice",
                text, now=now, kind="steering", subject=name,
                reason=(self.rules.get(name) or {}).get("reason", "")
                [:ev_mod.REASON_MAX]))

    def bfd_peers(self):
        """FRR's BFD sessions, [] when FRR cannot be asked."""
        try:
            rc, text = self.frr(["-c", "show bfd peers json"])
        except Exception:      # noqa: BLE001 - no FRR is no session
            return []
        if rc:
            return []
        try:
            data = json.loads(text[text.index("["):]) if "[" in text else []
        except ValueError:
            return []
        return data if isinstance(data, list) else []

    def tick(self, now, demoted):
        """One second: judge, act, say, write. `demoted` is {tunnel:
        reason} of the quality prober's demoted paths."""
        self.load()
        if not self.active():
            if self.rules:
                self.rules = {}
                self.suppressed = {}
            self.write(now)
            return []
        plan_ = self.conf.get("plan") or {}
        bfd = bfd_down(self.bfd_peers(), plan_.get("tunnels"))
        links = link_states(self.vpp)
        sup = self.judge(demoted, bfd)
        done = []
        if set(sup) != set(self.suppressed) or self.changed or \
                now - self.last_check >= self.RECHECK:
            done, read = reconcile(self.vpp, plan_, index_map(self.vpp),
                                   set(sup))
            if read:
                self.last_check = now
                self.changed = False
                self.last_done = done
        self.suppressed = sup
        self.say(self.rule_states(sup, links, now), now)
        self.write(now)
        return done

    def snapshot(self, now) -> dict:
        """The state the screens read."""
        return {"at": round(now, 3), "pid": os.getpid(),
                "suppressed": dict(self.suppressed),
                "rules": {n: {"status": r["status"], "reason": r["reason"],
                              "via": r.get("via", ""),
                              "destination": r.get("destination", ""),
                              "dscp": r.get("dscp", ""),
                              "age": round(now - r["since"])}
                          for n, r in sorted(self.rules.items())}}

    def write(self, now):
        """The state, whole and by rename."""
        tmp = self.state_path + ".new"
        try:
            os.makedirs(os.path.dirname(self.state_path), exist_ok=True)
            with open(tmp, "w") as f:
                json.dump(self.snapshot(now), f, sort_keys=True)
            os.replace(tmp, self.state_path)
        except OSError:
            pass


# ------------------------------------------------------------ the screens

def _age(seconds) -> str:
    import quality
    return quality.age(seconds)


def hits_by_match(text) -> dict:
    """{(classifier table index, match hex): hits} out of `show classify
    tables verbose`."""
    out, table, key = {}, None, None
    for line in (text or "").splitlines():
        s = line.strip()
        w = s.split()
        if len(w) == 4 and is_number(w[0]) and (is_number(w[2]) or
                                                 w[2] == "-1"):
            table = int(w[0])
            continue
        if s.startswith("k: "):
            key = s[3:].strip()
            continue
        m = re.match(r"hits (\d+)", s)
        if m and key is not None and table is not None:
            out[(table, key)] = int(m.group(1))
            key = None
    return out


def route_packets(text) -> int:
    """The packets a route's load-balance counted (`to:[n:bytes]`) on `show
    ip fib table <t> <prefix>`; 0 when none is shown."""
    m = re.search(r"to:\[(\d+):\d+\]", text or "")
    return int(m.group(1)) if m else 0


def rule_rows(conf, state, why, counts=None) -> list:
    """
    [{"name", "destination", "dscp", "via", "status", "reason", "age",
    "packets"}] - one per rule, the reading `show traffic-steering`, the API
    and SNMP share. `counts` is {rule: packets} when the dataplane was read.
    """
    held = (conf.get("held") or {}).get("rules") or {}
    rs = (state.get("rules") or {}) if not why else {}
    out = []
    for name in sorted(held):
        r = held[name]
        s = rs.get(name) or {}
        out.append({"name": name, "destination": r.get("destination", ""),
                    "dscp": r.get("dscp", ""), "via": r.get("via", ""),
                    "status": s.get("status", "") if not why else "",
                    "reason": s.get("reason", ""),
                    "age": int(s.get("age") or 0),
                    "packets": int((counts or {}).get(name, -1))})
    return out


def _wrap(label, text) -> list:
    """`text` under a screen's `label`, folded to 79 columns."""
    import textwrap
    rows = textwrap.wrap(text, 79 - 14) or [""]
    return [f"  {label:<11} {rows[0]}"] + [f"{'':14}{r}" for r in rows[1:]]


def show_rows(conf, rows, why, hits=None) -> list:
    """`show traffic-steering`: the interfaces, then each rule - what it
    matches, the tunnel, its state and why, and the packets it matched -
    and what the classifier counted per DSCP."""
    held = conf.get("held") or empty()
    if is_empty(held):
        return ["nothing is steered: 'traffic-steering' in configuration "
                "mode"]
    plan_ = conf.get("plan") or {}
    fams = sorted(plan_.get("families") or {})
    out = _wrap("interfaces", ", ".join(held.get("interfaces") or []) or "-")
    out += _wrap("families", ", ".join("IPv" + f for f in fams)
                 or "none applied")
    if why:
        out += _wrap("prober", why)
    for r in rows:
        out += _wrap(f"rule {r['name']}" if len(r["name"]) <= 6 else "rule",
                     (f"{r['name']}: " if len(r["name"]) > 6 else "")
                     + f"{r['destination'] or 'any destination'}, "
                     + (f"DSCP {r['dscp']}" if r["dscp"] else "any DSCP")
                     + f", via {r['via']}")
        st = r["status"]
        if st == "steering":
            text = f"steering for {_age(r['age'])}"
        elif st == "fallen back":
            text = f"FALLEN BACK {_age(r['age'])} ago: {r['reason']}"
        elif st:
            text = f"{st}: {r['reason']}" if r["reason"] else st
        else:
            text = "state not known"
        if r["packets"] >= 0:
            text += f"; {r['packets']} packets matched"
        out += _wrap("", text)
    if hits:
        out += _wrap("classifier", ", ".join(f"{k} {v} packets"
                                             for k, v in hits.items()))
    return out


def api_rows(rows) -> list:
    """ListSteeringRules' rules: the screen's reading with the packet count
    as -1 when it was not read."""
    return [{"name": r["name"], "destination": r["destination"],
             "dscp": r["dscp"], "via": r["via"], "state": r["status"],
             "reason": r["reason"], "state_seconds": r["age"],
             "packets": r["packets"]} for r in rows]
