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
import json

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

#: Rules a box keeps from all of its peers, and from one; beyond it a rule is
#: shown as refused by name, never dropped silently.
RULES_MAX = 10000
PEER_MAX = 5000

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


def dataplane(comps, acts):
    """
    What stage 2 can do with a rule: "enforceable" or "unsupported: <what>",
    naming every component and action the dataplane cannot say.
    """
    gaps = [COMPONENTS[k] for k in comps if k not in DATAPLANE_SAYS]
    gaps += [a[0] if a[0] != "other" else "action " + a[1]
             for a in acts if a[0] in ("other", "mark", "rate", "redirect-vrf")]
    if not [a for a in acts if a[0] == "drop"] and not gaps:
        gaps.append("no action it can take")
    return "enforceable" if not gaps else "unsupported: " + ", ".join(gaps)


def rules(detail, peers, family):
    """
    The rules from `detail json` joined with the `json` table's peers, as
    dicts: peer, family, components, actions, text, dataplane, state. The
    `state` is always "received" in this stage, because nothing installs.
    """
    by_comps = {}
    table = peers.get("routes") if isinstance(peers, dict) else None
    for _key, paths in (table or {}).items():
        for p in paths or []:
            by_comps[json.dumps(_components(p), sort_keys=True)] = \
                p.get("peerId", "")
    out = []
    if isinstance(detail, list) and detail and isinstance(detail[0], dict):
        detail = [detail]      # one rule alone: FRR printed one array
    for item in detail if isinstance(detail, list) else []:
        if not (isinstance(item, list) and item and isinstance(item[0], dict)):
            continue
        comps = _components(item[0])
        ecom = next((x.get("ecomlist") for x in item[1:]
                     if isinstance(x, dict) and "ecomlist" in x), "")
        acts = actions(ecom)
        out.append({"peer": by_comps.get(json.dumps(comps, sort_keys=True), ""),
                    "family": family,
                    "components": comps,
                    "actions": acts,
                    "text": " ".join(f"{COMPONENTS[k]} {str(v).strip()}"
                                     for k, v in comps.items()),
                    "dataplane": dataplane(comps, acts),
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
        if r["dataplane"] != "enforceable":
            out += _wrap("dataplane " + r["dataplane"], "  ")
    out.append("")
    out += _wrap("none of these is enforced yet: the dataplane does not apply "
                 "FlowSpec rules in this release", "")
    return out
