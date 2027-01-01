#!/usr/bin/env python3
"""
What ring a card takes (#723): the table of descriptor limits by PCI ID, the
rule that a figure is checked against every card the dataplane claims, and
the one thing that keeps the VTY's table and the tuner's from drifting - this
file, which fails the day the two differ.

Every limit here was read from DPDK 25.03's sources on 2026-12-24; the first
production box's own `show hardware-interfaces` agrees for its 82599 (8086:154d,
"desc 1024 (min 64 max 8192 align 8)"), which is the one figure measured
rather than read.
"""
import importlib.machinery
import importlib.util
import os
import sys
import tempfile

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
sys.path.insert(0, os.path.join(ROOT, "src", "prismash"))
import cardrings as C  # noqa: E402

fail = 0


def check(cond, msg):
    global fail
    if not cond:
        fail += 1
        print(f"  FAIL: {msg}")
    else:
        print(f"  [ ok ] {msg}")


def sysfs(root, cards):
    """A sysfs with each (pci, vendor, device); a None leaves the file out."""
    for pci, vendor, device in cards:
        d = os.path.join(root, pci)
        os.makedirs(d, exist_ok=True)
        for name, v in (("vendor", vendor), ("device", device)):
            if v is not None:
                with open(os.path.join(d, name), "w") as f:
                    f.write(f"0x{v:04x}\n")


def conf(*pcis):
    return "dpdk {\n" + "".join(
        f"  dev {p} {{\n    name eth{i}\n  }}\n" for i, p in enumerate(pcis)
    ) + "  dev default {\n    num-rx-queues 4\n  }\n}\n"


print("=== the families, as DPDK 25.03 has them ===")
check(C.FAMILIES["ixgbe"] == {"min": 64, "max": 8192, "multiple": 8,
                              "power_of_two": False},
      "ixgbe: 64 to 8192, a multiple of 8")
check(C.FAMILIES["i40e"] == {"min": 64, "max": 8160, "multiple": 32,
                             "power_of_two": False},
      "i40e: 64 to 8160, a multiple of 32 - NOT 4096, which was a guess")
check(C.FAMILIES["mlx5"]["max"] is None and C.FAMILIES["mlx5"]["power_of_two"],
      "mlx5: a power of two, and no maximum written down: the card says it")
check(C.family(0x8086, 0x154d) == "ixgbe",
      "8086:154d, the first production box's 82599, is ixgbe")
check(C.family(0x8086, 0x1572) == "i40e" and C.family(0x15b3, 0x1017) == "mlx5",
      "8086:1572 (X710) is i40e and 15b3:1017 (ConnectX-5) is mlx5")
check(C.family(0x1af4, 0x1000) is None and C.family(0x8086, 0x10ed) is None,
      "a virtio card, and the ixgbe VIRTUAL function, are not known")
check(all(0x0000 <= d <= 0xffff for (_, d) in C.IDS),
      "every ID is a 16-bit figure")

print("\n=== describe() and error() ===")
ix, i4, mx = C.FAMILIES["ixgbe"], C.FAMILIES["i40e"], C.FAMILIES["mlx5"]
check(C.describe(ix) == "64 to 8192, a multiple of 8", f"{C.describe(ix)!r}")
check(C.describe(i4) == "64 to 8160, a multiple of 32", f"{C.describe(i4)!r}")
check(C.describe(mx) == "64 up, a power of two (the card says how far)",
      f"{C.describe(mx)!r}")
check(C.describe(C.SAFE) == "64 to 4096, a power of two",
      f"{C.describe(C.SAFE)!r}")
for n, lim, ok in ((2048, ix, True), (4104, ix, True), (8192, ix, True),
                   (4100, ix, False), (63, ix, False), (8200, ix, False),
                   (4104, i4, False), (8160, i4, True), (8192, i4, False),
                   (3000, mx, False), (32768, mx, True), (4096, C.SAFE, True),
                   (8192, C.SAFE, False), (1000, C.SAFE, False)):
    check((C.error(n, lim) is None) is ok,
          f"{n} on {C.describe(lim)}: {'taken' if ok else C.error(n, lim)}")

print("\n=== installed(): the cards startup.conf names, by what sysfs keeps ===")
with tempfile.TemporaryDirectory() as d:
    sysfs(d, [("0000:3b:00.0", 0x8086, 0x154d),
              ("0000:3b:00.1", 0x8086, 0x1572),
              ("0000:5e:00.0", 0x1af4, 0x1000),
              ("0000:5f:00.0", None, None)])
    got = C.installed(d, conf("0000:3b:00.0", "0000:3b:00.1", "0000:5e:00.0",
                              "0000:5f:00.0", "0000:99:00.0"))
    check([c["family"] for c in got] == ["ixgbe", "i40e", None, None, None],
          f"ixgbe, i40e, then three not known: {[c['family'] for c in got]}")
    check([c["pci"] for c in got][-1] == "0000:99:00.0"
          and got[-1]["vendor"] is None,
          "a card sysfs has no entry for is named, with no IDs, not dropped")
    check(C.installed(d, "dpdk {\n  dev default {\n  }\n}\n") == []
          and C.installed(d, "") == [] and C.installed(d, None) == [],
          "`dev default` is no card, and an empty or missing file is no cards")
    check(C.hex_id("0x8086\n") == 0x8086 and C.hex_id("") is None
          and C.hex_id("zz") is None and C.hex_id(None) is None,
          "hex_id: a sysfs ID, and None for anything that is not one")

print("\n=== combined(): one setting reaches every card ===")
one = C.combined([{"family": "ixgbe"}])
check(one["known"] and one["families"] == ["ixgbe"]
      and one["limits"] == ix, "one ixgbe card: ixgbe's own limits")
two = C.combined([{"family": "ixgbe"}, {"family": "i40e"}])
check(two["limits"] == {"min": 64, "max": 8160, "multiple": 32,
                        "power_of_two": False}
      and two["families"] == ["i40e", "ixgbe"],
      f"ixgbe beside i40e: the strictest of each bound: {two['limits']}")
three = C.combined([{"family": "ixgbe"}, {"family": "mlx5"}])
check(three["limits"] == {"min": 64, "max": 8192, "multiple": 8,
                          "power_of_two": True},
      f"ixgbe beside mlx5: a power of two, 8192 at most: {three['limits']}")
unk = C.combined([{"family": "ixgbe"}, {"family": None}])
check(not unk["known"] and unk["limits"] == C.SAFE and unk["families"] == [],
      "one card not known makes it the figure every family takes")
check(C.combined([]) == {"limits": C.SAFE, "families": [], "known": False},
      "no card named yet is the same")
check(C._gcd(8, 32) == 8 and C._gcd(8, 1) == 1 and C._gcd(12, 18) == 6,
      "_gcd")

print("\n=== current(): what config asks, with and without a Shell ===")
saved = C.PROVIDER
try:
    C.PROVIDER = None
    check(C.current()["limits"] == C.SAFE and not C.current()["known"],
          "nobody set the provider: what every card takes")
    C.PROVIDER = lambda: C.combined([{"family": "i40e"}])
    check(C.current()["limits"] == i4, "the provider is asked")
finally:
    C.PROVIDER = saved

print("\n=== the tuner carries the same table, and says the same words ===")
loader = importlib.machinery.SourceFileLoader(
    "tune", os.path.join(ROOT, "appliance", "prisma-routing-tune"))
spec = importlib.util.spec_from_loader("tune", loader)
tune = importlib.util.module_from_spec(spec)
loader.exec_module(tune)
check(tune.RING_FAMILIES == C.FAMILIES,
      "the tuner's families are cardrings.FAMILIES")
check((tune.MLX4_RX_DESC, tune.MLX4_TX_DESC)
      == (C.MLX4["rx-ring"], C.MLX4["tx-ring"]),
      "#29: the ConnectX-3's rings the tuner writes are the ones the VTY says")
_cx3, _x520 = ({"vendor": 0x15b3, "device": 0x1003},
               {"vendor": 0x8086, "device": 0x10fb})
check(C.unset("rx-ring", [_cx3]).startswith("the box's 4096")
      and C.unset("tx-ring", [_cx3, _cx3]).startswith("the box's 2048"),
      "#29: a ring nobody set on a ConnectX-3 is the box's figure")
check({C.unset("rx-ring", c) for c in (
          [], [_cx3, _x520], [_x520], [{"vendor": None, "device": None}])}
      == {"the driver's 1024"},
      "#29: and the driver's on any other, on both kinds together, on none")
check(len("  RX ring              " + C.unset("rx-ring", [_cx3])) <= 79,
      "#29: in 79 columns")
check(tune.RING_IDS == C.IDS,
      "and its PCI IDs are cardrings.IDS: edit one, edit the other")
for fam, lim in C.FAMILIES.items():
    # The phrase is the same but for the mlx5 parenthesis, which the VTY adds.
    check(C.describe(lim).split(" (")[0] == tune.ring_rule(lim),
          f"{fam}: {tune.ring_rule(lim)!r} in both")
check(tune.ring_refusal(4104, "i40e") == "i40e takes 64 to 8160, a multiple of 32"
      and tune.ring_refusal(4104, "ixgbe") is None
      and tune.ring_refusal(3000, "mlx5") == "mlx5 takes 64 up, a power of two"
      and tune.ring_refusal(1000, None) is None,
      "ring_refusal: refuses what a known family does not take, and only that")

print()
print("ALL TESTS PASSED" if not fail else f"{fail} FAILURES")
sys.exit(1 if fail else 0)
