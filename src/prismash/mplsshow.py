"""
The MPLS screens (#741): `show mpls ldp neighbor|binding|discovery` and
`show mpls table`, read from FRR's own JSON and drawn in the box's columns.

FRR's text for them already works through the VTY's pass-through (measured on
lab/mpls-ldp.sh), but a command nobody can find by pressing `?` is one an
operator learns from a colleague, and an API client gets no fields at all.
So the same JSON is read once, here, into rows: the screen draws them, and
the API's GetMpls carries them.

What FRR's JSON says that the text hides, kept: a label that is `imp-null`
stays that word (it is the label a neighbour asks for to have the packet
popped one hop early, and "3" would read as a label that is on the wire), and
`in use` is a yes or a no, not 0 and 1.
"""
import json

from system import is_number

KINDS = ("neighbor", "binding", "discovery", "table")
COMMANDS = {"neighbor": "show mpls ldp neighbor json",
            "binding": "show mpls ldp binding json",
            "discovery": "show mpls ldp discovery json",
            "table": "show mpls table json"}
NONE_SAYS = {"neighbor": "no LDP neighbour",
             "binding": "no LDP binding",
             "discovery": "no LDP discovery adjacency",
             "table": "no MPLS label in the table"}


def loads(text):
    """FRR's JSON from its output, or None when it did not answer with any."""
    if not text or "{" not in text:
        return None
    try:
        return json.loads(text[text.index("{"):])
    except ValueError:
        return None


def rows(kind, data):
    """The rows of one screen from FRR's JSON, as dicts; [] for a box with none."""
    data = data if isinstance(data, dict) else {}
    out = []
    if kind == "neighbor":
        for n in data.get("neighbors") or []:
            out.append({"family": n.get("addressFamily", ""),
                        "id": n.get("neighborId", ""),
                        "state": n.get("state", ""),
                        "address": n.get("transportAddress", ""),
                        "uptime": n.get("upTime", "")})
    elif kind == "binding":
        for b in data.get("bindings") or []:
            out.append({"family": b.get("addressFamily", ""),
                        "prefix": b.get("prefix", ""),
                        "neighbor": b.get("neighborId", ""),
                        "local_label": str(b.get("localLabel", "")),
                        "remote_label": str(b.get("remoteLabel", "")),
                        "in_use": bool(b.get("inUse"))})
    elif kind == "discovery":
        for d in data.get("adjacencies") or []:
            out.append({"family": d.get("addressFamily", ""),
                        "id": d.get("neighborId", ""),
                        "kind": d.get("type", ""),
                        "interface": d.get("interface", ""),
                        "holdtime": int(d.get("helloHoldtime") or 0)})
    elif kind == "table":
        for label in sorted(data, key=lambda k: int(k) if is_number(k) else 0):
            entry = data[label]
            for nh in (entry or {}).get("nexthops") or [{}]:
                out.append({"label": int((entry or {}).get("inLabel") or 0),
                            "protocol": nh.get("type", ""),
                            "nexthop": nh.get("nexthop", ""),
                            "interface": nh.get("interface", ""),
                            "out_labels": [int(x) for x in
                                           nh.get("outLabelStack") or []
                                           if is_number(x)],
                            "installed": bool(nh.get("installed",
                                                     (entry or {})
                                                     .get("installed")))})
    return out


def screen(kind, found):
    """The lines of one screen from its rows."""
    if not found:
        return [NONE_SAYS[kind]]
    if kind == "neighbor":
        out = [f"{'family':<6} {'id':<16} {'state':<12} {'transport':<16} "
               "uptime"]
        out += [f"{r['family']:<6} {r['id']:<16} {r['state']:<12} "
                f"{r['address']:<16} {r['uptime']}" for r in found]
    elif kind == "binding":
        out = [f"{'family':<6} {'prefix':<19} {'neighbour':<16} "
               f"{'local':>8} {'remote':>8} in use"]
        out += [f"{r['family']:<6} {r['prefix']:<19} {r['neighbor']:<16} "
                f"{r['local_label']:>8} {r['remote_label']:>8} "
                f"{'yes' if r['in_use'] else 'no'}" for r in found]
    elif kind == "discovery":
        out = [f"{'family':<6} {'id':<16} {'type':<8} {'interface':<14} "
               "hold"]
        out += [f"{r['family']:<6} {r['id']:<16} {r['kind']:<8} "
                f"{r['interface']:<14} {r['holdtime']}s" for r in found]
    else:
        out = [f"{'label':>7} {'type':<6} {'next hop':<16} "
               f"{'interface':<12} out"]
        out += [f"{r['label']:>7} {r['protocol']:<6} {r['nexthop']:<16} "
                f"{r['interface']:<12} "
                f"{'/'.join(str(x) for x in r['out_labels']) or '-'}"
                + ("" if r["installed"] else "  (not installed)")
                for r in found]
    return out
