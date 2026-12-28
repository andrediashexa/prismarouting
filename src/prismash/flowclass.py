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

A VLAN tag moves the IP header four bytes further and nothing here knows it:
an interface with one is not classified (the caller refuses it).
"""
from flowspec import span, term, _prefix

OFFSET = {"tos": 15, "len": 16, "frag": 20, "proto": 23, "src": 26, "dst": 30,
          "l4": 34, "tcpflags": 47}
VECTOR = 16
FRAME_BYTES = 48          # three vectors, up to and including the TCP flags
SESSIONS_MAX = 64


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


def alternatives(key, text, v6=False):
    """
    ([[(offset, nbytes, value, mask), ...], ...], why): the OR of the AND-groups
    one component says, or ([], the reason the classifier cannot say it).
    """
    if v6:
        return [], "IPv6 through the classifier is not offered yet"
    if key in ("to", "from"):
        p = _prefix(text, False)
        if p is None:
            return [], "prefix"
        import ipaddress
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
        return [[(at, 2, mf, mf)]] + [[(at, 2, 1 << i, 1 << i)]
                                      for i in range(13)], ""
    return [], f"{key} is not a classifier field"


def sessions(comps, family):
    """
    ([(mask hex, value hex)], gaps): every (mask, value) pair of the 48-byte
    window that says the rule, or the reasons it cannot be said.
    """
    gaps, groups = [], []
    for key, text in comps.items():
        alts, why = alternatives(key, text, family == "ipv6")
        if why:
            gaps.append(f"{key}: {why}")
        else:
            groups.append(alts)
    if gaps:
        return [], gaps
    n = 1
    for g in groups:
        n *= len(g)
    if n > SESSIONS_MAX:
        return [], [f"would take {n} sessions, {SESSIONS_MAX} at most"]
    products = [[]]
    for g in groups:
        products = [p + alt for p in products for alt in g]
    out = []
    for fields in products:
        m, v = bytearray(FRAME_BYTES), bytearray(FRAME_BYTES)
        for offset, nbytes, value, mask in fields:
            _put(m, v, offset, nbytes, value, mask)
        out.append((bytes(m).hex(), bytes(v).hex()))
    return out, []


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
#: ip4-inacl's next for a hit: 0 is the drop (measured with `hit-next drop`).
DROP = 0


def build(api, found):
    """
    The chain of tables that holds `found` ([(mask hex, value hex)]): one table
    per distinct mask, each missing into the next. (head table index, [indexes],
    "") or (None, [], why). Built from the last to the first so each table
    knows the one it misses into.
    """
    order = []
    for mask, value in found:
        if mask not in [m for m, _ in order]:
            order.append((mask, []))
        dict(order)[mask].append(value)
    tables, nxt, why = [], NOT_SET, ""
    for mask, values in reversed(order):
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
        for value in values:
            key = key_for(value, skip, match)
            r = api.call("classify_add_del_session", {
                "is_add": True, "table_index": nxt, "hit_next_index": DROP,
                "opaque_index": NOT_SET, "advance": 0, "action": 0,
                "metadata": 0, "match_len": len(key), "match": key})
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
    """Delete the chain that starts at `head`, sessions and all; True when it is gone."""
    if head is None:
        return True
    return api.call("classify_add_del_table", {
        "is_add": False, "del_chain": True, "table_index": head,
        "mask_len": 0, "mask": b""}).ok


def attach(api, indexes, head, old_head=None):
    """
    `head` as the input classifier of each interface (sw_if_index list), then
    the previous chain deleted: the new chain is in place before the old one
    goes, so a rule that did not change is never unenforced between the two.
    (True, "") or (False, why).
    """
    for sw in indexes:
        r = api.call("input_acl_set_interface", {
            "sw_if_index": sw, "is_add": True, "ip4_table_index": head,
            "ip6_table_index": NOT_SET, "l2_table_index": NOT_SET})
        if not r.ok:
            return False, f"interface {sw}: {r.reason}"
    if old_head is not None and old_head != head:
        release(api, old_head)
    return True, ""


def detach(api, indexes, head):
    """Take `head` off each interface and delete the chain."""
    for sw in indexes:
        api.call("input_acl_set_interface", {
            "sw_if_index": sw, "is_add": False, "ip4_table_index": head,
            "ip6_table_index": NOT_SET, "l2_table_index": NOT_SET})
    return release(api, head)


def count(api, tables):
    """How many sessions the dataplane holds in `tables`, read back."""
    n = 0
    for t in tables:
        r = api.dump("classify_session_dump", {"table_id": t})
        n += len((r.fields or {}).get("rows", [])) if r.ok else 0
    return n
