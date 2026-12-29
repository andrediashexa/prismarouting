#!/usr/bin/env python3
"""
FlowSpec rules the input classifier says (#730, stage 3):
src/prismash/flowclass.py and its place in flowspec.route()/tick().

What was measured on VPP 26.06 and is pinned here, each shown red by a
mutation:

  * a range is an exact cover of aligned blocks (mutation: a block one too
    wide, so 200..1500 also matches 199);
  * an IPv4 field sits at 14 plus its place in the header (mutation: the DSCP
    at byte 14, which is the version byte);
  * a session key over the API carries the skipped vectors too (mutation: the
    window alone, which VPP refused as invalid value);
  * a rule too wide for SESSIONS_MAX is refused by name, not approximated;
  * a rule the ACL plugin can say stays on the ACL plugin.
"""
import ipaddress
import os
import sys

HERE = os.path.dirname(__file__)
sys.path.insert(0, os.path.join(HERE, "..", "src", "prismash"))
import flowclass as c  # noqa: E402
import flowspec as f  # noqa: E402

FAILED = []


def check(name, ok, detail=""):
    print(f"  [{' ok ' if ok else 'FAIL'}] {name}")
    if not ok:
        FAILED.append(name)
        if detail:
            print("        " + detail)


class Reply:
    def __init__(self, ok=True, fields=None, reason=""):
        self.ok, self.fields, self.reason = ok, fields or {}, reason


class FakeApi:
    """The classifier as the messages see it: tables with their sessions."""

    def __init__(self, refuse=None):
        self.tables, self.next, self.refuse = {}, 0, refuse
        self.attached, self.ifaces = {}, {"host-b-s": 1}
        self.policers, self.pnext, self.pattached = {}, 0, {}

    def restart(self):
        """VPP restarted: nothing held, and the indexes start again."""
        self.tables, self.next = {}, 0
        self.policers, self.pnext = {}, 0
        self.attached, self.pattached = {}, {}

    def set_table(self, where, args):
        """
        in_out_acl.c and policer_classify.c, 26.06: an unknown table is an
        error; a removal must name the table that is there; and an ADD over a
        table answers ok and changes nothing (#744).
        """
        sw, t = args["sw_if_index"], args["ip4_table_index"]
        if t == c.NOT_SET:              # the IPv6 table is a place of its own
            sw, t = (sw, 6), args["ip6_table_index"]
        if t not in self.tables:
            return Reply(False, reason="no such table")
        if args["is_add"]:
            where.setdefault(sw, t)
        elif where.get(sw) != t:
            return Reply(False, reason="no such entry")
        else:
            del where[sw]
        return Reply()

    def dangling(self):
        """Interfaces left on a table that does not exist."""
        return [sw for w in (self.attached, self.pattached)
                for sw, t in w.items() if t not in self.tables]

    def interface_index(self, name):
        return self.ifaces.get(name)

    def dump(self, message, args):
        if message == "policer_dump":
            return Reply(fields={"rows": [{"name": n + "\x00\x00"}
                                          for n in self.policers.values()]}) \
                if self.refuse != message else Reply(False, reason="refused")
        if message == "policer_dump_v2":
            n = self.policers.get(args["policer_index"])
            return Reply(fields={"rows": [{"name": n}] if n else []})
        if message == "sw_interface_dump":
            return Reply(fields={"rows": [{"sw_if_index": i} for i in
                                          (0, *self.ifaces.values())]})
        if "table_id" not in args:      # the ACL plugin's, which holds nothing
            return Reply(fields={"rows": []})
        t = self.tables.get(args["table_id"])
        return Reply(fields={"rows": [{"hit_next_index": h, "opaque_index": o}
                                      for h, o in t["hits"]]}) \
            if t else Reply(False, reason="no table")

    def call(self, message, args):
        if self.refuse == message:
            return Reply(False, reason="refused")
        if message == "classify_add_del_table":
            if args["is_add"]:
                self.next += 1
                self.tables[self.next] = {"args": args, "sessions": [], "hits": []}
                return Reply(fields={"new_table_index": self.next})
            # classify_api.c looks at the mask's length before is_add.
            if args["mask_len"] != args.get("match_n_vectors", 1) * 16:
                return Reply(False, reason="invalid value")
            t = args["table_index"]
            if t not in self.tables:
                return Reply(False, reason="no such table")
            while t in self.tables:
                nxt = self.tables.pop(t)["args"]["next_table_index"]
                t = nxt if args["del_chain"] else None
            return Reply()
        if message == "classify_add_del_session":
            t = self.tables[args["table_index"]]
            need = (t["args"]["skip_n_vectors"] + t["args"]["match_n_vectors"]) * 16
            if args["match_len"] != need:
                return Reply(False, reason="invalid value")
            t["sessions"].append(args["match"])
            t["hits"].append((args["hit_next_index"], args["opaque_index"]))
            return Reply()
        if message == "classify_table_ids":
            return Reply(fields={"count": len(self.tables),
                                 "ids": list(self.tables)})
        if message == "classify_table_info":
            return Reply(fields={"next_table_index": self.tables[
                args["table_id"]]["args"]["next_table_index"]})
        if message == "classify_table_by_interface":
            return Reply(fields={"ip4_table_id":
                                 self.attached.get(args["sw_if_index"], c.NOT_SET)})
        if message == "policer_add":
            self.pnext += 1
            self.policers[self.pnext] = args["name"]
            return Reply(fields={"policer_index": self.pnext})
        if message == "policer_del":
            return Reply() if self.policers.pop(args["policer_index"], None) \
                else Reply(False, reason="no policer")
        if message == "bpa_police_get":     # the plugin's (#759)
            sw = args["sw_if_index"]
            return Reply(fields={
                "ip4_table_index": self.pattached.get(sw, c.NOT_SET),
                "ip6_table_index": self.pattached.get((sw, 6), c.NOT_SET)})
        if message == "bpa_police_set":     # an add replaces what is there
            if args["is_add"] and "l2_table_index" not in args:
                sw, t = args["sw_if_index"], args["ip4_table_index"]
                if t == c.NOT_SET:
                    sw, t = (sw, 6), args["ip6_table_index"]
                if t in self.tables:
                    self.pattached.pop(sw, None)
            return self.set_table(self.pattached, args)
        if message == "input_acl_set_interface":
            return self.set_table(self.attached, args)
        return Reply(False, reason="unknown")


def at(h, offset, n):
    return int.from_bytes(bytes.fromhex(h)[offset:offset + n], "big")


def packet(proto=17, l4=b"", offset=0, more=False, size=None, tos=0,
           src="10.10.0.2", dst="10.20.0.2"):
    """An Ethernet frame with an IPv4 header, as many bytes as a classifier reads."""
    head = bytes([0x45, tos]) + (size or 20 + len(l4)).to_bytes(2, "big") \
        + b"\0\1" + ((0x2000 if more else 0) | offset).to_bytes(2, "big") \
        + bytes([64, proto]) + b"\0\0" \
        + ipaddress.ip_address(src).packed + ipaddress.ip_address(dst).packed
    return (b"\2" * 12 + b"\x08\0" + head + l4).ljust(80, b"\0")


def ports(src, dst, flags=0):
    """The first bytes of a TCP or UDP header."""
    return src.to_bytes(2, "big") + dst.to_bytes(2, "big") + bytes(9) \
        + bytes([flags])


def hits(comps, frame, family="ipv4"):
    """Whether the sessions of a rule match a frame, as the dataplane compares."""
    found, gaps = c.sessions(comps, family)
    assert not gaps, gaps
    return any(all(f & mk == v for f, mk, v in
                   zip(frame, bytes.fromhex(m), bytes.fromhex(val)))
               for m, val in found)


def packet6(proto=17, l4=b"", frag=None, dscp=0, flow=0, size=None, before=b"",
            src="2001:db8:10::2", dst="2001:db8:20::2"):
    """
    An Ethernet frame with an IPv6 header. `frag` (offset, more) puts a fragment
    header before the transport; `before` (its number, bytes) another one.
    """
    nxt, ext = proto, b""
    if frag:
        nxt, ext = 44, bytes([proto, 0]) + (frag[0] << 3 | frag[1]).to_bytes(2, "big") + bytes(4)
    if before:
        nxt, ext = before[0], bytes([proto, 0]) + bytes(6)
    head = (6 << 28 | dscp << 22 | flow).to_bytes(4, "big") \
        + (size - 40 if size else len(ext + l4)).to_bytes(2, "big") + bytes([nxt, 64]) \
        + ipaddress.ip_address(src).packed + ipaddress.ip_address(dst).packed
    return (b"\2" * 12 + b"\x86\xdd" + head + ext + l4).ljust(96, b"\0")


def ipv6():
    """The rules of RFC 8956, on packets built byte by byte."""
    print("IPv6 (RFC 8956): what each rule matches")
    def on(comps, frame):
        return hits(comps, frame, "ipv6")
    udp = ports(9, 53)
    for name, comps, yes, no in (
            ("DSCP 46", {"dscp": "= 46 "}, [packet6(dscp=46), packet6(6, dscp=46, flow=5)],
             [packet6(dscp=45), packet6(dscp=0, flow=0xFFFFF)]),
            ("flow label 4660", {"flwlbl": "= 4660 "}, [packet6(flow=4660)],
             [packet6(flow=4661), packet6(flow=4660 | 1 << 19)]),
            ("flow label up to 7", {"flwlbl": "<= 7 "}, [packet6(flow=7, dscp=63)],
             [packet6(flow=8)]),
            ("length 1000 or more, the header counted", {"pktlen": ">= 1000 "},
             [packet6(size=1000), packet6(size=1500)], [packet6(size=999)]),
            ("length up to 100", {"pktlen": "<= 100 "}, [packet6(size=100), packet6(size=40)],
             [packet6(size=101)]),
            ("protocol UDP and DSCP 46, behind a fragment header too",
             {"proto": "= 17 ", "dscp": "= 46 "},
             [packet6(17, dscp=46), packet6(17, dscp=46, frag=(0, 1)),
              packet6(17, dscp=46, frag=(100, 0))],
             [packet6(6, dscp=46), packet6(6, dscp=46, frag=(0, 1))]),
            ("destination port 53, no protocol", {"dstp": "= 53 ", "dscp": "= 0 "},
             [packet6(17, udp), packet6(6, udp), packet6(17, udp, frag=(0, 1))],
             [packet6(50, udp), packet6(17, udp, frag=(9, 1)), packet6(17, ports(53, 9)),
              packet6(17, udp, before=(60, 0))]),
            ("ICMPv6 echo", {"type": "= 128 ", "pktlen": "<= 1500 "},
             [packet6(58, b"\x80\0")], [packet6(1, b"\x80\0"), packet6(58, b"\x81\0"),
                                       packet6(6, b"\x80\0")]),
            ("TCP SYN", {"tcp": "∋ 2", "pktlen": "<= 1500 "},
             [packet6(6, ports(9, 80, 2)), packet6(6, ports(9, 80, 2), frag=(0, 1))],
             [packet6(6, ports(9, 80, 16)), packet6(17, ports(9, 80, 2))]),
            ("is-fragment", {"pktfrag": "∋ 2"},
             [packet6(17, frag=(9, 1)), packet6(17, frag=(4096, 0))],
             [packet6(17), packet6(17, frag=(0, 1)), packet6(17, frag=(0, 0))]),
            ("first fragment", {"pktfrag": "∋ 4"}, [packet6(17, frag=(0, 1))],
             [packet6(17), packet6(17, frag=(9, 1)), packet6(17, frag=(0, 0))]),
            ("last fragment", {"pktfrag": "∋ 8"}, [packet6(17, frag=(9, 0))],
             [packet6(17, frag=(9, 1)), packet6(17, frag=(0, 0))]),
            ("destination 2001:db8:20::/48, no more", {"to": "2001:db8:20::/48/off 0",
                                                      "dscp": "= 0 "},
             [packet6()], [packet6(dst="2001:db8:21::2")]),
            ("source 2001:db8:10::2", {"from": "2001:db8:10::2/128", "dscp": "= 0 "},
             [packet6()], [packet6(src="2001:db8:10::3")])):
        got = [on(comps, p) for p in yes], [on(comps, p) for p in no]
        check(name, all(got[0]) and not any(got[1]), str(got))
    for name, comps, why in (
            ("don't-fragment", {"pktfrag": "∋ 1"}, "not in an IPv6 packet"),
            ("a prefix at an offset", {"to": "::1234:0:0:0/96/off 64"}, "offset"),
            ("an extension header as a protocol", {"proto": "= 44 "}, "extension header"),
            ("ports in a later fragment", {"dstp": "= 53 ", "pktfrag": "∋ 2"},
             "no packet can match"),
            ("a length under the header", {"pktlen": "< 40 "}, "40 bytes"),
            ("a port of ICMPv6", {"dstp": "= 53 ", "proto": "= 58 "}, "no packet can match"),
            ("next header of FRR's own", {"nhdr": "= 6 "}, "not a classifier field")):
        s, g = c.sessions(comps, "ipv6")
        check(f"{name}: refused by name", not s and why in " ".join(g), str(g))
    s, _ = c.sessions({"from": "2001:db8::/32", "tcp": "∋ 2", "dscp": "= 1 "}, "ipv6")
    check("the widest rule fits five vectors, which is a table's most",
          all(sum(c.window(m)[:2]) <= 5 and c.window(m)[1] <= 5 for m, _ in s))
    m, v = c.exempt(["2001:db8:20::1"], v6=True)[0]
    check("exempt: this box's own address is its 16 bytes at 38",
          bytes.fromhex(m)[38:54] == b"\xff" * 16
          and bytes.fromhex(v)[38:54] == ipaddress.ip_address("2001:db8:20::1").packed)
    check("alternatives_v6: a port moves eight bytes behind a fragment header",
          [c.alternatives_v6("dstp", "= 53 ", b)[0][0][0][0] for b in (False, True)]
          == [56, 64])
    check("sessions_v6: a rule about no transport is said once, a protocol twice",
          len(c.sessions_v6({"dscp": "= 1 "})[0]) == 1
          and len(c.sessions_v6({"proto": "= 17 "})[0]) == 2)
    check("lines_v6: behind a fragment header the transport is eight bytes on",
          c.lines_v6(14, True)["l4"] - c.lines_v6(14, False)["l4"] == 8)
    check("products and settled: too many, and none, are said",
          "at most" in c.products([[[]] * 100] * 3)[1]
          and "at most" in c.settled([1] * 65)[1][0]
          and "no packet" in c.settled([])[1][0] and c.settled([1]) == ([1], []))
    check("protocols: none asked is not none possible",
          c.protocols({"dscp": "= 1 "}) == (None, "")
          and c.protocols({"type": "= 8 "}, True)[0] == [58])


def main():
    print("a rule matches what it says and nothing more (#730)")
    # Each shown red on 0.163.0: the first fragment was one of is-fragment's,
    # and a port was a port in any protocol and in any fragment.
    for text, want in (("∋ 2", (False, False, True, True)),
                       ("∋ 4", (False, True, False, False)),
                       ("∋ 8", (False, False, False, True))):
        got = tuple(hits({"pktfrag": text}, packet(offset=o, more=mf))
                    for o, mf in ((0, False), (0, True), (185, True), (370, False)))
        check(f"fragment {text}: whole, first, middle, last = {want}", got == want,
              str(got))
    p53 = {"dstp": "= 53 ", "pktlen": "<= 1500 "}
    for name, frame, want in (
            ("UDP to port 53", packet(17, ports(9, 53)), True),
            ("TCP to port 53", packet(6, ports(9, 53)), True),
            ("ESP with 53 in that place", packet(50, ports(9, 53)), False),
            ("GRE with 53 in that place", packet(47, ports(9, 53)), False),
            ("the first fragment, which has the port",
             packet(17, ports(9, 53), more=True), True),
            ("a later fragment with 53 in its payload",
             packet(17, ports(9, 53), offset=185), False),
            ("UDP to port 54", packet(17, ports(9, 54)), False)):
        check(f"port 53 and no protocol: {name}", hits(p53, frame) == want)
    ping = {"type": "= 8 ", "pktlen": "<= 1500 "}
    check("ICMP type 8 and no protocol: a ping, and not TCP from port 2048",
          hits(ping, packet(1, b"\x08\0")) and not hits(ping, packet(6, b"\x08\0")))
    syn = {"tcp": "∋ 2", "pktlen": "<= 1500 "}
    check("TCP flag SYN and no protocol: TCP, and not UDP with that byte",
          hits(syn, packet(6, ports(9, 80, 2))) and not hits(syn, packet(17, ports(9, 80, 2))))
    check("a protocol given is still the only one",
          not hits(dict(p53, proto="= 17 "), packet(6, ports(9, 53))))
    check("transport: nothing asked, nothing added",
          c.transport({"to": "10.0.0.0/8", "proto": "= 17 "}) == ([], ""))
    for name, comps in (("a port of ICMP", dict(p53, proto="= 1 ")),
                        ("a port and an ICMP type", dict(p53, type="= 8 ")),
                        ("a port in a later fragment", dict(p53, pktfrag="∋ 2"))):
        s, g = c.sessions(comps, "ipv4")
        check(f"{name}: refused by name, no packet can match it",
              not s and g and g[0].startswith("no packet can match"), str(g))
    check("joined: two fields that disagree on a bit are no packet",
          c.joined([(20, 1, 1, 1), (20, 1, 0, 1)]) is None
          and c.joined([(20, 1, 1, 1), (20, 1, 2, 2)])[1][20] == 3)

    ipv6()

    print("the cover")
    got = c.cover(200, 1500, 16)
    ok = True
    for v in range(0, 2000):
        hit = any(v & m == val for val, m in got)
        ok = ok and hit == (200 <= v <= 1500)
    check("200..1500 is matched exactly, every value of 0..2000", ok)
    check("a cover is at most two blocks per bit", len(got) <= 32, str(len(got)))
    check("one value is one block", c.cover(53, 53, 16) == [(53, 0xFFFF)])
    check("the whole field is one block with mask 0", c.cover(0, 65535, 16) == [(0, 0)])
    check("1000..65535", len(c.cover(1000, 65535, 16)) == 8)

    print("the fields")
    buf_m, buf_v = bytearray(4), bytearray(4)
    c._put(buf_m, buf_v, 1, 2, 0x1234, 0xFFF0)
    check("_put writes big-endian under the mask",
          bytes(buf_m) == b"\x00\xff\xf0\x00" and bytes(buf_v) == b"\x00\x12\x30\x00",
          bytes(buf_v).hex())
    alts, why = c.alternatives("dscp", "= 46 ")
    check("DSCP 46 is byte 15, 0xb8 under 0xfc",
          not why and alts == [[(15, 1, 0xB8, 0xFC)]], str(alts))
    alts, why = c.alternatives("port", "= 53 ")
    check("a port is the source OR the destination: two alternatives",
          len(alts) == 2 and {a[0][0] for a in alts} == {34, 36})
    alts, _ = c.alternatives("pktfrag", "∋ 4")
    check("first fragment: more-fragments set, offset 0",
          alts == [[(20, 2, 0x2000, 0x3FFF)]], str(alts))
    alts, _ = c.alternatives("pktfrag", "∋ 8")
    check("last fragment: one alternative per offset bit", len(alts) == 13)
    check("an unknown component is named",
          "not a classifier field" in c.alternatives("flwlbl", "= 1")[1])
    check("IPv6 has its own places", c.alternatives("dscp", "= 1", True)[0]
          == [[(14, 2, 1 << 6, 63 << 6)]])
    check("tcp flags other than one bit are refused",
          c.alternatives("tcp", "∋ 3")[1] != "")
    check("protocol with a range is refused",
          c.alternatives("proto", ">= 6 , <= 17")[1] != ""
          or c.alternatives("proto", ">= 6 , <= 17")[0] != [])

    print("the sessions")
    s, g = c.sessions({"to": "10.20.0.0/24", "proto": "= 17 ", "pktlen": ">= 1000 "}, "ipv4")
    check("destination, protocol and length: one session per length block",
          not g and len(s) == len(c.cover(1000, 65535, 16)))
    check("the destination is at 30..33 in every mask",
          all(at(m, 30, 4) == 0xFFFFFF00 and at(v, 30, 4) == 0x0A140000 for m, v in s))
    wide = {"to": "10.0.0.0/8", "pktlen": ">= 3 ", "port": ">= 3 "}
    s, g = c.sessions(wide, "ipv4")
    check("past SESSIONS_MAX: no sessions and the number",
          not s and g and "sessions" in g[0], str(g))
    s, g = c.sessions({"flwlbl": "= 1"}, "ipv4")
    check("a gap is a gap", not s and g)

    print("the table shape")
    m, v = c.sessions({"to": "10.20.0.0/24", "dscp": "= 46 "}, "ipv4")[0][0]
    check("DSCP and destination: skip 0, match 3", c.window(m)[:2] == (0, 3))
    m, v = c.sessions({"to": "10.20.0.0/24", "pktlen": "= 1200 "}, "ipv4")[0][0]
    check("length and destination: skip 1, match 2", c.window(m)[:2] == (1, 2))
    check("an empty mask is one vector", c.window("00" * 48)[:2] == (0, 1))
    check("the key carries the skipped vectors", len(c.key_for(v, 1, 2)) == 48
          and c.key_for(v, 0, 1) == bytes.fromhex(v)[:16])

    print("the dataplane")
    api = FakeApi()
    found = c.sessions({"to": "10.20.0.0/24", "pktlen": ">= 1000 "}, "ipv4")[0]
    head, tables, why = c.build(api, found)
    check("one table per distinct mask, chained, sessions in them",
          head is not None and not why and len(tables) == len(set(m for m, _ in found))
          and c.count(api, tables) == len(found), f"{head} {tables} {why}")
    check("the head table is the first of the chain", tables[0] == head)
    check("a refused table leaves nothing behind",
          c.build(FakeApi(refuse="classify_add_del_table"), found)[2] != "")
    bad = FakeApi(refuse="classify_add_del_session")
    check("a refused session removes the tables it made",
          c.build(bad, found)[0] is None and not bad.tables)
    ok, why = c.swap(api, head, [1], None, [])
    check("swap puts the head on the interface",
          ok and api.attached == {1: head} and c.attached(api, 1) == head, why)
    h2, _t2, _ = c.build(api, found[:2])
    ok, why = c.swap(api, h2, [1], head, [1])
    check("swap: the interface is on the NEW chain and the old one is deleted (#744)",
          ok and api.attached == {1: h2} and head not in api.tables
          and not api.dangling(), str((why, api.attached)))
    other = FakeApi()
    theirs, _t, _ = c.build(other, found[:2])
    other.attached = {1: theirs}
    mine, _t, _ = c.build(other, found[:2])
    ok, why = c.swap(other, mine, [1], None, [])
    check("_set: an add over a table answers ok and changes nothing",
          c._set(other, c.INPUT_ACL, 1, mine, True).ok and other.attached == {1: theirs})
    check("swap: another feature's table is refused, not replaced",
          not ok and "another feature" in why and other.attached == {1: theirs}, why)
    ok, why = c.swap(api, None, [], h2, [1])
    check("swap to nothing takes it off and deletes the chain",
          ok and not api.attached and not api.tables, why)
    check("release of nothing is fine", c.release(api, None))
    bad = FakeApi()
    hb, _t, _ = c.build(bad, found[:2])
    bad.refuse = "input_acl_set_interface"
    ok, why = c.swap(bad, hb, [1], None, [])
    check("a refused swap says so", not ok and "interface 1" in why)
    check("unique: the first of two sessions with one match is the one kept",
          c.unique([("m", "v", 1, 2), ("m", "v", 3, 4), ("m", "w")])
          == [c.item("m", "v", 1, 2), c.item("m", "w")])
    o = FakeApi()
    c.build(o, [c.item("ff" + "00" * 47, "01" + "00" * 47, 1),
                c.item("f0" + "00" * 47, "10" + "00" * 47, 2),
                c.item("ff" + "00" * 47, "02" + "00" * 47, 3)])
    check("build: the order given is the order met, a mask may have two tables",
          len(o.tables) == 3, str(len(o.tables)))

    print("the choice of engine")
    drop = [("drop", "")]
    eng, pay, gaps = f.route({"to": "10.20.0.0/24", "dscp": "= 46 "}, drop, "ipv4")
    check("a drop by DSCP is a policer that drops",
          eng == "police" and pay["kind"] == "drop" and len(pay["sessions"]) == 1)
    eng, pay, gaps = f.route({"to": "10.20.0.0/24", "proto": "= 17 ", "dstp": "= 53 "},
                             drop, "ipv4")
    check("what the ACL plugin says stays on it", eng == "acl")
    eng, pay, gaps = f.route({"to": "10.20.0.0/24", "dscp": "= 46 "},
                             [("rate", "9600")], "ipv4")
    check("a rate is the policer's, not the drop classifier's", eng == "police" and not gaps)
    eng, pay, gaps = f.route({"to": "10.20.0.0/24", "flwlbl": "= 1"}, drop, "ipv4")
    check("a field neither can say is refused with the reasons", eng is None and gaps)
    eng, pay, gaps = f.route({"to": "10.20.0.0/24", "proto": "= 17 "},
                             [("redirect-vrf", "RT:65001:100")], "ipv4")
    check("a redirect is the input classifier's, by its route target",
          eng == "redirect" and pay["rt"] == "65001:100" and not gaps)
    check("a redirect with a rate beside it is refused",
          f.route({"to": "10.20.0.0/24"}, [("redirect-vrf", "RT:1:1"), ("rate", "9")],
                  "ipv4")[0] is None)
    check("dataplane() says enforceable for a classifier rule",
          f.dataplane({"to": "10.20.0.0/24", "dscp": "= 46 "}, drop) == "enforceable")

    print("the tick")
    conf = f.empty_conf()
    conf["peers"], conf["interfaces"] = ["10.0.0.2"], ["host-b-s"]
    rule = {"peer": "10.0.0.2", "family": "ipv4", "state": "received",
            "components": {"to": "10.20.0.0/24", "dscp": "= 46 "},
            "actions": [("redirect-vrf", "RT:65001:100")], "text": "dscp", "dataplane": "enforceable"}
    api = FakeApi()
    api.lists = {}
    got = f.plan([rule], conf, [])
    check("plan: a redirect to a route target no VRF receives is refused, saying how",
          got[1][f.key_of(rule)] == ("refused", "no VRF has 'rt redirect import 65001:100'"),
          got[1])
    conf["redirects"] = {"65001:100": [("red", 10), ("blue", 20)]}
    check("plan: nor one that two VRFs receive",
          "blue and red" in f.plan([rule], conf, [])[1][f.key_of(rule)][1])
    conf["redirects"] = {"65001:100": [("red", 10)]}
    check("_vrf_of: the one VRF's table", f._vrf_of("65001:100", conf["redirects"]) == (10, ""))
    sess = f.plan([rule], conf, ["10.20.0.1"])[2]
    check("plan: the box's own address goes on as it was, then the redirect to table 10",
          [(x[2], x[4], x[5]) for x in sess] == [(c.PERMIT, c.NO_ACTION, 0),
                                                 (c.NOT_SET, c.TO_TABLE, 10)], sess)
    sess = f.plan([rule], conf, [])[2]
    st = f.classify_tick(api, sess, conf, {})
    check("classify_tick builds, attaches, reads back",
          st["applied"] and st["readback"] == 1 == st["wanted"] and api.attached == {1: st["head"]})
    again = f.classify_tick(api, sess, conf, st)
    check("the same sessions change nothing", again["head"] == st["head"])
    api.restart()
    healed = f.classify_tick(api, sess, conf, st)
    check("a restarted dataplane is rebuilt", healed["applied"] and healed["readback"] == 1)
    gone = f.classify_tick(api, [], conf, healed)
    check("no sessions: detached and deleted", gone["head"] is None and not api.attached
          and not api.tables)
    refused = f.classify_tick(FakeApi(refuse="input_acl_set_interface"), sess, conf, {})
    check("a refusal is said and not applied", not refused["applied"] and refused["error"])
    st = {"verdicts": {f.key_of(rule): ["enforced", "redirect"]}, "applied": True,
          "wanted": 0, "readback": {"entries": 0, "interfaces": []},
          "classify": healed}
    out = f.overlay([dict(rule)], st, conf)[0]
    check("overlay: enforced when the classifier read it back", out["state"] == "enforced")
    st["classify"] = dict(healed, readback=0)
    out = f.overlay([dict(rule)], st, conf)[0]
    check("overlay: pending when it did not", out["state"] == "pending")

    print("the policer half")
    check("offsets: every field sits at its base plus its place",
          c.offsets(0)["dst"] == 16 and c.offsets(14)["dst"] == 30
          and c.offsets(14)["tos"] == 15 and c.offsets(0)["l4"] == 20)
    ex = c.exempt(["10.20.0.1"])
    check("exempt: one session per address, the destination and nothing else",
          len(ex) == 1 and at(ex[0][0], 30, 4) == 0xFFFFFFFF
          and at(ex[0][1], 30, 4) == 0x0A140001
          and not any(bytes.fromhex(ex[0][0])[:30]), str(ex))
    check("exempt: a base moves the field",
          at(c.exempt(["10.20.0.1"], 0)[0][0], 16, 4) == 0xFFFFFFFF)
    check("item: a drop by default, the policer when given",
          c.item("m", "v") == ("m", "v", c.DROP, c.NOT_SET, c.NO_ACTION, 0)
          and c.item("m", "v", 7)[2] == 7)
    api = FakeApi()
    head, tables, why = c.build(api, [c.item(ex[0][0], ex[0][1], c.PERMIT)])
    ok, why = c.swap(api, head, [1], None, [], c.POLICER)
    check("swap: the policer classifier carries it, the input ACL does not",
          ok and api.pattached == {1: head} and api.attached == {}, why)
    check("attached: read back from the plugin, by family",
          c.attached(api, 1, c.POLICER) == head and c.attached(api, 2, c.POLICER)
          is None and c.attached(api, 1, c.POLICER, True) is None)
    sent, plain = [], api.call
    api.call = lambda m, a: (sent.append((m, a.get("is_add"))), plain(m, a))[1]
    nxt, _, _ = c.build(api, [c.item(ex[0][0], ex[0][1], c.PERMIT)])
    ok, why = c.swap(api, nxt, [1], head, [1], c.POLICER)
    check("swap: a rate's chain is replaced in one message, never taken off first",
          ok and api.pattached == {1: nxt} and head not in api.tables
          and [s for s in sent if s[0] == c.POLICER] == [(c.POLICER, True)], str(sent))
    third, _, _ = c.build(api, [c.item(ex[0][0], ex[0][1], c.PERMIT)])
    api.call = lambda m, a: Reply(False, reason="no") \
        if m == c.POLICER and a["sw_if_index"] == 2 else plain(m, a)
    ok, why = c.swap(api, third, [1, 2], nxt, [1], c.POLICER)
    check("swap: one interface refuses, and the other has its old chain back",
          not ok and api.pattached == {1: nxt} and nxt in api.tables, why)

    print("what a rate or a marking is")
    k, v, why = f._police_action([("rate", "1000")])
    check("_police_action: a rate", (k, v, why) == ("rate", 1000, ""), why)
    check("_police_action: a marking",
          f._police_action([("mark", "46")]) == ("mark", 46, ""))
    check("_police_action: a DSCP over 63 is refused",
          f._police_action([("mark", "64")])[0] is None)
    check("_police_action: a rate of zero or past the maximum is refused",
          f._police_action([("rate", "0")])[0] is None
          and f._police_action([("rate", str(f.RATE_MAX + 1))])[0] is None)
    check("_police_action: drop beside a rate is not one policer",
          f._police_action([("drop", ""), ("rate", "10")])[0] is None)
    check("_police_action: a redirect beside a rate is refused, with a reason",
          f._police_action([("other", "FS:redirect IP 1"), ("rate", "10")])[::2]
          == (None, "other"))
    check("_police_action: nothing metered is refused",
          f._police_action([("sample", "")])[0] is None)
    cfg = f.police_config("rate", 1000)
    check("police_config: 1000 B/s is 8 kbit/s, a burst of 3000 bytes, an exceed that drops",
          cfg["cir"] == 8 and cfg["cb"] == 3000
          and cfg["exceed_action"]["type"] == "SSE2_QOS_ACTION_API_DROP"
          and cfg["conform_action"]["type"] == "SSE2_QOS_ACTION_API_TRANSMIT", str(cfg))
    check("police_config: a big rate keeps a tenth of a second of burst",
          f.police_config("rate", 12_500_000)["cb"] == 1_250_000)
    cfg = f.police_config("mark", 46)
    check("police_config: a marking never limits (both actions mark)",
          cfg["conform_action"]["dscp"] == 46 and cfg["exceed_action"]["dscp"] == 46
          and cfg["cir"] == 40_000_000, str(cfg))
    cfg = f.police_config("unmetered", 0)
    check("police_config: the unmetered one transmits and marks nothing",
          cfg["conform_action"]["type"] == cfg["exceed_action"]["type"]
          == "SSE2_QOS_ACTION_API_TRANSMIT")
    cfg = f.police_config("drop", 0)
    check("police_config: a drop drops whatever the bucket says, and a marking or an "
          "unmetered address is never dropped",
          {cfg[x]["type"] for x in ("conform_action", "exceed_action", "violate_action")}
          == {"SSE2_QOS_ACTION_API_DROP"}
          and f.police_config("mark", 46)["violate_action"]["dscp"] == 46
          and f.police_config("unmetered", 0)["violate_action"]["type"]
          == "SSE2_QOS_ACTION_API_TRANSMIT")
    mine = [ipaddress.ip_address(a) for a in ("10.20.0.1", "10.0.0.1", "fd00::1")]
    check("_own_inside: a /32 that IS an address",
          f._own_inside({"to": "10.20.0.1/32"}, mine) == (mine[0], [mine[0]]))
    check("_own_inside: a prefix that contains one",
          f._own_inside({"to": "10.20.0.0/24"}, mine) == (None, [mine[0]]))
    check("_own_inside: no destination contains every IPv4 address",
          f._own_inside({}, mine)[1] == mine[:2])
    check("_own_inside: a destination that is not an address contains none",
          f._own_inside({"to": "10.99.0.0/24"}, mine) == (None, []))

    print("the policer tick")
    conf = {"interfaces": ["host-b-s"]}
    rule = {"key": "k", "kind": "rate", "value": 1000,
            "sessions": [(ex[0][0], ex[0][1])], "exempt": ["10.20.0.1"]}
    api = FakeApi()
    st = f.police_tick(api, [rule], conf, {})
    check("police_tick: policers and a chain made, attached, read back",
          st["applied"] and st["readback_policers"] == st["wanted_policers"]
          and len(api.policers) == 2 and api.pattached.get(1) == st["head"], str(st))
    n = len(api.policers)
    st2 = f.police_tick(api, [rule], conf, st)
    check("police_tick: unchanged writes nothing", st2["applied"]
          and len(api.policers) == n and st2["head"] == st["head"])
    st3 = f.police_tick(api, [], conf, st2)
    check("police_tick: the rule withdrawn detaches and deletes it all",
          api.pattached == {} and api.policers == {} and api.tables == {}, str(st3))
    api2 = FakeApi()
    api2.sent = 0
    st4 = f.police_tick(api2, [], conf, {})
    check("police_tick: nothing wanted, nothing held, no message",
          st4["applied"] and not api2.policers and not api2.pattached)
    st5 = f.police_tick(FakeApi(refuse="policer_add"), [rule], conf, {})
    check("police_tick: a refused policer is said and not applied",
          not st5["applied"] and "policer was refused" in st5["error"], str(st5))
    print("what each rule matched")
    check("read_stats: ACL entries and policers, summed over the workers",
          f.read_stats(lambda: "[1 @ 0]: 3 packets, 300 bytes /acl/2/matches\n"
                       "[1 @ 1]: 4 packets, 400 bytes /acl/2/matches\n"
                       "[5 @ 1]: 7 packets, 70 bytes /net/policer/exceed\nnoise\n")
          == {("acl", 2, 1): [7, 700], ("exceed", 5): [7, 70]})
    last = {"signature": "s", "keys": ["", "A", "A"], "readback": {"index": 2},
            "police": {"names": ["fs1-0", "fs1-1", "fs1-x"], "policers": [5, 6, 7],
                       "keys": ["R", "D"], "kinds": ["rate", "drop"]}}
    got = {("acl", 2, 0): [99, 99], ("acl", 2, 1): [3, 300], ("acl", 2, 2): [4, 400],
           ("conform", 5): [10, 100], ("exceed", 5): [2, 20], ("conform", 6): [8, 80]}
    now = f.held_now(last, got)
    check("held_now: a rule of two entries is one rule; a rate dropped only its excess",
          now == {"A": ["acl s", 7, 700, 7], "R": ["fs1-0", 12, 120, 2],
                  "D": ["fs1-1", 8, 80, 8]}, now)
    keep = {"A", "R", "D"}
    n1, raw = f.count(last, got, keep)
    n2, _r = f.count(dict(last, counts=n1, raw=raw), got, keep)
    check("count: the same reading twice adds nothing", n1 == n2
          and n1["R"] == {"packets": 12, "bytes": 120, "dropped": 2}, n2)
    again = {k: v for k, v in got.items() if k[0] != "acl"}
    again[("acl", 2, 1)] = [1, 100]
    n3, _r = f.count(dict(last, signature="t", counts=n1, raw=raw), again, keep)
    check("count: an ACL written again starts from zero, and the rule keeps its total",
          n3["A"] == {"packets": 8, "bytes": 800, "dropped": 8}, n3)
    n4, _r = f.count(dict(last, counts=n1, raw=raw), {}, {"A", "NEW"})
    check("count: nothing read adds nothing, a rule that is gone is forgotten",
          n4 == {"A": n1["A"], "NEW": {"packets": 0, "bytes": 0, "dropped": 0}}, n4)
    line = dict(rule, actions=[("drop", "")], counts=n1["A"])
    check("counted_text: matched and dropped, and what is not counted says so",
          "matched 7 packets, 700 bytes; dropped 7" == f.counted_text(line)
          and "does not count" in f.counted_text(dict(line, actions=[("redirect-vrf", "x")]))
          and "not counted yet" in f.counted_text({"actions": [("drop", "")]}))
    check("is_counted: an enforced rule with a count, and not a redirect",
          f.is_counted(dict(line, state="enforced")) and not f.is_counted(dict(line, state="received"))
          and not f.is_counted(dict(line, state="enforced", actions=[("redirect-vrf", "x")])))
    check("redirects: FRR's statement for it, in the VRFs this host has, not the VPN's import",
          f.redirects(["router bgp 1 vrf red", " address-family ipv4 unicast",
                       "  rt redirect import 65001:100 65001:101", "  rt vpn import 65001:9",
                       " exit-address-family", "exit", "router bgp 1 vrf gone",
                       " address-family ipv4 unicast", "  rt redirect import 65001:100",
                       "exit"], {"red": 10})
          == {"65001:100": [("red", 10)], "65001:101": [("red", 10)]})
    check("vrf_tables: the host's, and {} when it cannot be read",
          f.vrf_tables(lambda: '[{"ifname":"red","linkinfo":{"info_data":{"table":10}}}]')
          == {"red": 10} and f.vrf_tables(lambda: "x") == {})

    print("the IPv6 half: a chain, a table and names of its own")
    api = FakeApi()
    conf = {"peers": ["10.0.0.2"], "interfaces": ["host-b-s"], "maximum": 10}

    def rule6(family, comps):
        """An accepted rule with a drop only the classifier can say."""
        acts = [("drop", "")]
        return {"family": family, "text": str(comps), "peer": "10.0.0.2",
                "components": comps, "actions": acts, "action": "drop",
                "dataplane": f.dataplane(comps, acts, family)}
    both = [rule6("ipv4", {"to": "10.20.0.0/24", "dscp": "= 46 "}),
            rule6("ipv6", {"to": "2001:db8:20::/48", "dscp": "= 46 "})]
    st = f.tick(api, both, conf, ["10.20.0.1", "2001:db8:20::1", "2001:db8:99::1"], {})
    check("both families enforced, each by its own engine",
          sorted(v[1] for v in st["verdicts"].values()) == ["police", "police6"]
          and f.confirmations(st)["police"] and f.confirmations(st)["police6"],
          str((st["police"].get("error"), st["police6"].get("error"))))
    check("on the interface's IPv4 table and on its IPv6 one",
          set(api.pattached) == {1, (1, 6)}
          and api.pattached[1] != api.pattached[(1, 6)], str(api.pattached))
    check("with names apart, so neither takes the other's for a stray",
          st["police"]["names"] == ["fs1-0", "fs1-x"]
          and st["police6"]["names"] == ["fv1-0", "fv1-x"]
          and f.strays(api, st["police"]["names"]) == []
          and f.strays(api, st["police6"]["names"], True) == [])
    check("this box's address in the attacked prefix is let through, and only it",
          st["police6"]["wanted"] == 2)
    st2 = f.tick(api, both, conf, ["10.20.0.1", "2001:db8:20::1", "2001:db8:99::1"], st)
    check("a second pass writes nothing", st2["police6"]["gen"] == 1)
    lost = f.tick(api, both, conf, ["10.20.0.1", "2001:db8:20::1"],
                  dict(st2, police6={}))
    check("an IPv6 chain nobody recorded is taken out and built again",
          f.confirmations(lost)["police6"] and not api.dangling()
          and lost["police"]["gen"] == 1, str(lost["police6"]))
    gone = f.tick(api, both[:1], conf, ["10.20.0.1"], lost)
    check("withdrawn, it goes and the IPv4 one stays",
          set(api.pattached) == {1} and f.confirmations(gone)["police"]
          and not [n for n in api.policers.values() if n.startswith("fv")])
    mine = rule6("ipv6", {"to": "2001:db8:20::1/128", "dscp": "= 46 "})
    check("a rule for this box's own IPv6 address is refused",
          "own address" in f.plan([mine], conf, ["2001:db8:20::1"])[1][f.key_of(mine)][1])
    check("an IPv6 redirect is refused by name", f.route(
        {"to": "2001:db8::/32"}, [("redirect-vrf", "RT:1:1")], "ipv6")[2]
        == ["redirect of an IPv6 rule"])
    check("police6_tick is police_tick on the other table",
          f.police6_tick(FakeApi(), [], conf, {})["applied"])

    print("rules that change, and a dataplane that restarts (#744)")
    r2 = dict(rule, key="k2", value=2000, sessions=[(ex[0][0], "00" * 48)])
    api = FakeApi()
    a = f.police_tick(api, [rule], conf, {})
    b = f.police_tick(api, [r2], conf, a)
    check("police_tick: a changed rule moves the interface to the new chain",
          b["applied"] and api.pattached == {1: b["head"]} and not api.dangling()
          and sorted(api.policers.values()) == sorted(b["names"])
          and len(api.tables) == len(b["tables"]), str((b, api.pattached)))
    api.restart()
    d = f.police_tick(api, [r2], conf, b)
    check("police_tick: after a restart the new policers are not deleted as the old",
          d["applied"] and d["readback_policers"] == d["wanted_policers"] == 2
          and api.pattached == {1: d["head"]} and not api.dangling(), str(d))
    e = f.police_tick(api, [r2], conf, d)
    check("police_tick: and the next pass writes nothing", e["names"] == d["names"])
    check("strays: ours that nobody listed",
          f.strays(api, []) == sorted(d["names"]) and f.strays(api, d["names"]) == [])
    # An input classifier on the same interface whose session says 1, a permit,
    # which is also the index of a policer to take out.
    head, _, _ = c.build(api, [c.item("ff" * 16 + "00" * 32, "11" * 16 + "00" * 32, 1)])
    api.attached = {1: head}
    check("leftovers: the policers' chain, not the input classifier's",
          1 in api.policers and c.leftovers(api, list(api.policers), [0, 1])
          == ([d["head"]], ""), str(c.leftovers(api, list(api.policers), [0, 1])))
    lost = f.police_tick(api, [r2], conf, {})
    check("police_tick: a chain nobody recorded is taken out and built again",
          lost["applied"] and api.pattached == {1: lost["head"]}
          and not api.dangling() and api.attached == {1: head} and head in api.tables
          and sorted(api.policers.values()) == sorted(lost["names"])
          and len(api.tables) == len(lost["tables"]) + 1, str(lost))
    api.refuse = "policer_dump"
    mute = f.police_tick(api, [r2], conf, lost)
    check("police_tick: policers that cannot be read are not taken as none",
          not mute["applied"] and "could not be read" in mute["error"]
          and mute["names"] == lost["names"])
    api.refuse = "policer_del"
    check("reclaim: one that stays is said", "was not deleted" in f.reclaim(api, lost["names"]))
    api.refuse = "classify_table_ids"
    check("reclaim: nothing is deleted when the tables cannot be read",
          "could not be read" in f.reclaim(api, lost["names"])
          and "not found" in f.reclaim(api, ["fs99-0"]))
    api.refuse = None

    def cut(*_a):
        raise TypeError("x")
    kept = f.guarded(cut, api, [], conf, dict(lost))
    check("guarded: a half that raises keeps its record and says so",
          kept["names"] == lost["names"] and not kept["applied"]
          and "TypeError" in kept["error"])
    api = FakeApi()
    real = c.build
    c.build = cut
    try:
        half = f.guarded(f.police_tick, api, [r2], conf, {})
    finally:
        c.build = real
    after = f.police_tick(api, [r2], conf, half)
    check("a pass cut after its policers were made is recovered from by the next",
          not half["applied"] and after["applied"]
          and sorted(api.policers.values()) == sorted(after["names"]), str(after))
    twin = dict(rule, key="k3", value=9)
    t = f.police_tick(FakeApi(), [rule, twin], conf, {})
    check("police_tick: two rules with one match settle, the first deciding",
          t["applied"] and t["readback"] == t["wanted"], str(t))
    its = f.police_items([rule, twin], [5, 6, 7])
    check("police_items: own addresses unmetered first, then each rule its policer",
          [x[2] for x in its] == [7, 5, 6], str(its))
    two = [(ex[0][0], ex[0][1])]
    three = [(ex[0][0], "00" * 48)]
    api = FakeApi()
    mark = [c.item(ex[0][0], ex[0][1], opaque=c.OURS, table=10)]
    first = f.classify_tick(api, mark, conf, {})
    lost = f.classify_tick(api, mark, conf, {})
    check("classify_tick: a redirect nobody recorded is taken back and built again",
          lost["applied"] and lost["head"] != first["head"]
          and api.attached == {1: lost["head"]} and list(api.tables) == lost["tables"],
          str((lost, api.attached)))
    gone = f.classify_tick(api, [], conf, {})
    check("classify_tick: or taken out when no rule redirects any more",
          gone["applied"] and not api.attached and not api.tables)
    f.police_tick(api, [r2], conf, {})
    gone = f.police_tick(api, [], conf, {})
    check("police_tick: and a policer chain nobody recorded, with no rule left",
          gone["applied"] and not api.policers and not api.pattached and not api.tables)
    theirs, _, _ = c.build(api, [c.item(ex[0][0], ex[0][1], table=10)])
    api.attached = {1: theirs}
    check("take_back: another feature's chain is left on its interface",
          c.take_back(api) == "" and api.attached == {1: theirs}
          and c.interfaces(api) == [0, 1])
    f.classify_tick(api, mark, conf, {})
    check("classify_tick: and it is not replaced", api.attached == {1: theirs})
    api.attached = {}
    f.classify_tick(api, mark, conf, {})
    api.refuse = "input_acl_set_interface"
    check("take_back: one that stays is said", "did not come off" in c.take_back(api))
    api = FakeApi()
    a = f.classify_tick(api, two, conf, {})
    b = f.classify_tick(api, three, conf, a)
    check("classify_tick: a changed rule moves the interface to the new chain",
          b["applied"] and api.attached == {1: b["head"]} and not api.dangling(),
          str((b, api.attached)))
    api.attached = {}
    g = f.classify_tick(api, three, conf, b)
    check("classify_tick: an interface that lost its table is put back",
          g["applied"] and api.attached == {1: g["head"]} and g["readback"] == 1, str(g))
    api.restart()
    theirs, _t, _ = c.build(api, two + three)
    api.attached = {1: theirs}
    h = f.classify_tick(api, three, conf, g)
    check("classify_tick: after a restart, another feature's table is left alone",
          not h["applied"] and h["readback"] == 0 and api.attached == {1: theirs}
          and theirs in api.tables, str(h))
    idx, why = f._indexes(FakeApi(), ["host-b-s", "eth9"])
    check("_indexes: the interface the dataplane lacks is named",
          idx == [1] and "eth9" in why)
    check("_policer_names: None when the dataplane does not say",
          f._policer_names(FakeApi()) == set())
    check("no_frame: a port serves, a sub-interface and a tunnel do not",
          f.no_frame(["ens1"]) == "" and "ens1.10" in f.no_frame(["ens1", "ens1.10"])
          and "tun1" in f.no_frame(["tun1"]))
    check("precedence: the longer prefix first, then the rule with one more field",
          f.precedence({"to": "10.0.0.1/32"})
          < f.precedence({"to": "10.0.0.0/24", "proto": "= 17 "})
          < f.precedence({"to": "10.0.0.0/24"}) < f.precedence({"proto": "= 17 "}))
    wide = {"peer": "p", "family": "ipv4", "dataplane": "enforceable", "text": "a",
            "components": {"to": "10.20.0.0/24"}, "actions": [("rate", "1000")]}
    narrow = dict(wide, text="b", components={"to": "10.20.0.9/32"})
    pconf = {"peers": ["p"], "interfaces": ["host-b-s"], "maximum": 10}
    got = f.plan([wide, narrow], pconf, [])[3]
    check("plan: the policed rule with the longer destination is met first",
          [g["key"] for g in got] == [f.key_of(narrow), f.key_of(wide)], str(got))
    sub = f.plan([wide], dict(pconf, interfaces=["ens1.10"]), [])
    check("plan: a policed rule on a sub-interface is refused by name",
          sub[1][f.key_of(wide)][0] == "refused" and "ens1.10" in sub[1][f.key_of(wide)][1]
          and not sub[3], str(sub[1]))
    api3 = FakeApi()
    check("policers_held: only the ones the dataplane holds, by name",
          f.policers_held(api3, []) == 0 and f.policers_held(api3, ["fs1-0"]) == 0)
    api3.call("policer_add", {"name": "fs1-0"})
    check("policers_held: counts the name read back",
          f.policers_held(api3, ["fs1-0", "fs1-1"]) == 1)
    left = f._policers_del(api3, [1, 99])
    check("_policers_del: the ones that would not go are returned",
          left == [99] and api3.policers == {})

    print()
    if FAILED:
        print(f"{len(FAILED)} FAILED")
        return 1
    print("ALL TESTS PASSED")
    return 0


if __name__ == "__main__":
    sys.exit(main())
