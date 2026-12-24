"""
A Shell on a dataplane that is a stub, and the one thing done with it: load a
saved-configuration text the way the box does at boot (`Shell.load`), and say
what it printed. Used by test_wiki_scenarios.py.

WHY IT IS HERE AND NOT IMPORTED. The same stubs exist at the top of
test_prismash_apply.py, which is a script that runs its assertions when it is
imported, so they cannot be taken from it. These are the smallest of them that
`Shell.load` needs, and no more: a dataplane that has the cards the text names
and accepts everything else, and an FRR that answers every reload with success.
What `load` REFUSES on its own - a line it does not understand, a prefix with
host bits, a card the box lacks, a next hop on no connected network - is what
this reaches; what a real VPP or a real FRR would refuse is not here.
"""
import contextlib
import io
import os
import sys
import tempfile

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)),
                                "..", "src", "prismash"))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
# Everything the product writes under /etc is pointed at a directory of its
# own BEFORE the modules are imported, because they read these once. A
# developer's account cannot write /etc, and where the files go is not what is
# being asked.
_HOME = tempfile.mkdtemp(prefix="scenario-")
for _k, _v in (("PRISMA_AAA_CONF", "aaa.conf"),
               ("PRISMA_PPPOE_CONF", "pppoe.conf"), ("PRISMA_BNG_DIR", "bng"),
               ("PRISMA_CONFIG", "prisma-routing.conf"),
               ("PRISMA_ROLLBACK", "rollback"),
               ("PRISMA_CONFIRM", "confirm-pending"),
               ("PRISMA_PEER_CONFIG", "peer.conf"),
               ("PRISMA_POLICY_PATH", "policy-options"),
               ("PRISMA_STATIC_DESC", "static-route-descriptions"),
               ("PRISMA_LIST_DESC", "prefix-list-descriptions"),
               ("PRISMA_WG_ENDPOINTS", "wireguard-endpoints"),
               ("PRISMA_IKE_DIR", "ike"),
               ("PRISMA_IPSEC_RECORD", "ike/tunnels.json"),
               ("PRISMA_WAN", "wan.json"), ("PRISMA_API_DIR", "api")):
    os.environ[_k] = os.path.join(_HOME, _v)
os.makedirs(os.path.join(_HOME, "ike"), exist_ok=True)
# The BNG's lifecycle script starts a container; here it is one that succeeds
# and says nothing, so a `pppoe` block is read and written but no container
# runs. What the real script does is for the labs.
_CTL = os.path.join(_HOME, "prisma-bng")
with open(_CTL, "w") as _fh:
    _fh.write("#!/bin/sh\nexit 0\n")
os.chmod(_CTL, 0o755)
os.environ["PRISMA_BNG_CTL"] = _CTL
import prismash   # noqa: E402
import vppapi     # noqa: E402
from nat_fixture import parse_nested   # noqa: E402

# A dataplane with nothing configured, as `prismash --load` is handed it at
# every boot (captured from a real VPP, as test_prismash_apply.py says).
FRESH_FIB = """ipv4-VRF:0, fib_index:0, flow hash:[src dst sport dport proto flowlabel ] epoch:0 flags:none locks:[default-route:1, ]
0.0.0.0/0
  unicast-ip4-chain
  [@0]: dpo-load-balance: [proto:ip4 index:1 buckets:1 uRPF:0 to:[0:0]]
    [0] [@0]: dpo-drop ip4
"""


class Api:
    """Answers OK to everything, and knows only the cards it was given."""

    def __init__(self, cards):
        self.have = {n: i for i, n in enumerate(cards, start=1)}
        self.calls = []
        # Virtual routers the VTY asked for, which `vrrp_vr_dump` then
        # reports back: the commit reads them off the dataplane to be sure it
        # took them, so a stub that forgets them is a refusal of every `vrrp`.
        self.vrs = {}
        self.tracks = {}
        self.tunnels = {}
        self.mtus = {}

    def available(self):
        return (vppapi.OK, "stub")

    def interface_index(self, name):
        return self.have.get(name)

    def call(self, message, args):
        self.calls.append((message, args))
        if message == "vrrp_vr_add_del":
            key = (args["sw_if_index"], args["vr_id"],
                   bool(args["flags"] != "VRRP_API_VR_PREEMPT"))
            if args["is_add"]:
                self.vrs[key] = args
            else:
                self.vrs.pop(key, None)
        if message == "sw_interface_set_mtu":
            self.mtus[args["sw_if_index"]] = args["mtu"][0]
        if message in ("gre_tunnel_add_del", "ipip_add_tunnel"):
            t = args["tunnel"]
            name = f"tun{t['instance']}"
            if message == "ipip_add_tunnel" or args["is_add"]:
                self.have[name] = 500 + t["instance"]
                self.tunnels[name] = (message, dict(t))
            else:
                self.have.pop(name, None)
                self.tunnels.pop(name, None)
        if message == "vrrp_vr_track_if_add_del":
            k = (args["sw_if_index"], args["vr_id"], args["is_ipv6"])
            self.tracks[k] = list(args["ifs"])
        return vppapi.Reply(vppapi.OK)

    def dump(self, message, args):
        # VPP's exporter 0 exists on every dataplane, zeroed until a collector
        # is named; an empty answer is "a dataplane this VTY does not
        # recognise" and `cgnat logging udp` refuses it. These are the fields
        # that statement reads.
        if message == "ipfix_exporter_dump":
            return vppapi.Reply(vppapi.OK, fields={"rows": [{
                "src_address": "0.0.0.0", "collector_port": 0, "vrf_id": 0,
                "path_mtu": 0, "template_interval": 0,
                "udp_checksum": False}]})
        if message in ("gre_tunnel_dump", "ipip_tunnel_dump"):
            want = "gre_tunnel_add_del" if message.startswith("gre") \
                else "ipip_add_tunnel"
            return vppapi.Reply(vppapi.OK, fields={"rows": [
                {"tunnel": dict(t, sw_if_index=self.have[n],
                                type="GRE_API_TUNNEL_TYPE_L3")}
                for n, (m, t) in self.tunnels.items() if m == want]})
        if message == "vrrp_vr_dump":
            return vppapi.Reply(vppapi.OK, fields={"rows": [
                {"config": {"sw_if_index": a["sw_if_index"],
                            "vr_id": a["vr_id"], "priority": a["priority"],
                            "interval": a["interval"], "flags": a["flags"]},
                 "runtime": {"state": "VRRP_API_VR_STATE_BACKUP",
                             "mac": "00:00:5e:00:01:%02x" % a["vr_id"],
                             "tracking": {"interfaces_dec": 0,
                                          "priority": a["priority"]}},
                 "n_addrs": a["n_addrs"], "addrs": a["addrs"]}
                for a in self.vrs.values()]})
        if message == "vrrp_vr_track_if_dump":
            k = (args["sw_if_index"], args["vr_id"], args["is_ipv6"])
            return vppapi.Reply(vppapi.OK, fields={
                "rows": [{"ifs": self.tracks[k]}] if k in self.tracks else []})
        return vppapi.Reply(vppapi.OK, fields={"rows": []})


class Vpp(prismash.Vpp):
    """Derived from the product's own, so what the product adds is in it."""

    TRACE = False

    def __init__(self, cards, api=None):
        self.commands = []
        self.cards = cards
        self.api = api

    def run(self, cmd):
        self.commands.append(cmd)
        if cmd.startswith("show ip fib"):
            return 0, FRESH_FIB
        if cmd.startswith("show interface"):
            head = ("              Name               Idx    State  MTU "
                    "(L3/IP4/IP6/MPLS)     Counter          Count\n")
            have = self.api.have if self.api else {
                n: i for i, n in enumerate(self.cards, start=1)}
            mtus = self.api.mtus if self.api else {}
            rows = "".join(f"{n:<34}{i:<7}up          "
                           f"{mtus.get(i, 1500)}/0/0/0\n"
                           for n, i in have.items())
            return 0, head + rows + "local0                            0" \
                "     down          0/0/0/0\n"
        return 0, ""

    def running(self):
        return 0, ""


def shell(cards):
    sh = prismash.Shell()
    sh.caps = {prismash.CAP_ALL, prismash.CAP_CGNAT}
    sh.api = Api(cards)
    sh.dp = Vpp(cards, sh.api)
    sh.frr = type("F", (prismash.Frr,), {
        "available": lambda s: True,
        "running": lambda s: [],
        "daemons": lambda s: {"zebra", "mgmtd", "staticd", "bgpd", "ospfd",
                              "ospf6d", "isisd", "bfdd"},
        "reload": lambda s, l, check_only=False: (0, ""),
        "show": lambda s, c: ((0, "vrf default id 0 table 254\n")
                              if c == "show vrf" else (1, "")),
    })()
    sh.rb = type("RB", (), {"push": lambda self, *a: None})()
    # The Linux half - `ip link`, sysctl, ip rule - is real commands on a real
    # kernel, and needs root. It answers success and an empty link list here:
    # whether the kernel takes a VRF is for the labs.
    sh.sys._run = lambda argv, *a, **k: (0, "[]")
    sh._running_text = ""
    sh.running_config = lambda: parse_nested("")
    return sh


def load(text, cards):
    """What `Shell.load` printed for `text`, on one line."""
    with tempfile.TemporaryDirectory() as d:
        # Where a box keeps the static routes' descriptions; a developer's
        # account cannot write /etc, and that is not what is being asked.
        path = os.path.join(d, "scenario.conf")
        with open(path, "w") as fh:
            fh.write(text)
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            shell(cards).load(path)
    return " ".join(buf.getvalue().split())


def paste(text, cards):
    """
    What the VTY said to `text` typed after `configure` and ended with `commit`
    - the way a reader uses the page: pasted into the console - on one line.

    This is the second reader of a scenario block, beside load(). load() is
    the box reading its SAVED file at boot, where the routing half is FRR's
    own text and is handed to FRR whole (a stub here); the paste goes through
    the VTY's command tree line by line, `neighbor X import P` and `router
    bgp` included, and `commit` is what refuses a pool that covers nothing or
    a next hop on no connected network.
    """
    with tempfile.TemporaryDirectory():
        sh = shell(cards)
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            sh.feed("configure")
            for line in text.splitlines():
                sh.feed(line)
            sh.feed("commit")
    return " ".join(buf.getvalue().split())
