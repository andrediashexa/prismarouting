"""
May this peer say this about this destination? The validation of a FlowSpec
rule (#730): RFC 8955 section 6 as RFC 9117 revises it.

FRR 10.7.1 does not do it - its manual says "The validation procedure depicted
in RFC5575 is not available" - so a rule from any peer it has a FlowSpec session
with sits in its table looking like every other. The questions are asked here,
of bgpd's unicast table, for the rules of the peers the operator accepted.

    a) the rule has a destination prefix;
    b) it comes from the peer that is also the best-match unicast route's
       source for that prefix, or its AS_PATH is empty (it was made inside
       this network);
       and over eBGP its left-most AS is that route's left-most AS;
    c) no more specific unicast route comes from another neighbouring AS than
       the best match's.

`b` and `c` are written on what bgpd's JSON carries, measured on 10.7.1. Two
things it does not carry: the ORIGINATOR_ID of a FlowSpec path, so behind a
route reflector the peer compared is the reflector, and the left-most AS is
asked to agree there too; and whether an AS_PATH segment is a confederation's
other than by the parentheses `path` prints around it.
"""
import ipaddress
import json
import re

from flowspec import _prefix

#: Seconds an answer about a prefix is kept. A new rule is asked about at once;
#: a unicast route that changes is seen this much later at worst. Bounded
#: because a full table never stands still and each prefix is two questions.
TTL = 60


def first_as(path):
    """
    The AS last added to an AS_PATH as bgpd prints it, or 0 for a path made in
    this network: empty, `Local`, or nothing but confederation segments. None
    for one that starts with an AS_SET, which has no left-most AS.
    """
    text = re.sub(r"\([^)]*\)|\[[^\]]*\]", " ", str(path or "")).split()
    if not text or text[0] in ("Local", "i", "e", "?"):
        return 0
    return int(text[0]) if text[0].isdecimal() else None


def _load(text):
    try:
        got = json.loads(text)
    except ValueError:
        return None
    return got if isinstance(got, dict) else None


def best_of(doc):
    """(prefix, peer, first AS) of the best path in a `show bgp <prefix> json`, or None."""
    for p in (doc or {}).get("paths") or []:
        if (p.get("bestpath") or {}).get("overall"):
            return (str(doc.get("prefix", "")),
                    str((p.get("peer") or {}).get("peerId", "")),
                    first_as((p.get("aspath") or {}).get("string", "")))
    return None


def best_match(show, afi, prefix):
    """
    The best path of the longest unicast route that covers `prefix` whole:
    best_of(), None for no such route, or False when bgpd does not answer.
    The address is asked first, which is one question nearly always; a route
    longer than the rule's prefix is no cover, and then each shorter length is
    asked for.
    """
    net = ipaddress.ip_network(prefix)
    asked = [str(net.network_address)] + [
        str(net.supernet(new_prefix=n)) for n in range(net.prefixlen, -1, -1)]
    for i, what in enumerate(asked):
        rc, text = show(f"show bgp {afi} unicast {what} json")
        doc = _load(text) if rc == 0 else None
        if doc is None:
            return False
        got = best_of(doc)
        if not i and got is None and not doc.get("paths"):
            return None                       # nothing covers even the address
        if got and ipaddress.ip_network(got[0]).prefixlen <= net.prefixlen:
            return got
    return None


def longer(show, afi, prefix):
    """
    {first AS: one prefix} of the best paths MORE specific than `prefix`, or
    False when bgpd does not answer.
    """
    net = ipaddress.ip_network(prefix)
    rc, text = show(f"show bgp {afi} unicast {net} longer-prefixes json")
    doc = _load(text) if rc == 0 else None
    if doc is None:
        return False
    out = {}
    for pfx, paths in (doc.get("routes") or {}).items():
        try:
            if ipaddress.ip_network(pfx).prefixlen <= net.prefixlen:
                continue
        except ValueError:
            continue
        for p in paths or []:
            if p.get("bestpath"):
                out.setdefault(first_as(p.get("path", "")), pfx)
    return out


def judge(rule, best, specifics):
    """
    "" for a rule that may be enforced, or why not. `best` is best_match()'s
    answer and `specifics` longer()'s, neither of them False.
    """
    mine = first_as(rule.get("path", ""))
    local = mine == 0
    if not local:
        if best is None:
            return "not valid: no unicast route covers its destination"
        if rule["peer"] != best[1]:
            whose = "this box" if best[1] in ("0.0.0.0", "::", "") else best[1]
            return f"not valid: the route to its destination is from {whose}"
        if mine is None or mine != best[2]:
            return (f"not valid: its first AS is not the one of the route to "
                    f"its destination, {best[2] or 'local'}")
    ref = best[2] if best else 0
    other = sorted((str(p), a) for a, p in specifics.items() if a != ref)
    if other:
        pfx, asn = other[0]
        return (f"not valid: {pfx}, inside its destination, is routed by "
                f"{'AS ' + str(asn) if asn else 'this network' if asn == 0 else 'others'}")
    return ""


class Validator:
    """judge() for the rules of a pass, with bgpd's answers kept for TTL seconds."""

    def __init__(self, show, clock):
        self.show, self.clock, self.kept = show, clock, {}

    def about(self, afi, prefix):
        """(best, specifics) for a prefix, or None when bgpd does not answer now."""
        now = self.clock()
        had = self.kept.get((afi, prefix))
        if had and now - had[0] < TTL:
            return had[1]
        best = best_match(self.show, afi, prefix)
        more = longer(self.show, afi, prefix) if best is not False else False
        if best is False or more is False:
            return None
        self.kept[(afi, prefix)] = (now, (best, more))
        return best, more

    def mark(self, found, conf):
        """
        Each rule of an accepted peer that is held to the procedure gets
        `invalid`: "" or why. A rule bgpd could not be asked about is not valid
        until it can: this decides what may drop traffic.
        """
        used = set()
        for r in found:
            if r["peer"] not in conf["peers"] or r["peer"] in conf["novalidate"]:
                continue
            to = r["components"].get("to")
            pfx = _prefix(to, r["family"] == "ipv6") if to else None
            if pfx is None:
                r["invalid"] = "not valid: it has no destination prefix"
                continue
            used.add((r["family"], pfx))
            got = self.about(r["family"], pfx)
            r["invalid"] = judge(r, *got) if got else \
                "not validated: bgpd does not answer for its destination"
        for k in set(self.kept) - used:
            del self.kept[k]
        return found
