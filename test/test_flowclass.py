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

    def interface_index(self, name):
        return self.ifaces.get(name)

    def dump(self, message, args):
        t = self.tables.get(args["table_id"])
        return Reply(fields={"rows": [{"hit_next_index": 0}] * len(t["sessions"])}) \
            if t else Reply(False, reason="no table")

    def call(self, message, args):
        if self.refuse == message:
            return Reply(False, reason="refused")
        if message == "classify_add_del_table":
            if args["is_add"]:
                self.next += 1
                self.tables[self.next] = {"args": args, "sessions": []}
                return Reply(fields={"new_table_index": self.next})
            t = args["table_index"]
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
            return Reply()
        if message == "input_acl_set_interface":
            if args["is_add"]:
                self.attached[args["sw_if_index"]] = args["ip4_table_index"]
            else:
                self.attached.pop(args["sw_if_index"], None)
            return Reply()
        return Reply(False, reason="unknown")


def at(h, offset, n):
    return int.from_bytes(bytes.fromhex(h)[offset:offset + n], "big")


def main():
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
    check("IPv6 is not offered", "IPv6" in c.alternatives("dscp", "= 1", True)[1])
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
    ok, why = c.attach(api, [1], head)
    check("attach puts the head on the interface", ok and api.attached == {1: head})
    h2, t2, _ = c.build(api, found[:2])
    ok, why = c.attach(api, [1], h2, head)
    check("attach swaps in the new chain and deletes the old one",
          ok and api.attached == {1: h2} and head not in api.tables)
    check("detach takes it off and deletes the chain",
          c.detach(api, [1], h2) and not api.attached and not api.tables)
    check("release of nothing is fine", c.release(api, None))
    ok, why = c.attach(FakeApi(refuse="input_acl_set_interface"), [1], 1)
    check("a refused attach says so", not ok and "interface 1" in why)

    print("the choice of engine")
    drop = [("drop", "")]
    eng, pay, gaps = f.route({"to": "10.20.0.0/24", "dscp": "= 46 "}, drop, "ipv4")
    check("DSCP goes to the classifier", eng == "classify" and len(pay) == 1)
    eng, pay, gaps = f.route({"to": "10.20.0.0/24", "proto": "= 17 ", "dstp": "= 53 "},
                             drop, "ipv4")
    check("what the ACL plugin says stays on it", eng == "acl")
    eng, pay, gaps = f.route({"to": "10.20.0.0/24", "dscp": "= 46 "},
                             [("rate", "9600")], "ipv4")
    check("a rate is neither", eng is None and gaps)
    eng, pay, gaps = f.route({"to": "10.20.0.0/24", "flwlbl": "= 1"}, drop, "ipv4")
    check("a field neither can say is refused with the reasons", eng is None and gaps)
    check("dataplane() says enforceable for a classifier rule",
          f.dataplane({"to": "10.20.0.0/24", "dscp": "= 46 "}, drop) == "enforceable")

    print("the tick")
    conf = f.empty_conf()
    conf["peers"], conf["interfaces"] = ["10.0.0.2"], ["host-b-s"]
    rule = {"peer": "10.0.0.2", "family": "ipv4", "state": "received",
            "components": {"to": "10.20.0.0/24", "dscp": "= 46 "}, "actions": drop,
            "text": "dscp", "dataplane": "enforceable"}
    api = FakeApi()
    api.lists = {}
    sess = f.plan([rule], conf, [])[2]
    check("plan returns the classifier sessions", len(sess) == 1)
    st = f.classify_tick(api, sess, conf, {})
    check("classify_tick builds, attaches, reads back",
          st["applied"] and st["readback"] == 1 == st["wanted"] and api.attached == {1: st["head"]})
    again = f.classify_tick(api, sess, conf, st)
    check("the same sessions change nothing", again["head"] == st["head"])
    api.tables.clear()
    healed = f.classify_tick(api, sess, conf, st)
    check("a restarted dataplane is rebuilt", healed["applied"] and healed["readback"] == 1)
    gone = f.classify_tick(api, [], conf, healed)
    check("no sessions: detached and deleted", gone["head"] is None and not api.attached
          and not api.tables)
    refused = f.classify_tick(FakeApi(refuse="input_acl_set_interface"), sess, conf, {})
    check("a refusal is said and not applied", not refused["applied"] and refused["error"])
    st = {"verdicts": {f.key_of(rule): ["enforced", "classify"]}, "applied": True,
          "wanted": 0, "readback": {"entries": 0, "interfaces": []},
          "classify": healed}
    out = f.overlay([dict(rule)], st, conf)[0]
    check("overlay: enforced when the classifier read it back", out["state"] == "enforced")
    st["classify"] = dict(healed, readback=0)
    out = f.overlay([dict(rule)], st, conf)[0]
    check("overlay: pending when it did not", out["state"] == "pending")

    print()
    if FAILED:
        print(f"{len(FAILED)} FAILED")
        return 1
    print("ALL TESTS PASSED")
    return 0


if __name__ == "__main__":
    sys.exit(main())
