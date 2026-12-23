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

    def available(self):
        return (vppapi.OK, "stub")

    def interface_index(self, name):
        return self.have.get(name)

    def call(self, message, args):
        self.calls.append((message, args))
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
        return vppapi.Reply(vppapi.OK, fields={"rows": []})


class Vpp(prismash.Vpp):
    """Derived from the product's own, so what the product adds is in it."""

    TRACE = False

    def __init__(self, cards):
        self.commands = []
        self.cards = cards

    def run(self, cmd):
        self.commands.append(cmd)
        if cmd.startswith("show ip fib"):
            return 0, FRESH_FIB
        if cmd.startswith("show interface"):
            head = ("              Name               Idx    State  MTU "
                    "(L3/IP4/IP6/MPLS)     Counter          Count\n")
            rows = "".join(f"{n:<34}{i:<7}up          1500/0/0/0\n"
                           for i, n in enumerate(self.cards, start=1))
            return 0, head + rows + "local0                            0" \
                "     down          0/0/0/0\n"
        return 0, ""

    def running(self):
        return 0, ""


def shell(cards):
    sh = prismash.Shell()
    sh.caps = {prismash.CAP_ALL, prismash.CAP_CGNAT}
    sh.api = Api(cards)
    sh.dp = Vpp(cards)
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
    sh._running_text = ""
    sh.running_config = lambda: parse_nested("")
    return sh


def load(text, cards):
    """What `Shell.load` printed for `text`, on one line."""
    with tempfile.TemporaryDirectory() as d:
        # Where a box keeps the static routes' descriptions; a developer's
        # account cannot write /etc, and that is not what is being asked.
        prismash.STATIC_DESC_PATH = os.path.join(d, "static-route-descriptions")
        path = os.path.join(d, "scenario.conf")
        with open(path, "w") as fh:
            fh.write(text)
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            shell(cards).load(path)
    return " ".join(buf.getvalue().split())
