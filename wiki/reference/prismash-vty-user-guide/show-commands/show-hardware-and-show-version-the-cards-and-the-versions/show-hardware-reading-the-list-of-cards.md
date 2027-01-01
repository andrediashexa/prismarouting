# show hardware: reading the list of cards

This page shows how to read the list of network cards in `show hardware`. Use it on a freshly installed box, to choose which card to hand to the dataplane, or when the dataplane has no interface at all.


:::info
**In short:** each card comes with its name, PCI address, current driver, link and speed. Below it come the MAC and what happens to the driver when the card is handed to the dataplane. The first line of the screen says which cards the dataplane already has, because those disappear from Linux's list.

:::

# Why this screen exists

`show interface` answers for the **dataplane** (the part of the box that forwards packets). On a freshly installed box, the dataplane has not been given any card yet. So that screen comes back empty, exactly when you need to see which cards exist to pick one.

`show hardware` answers a different question: **which physical cards Linux sees on this box**, with just enough to decide.

# Example

```
  Interface     PCI            Driver           Link           Speed
  eno1          0000:03:00.0   ixgbe            up             1000Mb/s
    3c:ec:ef:1a:2b:3c  ixgbe, a kernel driver
      DPDK cannot take the card through it as it is; when this card is given to
      the dataplane the box moves it to vfio-pci
    *** carries the DEFAULT ROUTE ***
  ens1f0        0000:5e:00.0   ixgbe            down           -
    b4:96:91:0d:1e:2f  ixgbe, a kernel driver
      DPDK cannot take the card through it as it is; when this card is given to
      the dataplane the box moves it to vfio-pci
```

Above the list comes a line about what the dataplane already has. Below it come the card count and **what the box will do with each card** (see [the default route and the cards the dataplane takes](/s/wiki-en/doc/show-hardware-the-default-route-and-the-cards-the-dataplane-takes-HuFYNEdUh5)).

# The columns

| Column | What it is |
|--------|------------|
| `Interface` | The name Linux gives the card |
| `PCI`  | The PCI address, which is how the dataplane claims the device |
| `Driver` | The driver that holds the card **right now** |
| `Link` | The link, as the kernel reports it |
| `Speed` | The speed, when the kernel reports it; `-` when the link is down and there is no speed to report |

**The** `**Link**` **column is wide** because the values the kernel writes there are not only `up` and `down`. When the state cannot be read, it becomes `unknown`, and there are also `lowerlayerdown`, `notpresent`, `dormant` and `testing`. In old versions the column was exactly as wide as `up`, and with a longer state the state and the speed came out stuck together (`unknown-`, `unknown1000Mb/s`).

# The lines below each card

* The **MAC**, whole on a single line: this is what you compare with the port label or with the DHCP reservation.
* The driver that holds the card.
* What happens to that driver when the card is handed to the dataplane.

**Why the last line matters.** Every freshly installed box has all its cards on kernel drivers. Saying only *"DPDK does not take a card through this driver"* is true, but it reads as *"this card is no good"*, even more so on a VM with a single card. Saying **which driver the box moves the card to** turns a dead end into a step.

**DPDK** is the fast mode in which the dataplane talks straight to the card, without going through the kernel. For that, the card must be on a driver DPDK can use.

# The driver verdict

There are three verdicts, and two of them come with a second line that says what the box will do:

| Verdict | What it means | Second line |
|---------|---------------|-------------|
| `<driver>, a kernel driver` | The card is on the kernel driver (`ixgbe`, `i40e`, `virtio-pci`, …) | `DPDK cannot take the card through it as it is; when this card is given to the dataplane the box moves it to <DPDK driver>` |
| `<driver> is a driver DPDK can use` | The card is already prepared for the dataplane: `vfio-pci`, `uio_pci_generic` or `igb_uio` | None: there is nothing to move |
| `no driver is bound to it at all` | No driver holds the device | `DPDK needs a driver bound to the card; when this card is given to the dataplane the box moves it to <DPDK driver>` |

```
  Interface     PCI            Driver           Link           Speed
  eno1          0000:03:00.0   ixgbe            up             1000Mb/s
    3c:ec:ef:1a:2b:3c  ixgbe, a kernel driver
      DPDK cannot take the card through it as it is; when this card is given to
      the dataplane the box moves it to vfio-pci
    *** carries the DEFAULT ROUTE ***
  ens1f0        0000:5e:00.0   vfio-pci         up             10000Mb/s
    b4:96:91:0d:1e:2f  vfio-pci is a driver DPDK can use
  ens1f1        0000:5e:00.1   (none)           down           -
    b4:96:91:0d:1e:30  no driver is bound to it at all
      DPDK needs a driver bound to the card; when this card is given to the
      dataplane the box moves it to vfio-pci
```

* **The DPDK driver name is this box's own**, not a generic name. On a box with IOMMU on, it shows `vfio-pci`; on one without IOMMU, `uio_pci_generic`. The screen does not work this choice out again: it asks the part that really makes it when the card is handed over. That way the screen never promises one driver while the handover uses another.
* `**(none)**` **in the** `**Driver**` **column** is a normal state, not a fault. It happens with a card that was with the dataplane and was given back, and with one the kernel could not claim.
* **Mellanox's** `**mlx5**` **is the exception:** it is a bifurcated driver, and the dataplane works with it without changing drivers.

# The first line: what the dataplane already has

It always comes, before the list. A card the **dataplane has already taken** disappears from Linux's listing: it is no longer there to be listed. Without this line, a card handed to the dataplane and a card that never existed on the box would look the same, and one of those two is a hardware fault.

```
prisma> show hardware
  the dataplane holds enp2s0. A NIC VPP owns is no longer listed by Linux, so
  it is not in the list below.
```

When the dataplane has no interface at all, the line is the **same diagnosis** that `show interface` and the boot self-test give, read from the same sources. Two diagnoses of the same fact that disagree with each other are worse than one.

## When the list comes back empty

A box where Linux sees no PCI card at all gets a sentence, not an empty table. The sentence tells apart three cases that look the same in a table:

| Case | What the sentence says |
|------|------------------------|
| The dataplane already has all the cards | The line above says which ones |
| The dataplane could not be queried | Where this box writes why the dataplane is silent: on an installed box, `systemctl status prisma-routing-containers` and the log of the dataplane container |
| There is no card anywhere | That there is no card anywhere |

A virtio card in a virtual machine has a PCI address and works: if it does not show up here, it is not in Linux either.

*"There is nothing to show"* and *"there is nothing wrong"* look the same on a screen, and this screen is read on a box that forwards nothing.

# Next step

* [show hardware: the default route and the cards the dataplane takes](/s/wiki-en/doc/show-hardware-the-default-route-and-the-cards-the-dataplane-takes-HuFYNEdUh5)
