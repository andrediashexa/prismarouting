"""
`show interface drops` (#656): why each interface's own drop counter is what it
is.

`show interface` gives an interface's drop count and `show cgnat drops` gives
the CGNAT's reasons, and nothing joined the two. Measured on the first
production box, three days in: 1,231,331 drops on the parent interface, of
which those two screens explained 864,511. The rest was read from `vppctl show
errors`, which prints one line per node PER WORKER THREAD - on a box with seven
workers every reason appears seven times, and the first forty lines, which is
what a person reads, are a partial sum. Quoting that partial sum to the
operator is how this module came to exist.

WHAT IT DOES NOT CLAIM. A reason is attributed to an interface only where the
counters alone settle which one: the CGNAT's in2out node to the one interface
that carries in2out, a transmit node to the interface it is named for, a
link-layer node to the one physical interface. Where that is not so - two
interfaces carry the same direction - the reason is listed apart, under
"elsewhere", and the interfaces' remainder stays what it is. Every interface
ends with the part NO counter read accounts for, as a number, because "all
of it is explained" is the sentence this screen exists to be unable to say
falsely. On the box above that number was 173,692 of the parent's own 366,820,
which is the half of the problem a list of reasons alone would have hidden.

Only the reasons in DROP_REASONS are read, and that is a decision: a counter
VPP names that is not in the table is not a drop this module can say is one
(`packets translated` and `packets handed to another worker` sit in the same
table), so it falls into the remainder rather than being guessed at.
"""
import re

from system import is_number

#: One reason this screen can name: (node, reason's first words, scope, what
#: it is, verdict). `node` ending in "*" matches the node's prefix; "*-tx"
#: style names a transmit node and takes the interface from the node's name.
#: `reason` is matched as a prefix on either side, because VPP cuts the
#: column at 34 characters ("block not allocated to any subscrib").
#: Scope: in2out and out2in - the CGNAT's two nodes; link - a node that sees
#: frames before any VLAN is stripped, so it belongs to the physical port;
#: tx - the interface named in the node; box - not tied to one interface. The
#: handoff queue's "dropped by congestion" is box: measured, the 182 it counted
#: on ens16.3002 were NOT in that interface's drop counter, which the other six
#: reasons matched to 28 packets, so crediting them there put the reasons 154
#: above the counter.
#: Verdict: "expected" is what a healthy box in service counts, "look" is a
#: counter that, when it grows, is somebody's problem.
DROP_REASONS = (
    ("bpa-out2in", "block not allocated to any subscriber", "out2in",
     "aimed at a block nobody holds", "expected"),
    ("bpa-out2in", "port outside every block", "out2in",
     "aimed at a port in no block", "expected"),
    ("bpa-out2in", "no session for destination", "out2in",
     "a reply with no session", "expected"),
    ("bpa-out2in", "unsupported protocol", "out2in",
     "a protocol the CGNAT does not translate", "expected"),
    ("bpa-out2in", "GRE that is not the enhanced GRE", "out2in",
     "GRE that is not PPTP's", "expected"),
    ("bpa-out2in", "truncated packet", "out2in",
     "malformed: cut short", "look"),
    ("bpa-out2in-handoff", "packets dropped by congestion", "box",
     "a worker's queue was full", "look"),
    ("bpa-in2out", "truncated packet", "in2out",
     "malformed: cut short", "look"),
    ("bpa-in2out-handoff", "packets dropped by congestion", "box",
     "a worker's queue was full", "look"),
    ("mpls-input", "MPLS not enabled", "link",
     "labelled MPLS, which this box does not route", "look"),
    ("lldp-input", "lldp packets received on disabled", "link",
     "LLDP, which is off on this port", "expected"),
    ("llc-input", "unknown llc ssap/dsap", "link",
     "link-layer frames nothing here speaks", "expected"),
    ("*-tx", "Tx packet drops (dpdk tx failure)", "tx",
     "the card would not take it at transmit", "look"),
    ("ip4-input", "ip4 ttl <= 1", "box",
     "TTL ran out", "expected"),
)

#: Width of the label column; with the count, the verdict and the margins the
#: widest row is 70 columns, inside the 79 of a console.
LABEL = 48


#: Interfaces that are not a port on the machine: the host's end of a pair, the
#: dataplane's own null interface, loopbacks and tunnels. A link-layer reason
#: is credited to THE physical port, and measured on the first production box
#: a TAP that had dropped one packet made there two of them and sent 175,032
#: labelled frames to "not tied to one interface".
VIRTUAL = ("tap", "local", "loop", "gre", "ipip", "wg", "ipsec", "vxlan")


def is_physical(name):
    """A port on the machine: not a sub-interface, not one of VIRTUAL."""
    return not is_sub_interface(name) and not name.startswith(VIRTUAL)


def is_sub_interface(name):
    """A VLAN sub-interface, by its name: `ens16.3002` is one, `ens16` is not."""
    return "." in name


def sum_errors(text):
    """
    `show errors` summed across worker threads: {(node, reason): count}.

    Each thread prints its own copy of the table, so the same node and reason
    appear once per thread. A line is read by its columns, split at two or
    more spaces, because a reason has single spaces inside it and a node never
    has any; a line whose first column is not a number - the header - is not
    a counter.
    """
    total = {}
    for line in (text or "").splitlines():
        cols = re.split(r"\s{2,}", line.strip())
        if len(cols) < 3 or not is_number(cols[0]):
            continue
        key = (cols[1], cols[2])
        total[key] = total.get(key, 0) + int(cols[0])
    return total


def classify(node, reason):
    """
    The DROP_REASONS row a counter is, or None when it is not one this screen
    names. Read by the node and by the first words of the reason, either side
    being a prefix of the other for the truncated column.
    """
    for row in DROP_REASONS:
        n, r = row[0], row[1]
        if n.startswith("*"):
            if not node.endswith(n[1:]):
                continue
        elif n != node:
            continue
        if reason.startswith(r) or r.startswith(reason):
            return row
    return None


def reconcile(counters, direction, errors):
    """
    Each interface's drop counter against the reasons that account for it.

    `counters` is {name: {counter: int}} as routes.parse_interface_counters
    reads `show interface`; `direction` is {name: "in2out" | "out2in"} for the
    interfaces the CGNAT is attached to; `errors` is sum_errors().

    Returns {"interfaces": [...], "elsewhere": [...]}. An interface is
    {name, received, drops, own, reasons: [{count, label, verdict}],
    explained, unexplained, over}: `own` is the drops that are its own - a
    physical port's counter includes its sub-interfaces', so theirs are taken
    out before it is compared - `unexplained` is own less explained and never
    negative, `over` is how much the reasons exceed own, when they do. A
    reason that no single interface can be given goes to "elsewhere".
    """
    names = sorted(n for n, c in counters.items() if c.get("drops", 0) > 0)
    carry = {}
    for name, way in direction.items():
        carry.setdefault(way, []).append(name)
    physical = [n for n in names if is_physical(n)]
    by = {n: [] for n in names}
    elsewhere = []
    for (node, reason), count in sorted(errors.items()):
        row = classify(node, reason)
        if row is None:
            continue
        scope, entry = row[2], {"count": count, "label": row[3],
                                "verdict": row[4], "node": node}
        owner = None
        if scope in ("in2out", "out2in"):
            if len(carry.get(scope, [])) == 1:
                owner = carry[scope][0]
        elif scope == "link":
            if len(physical) == 1:
                owner = physical[0]
        elif scope == "tx":
            owner = node[:-len("-tx")] if node.endswith("-tx") else None
        if owner in by:
            by[owner].append(entry)
        else:
            elsewhere.append(entry)
    out = []
    for name in names:
        c = counters[name]
        kids = sum(counters[k].get("drops", 0) for k in names
                   if k.startswith(name + ".") and not is_sub_interface(name))
        own = max(c["drops"] - kids, 0)
        reasons = sorted(by[name], key=lambda r: -r["count"])
        explained = sum(r["count"] for r in reasons)
        out.append({"name": name, "received": c.get("rx packets", 0),
                    "drops": c["drops"], "own": own, "reasons": reasons,
                    "explained": explained,
                    "unexplained": max(own - explained, 0),
                    "over": max(explained - own, 0)})
    return {"interfaces": out, "elsewhere": elsewhere}


def percent(part, whole):
    """`part` of `whole` as a one-decimal percentage; "-" for nothing received."""
    if whole <= 0:
        return "-"
    return f"{100.0 * part / whole:.1f}%"


def render(result):
    """
    The screen's lines. Every row fits a 79-column console at its widest
    value: the count column is 10 wide, the label is cut at LABEL.
    """
    lines = []
    if not result["interfaces"]:
        return ["  no interface has dropped a packet"]
    for i in result["interfaces"]:
        # The name on a line of its own: VPP names run to 26 characters and
        # more ("GigabitEthernet0/12/0.4094"), and the figures after one of
        # those did not fit 79 columns on one row.
        lines.append(f"  {i['name']}")
        lines.append(f"      dropped {i['drops']} of {i['received']} received "
                     f"({percent(i['drops'], i['received'])})")
        if i["own"] != i["drops"]:
            lines.append(f"      {i['own']} of them are this port's own; the "
                         f"rest its sub-interfaces'")
        for r in i["reasons"]:
            lines.append(f"      {r['count']:>10}  {r['label'][:LABEL]:<{LABEL}} "
                         f" {r['verdict']}")
        if i["over"]:
            lines.append(f"      the reasons above add up to {i['over']} more "
                         f"than the port dropped")
        lines.append(f"      {i['unexplained']:>10}  not explained by any "
                     f"counter read")
        lines.append("")
    if result["elsewhere"]:
        lines.append("  not tied to one interface")
        for r in sorted(result["elsewhere"], key=lambda r: -r["count"]):
            lines.append(f"      {r['count']:>10}  {r['label'][:LABEL]:<{LABEL}} "
                         f" {r['verdict']}")
        lines.append("")
    lines.append("  expected: what a box in service counts. look: when this "
                 "grows, find who")
    lines.append("  sends it. A number under 'not explained' is a drop no "
                 "counter named.")
    return lines
