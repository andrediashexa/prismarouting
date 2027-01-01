"""
What ring a card takes (#723): the descriptors per queue that `system
hardware rx-ring` and `tx-ring` may name, by the card the dataplane claims.

WHY A TABLE AND NOT THE DRIVER. `show hardware-interfaces detail` prints the
card's limits ("desc 1024 (min 64 max 8192 align 8)") and is NOT mp-safe: VPP
stops every worker for as long as it runs, and on the first production box
one call cost about 190,000 packets. So the limits are kept here, keyed on
what survives the bind to the dataplane - the PCI vendor and device ID, which
sysfs keeps whichever driver holds the card - and every figure names where it
was read.

WHAT THE LIMITS ARE, read from DPDK 25.03's own sources on 2026-12-24 (an
earlier answer of mine said i40e took 4096 and mlx5 65535; both were from
memory and both were wrong, which is why every row below says where it is
from):

  ixgbe   64 to 8192, a multiple of 8
          drivers/net/intel/ixgbe/ixgbe_rxtx.h: IXGBE_MIN_RING_DESC 64,
          IXGBE_MAX_RING_DESC 8192; IXGBE_RXD_ALIGN is IXGBE_ALIGN 128 over
          the 16-byte advanced descriptor, which is 8. The first production
          box (82599, 8086:154d) prints exactly this.
  i40e    64 to 8160, a multiple of 32
          drivers/net/intel/i40e/i40e_rxtx.h: I40E_MIN_RING_DESC 64,
          I40E_MAX_RING_DESC 8160, I40E_ALIGN_RING_DESC 32.
  mlx5    a power of two, the maximum is the card's
          drivers/net/mlx5/mlx5_ethdev.c: rx_desc_lim.nb_max and
          tx_desc_lim.nb_max are `1 << log_max_wq_sz`, a figure the firmware
          reports when the dataplane starts. No number here is true of every
          ConnectX, so none is written down; the dataplane says it at start.

A CARD THIS TABLE DOES NOT KNOW is not guessed at. The figure that every
family above takes is a power of two from 64 to 4096, and that is what is
accepted for a card that cannot be identified, said as such.

Pure: the Shell reads sysfs and startup.conf, this decides.
"""
import os
import re

#: The descriptors per queue the dataplane uses when nothing is set.
DEFAULT = 1024

#: What the tuner writes for a box whose every DPDK card is a ConnectX-3 and
#: whose workers are 2 to 4 (#29); appliance/prisma-routing-tune's
#: MLX4_RX_DESC and MLX4_TX_DESC, held equal by test/test_cardrings.py.
MLX4 = {"rx-ring": 4096, "tx-ring": 2048}


def unset(which, cards):
    """The words for a ring nobody set, `which` being "rx-ring" or "tx-ring",
    on these `cards` (installed())."""
    if cards and all(c["vendor"] == 0x15b3 and c["device"] is not None
                     and 0x1002 <= c["device"] <= 0x1010 for c in cards):
        return f"the box's {MLX4[which]}, for a ConnectX-3 with 2 to 4 workers"
    return f"the driver's {DEFAULT}"


#: What a ring may be, by driver family. "max" None is "the card says".
FAMILIES = {
    "ixgbe": {"min": 64, "max": 8192, "multiple": 8, "power_of_two": False},
    "i40e": {"min": 64, "max": 8160, "multiple": 32, "power_of_two": False},
    "mlx5": {"min": 64, "max": None, "multiple": 1, "power_of_two": True},
}

#: Taken by every family above, and so by a card that is not identified.
SAFE = {"min": 64, "max": 4096, "multiple": 1, "power_of_two": True}

#: PCI vendor and device IDs by family, from each driver's own ID table in
#: DPDK 25.03 (pci_id_ixgbe_map, pci_id_i40e_map, and the mlx5 PCI table), the
#: physical functions only: a virtual function is a different driver.
INTEL = 0x8086
MELLANOX = 0x15b3
_IXGBE = (0x10b6, 0x10c6, 0x10c7, 0x10c8, 0x10db, 0x10dd, 0x10e1, 0x10ec,
          0x10f1, 0x10f4, 0x10f7, 0x10f8, 0x10f9, 0x10fb, 0x10fc, 0x1507,
          0x1508, 0x150b, 0x1514, 0x1517, 0x151c, 0x1528, 0x1529, 0x152a,
          0x154a, 0x154d, 0x154f, 0x1557, 0x1558, 0x1560, 0x1563, 0x15aa,
          0x15ab, 0x15ac, 0x15ad, 0x15ae, 0x15b0, 0x15c2, 0x15c3, 0x15c4,
          0x15c6, 0x15c7, 0x15c8, 0x15ca, 0x15cc, 0x15ce, 0x15d1, 0x15e4,
          0x15e5, 0x57ae, 0x57af, 0x57b0, 0x57b1, 0x57b2)
_I40E = (0x0cf8, 0x0d58, 0x0dd2, 0x0dda, 0x101f, 0x104e, 0x104f, 0x1572,
         0x1574, 0x1580, 0x1581, 0x1583, 0x1584, 0x1585, 0x1586, 0x1587,
         0x1588, 0x1589, 0x158a, 0x158b, 0x15ff, 0x37ce, 0x37cf, 0x37d0,
         0x37d1, 0x37d2, 0x37d3)
# ConnectX-4, 4 Lx, 5, 5 Ex, 6, 6 Dx, 6 Lx, 7, 8 and the BlueField 1 to 3.
_MLX5 = (0x1013, 0x1015, 0x1017, 0x1019, 0x101b, 0x101d, 0x101f, 0x1021,
         0x1023, 0xa2d2, 0xa2d6, 0xa2dc)

IDS = {}
for _d in _IXGBE:
    IDS[(INTEL, _d)] = "ixgbe"
for _d in _I40E:
    IDS[(INTEL, _d)] = "i40e"
for _d in _MLX5:
    IDS[(MELLANOX, _d)] = "mlx5"

#: Where `show system hardware` finds the card's limits, set by the Shell: a
#: callable returning installed()'s answer. None is a box nobody asked.
PROVIDER = None


def family(vendor, device):
    """The driver family of a PCI vendor and device ID, or None."""
    return IDS.get((vendor, device))


def hex_id(text):
    """A sysfs `vendor` or `device` file ("0x8086\\n") as an int, or None."""
    try:
        return int((text or "").strip(), 16)
    except ValueError:
        return None


def installed(pci_dir, conf_text):
    """
    The cards the dataplane's startup.conf names (`dev 0000:3b:00.0`):
    [{"pci", "vendor", "device", "family"}], in the order named. A card whose
    vendor or device sysfs cannot give has family None, which is "not known",
    not an error.
    """
    out = []
    for pci in re.findall(r"^\s*dev\s+(0000:[0-9a-fA-F:.]+)", conf_text or "",
                          re.M):
        ids = []
        for name in ("vendor", "device"):
            try:
                with open(os.path.join(pci_dir, pci, name)) as f:
                    ids.append(hex_id(f.read()))
            except OSError:
                ids.append(None)
        fam = family(ids[0], ids[1]) if None not in ids else None
        out.append({"pci": pci, "vendor": ids[0], "device": ids[1],
                    "family": fam})
    return out


def combined(cards):
    """
    What a ring may be on EVERY card named, since one setting reaches them all:
    {"limits", "families", "known"}. The strictest of each bound; a card that
    is not known makes the answer SAFE, and "known" False. No card at all is
    the same: a box the dataplane has not claimed a card on yet.
    """
    if not cards or any(c["family"] is None for c in cards):
        return {"limits": dict(SAFE), "families": [], "known": False}
    fams = sorted({c["family"] for c in cards})
    lim = [FAMILIES[f] for f in fams]
    maxes = [x["max"] for x in lim if x["max"] is not None]
    multiple = 1
    for x in lim:
        multiple = multiple * x["multiple"] // _gcd(multiple, x["multiple"])
    return {"limits": {"min": max(x["min"] for x in lim),
                       "max": min(maxes) if maxes else None,
                       "multiple": multiple,
                       "power_of_two": any(x["power_of_two"] for x in lim)},
            "families": fams, "known": True}


def _gcd(a, b):
    while b:
        a, b = b, a % b
    return a


def describe(lim):
    """The rule in a few words: `64 to 8192, a multiple of 8`."""
    top = f"{lim['min']} to {lim['max']}" if lim["max"] is not None \
        else f"{lim['min']} up"
    if lim["power_of_two"]:
        top += ", a power of two"
        if lim["max"] is None:
            top += " (the card says how far)"
    elif lim["multiple"] > 1:
        top += f", a multiple of {lim['multiple']}"
    return top


def error(n, lim):
    """Why `n` is not a ring `lim` allows, or None."""
    if n < lim["min"] or (lim["max"] is not None and n > lim["max"]):
        return f"outside {describe(lim)}"
    if lim["power_of_two"] and n & (n - 1):
        return f"not a power of two: {describe(lim)}"
    if n % lim["multiple"]:
        return f"not a multiple of {lim['multiple']}: {describe(lim)}"
    return None


def current():
    """combined() of the cards the Shell can see, or of none when nobody set
    the PROVIDER (a file being read, a test)."""
    return PROVIDER() if PROVIDER else combined([])
