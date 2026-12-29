"""
FlowSpec rules the ACL plugin cannot say, said by VPP's input classifier
(#730, stage 3): packet length, DSCP, fragment, and a range of anything, as
mask/value sessions on the bytes of the frame.

Measured on VPP 26.06 (lab, real UDP through af_packet): the input classifier
(`input_acl_set_interface`, node ip4-inacl) reads from the start of the FRAME,
the Ethernet header, so an IPv4 field is at 14 plus its place in the header:

    tos 15   total length 16-17   flags/offset 20-21   protocol 23
    source 26-29   destination 30-33   transport header 34 (no IP options:
    ip4-input drops a packet with them before the arc this runs on)
    TCP flags 47

A session says "these masked bits equal this", so a RANGE (packet length 200 to
1500, ports above 1023) is written as a cover of aligned blocks, each a
(value, mask): at most 2 per bit of the field, and a rule whose cover would
take more than SESSIONS_MAX sessions is refused by name rather than approximated.
A rule is a product: every alternative of every component, so a port that is
"source or destination" and a fragment that is "any fragment" multiply.

IPv6 (RFC 8956) has the same frame and another header (lines_v6): what a field
is about may sit behind a fragment header, so a rule on a protocol or a port is
said twice, once for each place. A packet with any other extension header is
not looked into and not matched: that is less than the rule says, never more.

A VLAN tag moves the IP header four bytes further and nothing here knows it:
flowspec.plan() refuses these rules when a listed interface is a sub-interface,
a tunnel or a loopback.
"""
import ipaddress

from flowspec import span, term, _prefix

#: Where the bytes a classifier table matches on start: the Ethernet header,
#: for the input ACL classifier AND for the policer classifier alike, so an IPv4
#: field is 14 plus its place in the header. (A first reading, from a CLI spike,
#: had the policer classifier reading from the IP header; a table built that way
#: through the API never hit: every packet was a miss, and the packet trace of
#: ip4-policer-classify showed policer_index -1.)
FRAME = 14


def offsets(base):
    """The field offsets for a classifier that reads from `base`."""
    return {"tos": base + 1, "len": base + 2, "frag": base + 6,
            "proto": base + 9, "src": base + 12, "dst": base + 16,
            "l4": base + 20, "tcpflags": base + 33}


OFFSET = offsets(FRAME)
VECTOR = 16
FRAME_BYTES = 48          # three vectors, up to and including the TCP flags
#: IPv6: five, the most a table takes, to the TCP flags behind a fragment header.
FRAME_BYTES_V6 = 80
SESSIONS_MAX = 64
PRODUCTS_MAX = 4096


def cover(lo, hi, bits):
    """
    [(value, mask)] of aligned blocks that together are exactly lo..hi in an
    unsigned field of `bits` bits: the smallest set, at most 2 * bits.
    """
    out = []
    top = (1 << bits) - 1
    while lo <= hi:
        size = lo & -lo if lo else 1 << bits
        while size > hi - lo + 1:
            size >>= 1
        out.append((lo, top & ~(size - 1)))
        lo += size
    return out


def _put(buf_m, buf_v, offset, nbytes, value, mask):
    """`value` under `mask` written big-endian into the two buffers at `offset`."""
    for i in range(nbytes):
        shift = 8 * (nbytes - 1 - i)
        buf_m[offset + i] |= (mask >> shift) & 0xFF
        buf_v[offset + i] |= (value & mask) >> shift & 0xFF


def alternatives(key, text, v6=False, base=FRAME):
    """
    ([[(offset, nbytes, value, mask), ...], ...], why): the OR of the AND-groups
    one component says, or ([], the reason the classifier cannot say it).
    """
    if v6:
        return alternatives_v6(key, text, False, base)
    OFFSET = offsets(base)
    if key in ("to", "from"):
        p = _prefix(text, False)
        if p is None:
            return [], "prefix"
        net = ipaddress.ip_network(p)
        mask = (0xFFFFFFFF << (32 - net.prefixlen)) & 0xFFFFFFFF
        return [[(OFFSET["dst" if key == "to" else "src"], 4,
                  int(net.network_address), mask)]], ""
    if key == "proto":
        r = span(text, 255)
        if r is None or r[0] != r[1]:
            return [], "protocol with several operands or a range"
        return [[(OFFSET["proto"], 1, r[0], 0xFF)]], ""
    if key in ("dscp", "pktlen", "dstp", "srcp", "port", "type", "code"):
        bits = {"dscp": 6, "pktlen": 16, "type": 8, "code": 8}.get(key, 16)
        r = span(text, (1 << bits) - 1)
        if r is None:
            return [], "several operands or none"
        out = []
        for value, mask in cover(r[0], r[1], bits):
            if key == "dscp":
                out.append([(OFFSET["tos"], 1, value << 2, mask << 2)])
            elif key == "pktlen":
                out.append([(OFFSET["len"], 2, value, mask)])
            elif key == "type":
                out.append([(OFFSET["l4"], 1, value, mask)])
            elif key == "code":
                out.append([(OFFSET["l4"] + 1, 1, value, mask)])
            elif key == "srcp":
                out.append([(OFFSET["l4"], 2, value, mask)])
            elif key == "dstp":
                out.append([(OFFSET["l4"] + 2, 2, value, mask)])
            else:                       # `port`: the source OR the destination
                out.append([(OFFSET["l4"], 2, value, mask)])
                out.append([(OFFSET["l4"] + 2, 2, value, mask)])
        return out, ""
    if key == "tcp":
        w = str(text).replace("∃", "∋").split()
        if len(w) == 2 and w[0] == "∋" and w[1].isdecimal() \
                and int(w[1]) in (1, 2, 4, 8, 16, 32, 64, 128):
            n = int(w[1])
            return [[(OFFSET["tcpflags"], 1, n, n)]], ""
        return [], "TCP flags other than one bit set"
    if key == "pktfrag":
        w = str(text).replace("∃", "∋").split()
        if not (len(w) == 2 and w[0] == "∋" and w[1].isdecimal()
                and int(w[1]) in (1, 2, 4, 8)):
            return [], "fragment other than one of don't-fragment, is, first or last"
        f, at = int(w[1]), OFFSET["frag"]
        mf, df, off = 0x2000, 0x4000, 0x1FFF
        if f == 1:
            return [[(at, 2, df, df)]], ""
        if f == 4:                     # first: offset 0, more fragments
            return [[(at, 2, mf, mf | off)]], ""
        if f == 8:                     # last: offset not 0, no more fragments
            return [[(at, 2, 1 << i, mf | (1 << i))] for i in range(13)], ""
        # is-fragment is "other than the first" (RFC 8955, 4.2.2.12: the
        # offset is not 0). More-fragments alone was one of these and is the
        # first fragment, the one with the ports: it was matched too, until
        # 0.163.0, and dropped with the rest.
        return [[(at, 2, 1 << i, 1 << i)] for i in range(13)], ""
    return [], f"{key} is not a classifier field"


#: The transport a component is about (RFC 8955, 4.2.2.4 to 4.2.2.9): it is
#: false for a packet of any other, whatever bytes stand in its place.
NEEDS = {"port": (6, 17), "dstp": (6, 17), "srcp": (6, 17), "tcp": (6,),
         "type": (1,), "code": (1,)}


def protocols(comps, v6=False):
    """
    (the protocols a packet of this rule may have, why): None for a rule on no
    field of a transport, and a reason when no packet has them all.
    """
    protos = None
    for key in comps:
        if key in NEEDS:
            need = (58,) if v6 and key in ("type", "code") else NEEDS[key]
            protos = [p for p in need if protos is None or p in protos]
    if protos is None:
        return None, ""
    if "proto" in comps:
        r = span(comps["proto"], 255)
        # A list or a range is the protocol component's own refusal.
        protos = [p for p in protos if r is None or r[0] <= p <= r[1]]
    return protos, "" if protos else (
        "no packet can match it: a port is TCP's or UDP's, a flag TCP's, an "
        "ICMP field ICMP's")


def transport(comps, base=FRAME):
    """
    ([AND-groups], why): what an IPv4 rule on ports, TCP flags or an ICMP field
    asks for besides, or ([], "") for a rule on none.

    A classifier compares bytes and knows no protocol. A rule for port 53 with
    no protocol matched any packet with 53 at that place, an ESP or a GRE one
    included, and the payload of a later fragment, which has no ports at all
    (#730). So the protocol is pinned to the ones that have the field, and the
    fragment offset to 0.
    """
    protos, why = protocols(comps)
    if not protos:
        return [], why
    at = offsets(base)
    return [[(at["proto"], 1, p, 0xFF), (at["frag"], 2, 0, 0x1FFF)]
            for p in protos], ""


def lines_v6(base, behind):
    """
    Where IPv6's fields are for a classifier that reads from `base`: the fixed
    header, then the transport right after it or, with `behind`, after a
    fragment header of eight bytes, whose own first byte is the protocol.
    """
    after = base + 40
    return {"tos": base, "flow": base, "len": base + 4, "next": base + 6,
            "src": base + 8, "dst": base + 24,
            "proto": after if behind else base + 6, "frag": after + 2,
            "l4": after + 8 if behind else after,
            "tcpflags": (after + 8 if behind else after) + 13}


FRAGMENT = 44
#: Next-header values that announce another header and not what the packet
#: carries: RFC 8956's component 3 is the upper layer, so none of these is one.
EXTENSIONS = (0, 43, FRAGMENT, 51, 60, 135, 139, 140)


def alternatives_v6(key, text, behind=False, base=FRAME):
    """
    alternatives() for IPv6. `behind`: the transport after a fragment header.
    """
    at = lines_v6(base, behind)
    if key in ("to", "from"):
        p = _prefix(text, True)
        if p is None:
            return [], "prefix at an offset"
        net = ipaddress.ip_network(p)
        return [[(at["dst" if key == "to" else "src"], 16,
                  int(net.network_address), int(net.netmask))]], ""
    if key == "proto":
        r = span(text, 255)
        if r is None or r[0] != r[1]:
            return [], "protocol with several operands or a range"
        if r[0] in EXTENSIONS:
            return [], f"protocol {r[0]} is an extension header"
        return [[(at["proto"], 1, r[0], 0xFF)]], ""
    if key == "pktlen":
        r = span(text, 65535)
        if r is None:
            return [], "several operands or none"
        # The packet's length has the 40 bytes of header the field leaves out.
        if r[1] < 40:
            return [], "no packet can match it: an IPv6 header is 40 bytes"
        return [[(at["len"], 2, value, mask)] for value, mask in
                cover(max(r[0] - 40, 0), r[1] - 40 if r[1] < 65535 else 65535, 16)], ""
    if key == "flwlbl":
        r = span(text, 0xFFFFF)
        if r is None:
            return [], "several operands or none"
        return [[(at["flow"], 4, value, mask)]
                for value, mask in cover(r[0], r[1], 20)], ""
    if key == "dscp":
        r = span(text, 63)
        if r is None:
            return [], "several operands or none"
        return [[(at["tos"], 2, value << 6, mask << 6)]
                for value, mask in cover(r[0], r[1], 6)], ""
    if key == "pktfrag":
        w = str(text).replace("\u2203", "\u220b").split()
        f = int(w[1]) if len(w) == 2 and w[0] == "\u220b" and w[1].isdecimal() else 0
        if f == 1:
            return [], "don't-fragment is not in an IPv6 packet"
        if f not in (2, 4, 8):
            return [], "fragment other than one of is, first or last"
        later = [1 << i for i in range(3, 16)]
        if f == 4:
            return [[(at["frag"], 2, 1, 0xFFF9)]], ""
        return [[(at["frag"], 2, b, b | (1 if f == 8 else 0))] for b in later], ""
    if key in ("srcp", "dstp", "port", "type", "code", "tcp"):
        # The transport's own fields are IPv4's, moved.
        alts, why = alternatives(key, text, False, base)
        move = at["l4"] - offsets(base)["l4"]
        return [[(o + move, n, v, m) for o, n, v, m in alt] for alt in alts], why
    return [], f"{key} is not a classifier field"


def sessions_v6(comps, base=FRAME):
    """
    sessions() for IPv6: the rule said for a transport right after the header
    and for one behind a fragment header, or once when it is about neither.
    """
    protos, why = protocols(comps, True)
    if why:
        return [], [why]
    places = [False, True]
    if "pktfrag" in comps:
        places = [True]
    elif "proto" not in comps and protos is None:
        places = [None]
    out, gaps = [], []
    for behind in places:
        groups = []
        for key, text in comps.items():
            alts, why = alternatives_v6(key, text, bool(behind), base)
            if why and f"{key}: {why}" not in gaps:
                gaps.append(f"{key}: {why}")
            groups.append(alts)
        if gaps:
            return [], gaps
        at = lines_v6(base, bool(behind))
        also = [(at["next"], 1, FRAGMENT, 0xFF)] if behind else []
        if protos is not None:
            # The first fragment is the one with the transport's fields.
            also += [(at["frag"], 2, 0, 0xFFF8)] if behind else []
            groups.append([[(at["proto"], 1, p, 0xFF)] for p in protos])
        got, why = products(groups + [[also]], FRAME_BYTES_V6)
        if why:
            return [], [why]
        out += got
    return settled(out)


def joined(fields, width=FRAME_BYTES):
    """
    (mask, value) of the window for one AND of fields, or None when two of
    them ask different values of one bit: that alternative is no packet, and
    ORed together it would be a different one.
    """
    m, v = bytearray(width), bytearray(width)
    for offset, nbytes, value, mask in fields:
        fm, fv = bytearray(width), bytearray(width)
        _put(fm, fv, offset, nbytes, value, mask)
        for i in range(width):
            if (v[i] ^ fv[i]) & m[i] & fm[i]:
                return None
            m[i] |= fm[i]
            v[i] |= fv[i]
    return bytes(m), bytes(v)


def products(groups, width=FRAME_BYTES):
    """
    ([(mask hex, value hex)], why): every way to take one alternative of each
    group, the ones that are no packet left out.
    """
    n = 1
    for g in groups:
        n *= len(g)
    # A ceiling on the work: some of these are dropped below, so the count that
    # is refused is settled()'s.
    if n > PRODUCTS_MAX:
        return [], f"would take {n} sessions, {SESSIONS_MAX} at most"
    combos = [[]]
    for g in groups:
        combos = [p + alt for p in combos for alt in g]
    got = [joined(fields, width) for fields in combos]
    return [(m.hex(), v.hex()) for m, v in filter(None, got)], ""


def settled(out):
    """(sessions, gaps) of what products() left: none, or too many, is a gap."""
    if not out:
        return [], ["no packet can match it: a later fragment carries no "
                    "ports, flags or ICMP fields"]
    if len(out) > SESSIONS_MAX:
        return [], [f"would take {len(out)} sessions, {SESSIONS_MAX} at most"]
    return out, []


def sessions(comps, family, base=FRAME):
    """
    ([(mask hex, value hex)], gaps): every (mask, value) pair of the window
    that says the rule, or the reasons it cannot be said.
    """
    if family == "ipv6":
        return sessions_v6(comps, base)
    gaps, groups = [], []
    for key, text in comps.items():
        alts, why = alternatives(key, text, False, base)
        if why:
            gaps.append(f"{key}: {why}")
        else:
            groups.append(alts)
    if not gaps:
        also, why = transport(comps, base)
        if why:
            gaps.append(why)
        elif also:
            groups.append(also)
    if gaps:
        return [], gaps
    out, why = products(groups)
    return ([], [why]) if why else settled(out)


def exempt(addresses, base=FRAME, v6=False):
    """
    [(mask hex, value hex)]: one session per address, matching that destination
    and nothing else. Put FIRST in a chain with a permit (or an unmetered
    policer) as its action, so an address of this box inside an attacked prefix
    is never dropped or metered by a rule written for the prefix.
    """
    out = []
    at = lines_v6(base, False)["dst"] if v6 else offsets(base)["dst"]
    for a in addresses:
        width, size = (FRAME_BYTES_V6, 16) if v6 else (FRAME_BYTES, 4)
        m, v = bytearray(width), bytearray(width)
        _put(m, v, at, size, int(ipaddress.ip_address(a)), (1 << 8 * size) - 1)
        out.append((bytes(m).hex(), bytes(v).hex()))
    return out


def window(mask_hex):
    """
    (skip, match, mask bytes): the table shape a 48-byte mask needs. `skip` is
    the leading all-zero vectors and `match` the vectors from there to the last
    one with a bit set; over the API both are explicit (the CLI works them
    out, and a CLI given `skip 0` for such a mask shifts it, measured).
    """
    raw = bytes.fromhex(mask_hex)
    vectors = [raw[i:i + VECTOR] for i in range(0, len(raw), VECTOR)]
    used = [i for i, vec in enumerate(vectors) if any(vec)]
    if not used:
        return 0, 1, vectors[0]
    skip, last = used[0], used[-1]
    return skip, last - skip + 1, raw[skip * VECTOR:(last + 1) * VECTOR]


def key_for(value_hex, skip, match):
    """
    The session key for a table of `skip` and `match`: over the API it carries
    the skipped vectors too (measured: the window alone is refused as invalid
    for any table whose skip is not 0).
    """
    raw = bytes.fromhex(value_hex)
    return raw[:(skip + match) * VECTOR]


# ------------------------------------------------------------- the dataplane
NOT_SET = 0xFFFFFFFF
#: ip4-inacl's next for a hit: 0 is the deny (measured with `hit-next drop`),
#: 1 the permit (in_out_acl.h). In a policer table the session's hit_next_index
#: IS the policer's index (the spike used policer 0, where that and an opaque
#: index of 0 look the same).
DROP = 0
PERMIT = 1

#: The two classifiers, by what attaches a table to an interface.
INPUT_ACL = "input_acl_set_interface"
#: The plugin's (bpa_police.c), in the place of VPP's policer classifier: that
#: one meters without a lock, and with two workers let nine times a rate through
#: (#759). It answers which table an interface has, and an add replaces it.
POLICER = "bpa_police_set"


#: A session's action: none, or the packet looked up in another IPv4 table (its
#: metadata: the table's id) instead of its interface's (vnet_classify.h).
NO_ACTION = 0
TO_TABLE = 1


#: The opaque index of the redirect chain's sessions: nothing reads it on the
#: way to a route, and it tells this chain from traffic-steering's, which uses
#: the same input classifier, when nobody recorded which is which ("FS").
OURS = 0x4653


def item(mask, value, hit_next=DROP, opaque=NOT_SET, table=None):
    """
    A session to build: its mask and value, what a hit does, its opaque index,
    and with `table` a hit that goes on and is looked up there.
    """
    if table is not None:
        return (mask, value, NOT_SET, opaque, TO_TABLE, table)
    return (mask, value, hit_next, opaque, NO_ACTION, 0)


def unique(found):
    """
    `found` as item() tuples with a (mask, value) said twice kept once, the
    first: VPP replaces a session added again, so the second would win there
    and the read-back would never count what was sent.
    """
    out, seen = [], set()
    for it in found:
        full = tuple(it) if len(it) == 6 else item(*it)
        if full[:2] not in seen:
            seen.add(full[:2])
            out.append(tuple(full))
    return out


def build(api, found):
    """
    The chain of tables that holds `found`, looked up in the order given: a
    table for each run of sessions with one mask, each missing into the next,
    so an exempt session listed first is met first and, between policed rules,
    the first that matches decides. `found` is a list of (mask hex, value hex)
    for a drop or of item() tuples.
    (head table index, [indexes], "") or (None, [], why). Built from the last to
    the first so each table knows the one it misses into.
    """
    runs = []
    for mask, value, *does in unique(found):
        if not runs or runs[-1][0] != mask:
            runs.append((mask, []))
        runs[-1][1].append((value, does))
    tables, nxt, why = [], NOT_SET, ""
    for mask, held in reversed(runs):
        skip, match, raw = window(mask)
        r = api.call("classify_add_del_table", {
            "is_add": True, "del_chain": False, "table_index": NOT_SET,
            "nbuckets": 16, "memory_size": 1 << 20,
            "skip_n_vectors": skip, "match_n_vectors": match,
            "next_table_index": nxt, "miss_next_index": NOT_SET,
            "mask_len": len(raw), "mask": raw})
        if not r.ok:
            why = f"a classifier table was refused: {r.reason}"
            break
        nxt = r.fields.get("new_table_index")
        tables.append(nxt)
        for value, (hit, opq, action, metadata) in held:
            key = key_for(value, skip, match)
            r = api.call("classify_add_del_session", {
                "is_add": True, "table_index": nxt, "hit_next_index": hit,
                "opaque_index": opq, "advance": 0, "action": action,
                "metadata": metadata, "match_len": len(key), "match": key})
            if not r.ok:
                why = f"a classifier session was refused: {r.reason}"
                break
        if why:
            break
    if why:
        release(api, tables[-1] if tables else None)
        return None, [], why
    return nxt, list(reversed(tables)), ""


def release(api, head):
    """
    Delete the chain that starts at `head`, sessions and all; True when it is
    gone. A mask of one vector goes with it although nothing reads it: VPP
    checks its length against match_n_vectors before it looks at is_add, and
    refused every delete sent without one (-7, "invalid value"; measured, #744),
    which left a megabyte behind per table and per change of the rules.
    """
    if head is None:
        return True
    return api.call("classify_add_del_table", {
        "is_add": False, "del_chain": True, "table_index": head,
        "match_n_vectors": 1, "mask_len": VECTOR, "mask": bytes(VECTOR)}).ok


def attached(api, sw, message=INPUT_ACL, v6=False):
    """
    The table the input classifier (its IPv4 one) or the policer classifier of
    `sw` uses, None for none, or False when the dataplane does not say. The
    second is asked of the plugin: VPP's policer_classify_dump (26.06,
    classify_api.c) takes the length of a vector from the middle of it, and
    MUST NOT be sent.
    """
    ask, field = ("bpa_police_get", "ip6_table_index" if v6 else "ip4_table_index") \
        if message == POLICER else ("classify_table_by_interface", "ip4_table_id")
    r = api.call(ask, {"sw_if_index": sw})
    if not r.ok:
        return False
    t = r.fields.get(field, NOT_SET)
    return None if t in (None, NOT_SET, -1) else t


def _set(api, message, sw, table, add, v6=False):
    args = {"sw_if_index": sw, "is_add": add,
            "ip4_table_index": NOT_SET if v6 else table,
            "ip6_table_index": table if v6 else NOT_SET}
    if message != POLICER:
        args["l2_table_index"] = NOT_SET
    return api.call(message, args)


def swap(api, new, want, old, held, message=INPUT_ACL, v6=False):
    """
    The interfaces `want` (sw_if_index) on the chain `new` (None: on none), the
    ones of `held` off the chain `old`, and `old` deleted once nothing uses it.
    (True, "") or (False, why), and then what was there is put back.

    THE OLD ONE OF THE INPUT CLASSIFIER COMES OFF FIRST (#744). VPP answers "ok" to an add on an
    interface that has a table and changes nothing (in_out_acl.c and
    policer_classify.c, 26.06: "Return ok on ADD operaton if feature is already
    enabled"). Adding over it left the interface on the old chain: the new rules
    did nothing, the withdrawn ones went on, and the screen said `enforced`
    (lab/flowspec.sh). So an interface has no classifier
    between two API messages, and a rule that did not change is not enforced
    for that long. The policer classifier is the plugin's, which replaces a
    table in one message: a rate has no such moment (#759).

    `v6`: the interface's IPv6 table, which is a place of its own.

    `old` is None when the caller knows the dataplane does not hold it (a
    restarted VPP): its indexes may be somebody else's by now. A table on the
    interface that is not `old` is another feature's (traffic-steering uses the
    same classifier) and is refused, not replaced.
    """
    off, on, over, stuck, why = [], [], [], [], ""
    for sw in sorted(set(want) | set(held)):
        cur = attached(api, sw, message, v6)
        if sw in want and cur is False:
            why = f"interface {sw}: its classifier could not be read"
        elif sw in want and cur is not None and cur != old:
            why = f"interface {sw}: another feature holds its classifier"
        if why:
            break
        if old is not None and cur == old and message == POLICER \
                and new is not None and sw in want:
            over.append(sw)           # replaced below, in one message
        elif old is not None and cur == old:
            r = _set(api, message, sw, old, False, v6)
            if r.ok:
                off.append(sw)
            elif sw in want:
                why = f"interface {sw}: the old rules did not come off: {r.reason}"
                break
            else:                     # gone, or not said: keep the chain
                stuck.append(sw)
        if new is not None and sw in want:
            r = _set(api, message, sw, new, True, v6)
            if not r.ok:
                why = f"interface {sw}: {r.reason}"
                break
            on.append(sw)
    if why:
        for sw in on:
            if sw in over:
                _set(api, message, sw, old, True, v6)
            else:
                _set(api, message, sw, new, False, v6)
        for sw in off:
            _set(api, message, sw, old, True, v6)
        return False, why
    if old is not None and not stuck:
        release(api, old)
    return True, ""


def interfaces(api):
    """The sw_if_index of every interface, [] when the dataplane does not say."""
    r = api.dump("sw_interface_dump", {"sw_if_index": NOT_SET,
                                       "name_filter_valid": False,
                                       "name_filter": ""})
    return [row["sw_if_index"] for row in (r.fields or {}).get("rows", [])
            if "sw_if_index" in row] if r.ok else []


def take_back(api):
    """
    Every input classifier whose sessions are all marked OURS off its
    interface and deleted: a redirect chain of a pass that was cut short and
    recorded nothing. "" or why not. Anybody else's is left where it is.
    """
    heads = {}
    for sw in interfaces(api):
        t = attached(api, sw)
        if t is None or t is False:
            continue
        d = api.dump("classify_session_dump", {"table_id": t})
        rows = (d.fields or {}).get("rows", []) if d.ok else []
        if rows and all(x.get("opaque_index") == OURS for x in rows):
            if not _set(api, INPUT_ACL, sw, t, False).ok:
                return f"interface {sw}: the old redirect did not come off"
            heads[t] = sw
    for t in heads:
        release(api, t)
    return ""


def leftovers(api, mine, sws):
    """
    The heads of the policer chains whose every session names a policer of
    `mine` (indexes), or None with why. For a pass that was cut short and
    recorded nothing (flowspec.reclaim).

    A session of an INPUT classifier says 0 or 1 in the same field (deny,
    permit) where a policer's says its index, so every table an input
    classifier of `sws` reaches is left alone, whatever its sessions say.
    """
    r = api.call("classify_table_ids", {})
    if not r.ok:
        return None, f"the classifier's tables could not be read: {r.reason}"
    nexts = {}
    for t in r.fields.get("ids") or []:
        i = api.call("classify_table_info", {"table_id": t})
        if not i.ok:
            return None, f"classifier table {t} could not be read: {i.reason}"
        nexts[t] = i.fields.get("next_table_index", NOT_SET)
    kept = set()
    for sw in sws:
        t = attached(api, sw)
        if t is False:
            return None, f"interface {sw}: its classifier could not be read"
        while t in nexts and t not in kept:
            kept.add(t)
            t = nexts[t]
    ours = set()
    for t in set(nexts) - kept:
        d = api.dump("classify_session_dump", {"table_id": t})
        hits = [x.get("hit_next_index") for x in
                (d.fields or {}).get("rows", [])] if d.ok else []
        if hits and set(hits) <= set(mine):
            ours.add(t)
    return sorted(ours - {nexts[t] for t in ours}), ""


def count(api, tables):
    """How many sessions the dataplane holds in `tables`, read back."""
    n = 0
    for t in tables:
        r = api.dump("classify_session_dump", {"table_id": t})
        n += len((r.fields or {}).get("rows", [])) if r.ok else 0
    return n
