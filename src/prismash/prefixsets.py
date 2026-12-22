"""
Traffic counted per named set of prefixes (#701): what `show traffic by-set`
prints and what the API's SetPrefixSets and ListPrefixSetCounters carry, so
that prisma-web can draw "what share of the traffic is each content".

The client pushes the sets (a name and its IPv4/IPv6 prefixes, about 50,000
prefixes in all); the dataplane counts every packet the CGNAT's interfaces
carry against the set the REMOTE address is in, longest prefix first, and
keeps counters, not rates - monotonic since the load. This module is the pure
half: what a push is checked against, the file the dataplane reads, and the
screens. The dataplane half is src/plugins/bpa/bpa_pfxset.c, whose lookup is
bpa_pfxset.h and is unit-tested there.

WHAT IS COUNTED. `in` is a packet whose SOURCE is in the set (a download),
`out` one whose DESTINATION is (an upload), read on the interfaces the CGNAT
runs on and before it rewrites an address, so the address is always the public
one. Bytes are layer 3 (the IP header and what follows). Traffic between two
interfaces with no CGNAT role is not counted, and IPv6 that the NAT64 turns is
counted before the translation, as an IPv6 packet.

THE SETS ARE KEPT, since #713, and were not before. They live in the
dataplane's memory, and a dataplane restart or a reboot empties them. This
said "a copy on the box would be a second place for it to be wrong" and left
the client to push again; on 2026-12-22 the first production box was
rebooted three times, the client did not push again, and the content view
stayed empty for hours with nothing saying why. The copy is the LAST push
accepted, replaced whole by the next push and deleted by a clear, so it can
only be older than the client's catalogue, never different from what the box
counted; the API server (apiserver.prefix_sets_keeper) puts it back when the
dataplane has no table, and says so in an event.
"""
import ipaddress
import re

#: As large as the dataplane accepts (bpa_pfxset.c).
MAX_SETS = 1024
MAX_PREFIXES = 2000000
NAME_MAX = 63
_NAME = re.compile(r"^[A-Za-z0-9._-]{1,%d}$" % NAME_MAX)

#: The row the traffic in no set is counted in.
OTHER = "other"

#: What the counters cover, said in the answer so the client never guesses.
SCOPE = "the interfaces the CGNAT runs on, before it rewrites an address"

WIDTH = 79


def check(sets):
    """
    `sets` is [(name, [prefix, ...]), ...]. Returns (lines, n_sets, n_prefixes)
    where `lines` is the file the dataplane reads, or raises ValueError with
    the reason and the set it is about: the whole push is refused and the old
    sets stay, so a catalogue is never half loaded.
    """
    if not sets:
        raise ValueError("no set given (an empty push turns counting off: "
                         "use clear)")
    if len(sets) > MAX_SETS:
        raise ValueError(f"{len(sets)} sets: at most {MAX_SETS}")
    seen, out, total = set(), [], 0
    for name, prefixes in sets:
        if not isinstance(name, str) or not _NAME.match(name):
            raise ValueError(f"set name {name!r}: 1 to {NAME_MAX} letters, "
                             "digits, '.', '-' or '_'")
        if name == OTHER:
            raise ValueError(f"set name {OTHER!r} is the row for the traffic "
                             "in no set")
        if name in seen:
            raise ValueError(f"set {name}: named twice")
        seen.add(name)
        if not prefixes:
            out.append(f"{name} -")
            continue
        for p in prefixes:
            try:
                if "/" not in p:
                    raise ValueError("a prefix is address/length: "
                                     "a bare address is refused")
                net = ipaddress.ip_network(p, strict=True)
            except (ValueError, TypeError) as e:  # TypeError: not text
                raise ValueError(f"set {name}: {p!r}: {e}") from None
            total += 1
            if total > MAX_PREFIXES:
                raise ValueError(f"more than {MAX_PREFIXES} prefixes")
            out.append(f"{name} {net}")
    return out, len(sets), total


def rows(details, scope=SCOPE):
    """
    The counters as the API and the screen carry them, from the dataplane's
    bpa_pfxset_details messages: {"loaded", "loaded_at", "sets": [{name, ...}],
    "other": {...}, "scope"}. `loaded` is false, with no set, when counting is
    off.
    """
    sets, other, at = [], None, 0
    for d in details or []:
        r = {"name": str(d.get("name", "")).rstrip("\x00"),
             "prefixes": int(d.get("n_prefixes", 0)),
             "bytes_in": int(d.get("bytes_in", 0)),
             "bytes_out": int(d.get("bytes_out", 0)),
             "packets_in": int(d.get("packets_in", 0)),
             "packets_out": int(d.get("packets_out", 0))}
        at = int(d.get("loaded_at", 0)) or at
        if d.get("is_other"):
            r["name"] = OTHER
            other = r
        else:
            sets.append(r)
    if other is None:
        other = {"name": OTHER, "prefixes": 0, "bytes_in": 0, "bytes_out": 0,
                 "packets_in": 0, "packets_out": 0}
    return {"loaded": bool(sets), "loaded_at": at if sets else 0,
            "sets": sets, "other": other, "scope": scope}


def _share(part, whole):
    return f"{100.0 * part / whole:5.1f}%" if whole else "    -"


def _human(n):
    for unit in ("B", "KB", "MB", "GB", "TB", "PB"):
        if n < 1000 or unit == "PB":
            return f"{n:.0f} {unit}" if unit == "B" else f"{n:.1f} {unit}"
        n /= 1000.0


def render(r):
    """The screen of `show traffic by-set`, every row inside WIDTH columns."""
    if not r["loaded"]:
        return ["no prefix sets loaded: traffic is not counted by set",
                "  a client pushes them (SetPrefixSets)"]
    both = r["sets"] + [r["other"]]
    tin = sum(x["bytes_in"] for x in both)
    tout = sum(x["bytes_out"] for x in both)
    out = ["traffic by set (CGNAT interfaces, counted before translation)",
           f"  {'set':<24}{'prefixes':>9}{'down':>12}{'share':>8}"
           f"{'up':>12}{'share':>8}"]
    for x in sorted(r["sets"], key=lambda x: -(x["bytes_in"] + x["bytes_out"])):
        out.append(f"  {x['name'][:24]:<24}{x['prefixes']:>9}"
                   f"{_human(x['bytes_in']):>12}{_share(x['bytes_in'], tin):>8}"
                   f"{_human(x['bytes_out']):>12}"
                   f"{_share(x['bytes_out'], tout):>8}")
    o = r["other"]
    out.append(f"  {OTHER:<24}{'':>9}{_human(o['bytes_in']):>12}"
               f"{_share(o['bytes_in'], tin):>8}"
               f"{_human(o['bytes_out']):>12}{_share(o['bytes_out'], tout):>8}")
    out.append("  down = the packet's source is in the set, up = its "
               "destination is;")
    out.append("  bytes from the IP header on, since the sets were loaded")
    return out
