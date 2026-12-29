"""
BGP FlowSpec rules as the box holds them (#730, stage 1): read from FRR,
named, and said plainly NOT to be enforced.

FRR's bgpd receives FlowSpec for a neighbour that has the family activated and
keeps every component and action of RFC 8955/8956 (measured with ExaBGP as the
announcing peer, FRR 10.7.1). What FRR does with a rule next is hand it to
zebra's policy routing into the LINUX kernel, which does not carry the traffic
here: VPP forwards it. A rule shown as installed on that path would be the box
saying something about itself that is not true, so nothing here says
"installed". A rule is `received`, and what the dataplane could do with it is
a separate column (`dataplane`): `unsupported: <components>` names what stage 2
cannot say, which is the refusal-by-name the issue asks for.

Two FRR outputs are read and joined, because neither has all of a rule:
`show bgp <afi> flowspec detail json` has the components and the actions (an
`ecomlist` string) but not the peer; `show bgp <afi> flowspec json` has the
peer (`peerId`) but not the actions. The components are the key between them.
"""
import ipaddress
import json
import os
import re

#: FRR's JSON key of each component -> the RFC's name for it.
COMPONENTS = {"to": "destination prefix", "from": "source prefix",
              "proto": "protocol", "port": "port",
              "dstp": "destination port", "srcp": "source port",
              "type": "ICMP type", "code": "ICMP code",
              "tcp": "TCP flags", "pktlen": "packet length",
              "dscp": "DSCP", "pktfrag": "fragment",
              "flwlbl": "flow label", "nhdr": "next header"}

#: What the ACL plugin can say as ONE rule (measured, VPP 26.06): prefixes,
#: protocol, port ranges, ICMP type and code as the port fields, TCP flags
#: with a mask. Not packet length, DSCP, fragment or flow label: those need
#: the classifier, a later stage, so they are named and refused for now.
DATAPLANE_SAYS = ("to", "from", "proto", "port", "dstp", "srcp", "type",
                  "code", "tcp")

#: Rules a box enforces at most, set by the operator up to a ceiling; beyond
#: it a rule is shown as refused by name, never dropped silently. The default
#: is what the ACL plugin was measured to carry without the lookup showing in
#: the worker load (stage 4 measures the ceiling; until then it is a guess
#: that is written as one).
RULES_MAX = 10000
#: The largest rate a rule may ask for, bytes per second: 100 Gbit/s. A policer's
#: rate is a u32 of kbit/s, so anything above 4.29 Tbit/s would wrap.
RATE_MAX = 12_500_000_000
RULES_DEFAULT = 1000

ACTIONS = ("drop", "rate", "mark", "redirect-vrf", "terminal", "sample")


def loads(text):
    """FRR's JSON from its output (an object or a list), or None."""
    if not text:
        return None
    starts = [i for i in (text.find("{"), text.find("[")) if i >= 0]
    if not starts:
        return None
    dec = json.JSONDecoder()
    out, i = [], min(starts)
    while i < len(text):
        try:
            obj, end = dec.raw_decode(text, i)
        except ValueError:
            break
        out.append(obj)
        i = end
        while i < len(text) and text[i] in " \r\n,":
            i += 1
    return out[0] if len(out) == 1 else out


def _components(d):
    """The component keys of one rule's dict, in FRR's own words."""
    return {k: v for k, v in d.items() if k in COMPONENTS}


def actions(ecomlist):
    """
    The actions of FRR's `ecomlist` string, as a list of (name, value):
    `FS:rate 0.000000` is a drop, any other rate a rate in bytes per second,
    `FS:marking 10` a DSCP, `FS:redirect VRF RT:65001:10` a redirect to a VRF,
    `FS:action eval stops` the terminal bit. What this does not know is kept
    as ("other", the words): it is refused, not guessed at.
    """
    out = []
    words = (ecomlist or "").split()
    i = 0
    while i < len(words):
        w = words[i]
        if w == "FS:rate" and i + 1 < len(words):
            try:
                r = float(words[i + 1])
            except ValueError:
                r = -1.0
            out.append(("drop", "") if r == 0 else ("rate", str(int(r))))
            i += 2
        elif w == "FS:marking" and i + 1 < len(words):
            out.append(("mark", words[i + 1]))
            i += 2
        elif w == "FS:redirect" and i + 2 < len(words) and words[i + 1] == "VRF":
            out.append(("redirect-vrf", words[i + 2]))
            i += 3
        elif w == "FS:action":
            seen = []
            i += 1
            while i < len(words) and not words[i].startswith("FS:"):
                seen.append(words[i])
                i += 1
            text = " ".join(seen)
            if "stops" in text:
                out.append(("terminal", ""))
            if "sample" in text:
                out.append(("sample", ""))
        else:
            j = i + 1
            while j < len(words) and not words[j].startswith("FS:"):
                j += 1
            out.append(("other", " ".join(words[i:j])))
            i = j
    return out


def term(text):
    """
    The one (operator, number) of a numeric component's text, or None when the
    text has several operands. FRR prints every list of operands with the same
    separator whether the RFC's AND bit or its OR bit joined them
    (`= 53 , = 80` is an OR, `>= 1024 , <= 2000` an AND, and nothing in the
    text says which), so only a single operand is unambiguous; the others
    are refused and say why (#730).
    """
    w = str(text).replace(",", " , ").split()
    if len(w) != 2 or w[0] not in ("=", ">", ">=", "<", "<="):
        return None
    try:
        return w[0], int(w[1])
    except ValueError:
        return None


def span(text, top):
    """(low, high) a single operand allows in 0..top, or None for none."""
    t = term(text)
    if t is None:
        return None
    op, n = t
    lo, hi = {"=": (n, n), ">": (n + 1, top), ">=": (n, top),
              "<": (0, n - 1), "<=": (0, n)}[op]
    lo, hi = max(lo, 0), min(hi, top)
    return (lo, hi) if lo <= hi else None


def _prefix(text, v6):
    """A FlowSpec prefix as `a/len`, or None: an IPv6 prefix at an offset is refused."""
    t = str(text).strip()
    if v6 and "/off" in t:
        base, off = t.split("/off")
        if off.strip() != "0":
            return None
        t = base
    try:
        net = ipaddress.ip_network(t, strict=False)
    except ValueError:
        return None
    return str(net) if (net.version == 6) == v6 else None


def translate(comps, acts, family):
    """
    (acl rules, gaps): a rule as the ACL plugin's deny entries, and every
    reason it cannot be one. `gaps` empty means enforceable. Only a drop
    (rate 0) is an action the ACL plugin takes; a rule is never widened or
    narrowed to fit, so what cannot be said is named instead.
    """
    v6 = family == "ipv6"
    gaps = []
    for k in comps:
        if k not in DATAPLANE_SAYS:
            gaps.append(COMPONENTS[k])
    for name, val in actions_needed(acts):
        gaps.append(name if name != "other" else "action " + val)
    if not [a for a in acts if a[0] == "drop"] and not actions_needed(acts):
        gaps.append("no drop action")
    dst = _prefix(comps["to"], v6) if "to" in comps else ("::/0" if v6 else "0.0.0.0/0")
    src = _prefix(comps["from"], v6) if "from" in comps else ("::/0" if v6 else "0.0.0.0/0")
    if dst is None or src is None:
        gaps.append("prefix at an offset" if v6 else "prefix")
    proto = None
    if "proto" in comps:
        p = span(comps["proto"], 255)
        if p is None or p[0] != p[1]:
            gaps.append("protocol with several operands or a range")
        else:
            proto = p[0]
    ranges = {}
    for key in ("port", "dstp", "srcp", "type", "code"):
        if key in comps:
            r = span(comps[key], 255 if key in ("type", "code") else 65535)
            if r is None:
                gaps.append(f"{COMPONENTS[key]} with several operands or none")
            else:
                ranges[key] = r
    ports = [k for k in ranges if k in ("port", "dstp", "srcp")]
    icmp = [k for k in ranges if k in ("type", "code")]
    if ports and proto not in (6, 17):
        gaps.append("a port without protocol TCP or UDP")
    if icmp and proto not in (1, 58):
        gaps.append("an ICMP field without protocol ICMP")
    flags = None
    if "tcp" in comps:
        t = str(comps["tcp"]).replace("\u2203", "\u220b").split()
        if proto != 6:
            gaps.append("TCP flags without protocol TCP")
        elif len(t) == 2 and t[0] == "\u220b" and t[1].isdecimal() \
                and int(t[1]) in (1, 2, 4, 8, 16, 32, 64, 128):
            flags = int(t[1])
        else:
            gaps.append("TCP flags other than one bit set")
    if gaps:
        return [], gaps
    base = {"is_ipv6": v6, "src": src, "dst": dst, "proto": proto or 0,
            "sport": (0, 65535), "dport": (0, 65535),
            "tcp_flags": (flags or 0, flags or 0)}
    if icmp:
        base["sport"] = ranges.get("type", (0, 255))
        base["dport"] = ranges.get("code", (0, 255))
    out = []
    if "port" in ranges:
        # Source OR destination: two entries, because one cannot say "or".
        out.append(dict(base, sport=ranges["port"]))
        out.append(dict(base, dport=ranges["port"]))
    else:
        if "srcp" in ranges:
            base["sport"] = ranges["srcp"]
        if "dstp" in ranges:
            base["dport"] = ranges["dstp"]
        out.append(base)
    return out, []


def _police_action(acts):
    """
    (kind, value, why): the one drop, rate or marking a rule asks for. A rule
    with two of them, or with a redirect or a sample beside it, is not one
    policer and is refused by name (kind None). `value` is bytes per second or a
    DSCP, and 0 for a drop.
    """
    if [n for n, _ in acts] == ["drop"]:
        return "drop", 0, ""
    pol = [(n, v) for n, v in acts if n in ("rate", "mark")]
    rest = [n for n, _ in actions_needed(acts) if n not in ("rate", "mark")]
    if rest:
        return None, None, rest[0]
    if len(pol) != 1 or [a for a in acts if a[0] == "drop"]:
        return None, None, "more than one of drop, rate and marking"
    kind, val = pol[0]
    if not val.isdecimal():
        return None, None, f"{kind} {val}"
    n = int(val)
    if kind == "mark" and n > 63:
        return None, None, f"marking {n}: a DSCP is 0 to 63"
    if kind == "rate" and not 1 <= n <= RATE_MAX:
        return None, None, f"rate {n} B/s: 1 to {RATE_MAX}"
    return kind, n, ""


def route(comps, acts, family):
    """
    (engine, payload, gaps): how a rule is enforced. `acl` with its entries
    when the ACL plugin can say it all, a drop of what it can match; otherwise
    `police` with {kind, value, sessions}: a drop of what only a classifier can
    match (packet length, DSCP, fragment, any range), one rate or one marking;
    `redirect` with {rt, sessions} for a redirect to a VRF and nothing beside
    it; otherwise (None, None, the reasons).
    """
    entries, gaps = translate(comps, acts, family)
    if not gaps:
        return "acl", entries, []
    import flowclass
    if [n for n, _ in acts] == ["redirect-vrf"]:
        if family == "ipv6":
            return None, None, ["redirect of an IPv6 rule"]
        sess, why = flowclass.sessions(comps, family)
        if why:
            return None, None, why
        rt = acts[0][1]
        return "redirect", {"rt": rt[3:] if rt.startswith("RT:") else rt,
                            "sessions": sess}, []
    kind, value, why = _police_action(acts)
    if kind:
        sess, swhy = flowclass.sessions(comps, family)
        if not swhy:
            return "police", {"kind": kind, "value": value, "sessions": sess}, []
        # What the ACL plugin lacked says more of a drop than the classifier's.
        return None, None, gaps if kind == "drop" else swhy
    return None, None, gaps


def actions_needed(acts):
    """The actions of a rule the ACL plugin cannot take, as (name, value)."""
    return [(n, v) for n, v in acts
            if n in ("rate", "mark", "redirect-vrf", "sample", "other")]


def dataplane(comps, acts, family="ipv4"):
    """What the dataplane can do with a rule: "enforceable", or "unsupported: <what>"."""
    engine, _, gaps = route(comps, acts, family)
    return "enforceable" if engine else "unsupported: " + ", ".join(gaps)


def _paths(item):
    """
    The paths of one rule in `detail json`, [(components, ecommunity text)]:
    FRR prints a rule two peers announce as ONE array, each path a run of
    objects that starts with the components again (measured, 10.7.1).
    """
    out = []
    for x in item if isinstance(item, list) else []:
        if not isinstance(x, dict):
            continue
        comps = _components(x)
        if comps:
            out.append((comps, None))
        elif "ecomlist" in x and out and out[-1][1] is None:
            out[-1] = (out[-1][0], x["ecomlist"])
    return [(c, e or "") for c, e in out]


def rules(detail, peers, family):
    """
    The rules from `detail json` joined with the `json` table's peers, one per
    PATH, as dicts: peer, path (its AS_PATH), best, family, components, actions,
    text, dataplane, state ("received": the enforcer's word is overlay()'s).

    The two answers list the paths of a rule in the same order, and that is the
    join. Until 0.162.8 the peer was the LAST path's and the action the FIRST's:
    with two peers announcing one rule, what a peer nobody accepted asked for
    was enforced as the accepted one's. When the two do not have the same number
    of paths, none is given a peer, and a rule with no peer is not enforced.
    """
    by_comps = {}
    table = peers.get("routes") if isinstance(peers, dict) else None
    for _key, paths in (table or {}).items():
        for p in paths or []:
            by_comps.setdefault(json.dumps(_components(p), sort_keys=True),
                                []).append(p)
    out = []
    if isinstance(detail, list) and detail and isinstance(detail[0], dict):
        detail = [detail]      # one rule alone: FRR printed one array
    for item in detail if isinstance(detail, list) else []:
        said = _paths(item)
        if not said:
            continue
        comps = said[0][0]
        held = by_comps.get(json.dumps(comps, sort_keys=True), [])
        if len(held) != len(said):
            held = [{}] * len(said)      # whose is whose cannot be said
        for (_c, ecom), p in zip(said, held):
            acts = actions(ecom)
            out.append({"peer": p.get("peerId", ""),
                        "path": p.get("path", ""),
                        "best": bool(p.get("bestpath")),
                        "family": family,
                        "components": comps,
                        "actions": acts,
                        "text": " ".join(f"{COMPONENTS[k]} {str(v).strip()}"
                                         for k, v in comps.items()),
                        "dataplane": dataplane(comps, acts, family),
                        "state": "received"})
    out.sort(key=lambda r: (r["peer"], r["text"]))
    return out


def action_text(acts):
    """The actions as one phrase: `drop`, `rate 9600 B/s`, `mark 10`..."""
    parts = []
    for name, val in acts:
        if name == "rate":
            parts.append(f"rate {val} B/s")
        elif name == "other":
            parts.append(val)
        else:
            parts.append(f"{name} {val}".strip())
    return ", ".join(parts) or "-"


def _wrap(text, indent, width=79):
    """`text` in lines of at most `width` columns, each after the first indented."""
    out, line = [], ""
    for word in text.split():
        if line and len(indent) + len(line) + 1 + len(word) > width:
            out.append(indent + line)
            line = word
        else:
            line = (line + " " + word).strip()
    return out + [indent + line] if line else out


def is_counted(r):
    """Whether rule `r`, overlaid, carries what the dataplane counted for it."""
    return bool(r["state"] == "enforced" and r.get("counts")
                and [n for n, _ in r["actions"]] != ["redirect-vrf"])


def counted_text(r):
    """What an enforced rule has matched so far, for its line of the screen."""
    c = r.get("counts")
    if [n for n, _ in r["actions"]] == ["redirect-vrf"]:
        return "redirected; the dataplane does not count these"
    if not c:
        return "matched: not counted yet"
    return (f"matched {c['packets']} packets, {c['bytes']} bytes; "
            f"dropped {c['dropped']}")


def screen(found, unreadable=False):
    """`show flowspec`: a rule is two or three lines, and the last says none is enforced."""
    if unreadable:
        return ["show flowspec: bgpd does not answer"]
    if not found:
        return ["no FlowSpec rule received"]
    out = [f"{'peer':<16} {'family':<6} {'state':<9} action"]
    for r in found:
        out.append(f"{r['peer']:<16} {r['family'][-2:]:<6} {r['state']:<9} "
                   f"{action_text(r['actions'])[:40]}")
        out += _wrap("match " + r["text"], "  ")
        if r["state"] == "enforced":
            out += _wrap(counted_text(r), "  ")
        elif r["dataplane"] != "enforceable":
            out += _wrap("dataplane " + r["dataplane"], "  ")
        elif r["state"] == "received":
            out += _wrap("dataplane enforceable, not enforced: no 'flowspec "
                         "peer' accepts it", "  ")
    out.append("")
    if not [r for r in found if r["state"] == "enforced"]:
        out += _wrap("none of these is enforced: a rule is dropped only for a "
                     "peer accepted under 'flowspec peer' and once the "
                     "dataplane reads it back", "")
    return out


# ---------------------------------------------------------------- enforcing
#
# Stage 2 (#730). A rule bgpd holds, from a peer the operator accepted, whose
# every component and action the ACL plugin can say (translate() above), is a
# deny entry in ONE ACL, applied on the input of the interfaces the operator
# listed, with a permit-everything entry last: an ACL with no match is a deny,
# so without it the first rule would drop all the rest of the traffic.
#
# WHERE IT RUNS relative to the NAT: an input ACL runs when the frame comes
# in, so on a WAN interface it sees a packet to the public pool BEFORE the
# reverse translation (destination = the public address, the attacked one)
# and on a LAN interface it sees a subscriber's packet BEFORE the translation
# (source = the private address). A rule written for what the upstream sees
# belongs on the WAN interface, which is the one place this stage is meant for.

TAG = "prisma-flowspec"
NO_ACL = 0xFFFFFFFF
CONF_PATH = os.environ.get("PRISMA_FLOWSPEC_CONFIG",
                           "/etc/prisma-routing/flowspec.json")
STATE_PATH = os.environ.get("PRISMA_FLOWSPEC_STATE",
                            "/run/prisma-routing/flowspec.json")


def key_of(rule):
    """A rule's identity: peer, family and what it matches and does."""
    return f"{rule['peer']}|{rule['family']}|{rule['text']}|" \
           f"{action_text(rule['actions'])}"


def _own_inside(comps, mine, family="ipv4"):
    """
    (exact, inside): of this box's addresses of the rule's family, the one its
    destination IS (a host prefix equal to it) or None, and the ones the
    destination prefix merely CONTAINS. A rule with no destination contains
    every one.
    """
    v6 = family == "ipv6"
    dst = _prefix(comps["to"], v6) if "to" in comps else ("::/0" if v6 else "0.0.0.0/0")
    if dst is None:
        return None, []
    net = ipaddress.ip_network(dst)
    same = [a for a in mine if a.version == net.version]
    exact = next((a for a in same if net.prefixlen == net.max_prefixlen
                  and a == net.network_address), None)
    return exact, [a for a in same if a in net]


def precedence(comps):
    """
    A sort key in the order of RFC 8955 section 5.1, for rules one packet can
    match both of: component by component in type order, a rule that has it
    before one that has not, and between two prefixes the longer first. Among
    policed rules the first that matches decides, so the order is the meaning.
    """
    out = []
    for key in COMPONENTS:
        if key not in comps:
            out.append((1, 0))
        elif key in ("to", "from"):
            n = _prefix(comps[key], False) or _prefix(comps[key], True)
            out.append((0, -ipaddress.ip_network(n).prefixlen if n else 0))
        else:
            out.append((0, 0))
    return out


def no_frame(interfaces):
    """Why the classifiers cannot serve one of `interfaces`, "" when they can."""
    import steering
    for name in sorted(interfaces):
        if steering.interface_kind_error(None, name):
            return (f"{name} is not a plain Ethernet port, and this match or "
                    "action needs one")
    return ""


def plan(found, conf, local=()):
    """
    (entries, verdicts, sessions, police): the ACL's deny entries, each with the
    `rule` (key_of) it is for; the input classifier's sessions, which redirect
    (an exempt session per address of this box inside a redirected prefix
    first); the policer rules; and for each rule key a pair (verdict, why):
    `enforced` with its engine (`acl`, `redirect` or `police`), `refused` with
    the reason, or `ignored` for a peer the operator did not accept.
    `conf["redirects"]` is redirects()' answer: the VRF a route target means.
    `local` is the addresses of this box: a rule whose destination IS one is
    refused whichever engine would carry it (a drop or a rate limit of the box's
    own address cuts off the peer that sent it, and the management with it), and
    a rule whose prefix merely CONTAINS one is enforced with that address let
    through, or left unmetered, before the rule.
    A `police` item is {key, kind, value, sessions, v6}: an IPv6 rule's chain is
    another one, on the interface's IPv6 table, and its engine is `police6`.
    """
    import flowclass
    entries, verdicts, seen, sessions, police = [], {}, set(), [], []
    mine = [ipaddress.ip_address(a) for a in local]
    taken, by_peer, limits = 0, {}, conf.get("limits") or {}
    moves, exempt_cls, exempt_pol = [], set(), {False: set(), True: set()}
    frameless = no_frame(conf["interfaces"])
    decided = {}
    found = sorted(found, key=lambda r: not r.get("best", True))
    for r in found:
        k = key_of(r)
        if r["peer"] not in conf["peers"]:
            verdicts[k] = ("ignored", "its peer is not accepted here")
            continue
        if r.get("invalid"):
            verdicts[k] = ("refused", r["invalid"])
            continue
        # Two accepted peers and one match: one action, and bgpd's best path
        # says which. Counted as taken only once it is enforced, below.
        same = (r["family"], r["text"])
        if same in decided:
            verdicts[k] = ("refused", f"{decided[same]} announces the same "
                           "match, and its action is the one enforced")
            continue
        if r["dataplane"] != "enforceable":
            verdicts[k] = ("refused", r["dataplane"])
            continue
        if taken >= conf["maximum"]:
            verdicts[k] = ("refused", f"more than {conf['maximum']} rules")
            continue
        # A peer's own ceiling: one that announces thousands takes its share
        # and leaves the rest of the box's to the others.
        top = limits.get(r["peer"])
        if top is not None and by_peer.get(r["peer"], 0) >= top:
            verdicts[k] = ("refused", f"more than {top} rules from {r['peer']}")
            continue
        engine, got, _ = route(r["components"], r["actions"], r["family"])
        if engine in ("redirect", "police"):
            if frameless:
                verdicts[k] = ("refused", frameless)
                continue
            to = None
            if engine == "redirect":
                to, why = _vrf_of(got["rt"], conf.get("redirects") or {})
                if why:
                    verdicts[k] = ("refused", why)
                    continue
            exact, inside = _own_inside(r["components"], mine, r["family"])
            if exact:
                verdicts[k] = ("refused", f"its destination is this box's own "
                               f"address {exact}")
                continue
            taken += 1
            by_peer[r["peer"]] = by_peer.get(r["peer"], 0) + 1
            decided[same] = r["peer"]
            v6 = r["family"] == "ipv6"
            verdicts[k] = ("enforced", "police6" if v6 else engine)
            if engine == "redirect":
                moves.append({"order": precedence(r["components"]), "key": k,
                              "table": to, "sessions": got["sessions"]})
                exempt_cls.update(str(a) for a in inside)
            else:
                police.append({"key": k, "kind": got["kind"],
                               "value": got["value"], "sessions": got["sessions"],
                               "v6": v6,
                               "order": precedence(r["components"])})
                exempt_pol[v6].update(str(a) for a in inside)
            continue
        own = None
        for e in got:
            net = ipaddress.ip_network(e["dst"])
            own = next((a for a in mine if a.version == net.version
                        and net.prefixlen == net.max_prefixlen
                        and a == net.network_address), None)
            if own:
                break
        if own:
            verdicts[k] = ("refused", f"its destination is this box's own "
                           f"address {own}")
            continue
        taken += 1
        by_peer[r["peer"]] = by_peer.get(r["peer"], 0) + 1
        decided[same] = r["peer"]
        verdicts[k] = ("enforced", "acl")
        for e in got:
            t = json.dumps(e, sort_keys=True)
            if t not in seen:
                seen.add(t)
                entries.append(dict(e, rule=k))
    # A rule for a prefix that holds one of this box's own addresses (the
    # gateway of the attacked LAN, say) must not take the box's traffic with
    # it: BGP, the management session and ARP's neighbours are addressed to
    # those. Each such address is let through, first, before any drop.
    exempt = []
    for a in sorted(set(mine), key=str):
        if any(ipaddress.ip_network(e["dst"]).version == a.version
               and a in ipaddress.ip_network(e["dst"]) for e in entries):
            exempt.append({"is_ipv6": a.version == 6, "permit": True,
                           "src": "::/0" if a.version == 6 else "0.0.0.0/0",
                           "dst": f"{a}/{a.max_prefixlen}", "proto": 0,
                           "sport": (0, 65535), "dport": (0, 65535),
                           "tcp_flags": (0, 0)})
    entries = exempt + entries
    permits = [flowclass.item(m, v, flowclass.PERMIT, flowclass.OURS)
               for m, v in flowclass.exempt(sorted(exempt_cls))]
    moves.sort(key=lambda m: (m["order"], m["key"]))
    sessions = flowclass.unique(permits + [
        flowclass.item(m, v, opaque=flowclass.OURS, table=mv["table"])
        for mv in moves
        for m, v in mv["sessions"]])
    police.sort(key=lambda p: (p.pop("order"), p["key"]))
    for pol in police:
        pol["exempt"] = sorted(exempt_pol[pol["v6"]])
    return entries, verdicts, sessions, police


def redirects(lines, tables):
    """
    {route target: [(VRF, table), ...]}: what a FlowSpec redirect to a route
    target means on this box, from FRR's own statement for it, `rt redirect
    import <rt>...` in the VRF's `address-family ipv4 unicast`. `lines` is the
    running routing and `tables` {VRF: its table}, the kernel's number and
    VPP's. An RT that a VRF imports for its VPN is NOT one: that says whose
    routes it takes, and nobody asked for it to receive an attack's traffic.
    """
    import vpnexport
    out = {}
    for _i, head, _above, families in vpnexport.instances(lines):
        vrf = head.split()[head.split().index("vrf") + 1]
        for s in families.get("address-family ipv4 unicast", []):
            w = s.split()
            if w[1:3] == ["redirect", "import"] and vrf in tables:
                for rt in w[3:]:
                    out.setdefault(rt, []).append((vrf, tables[vrf]))
    return out


def _vrf_of(rt, known):
    """(table, "") of the one VRF `rt` redirects to, or (None, why)."""
    got = known.get(rt) or []
    if not got:
        return None, f"no VRF has 'rt redirect import {rt}'"
    if len(got) > 1:
        return None, f"{rt} redirects to {' and '.join(sorted(v for v, _ in got))}"
    return got[0][1], ""


def vrf_tables(run=None):
    """{VRF: its table} of this host (`ip -d -j link show type vrf`), {} unread."""
    import subprocess
    try:
        out = (run or (lambda: subprocess.run(
            ["ip", "-d", "-j", "link", "show", "type", "vrf"],
            capture_output=True, text=True, timeout=10).stdout))()
        return {x["ifname"]: x["linkinfo"]["info_data"]["table"]
                for x in json.loads(out or "[]")}
    except (OSError, ValueError, TypeError, KeyError, subprocess.SubprocessError):
        return {}


def _api_prefix(text):
    net = ipaddress.ip_network(text)
    return {"address": {"af": "ADDRESS_IP6" if net.version == 6 else "ADDRESS_IP4",
                        "un": {"ip6" if net.version == 6 else "ip4":
                               str(net.network_address)}},
            "len": net.prefixlen}


def acl_rules(entries):
    """The ACL plugin's rule structs: every deny, then a permit for each family."""
    # not a unit: a closure inside acl_rules, driven through it by
    # test/test_flowspec.py.
    def one(e, permit):
        return {"is_permit": 1 if permit else 0,
                "src_prefix": _api_prefix(e["src"]),
                "dst_prefix": _api_prefix(e["dst"]),
                "proto": e["proto"],
                "srcport_or_icmptype_first": e["sport"][0],
                "srcport_or_icmptype_last": e["sport"][1],
                "dstport_or_icmpcode_first": e["dport"][0],
                "dstport_or_icmpcode_last": e["dport"][1],
                "tcp_flags_mask": e["tcp_flags"][0],
                "tcp_flags_value": e["tcp_flags"][1]}
    out = [one(e, bool(e.get("permit"))) for e in entries]
    for v6, any_ in ((False, "0.0.0.0/0"), (True, "::/0")):
        out.append(one({"src": any_, "dst": any_, "proto": 0,
                        "sport": (0, 65535), "dport": (0, 65535),
                        "tcp_flags": (0, 0)}, True))
    return out


def held_index(api):
    """The index of this feature's ACL in the dataplane, or NO_ACL when it has none."""
    r = api.dump("acl_dump", {"acl_index": NO_ACL})
    for row in (r.fields or {}).get("rows", []) if r.ok else []:
        if row.get("tag") == TAG:
            return row["acl_index"]
    return NO_ACL


def lists(api):
    """{sw_if_index: (inputs, outputs)} of the ACLs on every interface."""
    r = api.dump("acl_interface_list_dump", {"sw_if_index": NO_ACL})
    out = {}
    for row in (r.fields or {}).get("rows", []) if r.ok else []:
        acls = list(row.get("acls") or [])
        n = int(row.get("n_input") or 0)
        out[row["sw_if_index"]] = (acls[:n], acls[n:])
    return out


def _set_list(api, idx, inputs, outputs):
    return api.call("acl_interface_set_acl_list", {
        "sw_if_index": idx, "count": len(inputs) + len(outputs),
        "n_input": len(inputs), "acls": list(inputs) + list(outputs)})


def apply(api, entries, interfaces):
    """
    The dataplane made to hold `entries` on `interfaces` (names), and nothing
    of this feature anywhere else; (True, "") or (False, why). No entry at all
    takes the ACL out instead of leaving a permit-everything one on the path.
    Other features' ACLs on the same interface are kept.
    """
    have = held_index(api)
    wanted = {}
    for name in interfaces:
        i = api.interface_index(name)
        if i is None:
            return False, f"interface {name}: the dataplane has none"
        wanted[i] = name
    if not entries:
        wanted = {}
    idx = have
    if entries:
        # Counted per entry, in the statistics segment. Asked each time the ACL
        # is written: it is the dataplane's setting and goes with a restart.
        api.call("acl_stats_intf_counters_enable", {"enable": True})
        r = api.call("acl_add_replace", {"acl_index": have, "tag": TAG,
                                         "count": len(acl_rules(entries)),
                                         "r": acl_rules(entries)})
        if not r.ok:
            return False, f"the ACL was refused: {r.reason}"
        idx = r.fields["acl_index"]
    for sw, (ins, outs) in lists(api).items():
        if idx != NO_ACL and idx in ins and sw not in wanted:
            r = _set_list(api, sw, [a for a in ins if a != idx], outs)
            if not r.ok:
                return False, f"interface {sw}: {r.reason}"
    for sw in wanted:
        ins, outs = lists(api).get(sw, ([], []))
        if idx not in ins:
            r = _set_list(api, sw, ins + [idx], outs)
            if not r.ok:
                return False, f"{wanted[sw]}: {r.reason}"
    if not entries and have != NO_ACL:
        r = api.call("acl_del", {"acl_index": have})
        if not r.ok:
            return False, f"the ACL could not be removed: {r.reason}"
    return True, ""


def read_back(api):
    """
    What the dataplane holds of this feature, as it is NOT what was meant:
    {"index", "entries" (deny entries), "interfaces" (sw_if_index list)}.
    The one thing `show flowspec` says is enforced is read here.
    """
    idx = held_index(api)
    if idx == NO_ACL:
        return {"index": None, "entries": 0, "interfaces": []}
    r = api.dump("acl_dump", {"acl_index": idx})
    rows = (r.fields or {}).get("rows", []) if r.ok else []
    n = 0
    for row in rows:
        # Everything but the two permit-everything entries that close it.
        n = max(0, len(row.get("r", [])) - 2)
    return {"index": idx, "entries": n,
            "interfaces": sorted(sw for sw, (ins, _) in lists(api).items()
                                 if idx in ins)}


# ----------------------------------------------------------- the statements
#
#     flowspec interface vppwan0
#     flowspec peer 10.0.0.2
#     flowspec maximum-rules 500
#
# Off by default: with no `peer` nothing a peer announces is installed, with
# no `interface` there is nowhere to install it. `prismash --watch-events`
# reads /etc/prisma-routing/flowspec.json and keeps the dataplane equal to it.

HIERARCHY = "flowspec"
SAYS = ("under 'flowspec': interface <name>, peer <address> "
        "[validation off|maximum-rules <n>], maximum-rules <n>")
_NAME = __import__("re").compile(r"^[A-Za-z0-9._/-]{1,48}$")


def empty_conf():
    """The model of a box that enforces nothing."""
    return {"interfaces": [], "peers": [], "novalidate": [],
            "maximum": RULES_DEFAULT, "limits": {}}


def is_empty(held):
    """True when nothing is configured."""
    return held == empty_conf()


def stage(held, words):
    """One `flowspec ...` or `no flowspec ...` statement applied to `held`; None, or why not."""
    from system import is_number
    w = list(words)
    neg = w[:1] == ["no"]
    if neg:
        w = w[1:]
    if w[:1] != [HIERARCHY]:
        return SAYS
    w = w[1:]
    if not w:
        if neg:
            held.clear()
            held.update(empty_conf())
            return None
        return SAYS
    kw, args = w[0], w[1:]
    if kw == "maximum-rules":
        if neg:
            held["maximum"] = RULES_DEFAULT
            return None
        ok = len(args) == 1 and is_number(args[0]) and 1 <= int(args[0]) <= RULES_MAX
        if not ok:
            return f"maximum-rules <1-{RULES_MAX}>"
        held["maximum"] = int(args[0])
        return None
    if kw == "peer" and args[1:2] == ["validation"]:
        return _stage_validation(held, args[0], args[2:], neg)
    if kw == "peer" and args[1:2] == ["maximum-rules"]:
        return _stage_limit(held, args[0], args[2:], neg)
    if kw not in ("interface", "peer") or len(args) != 1:
        return SAYS
    key = "interfaces" if kw == "interface" else "peers"
    val = args[0]
    if kw == "peer":
        try:
            val = str(ipaddress.ip_address(val))
        except ValueError:
            return "peer <address>: the neighbour's address, as bgpd names it"
    elif not _NAME.match(val):
        return "interface <name>: the interface the rules are enforced on"
    if neg:
        if val not in held[key]:
            return f"no {kw}: {val} is not configured under flowspec"
        held[key].remove(val)
        if key == "peers" and val in held["novalidate"]:
            held["novalidate"].remove(val)
        if key == "peers":
            held["limits"].pop(val, None)
    elif val not in held[key]:
        held[key].append(val)
    return None


def _stage_validation(held, peer, args, neg):
    """
    `peer <address> validation off`, and its `no`: whether the rules of that
    peer are held to RFC 8955 section 6 (flowvalid.py). On unless said: off is
    for a mitigation system in another AS, which announces rules for prefixes
    it has no route to. It accepts the peer as well, as the statement reads.
    """
    try:
        val = str(ipaddress.ip_address(peer))
    except ValueError:
        return "peer <address>: the neighbour's address, as bgpd names it"
    if neg:
        if args not in ([], ["off"]) or val not in held["novalidate"]:
            return f"no validation: {val} is validated already"
        held["novalidate"].remove(val)
        return None
    if args != ["off"]:
        return "peer <address> validation off; 'no' puts it back"
    for key in ("peers", "novalidate"):
        if val not in held[key]:
            held[key].append(val)
    return None


def _stage_limit(held, peer, args, neg):
    """
    `peer <address> maximum-rules <n>`, and its `no`: the most rules of that
    peer that are enforced, inside the box's own `maximum-rules`. It accepts
    the peer as well, as `validation off` does.
    """
    from system import is_number
    try:
        val = str(ipaddress.ip_address(peer))
    except ValueError:
        return "peer <address>: the neighbour's address, as bgpd names it"
    if neg:
        if len(args) > 1 or val not in held["limits"]:
            return f"no maximum-rules: {val} has no limit of its own"
        del held["limits"][val]
        return None
    if not (len(args) == 1 and is_number(args[0])
            and 1 <= int(args[0]) <= RULES_MAX):
        return f"peer <address> maximum-rules <1-{RULES_MAX}>"
    if val not in held["peers"]:
        held["peers"].append(val)
    held["limits"][val] = int(args[0])
    return None


def check(held):
    """Why this model cannot be committed, as a list of sentences."""
    out = []
    if held["peers"] and not held["interfaces"]:
        out.append("flowspec: 'peer' is set but no 'interface' to enforce on")
    if held["interfaces"] and not held["peers"]:
        out.append("flowspec: 'interface' is set but no 'peer' to accept from")
    return out


def pair_findings(mine, theirs):
    """
    Where the two boxes of an HA pair would not enforce the same FlowSpec
    rules, as sentences for `show cgnat ha`. Nothing is copied between them:
    each has its own BGP sessions and is sent the rules itself, so what has to
    agree is who they are taken from and how many. The interfaces are left out,
    each box naming its own; whether there is any is not.
    """
    if is_empty(mine) and is_empty(theirs):
        return []
    out = []
    for a, b, here, there in ((mine, theirs, "this box", "the peer"),
                              (theirs, mine, "the peer", "this box")):
        if a["interfaces"] and not b["interfaces"]:
            out.append(f"flowspec: {here} enforces rules on an interface and "
                       f"{there} on none, so a takeover changes what is dropped")
        out += [f"flowspec: peer {p} is accepted on {here} and not on {there}"
                for p in sorted(set(a["peers"]) - set(b["peers"]))]
    for p in sorted(set(mine["peers"]) & set(theirs["peers"])):
        if (p in mine["novalidate"]) != (p in theirs["novalidate"]):
            out.append(f"flowspec: the rules of peer {p} are validated on one "
                       "box and not on the other")
        a, b = mine["limits"].get(p), theirs["limits"].get(p)
        if a != b:
            out.append(f"flowspec: peer {p} may have {a or 'any number of'} "
                       f"rules on this box and {b or 'any number of'} on the peer")
    if mine["maximum"] != theirs["maximum"]:
        out.append(f"flowspec: at most {mine['maximum']} rules on this box and "
                   f"{theirs['maximum']} on the peer")
    return out


def lines(held):
    """The statements a file carries, flat, in a fixed order."""
    out = [f"{HIERARCHY} interface {i}" for i in sorted(held["interfaces"])]
    out += [f"{HIERARCHY} peer {p}"
            + (" validation off" if p in held["novalidate"] else "")
            for p in sorted(held["peers"])]
    limits = held.get("limits") or {}
    out += [f"{HIERARCHY} peer {p} maximum-rules {limits[p]}"
            for p in sorted(limits)]
    if held["maximum"] != RULES_DEFAULT:
        out.append(f"{HIERARCHY} maximum-rules {held['maximum']}")
    return out


def write_conf(held, path=None):
    """The model into flowspec.json, or the file removed; (True, what) or why not."""
    path = path or CONF_PATH
    try:
        if is_empty(held):
            if os.path.exists(path):
                os.unlink(path)
            return True, "not configured"
        os.makedirs(os.path.dirname(path), exist_ok=True)
        tmp = path + ".new"
        with open(tmp, "w") as f:
            json.dump({"interfaces": sorted(held["interfaces"]),
                       "peers": sorted(held["peers"]),
                       "novalidate": sorted(held["novalidate"]),
                       "maximum": held["maximum"],
                       "limits": held.get("limits") or {}}, f, indent=1)
            f.write("\n")
        os.replace(tmp, path)
    except OSError as e:
        return False, f"could not write {e.filename}: {e.strerror}"
    return True, "written"


def read_conf(path=None):
    """The model flowspec.json holds; a file not there or not its shape is no configuration."""
    held = empty_conf()
    try:
        with open(path or CONF_PATH) as f:
            doc = json.load(f)
        held["interfaces"] = [i for i in doc.get("interfaces", [])
                              if _NAME.match(str(i))]
        for p in doc.get("peers", []):
            held["peers"].append(str(ipaddress.ip_address(p)))
        for p in doc.get("novalidate", []):
            if str(ipaddress.ip_address(p)) in held["peers"]:
                held["novalidate"].append(str(ipaddress.ip_address(p)))
        held["maximum"] = max(1, min(RULES_MAX, int(doc.get("maximum", RULES_DEFAULT))))
        for p, n in (doc.get("limits") or {}).items():
            if str(ipaddress.ip_address(p)) in held["peers"]:
                held["limits"][str(ipaddress.ip_address(p))] = \
                    max(1, min(RULES_MAX, int(n)))
    except (OSError, ValueError, TypeError, AttributeError):
        return empty_conf()
    return held


# ------------------------------------------------------------ the watcher's tick

def own_addresses(run=None):
    """
    The addresses of this box, read from the host (`ip -j address`, whose
    link-pair devices carry what the dataplane has), or None when they cannot
    be read: a tick that cannot say where the box is enforces nothing new.
    """
    import subprocess
    try:
        out = (run or (lambda: subprocess.run(
            ["ip", "-j", "address"], capture_output=True, text=True,
            timeout=10).stdout))()
        got = []
        for link in json.loads(out):
            for a in link.get("addr_info", []):
                if a.get("local"):
                    got.append(a["local"].split("%")[0])
        return got
    except (OSError, ValueError, TypeError, subprocess.SubprocessError):
        return None


def signature(entries, interfaces):
    """What the dataplane is meant to hold, as a string to compare between ticks."""
    return json.dumps([entries, sorted(interfaces)], sort_keys=True)


def read_stats(run=None):
    """
    The dataplane's counters of ACL entries and policers, from the statistics
    segment (shared memory: no worker stops for it), summed over the workers:
    {("acl", ACL, entry) or ("conform"|"exceed"|"violate", policer): [packets,
    bytes]}. {} when they could not be read.
    """
    import subprocess
    try:
        text = (run or (lambda: subprocess.run(
            [os.environ.get("PRISMA_VPP_GET_STATS", "/usr/bin/vpp_get_stats"),
             "socket-name", os.environ.get("PRISMA_STATS_SOCKET",
                                           "/run/vpp/stats.sock"),
             "dump", "^/acl/", "^/net/policer/"],
            capture_output=True, text=True, timeout=10).stdout))()
    except (OSError, subprocess.SubprocessError):
        return {}
    out = {}
    for line in text.splitlines():
        m = _STAT.match(line.strip())
        if m:
            key = ("acl", int(m[5]), int(m[1])) if m[5] else (m[4], int(m[1]))
            c = out.setdefault(key, [0, 0])
            c[0] += int(m[2])
            c[1] += int(m[3])
    return out


#: `[3 @ 1]: 12 packets, 800 bytes /net/policer/conform`, `.../acl/0/matches`.
_STAT = re.compile(r"^\[(\d+) @ \d+\]: (\d+) packets, (\d+) bytes "
                   r"/(?:net/policer/(conform|exceed|violate)|acl/(\d+)/matches)$")


def held_now(last, got):
    """
    {rule key: [where, packets, bytes, dropped]} as the dataplane counts what
    `last` says it holds. `where` names the counter, so that one made again
    from zero is told from one that went on.
    """
    out = {}
    acl = (last.get("readback") or {}).get("index")
    for i, key in enumerate(last.get("keys") or []):
        c = got.get(("acl", acl, i))
        if key and c:
            h = out.setdefault(key, [f"acl {last.get('signature')}", 0, 0, 0])
            h[1:] = [h[1] + c[0], h[2] + c[1], h[3] + c[0]]
    for half in ("police", "police6"):
        pol = last.get(half) or {}
        for key, idx, name, kind in zip(pol.get("keys") or [],
                                        pol.get("policers") or [],
                                        pol.get("names") or [],
                                        pol.get("kinds") or []):
            c = [got.get((x, idx), [0, 0]) for x in ("conform", "exceed", "violate")]
            lost = {"drop": c, "rate": c[1:]}.get(kind, [])
            out[key] = [name, sum(x[0] for x in c), sum(x[1] for x in c),
                        sum(x[0] for x in lost)]
    return out


def count(last, got, keep):
    """
    (counts, raw): since each rule of `keep` was first enforced, {key:
    {"packets", "bytes", "dropped"}}; and held_now() for the next pass to
    subtract. A counter that is another one, or that went back, started again
    from zero, so what it shows is all new. Nothing read is nothing added.
    """
    before, counts = last.get("raw") or {}, {}
    now = held_now(last, got) if got else before
    for key in keep:
        c = dict((last.get("counts") or {}).get(key)
                 or {"packets": 0, "bytes": 0, "dropped": 0})
        n, b = now.get(key), before.get(key)
        if n and got:
            zero = not b or b[0] != n[0] or n[1] < b[1]
            for i, name in enumerate(("packets", "bytes", "dropped"), 1):
                c[name] += n[i] - (0 if zero else b[i])
        counts[key] = c
    return counts, {k: v for k, v in now.items() if k in keep}


def tick(api, found, conf, local, last, stats=read_stats):
    """
    One pass of the enforcer: `last` is the state it wrote before ({} for
    none), and what it returns is the state to write now:

        {"signature", "applied" (bool), "error", "verdicts" {key: [v, engine]},
         "readback" {"index", "entries", "interfaces"}, "wanted" (n entries),
         "classify": {"signature", "head", "tables", "interfaces", "wanted",
                      "readback", "applied", "error"}}

    The dataplane is written only when what it is meant to hold changed or
    what it reads back is not that (a restarted VPP holds nothing); a failure
    leaves `applied` false and the reason, so `show flowspec` says `pending`
    and not `enforced`.
    """
    if found is None or local is None:
        return dict(last, error=("bgpd does not answer" if found is None
                                 else "this box's addresses could not be read"),
                    unchanged=True)
    entries, verdicts, sessions, police = plan(found, conf, local)
    # Before anything is written: a rule about to be replaced has its last
    # packets in the counters of what is there now.
    counted, raw = count(last, stats() if last.get("keys") or
                         (last.get("police") or {}).get("names") or
                         (last.get("police6") or {}).get("names") else {},
                         {k for k, v in verdicts.items() if v[0] == "enforced"})
    sig = signature(entries, conf["interfaces"])
    back = read_back(api)
    want = {api.interface_index(i) for i in conf["interfaces"]} - {None}
    holds = (back["entries"] == len(entries) and set(back["interfaces"]) == (want if entries else set())
             and (back["index"] is not None) == bool(entries))
    err = ""
    if sig != last.get("signature") or not holds or not last.get("applied"):
        ok, why = apply(api, entries, conf["interfaces"])
        err = "" if ok else why
        back = read_back(api)
    return {"signature": sig, "applied": not err, "error": err,
            "verdicts": {k: list(v) for k, v in verdicts.items()},
            "readback": back, "wanted": len(entries),
            "keys": [e.get("rule", "") for e in entries],
            "counts": counted,
            "raw": raw,
            "classify": guarded(classify_tick, api, sessions, conf,
                                last.get("classify") or {}),
            "police": guarded(police_tick, api,
                              [p for p in police if not p["v6"]], conf,
                              last.get("police") or {}),
            "police6": guarded(police6_tick, api,
                               [p for p in police if p["v6"]], conf,
                               last.get("police6") or {})}


def police6_tick(api, police, conf, last):
    """police_tick() for the IPv6 rules: a chain and a set of policers apart."""
    return police_tick(api, police, conf, last, True)


def classify_tick(api, sessions, conf, last):
    """
    The classifier's half of a tick: the chain of tables holding `sessions`
    on each listed interface, built beside the old one and swapped in, the old
    one deleted after. Same state shape as the ACL's: what was meant, what the
    dataplane reads back, and why not.
    """
    import flowclass
    idx, gone = _indexes(api, conf["interfaces"])
    sig = signature([list(x) for x in sessions], conf["interfaces"])
    head, tables = last.get("head"), last.get("tables") or []
    was = last.get("interfaces") or []
    held = flowclass.count(api, tables) if tables else 0
    if not sessions and not tables:
        # With no record at all, a pass that was cut short may have left one.
        left = flowclass.take_back(api) if not last else ""
        return {"signature": sig, "head": None, "tables": [], "interfaces": idx,
                "wanted": 0, "readback": 0, "applied": not left, "error": left}
    # Ours only while the dataplane still holds what was written: after a
    # restart of VPP these numbers are free, or another feature's.
    alive = bool(tables) and held == last.get("held", last.get("wanted"))
    if sig == last.get("signature") and last.get("applied") and alive \
            and held == len(sessions) and idx == was \
            and all(flowclass.attached(api, sw) == head for sw in idx):
        return dict(last, readback=held)
    old, err, new, made = (head if alive else None), gone, None, []
    if not err and not alive:
        err = flowclass.take_back(api)
    if not err and sessions:
        new, made, err = flowclass.build(api, sessions)
    if not err:
        ok, err = flowclass.swap(api, new, idx if sessions else [], old, was)
        if not ok:
            flowclass.release(api, new)
    if not err:
        head, tables, was = new, made, idx
    elif not alive:
        head, tables, was = None, [], []
    held = flowclass.count(api, tables) if tables else 0
    on = all(flowclass.attached(api, sw) == head for sw in was) if tables else True
    return {"signature": sig, "head": head, "tables": tables, "interfaces": was,
            "wanted": len(sessions), "held": held,
            "readback": held if on else 0, "applied": not err, "error": err}


def _indexes(api, names):
    """([sw_if_index of each name], "") or ([...], which one the dataplane lacks)."""
    out, why = [], ""
    for n in sorted(names):
        i = api.interface_index(n)
        if i is None:
            why = why or f"interface {n}: the dataplane has none"
        else:
            out.append(i)
    return sorted(out), why


def police_config(kind, value):
    """
    The policer a rate or a marking is, as the binary API's `policer_config`:
    1R2C, rate in kbit/s. A `rate` (bytes per second) conforms to a transmit and
    exceeds to a drop, with a burst of a tenth of a second at that rate and
    never under 3000 bytes (two full frames; measured: a 1000-byte burst at
    8 kbit/s passed 2 of 5 datagrams of 400 bytes). A `mark` (a DSCP) transmits
    everything marked: the rate is set at 40 Gbit/s and the exceed and violate
    actions mark too, so a rule never turns into a rate limit by accident. A
    `drop` drops whatever the bucket says: the policer is there to be found by
    the classifier and to count. Any other kind is
    the unmetered policer an own address of this box is sent to: it transmits
    and marks nothing.
    """
    tx = {"type": "SSE2_QOS_ACTION_API_TRANSMIT", "dscp": 0}
    drop = {"type": "SSE2_QOS_ACTION_API_DROP", "dscp": 0}
    violate = drop
    if kind == "rate":
        cir = max(1, -(-int(value) * 8 // 1000))
        cb, conform, exceed = max(3000, int(value) // 10), tx, drop
    elif kind == "mark":
        mark = {"type": "SSE2_QOS_ACTION_API_MARK_AND_TRANSMIT", "dscp": int(value)}
        cir, cb, conform, exceed = 40_000_000, 1 << 20, mark, mark
        violate = mark
    elif kind == "drop":
        cir, cb, conform, exceed = 40_000_000, 1 << 20, drop, drop
    else:
        cir, cb, conform, exceed = 40_000_000, 1 << 20, tx, tx
        violate = tx
    return {"cir": cir, "eir": 0, "cb": cb, "eb": 0,
            "rate_type": "SSE2_QOS_RATE_API_KBPS",
            "round_type": "SSE2_QOS_ROUND_API_TO_CLOSEST",
            "type": "SSE2_QOS_POLICER_TYPE_API_1R2C", "color_aware": False,
            "conform_action": conform, "exceed_action": exceed,
            "violate_action": violate}


def _policers_del(api, indexes):
    """Delete policers by index; the ones that would not go."""
    return [i for i in indexes
            if not api.call("policer_del", {"policer_index": i}).ok]


def police_tick(api, police, conf, last, v6=False):
    """
    The policer half of a tick: one policer per rate or marking rule, a
    classifier chain whose sessions name them (the session's hit_next_index is
    the policer's index), the chain on each listed interface through the policer
    classifier, and an unmetered policer first for this box's own addresses
    inside an attacked prefix. The rules are met in the order of RFC 8955
    section 5.1 and the first that matches decides. Built beside the old and
    swapped in (flowclass.swap); the old chain and its policers go after. State, like the others: what was meant,
    what the dataplane reads back, and why not:

        {"signature", "head", "tables", "interfaces", "policers" [index],
         "names" [name], "gen", "wanted" (sessions), "wanted_policers",
         "readback", "readback_policers", "applied", "error"}

    A policer is read back BY NAME: policer_details carries no index. The names
    also say whether the dataplane is the one that was written: a restarted VPP
    holds none of them, and the indexes in `last` are then not ours to delete
    (they are the ones just made). A name of ours that `last` does not list is
    of a pass that was cut short and recorded nothing, its chain perhaps on the
    interface, where an add would answer "ok" and do nothing: reclaim() takes it
    out first. Until 0.162.11 it was only said ("restart the dataplane"), and
    every rate, marking and drop by length stayed out until somebody did.

    `v6`: the IPv6 rules' own, on the interface's IPv6 table and with a name of
    their own, so that neither family takes the other's for a stray.
    """
    import flowclass
    idx, gone = _indexes(api, conf["interfaces"])
    sig = signature([[p["key"], p["kind"], p["value"], p["sessions"], p["exempt"]]
                     for p in police], conf["interfaces"])
    head, tables = last.get("head"), last.get("tables") or []
    held, names = last.get("policers") or [], last.get("names") or []
    was, gen = last.get("interfaces") or [], int(last.get("gen") or 0)
    empty = {"signature": sig, "head": None, "tables": [], "interfaces": [],
             "policers": [], "names": [], "gen": gen, "wanted": 0,
             "wanted_policers": 0, "readback": 0, "readback_policers": 0,
             "applied": True, "error": ""}
    if not police and not names and last:
        return empty       # nothing wanted, nothing held: no message at all
    want = len(flowclass.unique(police_items(police, range(len(police) + 1)))) \
        if police else 0
    if _policer_names(api) is None:
        # Not "it holds none", which is a restarted dataplane and would have
        # this pass forget what it has there and build a second one.
        return dict(last or empty, applied=False,
                    error="the dataplane's policers could not be read")
    alive = bool(names) and policers_held(api, names) == len(names)
    if sig == last.get("signature") and last.get("applied") and alive \
            and flowclass.count(api, tables) == want and idx == was \
            and all(flowclass.attached(api, sw, flowclass.POLICER, v6) == head
                    for sw in was):
        return dict(last, readback=want, readback_policers=len(names))
    if not alive:
        head, tables, held, names, was = None, [], [], [], []
    err, made, fresh, new, new_tables = gone, [], [], None, []
    stray = strays(api, names, v6)
    if stray and not err:
        err = reclaim(api, stray, v6)
    if police and not err:
        gen += 1
        mine = f"{POLICERS[v6]}{gen}"
        fresh = [f"{mine}-{n}" for n in range(len(police))] + [f"{mine}-x"]
        confs = [police_config(p["kind"], p["value"]) for p in police] \
            + [police_config("unmetered", 0)]
        for name, cfg in zip(fresh, confs):
            r = api.call("policer_add", {"name": name, "infos": cfg})
            if not r.ok:
                err = f"a policer was refused: {r.reason}"
                break
            made.append(r.fields.get("policer_index"))
        if not err:
            new, new_tables, err = flowclass.build(api, police_items(police, made))
    if not err:
        ok, err = flowclass.swap(api, new, idx if police else [], head, was,
                                 flowclass.POLICER, v6)
        if not ok:
            flowclass.release(api, new)
    if err:
        _policers_del(api, made)
        return dict(empty, head=head, tables=tables, interfaces=was,
                    policers=held, names=names, gen=gen, wanted=want,
                    keys=last.get("keys") or [], kinds=last.get("kinds") or [],
                    wanted_policers=len(police) + 1 if police else 0,
                    readback_policers=policers_held(api, names),
                    applied=False, error=err)
    _policers_del(api, held)
    if not police:
        return dict(empty, gen=gen)
    return dict(empty, keys=[p["key"] for p in police],
                kinds=[p["kind"] for p in police],
                head=new, tables=new_tables, interfaces=idx,
                policers=made, names=fresh, gen=gen, wanted=want,
                wanted_policers=len(made),
                readback=flowclass.count(api, new_tables),
                readback_policers=policers_held(api, fresh))


def police_items(police, indexes):
    """
    The sessions of the policer chain, in the order they are met: this box's own
    addresses to the unmetered policer (the last of `indexes`), then each rule's
    to its own. The policer is the session's hit_next_index.
    """
    import flowclass
    indexes = list(indexes)
    out = [flowclass.item(m, v, indexes[-1])
           for m, v in flowclass.exempt(police[0]["exempt"],
                                        v6=police[0].get("v6", False))]
    for p, i in zip(police, indexes):
        out += [flowclass.item(m, v, i) for m, v in p["sessions"]]
    return out


def _policer_names(api):
    """The names of every policer in the dataplane, or None when it does not say."""
    r = api.dump("policer_dump", {"match_name_valid": False, "match_name": ""})
    if not r.ok:
        return None
    return {str(row.get("name", "")).rstrip("\x00")
            for row in (r.fields or {}).get("rows", [])}


#: What a policer of ours is called, by family: `fs3-0`, and `fv3-0` for IPv6.
POLICERS = {False: "fs", True: "fv"}


def strays(api, names, v6=False):
    """The policers named as this file names them that `names` does not list."""
    return sorted(n for n in _policer_names(api) or ()
                  if re.match(rf"^{POLICERS[v6]}\d+-(\d+|x)$", n)
                  and n not in names)


#: How many policer indexes reclaim() asks about. They are a pool's, given out
#: from the lowest free one, so a box's own are the first few.
INDEXES_MAX = 4096


def reclaim(api, stray, v6=False):
    """
    Take out of the dataplane the policers called `stray` and the chains that
    lead to them; "" when they are gone, or why not. Nothing is deleted while
    an interface may still use it: each chain comes off every interface first,
    which is safe to ask of one that has another table or none (VPP refuses a
    removal that does not name the table there, bpa_police.c).
    """
    import flowclass
    where, left = {}, set(stray)
    for i in range(INDEXES_MAX):
        if not left:
            break
        r = api.dump("policer_dump_v2", {"policer_index": i})
        for row in (r.fields or {}).get("rows", []) if r.ok else []:
            name = str(row.get("name", "")).rstrip("\x00")
            if name in left:
                left.discard(name)
                where[name] = i
    if left:
        return f"policer {min(left)} is held and its index was not found"
    sws = flowclass.interfaces(api)
    if not sws:
        return "the dataplane's interfaces could not be read"
    heads, why = flowclass.leftovers(api, where.values(), sws)
    if heads is None:
        return why
    for head in heads:
        for sw in sws:
            flowclass._set(api, flowclass.POLICER, sw, head, False, v6)
        if not flowclass.release(api, head):
            return f"classifier table {head} was not deleted"
    kept = _policers_del(api, where.values())
    return f"policer {kept[0]} was not deleted" if kept else ""


def unreached(last, why):
    """
    `last` when the dataplane could not be asked: nothing it holds is known, so
    nothing is `enforced`, and what was made is kept to be compared next time.
    """
    out = dict(last, applied=False, error=why)
    for half in ("classify", "police", "police6"):
        if last.get(half):
            out[half] = dict(last[half], applied=False, error=why)
    return out


def guarded(half, api, wanted, conf, last):
    """
    One half of a pass (classify_tick, police_tick), a failure inside it kept
    to it: what the other half did is recorded all the same, and this one is
    not `enforced` and says why.
    """
    try:
        return half(api, wanted, conf, last)
    except Exception as e:     # noqa: BLE001 - see the docstring
        return dict(last, applied=False,
                    error=f"the pass failed: {type(e).__name__}: {str(e)[:80]}")


def policers_held(api, names):
    """How many of the policers called `names` the dataplane still holds, read back."""
    if not names:
        return 0
    have = _policer_names(api) or set()
    return len([n for n in names if n in have])


def confirmations(state):
    """{engine: the dataplane read back all this state wanted of that engine}."""
    back = state.get("readback") or {}
    cls = state.get("classify") or {}
    out = {
        "acl": bool(state.get("applied") and back.get("entries") == state.get("wanted")
                    and back.get("interfaces")),
        "redirect": bool(cls.get("applied") and cls.get("readback") == cls.get("wanted")
                         and cls.get("interfaces"))}
    for half in ("police", "police6"):
        pol = state.get(half) or {}
        out[half] = bool(
            pol.get("applied") and pol.get("readback") == pol.get("wanted")
            and pol.get("readback_policers") == pol.get("wanted_policers")
            and pol.get("interfaces"))
    return out


#: More rules of one peer than this doing the same thing in one pass are said
#: in one event. The record holds about 1500 events (events.EVENTS_MAX), and a
#: peer whose session flaps with 1000 rules would push out everything else.
EVENTS_EACH = 10


def outcomes(state):
    """
    {rule key: (what, why)} of a state, for the audit trail: `enforced` only
    when the dataplane read it back, `refused` with the reason. A rule still
    pending, or of a peer nobody accepted, is not an outcome.
    """
    sure = confirmations(state)
    out = {}
    for k, v in (state.get("verdicts") or {}).items():
        if v[0] == "enforced" and sure.get(v[1], sure["acl"]):
            out[k] = ("enforced", "")
        elif v[0] == "refused":
            out[k] = ("refused", v[1])
    return out


def changes(last, now):
    """
    What one pass changed, as [(severity, peer, text, reason)] for the event
    record: a rule enforced, refused, or no longer enforced because the peer
    withdrew it, its session ended or the configuration changed. A rule
    pending in both, or put back by the same pass that found it gone, is no
    change.
    """
    before, after = outcomes(last), outcomes(now)
    pending = {k for k, v in (now.get("verdicts") or {}).items()
               if v[0] == "enforced"} - set(after)
    groups = {}
    for k in sorted(set(before) | set(after)):
        was, is_ = before.get(k), after.get(k)
        if was == is_:
            continue
        if is_:
            what, why = is_
        elif was[0] != "enforced":
            continue
        elif k in pending:
            what, why = "pending", "the dataplane does not confirm it"
        else:
            what, why = "removed", "no longer announced or accepted"
        groups.setdefault((k.split("|", 1)[0], what, why), []).append(k)
    said = {"enforced": "enforced", "refused": "refused",
            "pending": "not confirmed on the dataplane",
            "removed": "removed from the dataplane"}
    out = []
    for (peer, what, why), keys in groups.items():
        sev = "notice" if what in ("enforced", "removed") else "warning"
        tail = f": {why}" if why else ""
        if len(keys) > EVENTS_EACH:
            out.append((sev, peer, f"{len(keys)} FlowSpec rules from {peer} "
                        f"{said[what]}{tail}", why))
            continue
        for k in keys:
            _, family, text, action = k.split("|", 3)
            out.append((sev, peer, f"FlowSpec rule from {peer} {said[what]}: "
                        f"{family} {text}, {action}{tail}", why))
    return out


def overlay(found, state, conf):
    """
    `found` with the state the enforcer wrote laid over it: `enforced` only
    for a rule the enforcer chose AND whose entries the dataplane read back
    (every interface, every entry or session); `pending` for one it chose and
    could not confirm; `refused` with its reason; `received` for what it never
    looked at (no configuration, or a peer not accepted). The reason is shown
    on the rule's dataplane line.
    """
    verdicts = state.get("verdicts") or {}
    cls = state.get("classify") or {}
    confirmed = confirmations(state)
    errors = {"acl": state.get("error"), "redirect": cls.get("error"),
              "police": (state.get("police") or {}).get("error"),
              "police6": (state.get("police6") or {}).get("error")}
    for r in found:
        v = verdicts.get(key_of(r))
        if not v or conf_empty(conf):
            continue
        if key_of(r) in (state.get("counts") or {}):
            r["counts"] = state["counts"][key_of(r)]
        if v[0] == "enforced":
            engine = v[1] if v[1] in confirmed else "acl"
            ok = confirmed[engine]
            r["state"] = "enforced" if ok else "pending"
            r["dataplane"] = ("enforced on the dataplane" if ok else
                              "chosen, not confirmed on the dataplane"
                              + (f": {errors[engine]}" if errors[engine] else ""))
        elif v[0] == "refused":
            r["state"] = "refused"
            r["dataplane"] = v[1]
        else:
            r["state"] = "received"
            r["dataplane"] = v[1]
    return found


def conf_empty(conf):
    """True when no peer is accepted: nothing is looked at."""
    return not conf["peers"]


def read_state(path=None):
    """The enforcer's last state from its file, {} when there is none."""
    try:
        with open(path or STATE_PATH) as f:
            data = json.load(f)
        return data if isinstance(data, dict) else {}
    except (OSError, ValueError):
        return {}


def write_state(state, path=None):
    """The state, atomically; True or False."""
    path = path or STATE_PATH
    try:
        os.makedirs(os.path.dirname(path), exist_ok=True)
        tmp = path + ".new"
        with open(tmp, "w") as f:
            json.dump(state, f)
        os.replace(tmp, path)
        return True
    except OSError:
        return False
