"""
RSVP-TE tunnels in the VTY (#740): the statements, the rule each obeys, and the
file the service reads.

    mpls traffic-eng router-id 10.0.0.1
    mpls traffic-eng tunnel to-tail destination 10.0.1.2
    mpls traffic-eng tunnel to-tail path 10.0.0.2 10.0.1.2
    mpls traffic-eng tunnel to-tail steer 10.8.8.8/32
    mpls traffic-eng tunnel to-tail refresh 30

`prisma-routing-rsvp` (#739) reads /etc/prisma-routing/rsvp.json and signals
what is in it; this is the model that file is written from, and the one rule
for it: the prompt and a saved file go through stage(), so a file cannot hold
what the prompt refuses.

A path is the explicit route, each hop the address of the next router on its
link, and it ends at the destination. That is checked when the configuration
is committed (check()), not statement by statement: `destination` and `path`
arrive in either order, and a half-built tunnel is not an error until it is
committed.
"""
import ipaddress
import json
import os
import re

from system import is_number

HIERARCHY = "mpls traffic-eng"
PATH = os.environ.get("PRISMA_RSVP_CONFIG", "/etc/prisma-routing/rsvp.json")
STATE_PATH = os.environ.get("PRISMA_RSVP_STATE", "/run/prisma-routing/rsvp.json")

REFRESH = 30
REFRESH_MAX = 3600
HOPS_MAX = 16
TUNNELS_MAX = 64
STEER_MAX = 64
_NAME = re.compile(r"^[A-Za-z0-9._-]{1,32}$")

SAYS = ("under 'mpls traffic-eng': router-id <address>, tunnel <name> "
        "destination|path|steer|refresh")
TUNNEL_SAYS = ("tunnel <name> destination <address> | path <address>... | "
               "steer <prefix> | refresh <seconds>")


def empty():
    """The model of a box with no tunnel."""
    return {"router-id": "", "tunnels": {}}


def is_empty(held) -> bool:
    """True when nothing is configured."""
    return held == empty()


def _addr4(word):
    """`word` as a dotted IPv4 address, or None."""
    try:
        return str(ipaddress.IPv4Address(word))
    except (ValueError, ipaddress.AddressValueError):
        return None


def _prefix4(word):
    """`word` as an IPv4 prefix with its length (a host address is a /32), or None."""
    try:
        return str(ipaddress.IPv4Network(word if "/" in word else word + "/32",
                                         strict=False))
    except (ValueError, ipaddress.AddressValueError):
        return None


def new_tunnel():
    """A tunnel with nothing said yet."""
    return {"destination": "", "path": [], "steer": [], "refresh": REFRESH}


def stage(held, words):
    """
    One `mpls traffic-eng ...` or `no mpls traffic-eng ...` statement applied
    to `held`; None, or why not.
    """
    w = list(words)
    neg = w[:1] == ["no"]
    if neg:
        w = w[1:]
    if w[:2] != HIERARCHY.split():
        return SAYS
    w = w[2:]
    if not w:
        if neg:
            held.clear()
            held.update(empty())
            return None
        return SAYS
    kw, args = w[0], w[1:]
    if kw == "router-id":
        if neg:
            held["router-id"] = ""
            return None
        a = _addr4(args[0]) if len(args) == 1 else None
        if not a:
            return "router-id <address>: one IPv4 address"
        held["router-id"] = a
        return None
    if kw != "tunnel":
        return SAYS
    if not args:
        return TUNNEL_SAYS
    name, rest = args[0], args[1:]
    if not _NAME.match(name):
        return (f"tunnel {name}: a name is 1-32 letters, digits, '.', '_' "
                "or '-'")
    if neg and not rest:
        if name not in held["tunnels"]:
            return f"no tunnel: {name} is not a tunnel here"
        del held["tunnels"][name]
        return None
    if not rest:
        return TUNNEL_SAYS
    if name not in held["tunnels"]:
        if neg:
            return f"no tunnel: {name} is not a tunnel here"
        if len(held["tunnels"]) >= TUNNELS_MAX:
            return f"a box signals {TUNNELS_MAX} tunnels at most"
    existed = name in held["tunnels"]
    t = held["tunnels"].setdefault(name, new_tunnel())
    why = _tunnel_statement(t, name, rest[0], rest[1:], neg)
    if why and not existed:
        # A refused statement does not leave an empty tunnel behind.
        del held["tunnels"][name]
    return why


def _tunnel_statement(t, name, what, vals, neg):
    """One statement under `tunnel <name>` applied to `t`; None, or why not."""
    if what == "destination":
        if neg:
            t["destination"] = ""
            return None
        a = _addr4(vals[0]) if len(vals) == 1 else None
        if not a:
            return "destination <address>: one IPv4 address"
        t["destination"] = a
        return None
    if what == "path":
        if neg:
            t["path"] = []
            return None
        addrs = [_addr4(v) for v in vals]
        if not vals or None in addrs:
            return "path <address>...: the next router on each link, in order"
        if len(addrs) > HOPS_MAX:
            return f"a path has {HOPS_MAX} hops at most"
        t["path"] = addrs
        return None
    if what == "steer":
        p = _prefix4(vals[0]) if len(vals) == 1 else None
        if not p:
            return "steer <prefix>: one IPv4 prefix, e.g. 10.8.8.0/24"
        if neg:
            if p not in t["steer"]:
                return f"no steer: {p} is not steered into {name}"
            t["steer"].remove(p)
        elif p not in t["steer"]:
            if len(t["steer"]) >= STEER_MAX:
                return f"a tunnel steers {STEER_MAX} prefixes at most"
            t["steer"].append(p)
        return None
    if what == "refresh":
        if neg:
            t["refresh"] = REFRESH
            return None
        ok = len(vals) == 1 and is_number(vals[0]) \
            and 1 <= int(vals[0]) <= REFRESH_MAX
        if not ok:
            return f"refresh <seconds>: 1 to {REFRESH_MAX}"
        t["refresh"] = int(vals[0])
        return None
    return TUNNEL_SAYS


def check(held):
    """
    Why this model cannot be committed, as a list of sentences: a tunnel needs
    a destination and a path that ends there, and tunnels need a router-id.
    """
    out = []
    if held["tunnels"] and not held["router-id"]:
        out.append("mpls traffic-eng: tunnels need a 'router-id'")
    for name in sorted(held["tunnels"]):
        t = held["tunnels"][name]
        if not t["destination"]:
            out.append(f"tunnel {name}: no destination")
        elif not t["path"]:
            out.append(f"tunnel {name}: no path")
        elif t["path"][-1] != t["destination"]:
            out.append(f"tunnel {name}: the path ends at {t['path'][-1]}, "
                       f"not at {t['destination']}")
    return out


def lines(held):
    """The statements a file carries, flat, in a fixed order."""
    out = []
    if held["router-id"]:
        out.append(f"{HIERARCHY} router-id {held['router-id']}")
    for name in sorted(held["tunnels"]):
        t = held["tunnels"][name]
        pre = f"{HIERARCHY} tunnel {name}"
        if t["destination"]:
            out.append(f"{pre} destination {t['destination']}")
        if t["path"]:
            out.append(f"{pre} path {' '.join(t['path'])}")
        out += [f"{pre} steer {p}" for p in t["steer"]]
        if t["refresh"] != REFRESH:
            out.append(f"{pre} refresh {t['refresh']}")
        if not (t["destination"] or t["path"] or t["steer"]
                or t["refresh"] != REFRESH):
            out.append(f"{pre} refresh {t['refresh']}")
    return out


def document(held):
    """What the service reads: the JSON object for rsvp.json."""
    return {"router-id": held["router-id"],
            "tunnels": [{"name": n, "destination": t["destination"],
                         "hops": list(t["path"]), "prefixes": list(t["steer"]),
                         "refresh": t["refresh"]}
                        for n, t in sorted(held["tunnels"].items())
                        if t["destination"] and t["path"]]}


def write_conf(held, path=None):
    """The model into rsvp.json, or the file removed; (True, what) or why not."""
    path = path or PATH
    try:
        if is_empty(held):
            if os.path.exists(path):
                os.unlink(path)
            return True, "not configured"
        os.makedirs(os.path.dirname(path), exist_ok=True)
        tmp = path + ".new"
        with open(tmp, "w") as f:
            json.dump(document(held), f, indent=1, sort_keys=True)
            f.write("\n")
        os.replace(tmp, path)
    except OSError as e:
        return False, f"could not write {e.filename}: {e.strerror}"
    return True, "written"


def read_conf(path=None):
    """
    The model rsvp.json holds: what the running configuration is made of,
    since the file is the only place the commit left it. A file that is not
    there, not JSON or not the shape written here is no configuration.
    """
    held = empty()
    try:
        with open(path or PATH) as f:
            doc = json.load(f)
        held["router-id"] = _addr4(doc.get("router-id", "")) or ""
        for t in doc.get("tunnels", []):
            name = t["name"]
            if _NAME.match(name):
                held["tunnels"][name] = {
                    "destination": _addr4(t.get("destination", "")) or "",
                    "path": [a for a in map(_addr4, t.get("hops", [])) if a],
                    "steer": [p for p in map(_prefix4, t.get("prefixes", [])) if p],
                    "refresh": int(t.get("refresh", REFRESH))}
    except (OSError, ValueError, KeyError, TypeError, AttributeError):
        return empty()
    return held


def state(path=None):
    """The LSPs the service holds, from its state file; [] when it has none."""
    try:
        with open(path or STATE_PATH) as f:
            data = json.load(f)
    except (OSError, ValueError):
        return []
    return data if isinstance(data, list) else []


def label(value):
    """A label as the screen shows it: `-` for none, `pop` for implicit null (3)."""
    if value is None:
        return "-"
    return "pop" if value == 3 else str(value)


def show_lines(rows):
    """`show mpls traffic-eng tunnel`: one row per LSP this box holds a part of."""
    if not rows:
        return ["no label switched path"]
    out = [f"{'name':<12} {'role':<8} {'state':<5} {'to':<15} "
           f"{'in':>8} {'out':>8} next"]
    for r in rows:
        out.append(f"{str(r.get('name', ''))[:12]:<12} "
                   f"{str(r.get('role', '')):<8} {str(r.get('state', '')):<5} "
                   f"{str(r.get('destination', '')):<15} "
                   f"{label(r.get('in')):>8} {label(r.get('out')):>8} "
                   f"{r.get('next') or '-'}")
    return out
