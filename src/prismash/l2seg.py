"""
Layer-2 segments over VXLAN with the far ends typed by hand (#758, stage 1 of
#746): the statements, the rule each obeys, what the dataplane is made to hold
and what it says it holds.

    segment office vni 100
    segment office source 10.0.0.1
    segment office remote 10.0.0.2
    segment office interface enp2s0.7

A segment is a bridge domain in VPP: its ports, and one VXLAN tunnel (RFC 7348)
to each far end. A frame for a MAC nobody has been heard from goes to every one
of them, and the MACs are learnt from what arrives.

Measured on VPP 26.06 against VXLAN endpoints of Linux:

  * the tunnels are in SPLIT-HORIZON GROUP 1: a frame that came out of one is
    never sent into another. Without it two far ends that also talk to each
    other are a loop, and nothing here speaks spanning tree;
  * a VLAN port gives its tag up on the way in and takes it on the way out, so
    the segment is untagged inside and each end may use a VLAN of its own;
  * a bridge domain learns for ever by default (the CLI says `Age off`): a MAC
    that moved without a word was sent to its old place until it spoke. Five
    minutes here, what a switch does;
  * a frame that does not fit the network underneath leaves as fragments and is
    put together at the far end. It arrives, at twice the packets.

THE DATAPLANE IS READ BACK BY ITS TAG. A bridge domain of ours is tagged
`prisma:<name>`, which is how one made here is told from any other.
"""
import ipaddress
import json
import os
import re

HIERARCHY = "segment"
PATH = os.environ.get("PRISMA_SEGMENTS_CONFIG",
                      "/etc/prisma-routing/segments.json")
TAG = "prisma:"

VNI_MAX = 16777214
#: What a box takes, refused by name beyond it (#746, requirement 7).
SEGMENTS_MAX = 256
REMOTES_MAX = 64
PORTS_MAX = 32
MACS = 4096
MACS_MAX = 65536
#: Minutes a MAC nobody speaks from is kept.
AGE = 5
#: What VXLAN puts in front of a frame, with the frame's own Ethernet header.
OVERHEAD = {4: 50, 6: 70}
SPLIT_HORIZON = 1
NOT_SET = 0xFFFFFFFF

_NAME = re.compile(r"^[A-Za-z][A-Za-z0-9._-]{0,31}$")
SAYS = ("segment <name> vni | source | remote | interface | mac-limit, and "
        "its value")


def empty():
    """The model of a box with no segment."""
    return {}


def new_segment():
    """A segment with nothing said yet."""
    return {"vni": 0, "source": "", "remotes": [], "ports": [],
            "macs": MACS}


def _address(word):
    """`word` as an address a tunnel may end at, or None."""
    try:
        a = ipaddress.ip_address(word)
    except ValueError:
        return None
    return None if a.is_multicast or a.is_unspecified or a.is_loopback \
        else str(a)


def _number(word, lo, hi):
    """`word` as a number of lo..hi, or None."""
    return int(word) if word.isdecimal() and lo <= int(word) <= hi else None


def stage(held, words):
    """
    One `segment ...` or `no segment ...` statement applied to `held`; None, or
    why not. The prompt's rule and a saved file's.
    """
    w = list(words)
    neg = w[:1] == ["no"]
    if neg:
        w = w[1:]
    w = w[1:]
    if not w:
        if not neg:
            return SAYS
        held.clear()
        return None
    name, rest = w[0], w[1:]
    if not _NAME.match(name):
        return (f"{name[:12]}: a name is a letter, then up to 31 letters, "
                "digits, . _ -")
    if neg and name not in held:
        return f"no segment: {name} is not a segment here"
    if not rest:
        if not neg:
            return SAYS
        del held[name]
        return None
    if name not in held and len(held) >= SEGMENTS_MAX:
        return f"a box has {SEGMENTS_MAX} segments at most"
    s = json.loads(json.dumps(held.get(name) or new_segment()))
    why = _statement(s, name, rest[0], rest[1:], neg)
    if not why:
        held[name] = s
    return why


def _statement(s, name, what, vals, neg):
    """One statement under `segment <name>` applied to `s`; None, or why not."""
    one = vals[0] if len(vals) == 1 else ""
    if what in ("vni", "source", "mac-limit") and neg:
        s[{"vni": "vni", "source": "source", "mac-limit": "macs"}[what]] = \
            {"vni": 0, "source": "", "mac-limit": MACS}[what]
        return None
    if what == "vni":
        n = _number(one, 1, VNI_MAX)
        if n is None:
            return f"vni <n>: 1 to {VNI_MAX}"
        s["vni"] = n
        return None
    if what == "mac-limit":
        n = _number(one, 1, MACS_MAX)
        if n is None:
            return f"mac-limit <n>: 1 to {MACS_MAX}"
        s["macs"] = n
        return None
    if what == "source":
        a = _address(one)
        if a is None:
            return "source <address>: one address of this box"
        s["source"] = a
        return None
    if what not in ("remote", "interface"):
        return SAYS
    key, top, value = ("remotes", REMOTES_MAX, _address(one)) \
        if what == "remote" else ("ports", PORTS_MAX, one or None)
    if value is None:
        return ("remote <address>: the far end's address" if what == "remote"
                else "interface <name>: a port or a VLAN sub-interface")
    if neg:
        if value not in s[key]:
            return f"no {what}: {value} is not in segment {name}"
        s[key].remove(value)
    elif value not in s[key]:
        if len(s[key]) >= top:
            return f"a segment has {top} {key} at most"
        s[key].append(value)
    return None


def port_uses(target):
    """
    {interface: what it is already}, for the ones that are routed, translated
    or somebody's member: a port is bridged or it is one of those.
    """
    out = {}
    for ifname in target.addresses:
        if target.addresses[ifname]:
            out[ifname] = "it has an address"
    for ifname in target.vrfs:
        out.setdefault(ifname, "it is in a VRF")
    for ifname in target.dhcp:
        out.setdefault(ifname, "it takes its address by DHCP")
    for b, spec in target.bundles.items():
        for m in spec.get("members", []):
            out[m] = f"it is a member of {b}"
    for ifname in target.interfaces:
        out[ifname] = "it has a side of the CGNAT"
    return out


def check(held, uses):
    """
    Why these segments cannot be committed, as sentences. `uses` is
    port_uses()' answer.
    """
    out, vnis, ports = [], {}, {}
    for name in sorted(held):
        s = held[name]
        if not s["vni"]:
            out.append(f"segment {name}: no vni")
        elif s["vni"] in vnis:
            out.append(f"segment {name}: vni {s['vni']} is segment "
                       f"{vnis[s['vni']]}'s")
        vnis.setdefault(s["vni"], name)
        if s["remotes"] and not s["source"]:
            out.append(f"segment {name}: a remote needs a source")
        if s["source"]:
            fam = ipaddress.ip_address(s["source"]).version
            for r in s["remotes"]:
                if ipaddress.ip_address(r).version != fam:
                    out.append(f"segment {name}: remote {r} is not of the "
                               "source's family")
                if r == s["source"]:
                    out.append(f"segment {name}: remote {r} is its own source")
        for p in s["ports"]:
            if p in ports:
                out.append(f"segment {name}: {p} is in segment {ports[p]}")
            ports.setdefault(p, name)
            if p in uses:
                out.append(f"segment {name}: {p} cannot be a port of it, "
                           f"{uses[p]}")
    return out


def lines(held):
    """The statements a file carries, flat, in a fixed order."""
    out = []
    for name in sorted(held):
        s, pre = held[name], f"{HIERARCHY} {name}"
        if s["vni"]:
            out.append(f"{pre} vni {s['vni']}")
        if s["source"]:
            out.append(f"{pre} source {s['source']}")
        out += [f"{pre} remote {r}" for r in s["remotes"]]
        out += [f"{pre} interface {p}" for p in s["ports"]]
        if s["macs"] != MACS or not (s["vni"] or s["source"] or s["remotes"]
                                     or s["ports"]):
            out.append(f"{pre} mac-limit {s['macs']}")
    return out


def write_conf(held, path=None):
    """The model into its file, or the file removed; (True, what) or why not."""
    path = path or PATH
    try:
        if not held:
            if os.path.exists(path):
                os.unlink(path)
            return True, "not configured"
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path + ".new", "w") as f:
            json.dump(held, f, indent=1, sort_keys=True)
            f.write("\n")
        os.replace(path + ".new", path)
    except OSError as e:
        return False, f"could not write {e.filename}: {e.strerror}"
    return True, "written"


def read_conf(path=None):
    """
    The model the file holds, statement by statement through stage(), so a
    file cannot hold what the prompt refuses; {} for none.
    """
    out = empty()
    try:
        with open(path or PATH) as f:
            doc = json.load(f)
        for s in doc.values():
            for key, v in new_segment().items():
                s.setdefault(key, v)
        for line in lines(doc):
            stage(out, line.split())
    except (OSError, ValueError, KeyError, TypeError, AttributeError):
        return empty()
    return out


# ------------------------------------------------------------- the dataplane
def _rows(api, message, args):
    """The rows of a dump, or None when the dataplane did not answer it."""
    r = api.dump(message, args)
    return (r.fields or {}).get("rows", []) if r.ok else None


def read_back(api, names=None):
    """
    {segment: {"bd", "ports": {sw_if_index}, "tunnels": {remote:
    sw_if_index}, "sources": {address}, "vni"}} as the dataplane holds it, or
    None when it does not answer. A segment's far ends are the tunnels that are
    members of its bridge domain: one made and never joined carries nothing.
    """
    bds = _rows(api, "bridge_domain_dump", {"bd_id": NOT_SET,
                                            "sw_if_index": NOT_SET})
    tuns = _rows(api, "vxlan_tunnel_v2_dump", {"sw_if_index": NOT_SET})
    if bds is None or tuns is None:
        return None
    by_sw = {t["sw_if_index"]: t for t in tuns}
    out = {}
    for bd in bds:
        tag = str(bd.get("bd_tag", "")).rstrip("\x00")
        if not tag.startswith(TAG):
            continue
        s = out[tag[len(TAG):]] = {"bd": bd["bd_id"], "ports": set(),
                                   "tunnels": {}, "sources": set()}
        for m in bd.get("sw_if_details") or []:
            t = by_sw.get(m["sw_if_index"])
            if t is None:
                s["ports"].add(m["sw_if_index"])
            else:
                s["tunnels"][str(t["dst_address"])] = m["sw_if_index"]
                s["sources"].add(str(t["src_address"]))
    return out


def as_held(conf, back, index):
    """
    `conf` as the dataplane bears it out: what it does not hold is not running,
    so a commit, or the load after a restart of the dataplane, puts it there.
    `back` None, a dataplane that does not answer, takes nothing away.
    """
    if back is None:
        return conf
    out = {}
    for name, s in conf.items():
        d = back.get(name)
        if d is None or d["bd"] != s["vni"]:
            continue
        out[name] = dict(
            s, remotes=[r for r in s["remotes"] if r in d["tunnels"]],
            ports=[p for p in s["ports"] if index.get(p) in d["ports"]])
    return out


def mtu_notes(held, addresses, mtus, default):
    """
    A sentence for each segment whose frames do not fit the network under it:
    they leave as fragments, twice the packets. The interface is the one with
    the segment's source; a source on none of them cannot be judged.
    """
    out = []
    for name in sorted(held):
        s = held[name]
        if not (s["source"] and s["remotes"] and s["ports"]):
            continue
        under = next((i for i, got in addresses.items()
                      if s["source"] in [a.split("/")[0] for a in got]), None)
        if under is None:
            continue
        room = mtus.get(under, default)
        need = max(mtus.get(p, mtus.get(p.split(".")[0], default))
                   for p in s["ports"]) + overhead(s["source"])
        if need > room:
            out.append(f"segment {name}: a full frame takes {need} bytes and "
                       f"{under} carries {room}, so it leaves as fragments. "
                       f"Give the underlay an MTU of {need}, or the hosts of "
                       f"the segment {room - overhead(s['source'])}")
    return out


def _tunnel(api, s, remote, add):
    """One VXLAN tunnel made or deleted; (its sw_if_index, "") or (None, why)."""
    r = api.call("vxlan_add_del_tunnel_v3", {
        "is_add": add, "instance": NOT_SET, "src_address": s["source"],
        "dst_address": remote, "src_port": 4789, "dst_port": 4789,
        "mcast_sw_if_index": NOT_SET, "encap_vrf_id": 0,
        "decap_next_index": NOT_SET, "vni": s["vni"], "is_l3": False})
    return (r.fields.get("sw_if_index"), "") if r.ok else (None, r.reason)


def _member(api, sw, bd, shg, on):
    """A port or a tunnel into its bridge domain, or out of it; "" or why not."""
    r = api.call("sw_interface_set_l2_bridge", {
        "rx_sw_if_index": sw, "bd_id": bd, "port_type": 0, "shg": shg,
        "enable": on})
    return "" if r.ok else r.reason


def _domain(api, name, s, add):
    """A segment's bridge domain made or deleted; "" or why not."""
    r = api.call("bridge_domain_add_del_v2", {
        "bd_id": s["vni"], "flood": True, "uu_flood": True, "forward": True,
        "learn": True, "arp_term": False, "arp_ufwd": False, "mac_age": AGE,
        "bd_tag": TAG + name, "is_add": add})
    return "" if r.ok else r.reason


def _limit(api, s):
    """How many MACs a segment learns; "" or why not."""
    r = api.call("bridge_domain_set_learn_limit",
                 {"bd_id": s["vni"], "learn_limit": s["macs"]})
    return "" if r.ok else r.reason


def tags_of(vlan):
    """How many VLAN tags a sub-interface's definition has: 0, 1 or 2."""
    return 0 if not vlan else 2 if vlan.get("inner") else 1


def take_out(api, held, target):
    """
    What the dataplane holds and `target` does not, out of it: "" or why not.
    Run before anything a commit deletes: a sub-interface still bridged is one
    VPP keeps.

    `held` is what the box ran with: with nothing there and nothing wanted, a
    dataplane that does not answer is no failure.
    """
    back = read_back(api)
    if back is None:
        return "the dataplane does not answer" if held or target else ""
    for name, was in back.items():
        now = target.get(name)
        same = now and now["vni"] == was["bd"] \
            and was["sources"] <= {now["source"]}
        keep = {api.interface_index(p) for p in now["ports"]} - {None} \
            if same else set()
        for sw in was["ports"] - keep:
            why = _member(api, sw, was["bd"], 0, False)
            if why:
                return f"segment {name}: a port did not leave it: {why}"
            _retag(api, sw, 0)
        for remote, sw in was["tunnels"].items():
            if same and remote in now["remotes"]:
                continue
            _member(api, sw, was["bd"], 0, False)
            for source in was["sources"]:
                _, why = _tunnel(api, {"source": source, "vni": was["bd"]},
                                 remote, False)
                if not why:
                    break
            if why:
                return f"segment {name}: remote {remote} did not go: {why}"
        if not same:
            why = _domain(api, name, {"vni": was["bd"]}, False)
            if why:
                return f"segment {name}: it did not go: {why}"
    return ""


def _retag(api, sw, tags):
    """A VLAN port's tags taken off on the way in: 0 (left alone), 1 or 2."""
    return api.call("l2_interface_vlan_tag_rewrite", {
        "sw_if_index": sw, "vtr_op": {0: 0, 1: 3, 2: 4}[tags],
        "push_dot1q": 0, "tag1": 0, "tag2": 0})


def put_in(api, target, vlans):
    """
    What `target` says and the dataplane does not hold, into it: "" or why not.
    `vlans` is the configuration's sub-interfaces.
    """
    if not target:
        return ""
    back = read_back(api)
    if back is None:
        return "the dataplane does not answer"
    for name in sorted(target):
        s = target[name]
        was = back.get(name)
        # VPP refuses a bridge domain it already has (-119), so one that is
        # there is not made again. The learn limit is said every time: it is
        # not in what VPP reads back.
        why = "" if was else _domain(api, name, s, True)
        was = was or {"ports": set(), "tunnels": {}}
        why = why or _limit(api, s)
        if why:
            return f"segment {name}: {why}"
        for p in s["ports"]:
            sw = api.interface_index(p)
            if sw is None:
                return f"segment {name}: the dataplane has no {p}"
            if sw in was["ports"]:
                continue
            why = _member(api, sw, s["vni"], 0, True)
            if not why and not _retag(api, sw, tags_of(vlans.get(p))).ok:
                why = "its VLAN tag could not be taken off"
            if why:
                return f"segment {name}: {p}: {why}"
        for r in s["remotes"]:
            if r in was["tunnels"]:
                continue
            sw, why = _tunnel(api, s, r, True)
            if not why:
                up = api.call("sw_interface_set_flags",
                              {"sw_if_index": sw,
                               "flags": "IF_STATUS_API_FLAG_ADMIN_UP"})
                why = _member(api, sw, s["vni"], SPLIT_HORIZON, True) \
                    if up.ok else up.reason
            if why:
                return f"segment {name}: remote {r}: {why}"
    return ""


def is_tunnel_name(name):
    """Whether `name` is what VPP calls a VXLAN tunnel: ours, and no port."""
    return bool(re.match(r"^vxlan_tunnel\d+$", str(name)))


def overhead(source):
    """The bytes a frame grows by under a tunnel from `source`."""
    return OVERHEAD[ipaddress.ip_address(source).version]


def facts(held, back, index, counters):
    """
    `show segment` as data, one dict a segment. `back` is read_back(), `index`
    {name: sw_if_index} and `counters` {interface: its counters}: a port or a
    far end is `in the dataplane` only when it was read there.
    """
    names = {sw: n for n, sw in index.items()}
    out = []
    for name in sorted(held):
        s = held[name]
        d = (back or {}).get(name)
        rows = []
        for r in s["remotes"]:
            sw = d["tunnels"].get(r) if d else None
            c = counters.get(names.get(sw, ""), {})
            rows.append({"remote": r, "held": sw is not None, "sw": sw,
                         "rx": c.get("rx packets", 0),
                         "tx": c.get("tx packets", 0)})
        out.append({
            "name": name, "vni": s["vni"], "source": s["source"],
            "macs": s["macs"], "held": bool(d), "read": back is not None,
            "ports": [{"port": p, "held": bool(d) and index.get(p) in d["ports"]}
                      for p in s["ports"]],
            "remotes": rows})
    return out


def interface_rows(api):
    """{interface: its sw_if_index}, {} when the dataplane does not answer."""
    return {str(r["interface_name"]).rstrip("\x00"): r["sw_if_index"]
            for r in _rows(api, "sw_interface_dump",
                           {"sw_if_index": NOT_SET, "name_filter_valid": False,
                            "name_filter": ""}) or []}


def macs(api, vni):
    """The MACs of one segment, or None when the dataplane does not answer."""
    return _rows(api, "l2_fib_table_dump", {"bd_id": vni})


def show_lines(rows):
    """`show segment`: each segment, its ports and its far ends."""
    if not rows:
        return ["no segment is configured"]
    if not rows[0]["read"]:
        return ["the dataplane does not answer: what it holds is not known"]
    out = []
    for r in rows:
        out.append(f"segment {r['name']}: vni {r['vni']}, source "
                   f"{r['source'] or '-'}, NOT ENCRYPTED"
                   + ("" if r["held"] else ", NOT IN THE DATAPLANE"))
        for p in r["ports"]:
            out.append(f"  port   {p['port']:<24} "
                       + ("in the dataplane" if p["held"] else
                          "NOT IN THE DATAPLANE"))
        for t in r["remotes"]:
            out.append(f"  remote {t['remote']:<24} "
                       + (f"rx {t['rx']} packets, tx {t['tx']}" if t["held"]
                          else "NOT IN THE DATAPLANE"))
        if not r["remotes"]:
            out.append("  no remote: the ports are bridged to each other only")
    return out


def mac_rows(found, index, segment):
    """
    Each MAC heard, as data: {"mac", "interface", "remote"}, one of the last
    two "". `found` is macs()' answer, `segment` one of facts()' rows.
    """
    if found is None:
        return None
    remotes = {r["sw"]: r["remote"] for r in segment["remotes"] if r["held"]}
    names = {sw: n for n, sw in index.items()}
    return [{"mac": str(r["mac"]),
             "interface": "" if r["sw_if_index"] in remotes else
             names.get(r["sw_if_index"], str(r["sw_if_index"])),
             "remote": remotes.get(r["sw_if_index"], "")}
            for r in sorted(found, key=lambda r: str(r["mac"]))]


def mac_lines(rows):
    """`show segment <name> mac`: where each MAC was last heard."""
    if not rows:
        return ["no MAC address heard yet"]
    return [f"{'mac':<18} behind"] + [
        f"{r['mac']:<18} "
        + (f"remote {r['remote']}" if r["remote"] else r["interface"])
        for r in rows]
