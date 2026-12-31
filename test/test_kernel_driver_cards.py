#!/usr/bin/env python3
"""
A card DPDK has no driver for (#754): the list of the ones it has, the rule
that leaves the others to the kernel, and what the screens say of them.

The box this is about is a DL360 Gen9: four onboard ports, BCM5719, driven by
tg3 in Linux and by nothing in DPDK.
"""
import importlib.machinery
import importlib.util
import io
import contextlib
import os
import struct
import sys
import tempfile

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(REPO, "src", "prismash"))
FAILURES = 0


def check(ok, what):
    """One assertion, counted."""
    global FAILURES
    print(f"  {'[ ok ]' if ok else 'FAIL:'} {what}")
    FAILURES += 0 if ok else 1


def load(name, path):
    """A program of the product, as a module."""
    ld = importlib.machinery.SourceFileLoader(name, os.path.join(REPO, path))
    m = importlib.util.module_from_spec(importlib.util.spec_from_loader(name, ld))
    ld.exec_module(m)
    return m


gen = load("dpdk_pci_ids", "tools/dpdk-pci-ids.py")
tune = load("tuner", "appliance/prisma-routing-tune")
import prismash                                                   # noqa: E402

LIST = os.path.join(REPO, "appliance", "dpdk-pci-ids")


def row(vendor, device):
    """One struct rte_pci_id."""
    return struct.pack("<IHHHH", 0xffffff, vendor, device, 0xffff, 0xffff)


print("=== the list is read out of the plugin's own tables ===")
blob = (b"\x01" * 8 + row(0x8086, 0x10fb) + row(0x8086, 0x1521) + bytes(12)
        + b"\x07" * 4 + row(0x4800, 0x1234) + b"\x07" * 12)
check(gen.table_ids(blob) == [(0x8086, 0x10fb), (0x8086, 0x1521)],
      f"a run closed by zeros is a table, and a row that is not closed is "
      f"not: {gen.table_ids(blob)}")
check(gen.entry(blob, 8) == (0x8086, 0x10fb) and gen.entry(blob, 0) is None
      and gen.entry(blob, -12) is None and gen.entry(blob, len(blob)) is None,
      "a row is read where there is one, and nowhere else")
check(gen.ends(blob, 32) and not gen.ends(blob, 8), "zeros end a table")
with tempfile.TemporaryDirectory() as tmp:
    so = os.path.join(tmp, "p.so")
    with open(so, "wb") as f:
        f.write(blob + row(0x15b3, 0x1003) + row(0x15b3, 0x1004) + bytes(12))
    out = io.StringIO()
    with contextlib.redirect_stdout(out):
        rc = gen.main(["x", so])
    check(rc == 0 and out.getvalue().splitlines()[-4:]
          == ["15b3:1003", "15b3:1004", "8086:10fb", "8086:1521"], "and written one a line, the "
          "ConnectX-3 with them: DPDK drives it through mlx4_core (#765)")
    with contextlib.redirect_stderr(io.StringIO()):
        check(gen.main(["x"]) == 2, "with no plugin named, it says how")

print("=== the list that ships ===")
ids = tune.dpdk_ids(LIST)
for card, want, what in (((0x14e4, 0x1657), False, "BCM5719, tg3: DL360 Gen9 onboard"),
                         ((0x14e4, 0x168e), False, "BCM57810, bnx2x"),
                         ((0x10ec, 0x8139), False, "rtl8139, the lab's card"),
                         ((0x15b3, 0x1003), True, "ConnectX-3, mlx4 (#765)"),
                         ((0x15b3, 0x1007), True, "ConnectX-3 Pro, mlx4"),
                         ((0x15b3, 0x1017), True, "ConnectX-5, mlx5"),
                         ((0x14e4, 0x16d7), True, "BCM57414, bnxt"),
                         ((0x8086, 0x10fb), True, "X520"),
                         ((0x8086, 0x1521), True, "i350"),
                         ((0x8086, 0x1572), True, "X710"),
                         ((0x1af4, 0x1000), True, "virtio"),
                         ((0x1af4, 0x1041), True, "virtio 1.0")):
    check((card in ids) is want, f"{what}: {'' if want else 'no '}DPDK driver")
check(all(c in ids for c in tune.RING_IDS),
      "every card whose rings the tuner knows is in it")
check(tune.dpdk_ids("/nonexistent") is None, "no list is not known, not none")
with tempfile.TemporaryDirectory() as tmp:
    p = os.path.join(tmp, "l")
    with open(p, "w") as f:
        f.write("# nothing\n")
    check(tune.dpdk_ids(p) is None, "and so is an empty one")
    with open(p, "w") as f:
        f.write("zz:1\n")
    check(tune.dpdk_ids(p) is None, "and one that is not a list")


class Topo:
    """The two readings without_dpdk() makes, by netdev."""

    def __init__(self, cards):
        self.cards = cards

    def pci_nics(self):
        """Every card with an address."""
        return list(self.cards)

    def nic_driver(self, _pci):
        """No card here is one DPDK works through the kernel for."""
        return None

    def steered(self, _pci):
        """And none asks anything of the boot."""
        return True

    def nic_pci(self, name):
        """The card's address, or None for one that is not PCI."""
        return name if name in self.cards else None

    def pci_ids(self, pci):
        """The card's vendor and device."""
        return self.cards[pci]


topo = Topo({"eno1": (0x14e4, 0x1657), "ens2f0": (0x8086, 0x10fb),
             "odd": (None, None)})
check(tune.without_dpdk(topo, ["eno1", "ens2f0", "odd", "veth0"], ids)
      == ["eno1"], "only a card known to have none is said to have none")
check(tune.without_dpdk(topo, ["eno1"], None) == [],
      "and with no list, no card is")

print("=== what the VTY reads and says ===")
with tempfile.TemporaryDirectory() as tmp:
    rec = os.path.join(tmp, "hot-cards")
    with open(rec, "w") as f:
        f.write("eno2 0000:02:00.1 xdp-eno2 kernel\n"
                "ens20 0000:00:14.0 xdp-ens20\n")
    check(prismash.kernel_cards(rec) == {"xdp-eno2": "eno2"},
          "the record says which cards are the kernel's for good")
    check(prismash.kernel_cards(rec + "x") == {}, "and no record is no card")
    notes = prismash.hot_card_notes(["eno2", "ens20"], rec)
    joined = " ".join(notes)
    check("ens20: added to the running box" in joined
          and "eno2" not in joined,
          f"a restart is offered to the card it would move, only: {notes}")
    check(all(len(l) <= 79 for l in notes), "inside a 79-column console")
    check(prismash.hot_card_notes(["ens3"], rec) == [],
          "and nothing about a card on DPDK")
    for v, d, want in (("0x14e4", "0x1657", False), ("0x8086", "0x10fb", True)):
        for n, t in (("vendor", v), ("device", d)):
            with open(os.path.join(tmp, n), "w") as f:
                f.write(t + "\n")
        check(prismash.dpdk_has_driver(tmp, LIST) is want,
              f"{v}:{d} has {'a' if want else 'no'} DPDK driver")
    check(prismash.dpdk_has_driver(tmp, tmp + "/none") is None
          and prismash.dpdk_has_driver(tmp + "/none", LIST) is None,
          "and a list or a card that cannot be read is not a no")

print("=== a card DPDK could not start, and one nothing drives (#757) ===")
with tempfile.TemporaryDirectory() as tmp:
    rec = os.path.join(tmp, "hot-cards")
    with open(rec, "w") as f:
        f.write("eno1 0000:02:00.0 xdp-eno1 kernel refused\n"
                "eno2 0000:02:00.1 xdp-eno2 kernel\nens20 0 xdp-ens20\n")
    check(prismash.refused_cards(rec) == {"eno1"}
          and set(prismash.kernel_cards(rec).values()) == {"eno1", "eno2"}
          and prismash.refused_cards(rec + "x") == set(),
          "the record says which one DPDK could not start")
    pci = os.path.join(tmp, "pci")

    def dev(name, cls, driver=None, link="driver"):
        """A PCI device in a stand-in sysfs."""
        at = os.path.join(pci, name)
        os.makedirs(at)
        for n, t in (("class", cls), ("vendor", "0x1234"), ("device", "0x5678")):
            with open(os.path.join(at, n), "w") as f:
                f.write(t + "\n")
        if driver:
            os.symlink("/x/" + driver, os.path.join(at, link))
    dev("0000:01:00.0", "0x020000", "tg3")
    dev("0000:01:00.1", "0x020000", "vfio-pci")
    dev("0000:01:00.2", "0x020000")
    dev("0000:01:00.3", "0x030000")
    dev("0000:01:00.4", "0x020000", "../0000:01:00.0", "physfn")
    check(prismash.driverless_cards(pci) == ["0000:01:00.2 (1234:5678)"]
          and prismash.driverless_cards(pci + "x") == [],
          f"only the card nothing drives: {prismash.driverless_cards(pci)}")
    root = os.path.join(tmp, "root")
    for path, text in (("usr/share/prisma-routing/VERSION", "0.163.1 (abc1234)\n"),
                       ("var/lib/prisma-routing/dpdk-refused",
                        "0000:02:00.0 0.163.1\n0000:02:00.1 0.163.0\nx 0.163.1\n")):
        os.makedirs(os.path.dirname(os.path.join(root, path)), exist_ok=True)
        with open(os.path.join(root, path), "w") as f:
            f.write(text)
    # VERSION has the build after the release, which the DL360 showed.
    check(tune.dpdk_refused(root) == {"0000:02:00.0"},
          f"a refusal is good for its release only: {tune.dpdk_refused(root)}")
    check(tune.dpdk_refused(root + "x") == set(), "and no record is none")
x520 = Topo({"0000:04:00.0": (0x8086, 0x10fb)})
check(tune.without_dpdk(x520, ["0000:04:00.0"], ids, {"0000:04:00.0"})
      == ["0000:04:00.0"] and not tune.without_dpdk(x520, ["0000:04:00.0"], ids),
      "a card in the list that DPDK could not start is Linux's too")
said = prismash.card_warnings(["eno1", "eno2", "eno3"], {"eno1", "eno2", "eno3"},
                              {"eno1", "eno2", "eno3"}, (), {"eno1"},
                              ["0000:01:00.2 (1234:5678)"])
check(len(said) == 3 and "eno2, eno3: NOT LOADED BY DPDK, which has no driver "
      "for them. They have" in said[0]
      and "eno1: NOT LOADED BY DPDK, which could not start it. It has" in said[1]
      and "0000:01:00.2 (1234:5678): NOT IN THE DATAPLANE" in said[2],
      f"each reason on its own, and in the right number: {said}")
check(len(prismash.card_warnings([], None, set(), (), (), ["a"])) == 1,
      "a card nothing drives is said with the dataplane down too")

_yaml = open(os.path.join(REPO, "appliance", "compose.yaml")).read()
_inst = open(os.path.join(REPO, "appliance", "install.sh")).read()
check("- /usr/share/prisma-routing:/usr/share/prisma-routing:ro" in _yaml
      and tune.DPDK_IDS_FILE == prismash.DPDK_IDS
      == "/usr/share/prisma-routing/dpdk-pci-ids"
      and '"$DESTDIR/usr/share/prisma-routing/dpdk-pci-ids"' in _inst,
      "the list is where install.sh puts it and the management container "
      "can read it")

print("=== a card's Linux end before its VLANs' (#756) ===")
import random                                                     # noqa: E402
names = ["ens16.7", "ens16", "bond0.100", "loop0", "bond0", "ens16.700"]
for _ in range(20):
    random.shuffle(names)
    order = prismash.pair_order(names)
    if order != ["bond0", "ens16", "loop0", "bond0.100", "ens16.7",
                 "ens16.700"]:
        break
check(order == ["bond0", "ens16", "loop0", "bond0.100", "ens16.7",
                "ens16.700"],
      f"parents first, whatever order they came in: {order}")
check('for ifname in pair_order(d["lcp_set"])' in
      open(os.path.join(REPO, "src", "prismash", "prismash.py")).read(),
      "and the apply uses it")

print("=== the warning ===")
cards = ["eno1", "eno2", "eno3", "ens2f0"]
said = prismash.card_warnings(cards, {"eno2", "ens2f0", "local0"}, {"eno2"},
                              {"eno1"})
check(len(said) == 2, f"two boxes in one, two warnings: {said}")
check(said[0].startswith("WARNING: eno2: NOT LOADED BY DPDK")
      and "no DPDK switching capacity" in said[0],
      "a card on the kernel's driver has no DPDK switching capacity")
check(said[1].startswith("WARNING: eno3: NOT IN THE DATAPLANE (VPP)")
      and "switches and routes nothing" in said[1],
      "a card the dataplane does not hold switches nothing")
check("eno1" not in " ".join(said) and "ens2f0" not in " ".join(said),
      "the management card and a card on DPDK are not warned about")
check(prismash.card_warnings(cards, None, {"eno2"}) == [],
      "a dataplane that could not be asked is not a card left out")
check(prismash.card_warnings(["ens2f0"], {"ens2f0"}, set()) == [],
      "and a box with nothing to say says nothing")


class Box:
    """The four readings say_card_warnings() makes."""

    def __init__(self, named=""):
        self.named = named

    def host_nics(self):
        """The cards Linux lists."""
        return [{"name": "eno1"}, {"name": "eno2"}]

    def dataplane_names(self):
        """What the dataplane holds."""
        return {"local0"}

    def read_dataplane_if(self):
        """The override."""
        return self.named

    def reserved_for_linux(self):
        """The management card."""
        return "eno1"

    PCI_DEVICES = "/nonexistent"


def warned(box, *args):
    """What it prints."""
    out = io.StringIO()
    with contextlib.redirect_stdout(out):
        prismash.Shell.say_card_warnings(box, *args)
    return out.getvalue()


text = warned(Box())
check("eno2: NOT IN THE DATAPLANE" in text and "eno1" not in text,
      f"asked of the box, the reserved card left out: {text!r}")
check(all(len(l) <= 79 for l in text.splitlines()), "inside 79 columns")
check(warned(Box("eno1")).count("NOT IN") == 1
      and "eno1: NOT IN" in warned(Box("eno1")),
      "with a card named, that one is the only one expected")
check(warned(Box(), {"eno2"}) == "", "and the caller's reading is used")

print("=== the pairs' TAPs do not keep the workers awake (#757) ===")


class Cli:
    """A dataplane that records what it is told."""

    def __init__(self):
        self.said = []

    def run(self, cmd):
        """Every command is accepted."""
        self.said.append(cmd)
        return 0, ""


class Quiet:
    """What quiet_taps() reads of a box."""

    def __init__(self, dpdk=()):
        self.dp, self.dpdk = Cli(), list(dpdk)

    def claimed_at_boot(self):
        """The cards on DPDK."""
        return self.dpdk

    def device_lcp_taps(self):
        """The pairs' TAPs."""
        return {"tap4097", "tap4096", "tap4096.100"}


with tempfile.TemporaryDirectory() as tmp:
    was, prismash.HOT_CARDS = prismash.HOT_CARDS, os.path.join(tmp, "h")
    q = Quiet()
    check(prismash.Shell.quiet_taps(q) == [] and not q.dp.said,
          "a box with no card on the kernel's driver is left as it is")
    with open(prismash.HOT_CARDS, "w") as f:
        f.write("eno1 0000:02:00.0 xdp-eno1 kernel\n")
    check(prismash.Shell.quiet_taps(q) == ["tap4096", "tap4097"]
          and q.dp.said == ["set interface rx-mode tap4096 interrupt",
                            "set interface rx-mode tap4097 interrupt"],
          f"with no card on DPDK the TAPs wait for traffic: {q.dp.said}")
    q = Quiet(["ens2f0"])
    check(prismash.Shell.quiet_taps(q) == [] and not q.dp.said,
          "beside a card on DPDK, which polls anyway, nothing changes")
    prismash.HOT_CARDS = was

print()
print("ALL TESTS PASSED" if not FAILURES else f"{FAILURES} FAILURES")
sys.exit(1 if FAILURES else 0)
