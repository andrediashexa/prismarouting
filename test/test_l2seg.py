#!/usr/bin/env python3
"""
Layer-2 segments over VXLAN (#758): src/prismash/l2seg.py, the statements, what
a commit refuses, and what the dataplane is asked for and read back from.

The traffic is lab/vxlan.sh's. What is pinned here, each measured on VPP 26.06:
the tunnels are in split-horizon group 1, a VLAN port gives up its tags, a MAC
ages, and a segment is `in the dataplane` only when it was read there.
"""
import os
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "src", "prismash"))
import config  # noqa: E402
import l2seg as g  # noqa: E402

FAILED = []


def check(name, ok, detail=""):
    """One assertion, said."""
    print(f"  [{' ok ' if ok else 'FAIL'}] {name}")
    if not ok:
        FAILED.append(name)
        print(f"        {detail}")


def typed(*lines):
    """(the model, the refusals) of statements typed one after another."""
    held, why = g.empty(), []
    for line in lines:
        w = g.stage(held, line.split())
        if w:
            why.append(w)
    return held, why


class Reply:
    """What a message answers."""

    def __init__(self, ok=True, fields=None, reason="refused"):
        self.ok, self.fields, self.reason = ok, fields or {}, reason


class Api:
    """VPP's bridge domains, tunnels and members, as the messages see them."""

    def __init__(self, refuse=""):
        self.index = {"enp2s0": 2, "enp2s0.7": 7, "enp3s0": 3}
        self.bds, self.tuns, self.next, self.refuse = {}, {}, 50, refuse
        self.shg, self.vtr, self.up, self.silent = {}, {}, set(), False

    def interface_index(self, name):
        """The index of an interface."""
        return self.index.get(name)

    def dump(self, message, args):
        """The dumps a segment is read back from."""
        if self.silent:
            return Reply(False)
        if message == "bridge_domain_dump":
            rows = [{"bd_id": b, "bd_tag": d["tag"] + "\x00",
                     "sw_if_details": [{"sw_if_index": m} for m in d["members"]]}
                    for b, d in self.bds.items()]
        elif message == "vxlan_tunnel_v2_dump":
            rows = [dict(t, sw_if_index=i) for i, t in self.tuns.items()]
        elif message == "l2_fib_table_dump":
            rows = [{"mac": "02:00:00:00:00:01", "sw_if_index": 7}] \
                if args["bd_id"] in self.bds else []
        else:
            rows = [{"interface_name": n + "\x00", "sw_if_index": i}
                    for n, i in self.index.items()]
        return Reply(fields={"rows": rows})

    def call(self, message, a):
        """The changes, with VPP's own refusals."""
        if message == self.refuse:
            return Reply(False)
        if message == "bridge_domain_add_del_v2":
            if a["is_add"] and a["bd_id"] in self.bds:
                return Reply(False, reason="error -119")
            if a["is_add"]:
                self.bds[a["bd_id"]] = {"members": [], "tag": a["bd_tag"],
                                        "age": a["mac_age"]}
            elif self.bds.get(a["bd_id"], {}).get("members"):
                return Reply(False, reason="bridge domain in use")
            else:
                del self.bds[a["bd_id"]]
        elif message == "bridge_domain_set_learn_limit":
            self.bds[a["bd_id"]]["limit"] = a["learn_limit"]
        elif message == "vxlan_add_del_tunnel_v3":
            t = {"src_address": a["src_address"], "dst_address": a["dst_address"],
                 "vni": a["vni"]}
            at = [i for i, x in self.tuns.items() if x == t]
            if a["is_add"] == bool(at):
                return Reply(False, reason="exists" if at else "no such tunnel")
            if a["is_add"]:
                self.next += 1
                self.tuns[self.next] = t
                return Reply(fields={"sw_if_index": self.next})
            del self.tuns[at[0]]
        elif message == "sw_interface_set_l2_bridge":
            m = self.bds[a["bd_id"]]["members"]
            if a["enable"]:
                m.append(a["rx_sw_if_index"])
                self.shg[a["rx_sw_if_index"]] = a["shg"]
            else:
                m.remove(a["rx_sw_if_index"])
        elif message == "l2_interface_vlan_tag_rewrite":
            self.vtr[a["sw_if_index"]] = a["vtr_op"]
        elif message == "sw_interface_set_flags":
            self.up.add(a["sw_if_index"])
        return Reply()


OFFICE = ("segment office vni 100", "segment office source 10.0.0.1",
          "segment office remote 10.0.0.2", "segment office remote 10.0.0.3",
          "segment office interface enp2s0.7")


def main():
    """Every check, and a status."""
    print("the statements")
    held, why = typed(*OFFICE)
    check("five statements are one segment", not why and held["office"] == {
        "vni": 100, "source": "10.0.0.1", "remotes": ["10.0.0.2", "10.0.0.3"],
        "ports": ["enp2s0.7"], "macs": g.MACS}, str((held, why)))
    check("and are written back as typed", g.lines(held) == list(OFFICE),
          str(g.lines(held)))
    check("the file goes through the same rule", config.Config.parse(
        "\n".join(OFFICE) + "\n").segments == held)
    check("and is in the running text",
          all(l in config.Config.parse("\n".join(OFFICE) + "\n").text()
              for l in OFFICE))
    for line, what in (("segment 1x vni 1", "a name is a letter"),
                       ("segment a vni 0", "1 to 16777214"),
                       ("segment a vni 16777215", "1 to 16777214"),
                       ("segment a source 0.0.0.0", "one address"),
                       ("segment a remote 239.1.1.1", "far end's address"),
                       ("segment a interface", "a port or a VLAN"),
                       ("segment a mac-limit 0", "1 to 65536"),
                       ("segment a flood", "segment <name>"),
                       ("no segment a", "not a segment here"),
                       ("segment", "segment <name>")):
        h, w = typed(line)
        check(f"refused, and nothing is left: {line}",
              len(w) == 1 and what in w[0] and not h, str((h, w)))
    check("every refusal fits the console",
          all(len(w) <= 79 for w in typed("segment " + "x" * 80 + " vni 1",
                                          "segment a remote x", "segment a flood")[1]))
    h, w = typed(*OFFICE, "no segment office remote 10.0.0.3",
                 "no segment office interface enp2s0.7",
                 "no segment office remote 10.9.9.9", "segment office mac-limit 9",
                 "no segment office mac-limit")
    check("taken back one by one, and what is not there is said",
          h["office"]["remotes"] == ["10.0.0.2"] and not h["office"]["ports"]
          and h["office"]["macs"] == g.MACS and len(w) == 1, str((h, w)))
    check("no segment <name>, and no segment",
          typed(*OFFICE, "no segment office")[0] == {}
          and typed(*OFFICE, "no segment")[0] == {})
    h, w = typed(*[f"segment s{i} vni {i + 1}" for i in range(g.SEGMENTS_MAX + 1)])
    check("one segment too many is refused by name",
          len(h) == g.SEGMENTS_MAX and "at most" in w[0])

    print("what a commit refuses")
    two = OFFICE + ("segment lab vni 100", "segment lab interface enp2s0.7",
                    "segment lab remote 10.0.0.2")
    why = " / ".join(g.check(typed(*two)[0], {}))
    check("one VNI twice, one port twice, a remote with no source",
          "vni 100 is segment lab's" in why and "enp2s0.7 is in segment lab" in why
          and "needs a source" in why, why)
    why = g.check(typed("segment a source 10.0.0.1", "segment a remote 10.0.0.1",
                        "segment a remote 2001:db8::1")[0], {})
    check("no VNI, its own address, the other family", len(why) == 3, str(why))
    cfg = config.Config.parse("""
interface enp2s0
 ipv4 address 10.1.1.1/24
!
interface enp3s0
 vrf 10
!
""")
    uses = g.port_uses(cfg)
    check("a routed port is not a bridged one",
          "has an address" in uses["enp2s0"] and "VRF" in uses["enp3s0"], str(uses))
    check("said for the segment that wants it", "it has an address" in g.check(
        typed("segment a vni 1", "segment a interface enp2s0")[0], uses)[0])
    full = typed(*OFFICE)[0]
    note = g.mtu_notes(full, {"enp1s0": ["10.0.0.1/24"]}, {}, 1500)
    check("a full frame that does not fit is said, with both ways out",
          len(note) == 1 and "1550" in note[0] and "1450" in note[0], str(note))
    check("and an underlay with room is not warned about",
          not g.mtu_notes(full, {"enp1s0": ["10.0.0.1/24"]}, {"enp1s0": 1550}, 1500)
          and not g.mtu_notes(full, {}, {}, 1500))
    check("IPv6 underneath takes 20 more",
          g.overhead("2001:db8::1") - g.overhead("10.0.0.1") == 20)

    print("the dataplane")
    api, vlans = Api(), {"enp2s0.7": {"outer": 7, "inner": None}}
    check("made", g.put_in(api, full, vlans) == "")
    back = g.read_back(api)["office"]
    check("read back whole: its port, and a tunnel to each far end",
          back["bd"] == 100 and back["ports"] == {7}
          and set(back["tunnels"]) == {"10.0.0.2", "10.0.0.3"}
          and back["sources"] == {"10.0.0.1"}, str(back))
    check("the tunnels are in the split-horizon group and up, the port in none",
          all(api.shg[i] == g.SPLIT_HORIZON and i in api.up for i in api.tuns)
          and api.shg[7] == 0)
    check("the port gives up its one tag, and a double-tagged one both",
          api.vtr[7] == 3 and g.tags_of({"outer": 1, "inner": 2}) == 2
          and g.tags_of(None) == 0)
    check("a MAC ages, and there is a limit to them",
          api.bds[100]["age"] == g.AGE and api.bds[100]["limit"] == g.MACS)
    n = api.next
    check("asked again: nothing is made twice",
          g.put_in(api, full, vlans) == "" and api.next == n)
    less = typed(*OFFICE, "no segment office remote 10.0.0.3",
                 "no segment office interface enp2s0.7",
                 "segment office interface enp3s0")[0]
    check("a far end and a port changed: only those move",
          g.take_out(api, full, less) == "" and g.put_in(api, less, {}) == ""
          and [t["dst_address"] for t in api.tuns.values()] == ["10.0.0.2"]
          and g.read_back(api)["office"]["ports"] == {3} and api.vtr[7] == 0)
    moved = typed(*[l.replace("source 10.0.0.1", "source 10.0.0.9")
                    for l in OFFICE])[0]
    check("another source: every tunnel is made again from it",
          g.take_out(api, less, moved) == "" and g.put_in(api, moved, vlans) == ""
          and {t["src_address"] for t in api.tuns.values()} == {"10.0.0.9"})
    api.bds[7] = {"tag": "somebody's", "members": [3]}
    check("withdrawn: all of it goes, and a bridge domain not ours stays",
          g.take_out(api, moved, {}) == "" and not api.tuns and list(api.bds) == [7])
    for message in ("bridge_domain_add_del_v2", "vxlan_add_del_tunnel_v3",
                    "sw_interface_set_l2_bridge"):
        check(f"{message} refused: said, by the segment's name",
              "segment office" in g.put_in(Api(message), full, vlans))
    check("a port the dataplane has not got is named",
          "no enp9s0" in g.put_in(Api(), typed("segment a vni 1",
                                               "segment a interface enp9s0")[0], {}))
    api = Api()
    api.silent = True
    check("a dataplane that does not answer is not one that holds nothing",
          g.read_back(api) is None and "answer" in g.put_in(api, full, vlans)
          and "answer" in g.take_out(api, full, full)
          and g.take_out(api, {}, {}) == "" and g.macs(api, 1) is None
          and g.interface_rows(api) == {})

    print("what is running, and the screens")
    api = Api()
    check("after a restart of the dataplane nothing is running",
          g.as_held(full, g.read_back(api), api.index) == {}
          and g.as_held(full, None, {}) == full)
    g.put_in(api, full, vlans)
    check("and with it all there, all of it is",
          g.as_held(full, g.read_back(api), api.index) == full)
    lost = next(i for i, t in api.tuns.items() if t["dst_address"] == "10.0.0.3")
    api.bds[100]["members"].remove(lost)
    check("a far end lost is not running",
          g.as_held(full, g.read_back(api), api.index)["office"]["remotes"]
          == ["10.0.0.2"])
    at = next(i for i, t in api.tuns.items() if t["dst_address"] == "10.0.0.2")
    rows = g.facts(full, g.read_back(api), dict(api.index, vxlan_tunnel0=at),
                   {"vxlan_tunnel0": {"rx packets": 5, "tx packets": 6}})
    text = "\n".join(g.show_lines(rows))
    check("the screen says which is there and which is not, and no encryption",
          "NOT ENCRYPTED" in text and "10.0.0.2                 rx 5 packets, tx 6"
          in text and "10.0.0.3                 NOT IN THE DATAPLANE" in text, text)
    check("inside 79 columns", all(len(l) <= 77 for l in text.splitlines()))
    check("nothing configured, and nobody answering, are two sentences",
          "no segment" in g.show_lines([])[0] and "does not answer" in
          g.show_lines(g.facts(full, None, {}, {}))[0])
    seg = {"remotes": [{"sw": 60, "remote": "10.0.0.2", "held": True}]}
    heard = g.mac_rows(g.macs(api, 100) + [{"mac": "02::9", "sw_if_index": 60}],
                       api.index, seg)
    check("a MAC is behind a port or behind a far end, never both",
          [(r["interface"], r["remote"]) for r in heard]
          == [("enp2s0.7", ""), ("", "10.0.0.2")]
          and "remote 10.0.0.2" in g.mac_lines(heard)[2]
          and "no MAC" in g.mac_lines([])[0]
          and g.mac_rows(None, {}, seg) is None, str(heard))
    check("interface_rows reads every name", g.interface_rows(api) == api.index)
    check("a tunnel's interface is VPP's and not a port",
          g.is_tunnel_name("vxlan_tunnel3") and not g.is_tunnel_name("enp2s0"))
    print("the commit and the screen, on a stand-in box")
    import prismash
    from contextlib import redirect_stdout
    import io

    class Dp:
        """The CLI's two answers."""

        def run(self, cmd):
            """`show lcp` has the port paired, `show interface` the counters."""
            return 0, ("itf-pair: [0] enp2s0.7 tap4096.7 enp2s0.7 9 type tap\n"
                       if cmd == "show lcp" else "")

    class Box:
        """What the segment methods of the VTY read of it."""
        apply_segments = prismash.Shell.apply_segments
        check_segments = prismash.Shell.check_segments
        release_segments = prismash.Shell.release_segments
        say_segment_mtus = prismash.Shell.say_segment_mtus
        segment_facts = prismash.Shell.segment_facts
        segment_mac_rows = prismash.Shell.segment_mac_rows
        show_segment = prismash.Shell.show_segment

        def __init__(self):
            self.api, self.dp, self.said, self.unpaired = Api(), Dp(), [], []
            self.failed = 0

        def err(self, text):
            """A refusal, printed the way the VTY prints it."""
            self.said.append(text)
            prismash.Shell.err(self, text)

        def err_prose(self, *text):
            """A refusal with its reason."""
            self.said.append(" ".join(text))

        def set_lcp_pair(self, name, host, on):
            """The Linux end taken away."""
            self.unpaired.append((name, host, on))
            return True

    with tempfile.TemporaryDirectory() as tmp:
        was, g.PATH = g.PATH, os.path.join(tmp, "segments.json")
        box = Box()
        t = config.Config.parse("interface enp2s0.7\n vlan 7\n!\n"
                                + "\n".join(OFFICE) + "\n")

        def says(what, *args):
            """What a method prints, and what it answers."""
            out = io.StringIO()
            with redirect_stdout(out):
                got = what(*args)
            return got, out.getvalue()
        check("a commit takes it", says(lambda: box.check_segments(t))[0] and not box.said)
        check("puts it in the dataplane and in its file, its port with no Linux end",
              box.apply_segments(t) and g.read_conf() == t.segments
              and box.unpaired == [("enp2s0.7", "", False)] and 100 in box.api.bds,
              str((box.said, box.unpaired)))
        check("the MTU it warns by is the dataplane's own: none read, none said",
              says(lambda: box.say_segment_mtus(t))[1] == "")
        check("the MACs as data, and False for no such segment",
              box.segment_mac_rows("office")[0]["interface"] == "enp2s0.7"
              and box.segment_mac_rows("x") is False)
        box.candidate = t
        check("? offers the segments by name",
              prismash.Shell.dyn_segments(box) == {"office": "layer-2 segment"}
              and prismash.Shell.DYNAMIC[prismash.ARG_SEGMENT] == "dyn_segments")
        text = says(lambda: box.show_segment([]))[1]
        check("show segment", "segment office: vni 100" in text
              and "NOT IN THE DATAPLANE" not in text, text)
        check("show segment <name> mac",
              "enp2s0.7" in says(lambda: box.show_segment(["office", "mac"]))[1])
        import apiserver
        got = apiserver.segments_of(box)
        check("the API reads the same: ListSegments",
              got["segments"][0]["remotes"][0]["in_dataplane"]
              and got["segments"][0]["ports"] == [
                  {"interface": "enp2s0.7", "in_dataplane": True}]
              and not got["unreadable"], str(got))
        got = apiserver.segment_macs_of(box, "office")
        check("and ListSegmentMacs, which says when the name is no segment",
              got["found"] and got["macs"][0]["interface"] == "enp2s0.7"
              and not apiserver.segment_macs_of(box, "x")["found"], str(got))
        for words in (["lab"], ["office", "x"]):
            says(lambda w=words: box.show_segment(w))
        check("a name that is not one, and a word that is not one, are said",
              len(box.said) == 2, str(box.said))
        box.api.silent = True
        box.said.clear()
        with_mac = g.facts
        g.facts = lambda *a: [{"name": "office", "vni": 100, "remotes": []}]
        says(lambda: box.show_segment(["office", "mac"]))
        g.facts, box.api.silent = with_mac, False
        check("a dataplane that stops answering is said", "does not answer" in box.said[0])
        check("released", box.release_segments(t, config.Config.parse(""))
              and not box.api.bds and not box.segment_facts()[0]["held"])
        bad = config.Config.parse("segment a remote 10.0.0.2\n")
        check("and what cannot be is refused at the commit",
              not says(lambda: box.check_segments(bad))[0] and "no vni" in " ".join(box.said))
        g.PATH = was
    check("the pieces: a model with nothing said, a statement, the rows of a dump",
          g.new_segment()["macs"] == g.MACS
          and g._statement(g.new_segment(), "a", "vni", ["5"], False) is None
          and g._rows(Api(), "bridge_domain_dump", {}) == [])
    api = Api()
    s = {"vni": 5, "source": "10.0.0.1", "macs": 1}
    check("and its messages: a domain, a tunnel, a member, its tags",
          g._domain(api, "a", s, True) == "" and g._limit(api, s) == ""
          and g._tunnel(api, s, "10.0.0.2", True) == (51, "")
          and g._member(api, 51, 5, 1, True) == "" and g._retag(api, 7, 2).ok
          and api.vtr[7] == 4 and "exists" in g._tunnel(api, s, "10.0.0.2", True)[1])
    with tempfile.TemporaryDirectory() as tmp:
        p = os.path.join(tmp, "x", "segments.json")
        check("written and read again",
              g.write_conf(full, p)[0] and g.read_conf(p) == full)
        with open(p, "w") as f:
            f.write('{"a": {"vni": 99999999}}')
        check("a file that holds what the prompt refuses is not taken",
              g.read_conf(p).get("a", {}).get("vni", 0) == 0)
        check("and none is written for no segment",
              g.write_conf({}, p)[0] and not os.path.exists(p)
              and g.read_conf(p) == {})
    print()
    print("ALL TESTS PASSED" if not FAILED else f"{len(FAILED)} FAILED")
    return 1 if FAILED else 0


if __name__ == "__main__":
    sys.exit(main())
