# Sizing and requirements

How much machine and how many public addresses your case requires. Read this before buying hardware or settling on the IPv4 block.

# Machine requirements

| Resource | Minimum | Why |
|----------|---------|-----|
| RAM      | **6 GB** (8 GB recommended) | with less, the box boots and does not forward: measured with 4 GB, the dataplane ends up with no card at all |
| CPU      | **SSE4.2** | the VPP binary assumes SSE4.2 and uses AVX when present |
| Network cards | **1**   | one is enough, and the box hands that same card to the dataplane, taking the management address with it; two is the shape of a rack appliance |
| Disk     | **8 GB root, plus the log volume** | the installer never leaves the root with less than 8 GB; the log volume is 30 GB by default and can be smaller (section *Log volume*) |


:::warning
**A CPU without SSE4.2 is not a slow problem, it is a silent problem.** VPP dies with `SIGILL` within milliseconds and, with `Restart=always`, the symptom becomes a restart loop that says nothing about the cause. That is why the boot self-test checks the instruction set **before** looking at VPP.

:::

Measured during validation: with 2 GB the ISO reports `Out of memory: Killed process (vpp)` with VPP holding only **19 MB resident** — it was not the glutton, it was the chosen victim. Installed on disk the consumption drops, because there is no RAM overlay, but the floor for a box that forwards is 6 GB, for the reason in the table above.


:::warning
**Below 6 GB the box does not forward.** On a 4 GB VM it boots in the conservative profile, without hugepages, and the dataplane gets no card at all.

:::

Measured on a VM with 8 cores, after the reboot that applies the tuning:

| RAM | What the box does |
|-----|-------------------|
| 4 GB | boots in the conservative profile, without hugepages: the dataplane gets no card and **forwards nothing** |
| 6 GB | forwards, with a 1 GB heap: about 2.7 million sessions fit |
| 8 GB | forwards, with a 2 GB heap |

Up to version 0.128 a 6 GB VM did not bring VPP up; since 0.129 it does.

# How many network cards

**One card is enough, and that is how most people know this product:** a virtual machine with one virtual card. The dataplane takes the port and the management address goes with it, to the interface the dataplane keeps paired with it on the Linux side. The box stops being reached *beside* the dataplane and starts being reached *through* it, with the same MAC, so nothing on the other end of the cable needs to relearn.

**Two cards is the shape of a rack appliance**, and the difference is not performance: it is where management lives. The box claims every card except the one answered as the management network during installation, and never the last one. With two and a management answer, management sits **beside** the dataplane: restarting the dataplane does not drop your session. With only one, management goes **through** the dataplane, and restarting it — or restarting the box — drops the session along with it; the box becomes reachable again when the dataplane comes up, without anyone typing anything on the console.

| Cards | What the box does | What you pay |
|-------|-------------------|--------------|
| 1     | hands the card to the dataplane and takes the management address to the pair | restarting the dataplane drops the management session until it comes back |
| 2 or more, with management answered during installation | keeps all except the management one | nothing      |
| 2 or more, with management `none` | keeps all of them; the management address, if any, goes to the pair of the card that carried it | the same as the single-card box |

## Card added with the box running

A card put into the machine while the box is running — on a virtual machine, a card added by the hypervisor — forwards **right away**, without restarting anything, if the boot rule would claim it. It comes in with the name Linux gave it, is configured in the VTY like any other, and `show interface` warns that it is in a provisional mode. `system dataplane restart`, in the window you choose, moves that card to the definitive mode: it costs every subscriber's sessions and a few seconds without forwarding, and the screen says so before acting.

## The card must be a PCI device

The dataplane takes the port by its PCI address. An interface that does **not** have a PCI address cannot be handed over: `lo`, a bridge, a bond and a veth do not have one. In that case the box writes `no-pci` in the dataplane file, boots, routes, responds - and forwards nothing. The boot self-test says so instead of letting you find out from the stalled counter.

## The box reads the card before writing its configuration

The boot tuning asks **the card** how many queues it has and what its maximum MTU is, instead of deducing from the processor. Before, it asked for one queue per worker, and on a virtual card, which has **one** queue, that made the device be refused: the box came up owning a card it could not start. The number of queues is corrected from the card.

The MTU is also read and **corrected**. Since 0.152.1 every interface without `mtu` starts at **1500**, the box's default — before it started at VPP's own 9000, and with that `tcp-mss auto` gave 8960 and lowered nothing on a 1500 path. A card that does not accept even the default refuses the device: the port goes into error and forwards nothing. So, when some claimed card has a maximum below 1500, the box makes interfaces start at the **smallest maximum** among the cards it claims. The value applies to all of them: on a box with a 1400 card next to a 9000 one, the 9000 one also starts at 1400, and `mtu <n>` in the interface block raises that port afterwards.

The boot report says what it found, one line per card. On an eight-core machine with a virtual card `enp1s0` with a maximum of 1500:

```
# NIC queues, enp1s0: 1, and this box has 7 worker(s). Capped at 1: only that many workers receive packets, so expect a fraction of the forwarding this CPU could do.
# interfaces start at: 1500, this box's default. 'mtu <n>' under
```

With a card whose maximum is 1400, its line appears and the paragraph starts at the card's maximum:

```
# NIC max MTU, enp1s0: 1400, below the box's default of 1500
```

followed by a paragraph that starts with `# interfaces start at: 1400` and says why that value applies to all cards.

**A box installed before 0.152.1 stays at 9000.** The upgrade writes `mtu 9000` on every interface in the saved configuration that had no `mtu` and leaves the file `/etc/prisma-routing/mtu-9000-kept`; with it, the boot tuning writes no `default-mtu` at all, as before, and the report says:

```
# interfaces start at: VPP's 9000, kept on a box installed before
```

**The limit is stated, not applied silently.** One queue with seven workers means one worker receiving packets, and that is a fraction of the capacity that processor would have — it is sizing information, and hiding the cap would trade a box that does not come up for a slow box with no explanation.

A card with queues to spare gets a short line, and a card that handles the default does **not** get any MTU line:

```
# NIC queues, enp1s0: 8, enough for 7 worker(s)
```

And when the box cannot read the card's queues, it **says so**, because that is exactly the state the defect lived in:

```
# NIC queues, enp1s0: could not be read, so this asks for 7, one per worker. A card with fewer will refuse the device.
```

In that case it goes back to asking for one queue per worker, which is the number that used to fail. A box about to refuse its own card cannot look the same as a healthy box.

A box **without** a dataplane card says nothing about queues: a queue count is not a fact about a machine that has no card to count.

## IOMMU: with or without, and what changes

With an IOMMU in the firmware, the card goes to `vfio-pci`, which passes the device through the IOMMU - a defect in the dataplane cannot write to memory the device was never given. Without an IOMMU, `vfio-pci` loads and refuses every device, so the box uses `uio_pci_generic`, which **does not have that protection**, and **says on screen** that it is using it:

```
bind: no IOMMU groups on this box, so vfio-pci cannot take a device.
      Using uio_pci_generic, which has no IOMMU protection.
```

The choice is made where it can be explained, rather than discovered as a bind that fails for no apparent reason. Enable the IOMMU in the firmware (`VT-d` on Intel, `AMD-Vi` on AMD) if the machine has one: it is a firmware option, not a product setting.

### When handing over the card fails, the advice is for **your** box

If the card does not accept the driver, the box says what state it was left in — and the worst state of all, a card with no driver at all, is spelled out:

```
bind: 0000:5e:00.0 did NOT bind to vfio-pci; it is on no driver at all now.
      The dataplane will start without it. 'dmesg' says why vfio-pci
      refused the device.
```

Then comes the advice, and it is **different on the two boxes**. On a box with an IOMMU:

```
      This box has IOMMU groups, so the kernel command line is not the
      cause: vfio-pci is being offered a device it will not take.
      Read this, on the box:
        /sys/bus/pci/devices/0000:5e:00.0/iommu_group
      A device with no group of its own cannot go, and a group whose
      other members are still held by host drivers cannot either.
```

And on a box without an IOMMU:

```
      This box has no IOMMU groups, which is why vfio-pci was not
      tried. uio_pci_generic needs a legacy INTx interrupt, and a
      device that has only MSI-X is refused. Enabling an IOMMU in the
      firmware and on the kernel command line is what makes vfio-pci
      available instead.
```

For a while both boxes got the same sentence — *"on a box with an IOMMU the cause is usually* `*intel_iommu=on*` *missing from the command line"* —, and it was false on both, in opposite directions. On the box with an IOMMU, the parameter **was already** there, and the operator was sent to check a command line that was correct, in the only message they get when the appliance comes up without forwarding. On the box without an IOMMU the sentence was talking about another machine, and the parameter it cites would not have helped: that driver uses no IOMMU at all.

# The kernel, and the hardware it recognizes

The box's kernel is Prisma Routing's: the same code and the same configuration as the Debian kernel, recompiled, and `uname -r` ends in `-prisma`. Left **out** are the module classes a router does not use: sound, Wi-Fi, Bluetooth, NFC, video capture, joystick, touchscreen, amateur radio, CAN, 802.15.4, cellular modem, FireWire, industrial sensors, dedicated AMD and NVIDIA graphics cards and the experimental drivers (*staging*).

**Every network card, every disk controller and every virtualization driver,** `**vfio**` **and** `**uio**` **remain.** A machine whose network and disk hardware Debian 12 recognizes is recognized here. A new kernel, including a security fix for it, arrives **on the installation medium** of a new version, not through `apt` and not through the upgrade package: the package replaces the product's files and does not bring a kernel. On a box already in service, that means reinstalling from the medium, with what [Taking the box to a new version](/s/wiki-en/doc/taking-the-box-to-a-new-version-spJOdnrvOD) says about what the reinstall erases.

# If the box will receive the full BGP table

6 GB is the floor for a box that does **not** carry a full table. Receiving a full IPv4 table from a transit, routing alone comes to take about **1.4 GB** of RAM. Measured with one session and one million prefixes: `bgpd` ended up with \~840 MB and `zebra` with \~550 MB, against 37 MB combined on a box that only receives a default route. Each additional transit with a full table adds again, and IPv6 adds on top.

| Peering scenario | RAM for routing alone | Recommended machine floor |
|------------------|----------------------:|--------------------------:|
| Default route only | \~40 MB               | 6 GB                      |
| One full IPv4 table | \~1.4 GB              | 16 GB                     |
| Two transits with full tables, plus IPv6 | more than that        | 32 GB                     |

The dataplane reserves most of the RAM in hugepages and, without tuning, leaves `máx(2, RAM/4)` GB for everything else; `system memory control-plane <GB>` changes that number (section *Memory by role*). On a 6 GB box that is 2 GB, and a full table alone already takes almost all of it — that is why 8 GB is already tight and 16 GB is the sensible number.


:::info
**There is no memory limit configured for routing, and that is deliberate.** A tight limit does not make BGP slower: it kills `bgpd` in the middle of convergence, the service restarts five seconds later, converges again and dies again. What protects the box is the other side — the dataplane is outside the OOM killer's choice, so that, when memory runs out, what the kernel picks is the routing process itself that grew, and the box keeps forwarding with what it has already learned. The boot self-test says on screen whether that protection is in effect.

:::

The longer calculations have their own page:

| Page | What it covers |
|------|----------------|
| [Cores and memory: what the dataplane uses](/s/wiki/doc/cores-and-memory-what-the-dataplane-uses-Zg3LTaZhXh) | the dataplane's cores and memory, by structure |
| [Public addresses, log volume and the counters segment](/s/wiki/doc/public-addresses-log-volume-and-the-counters-segment-WC6kZZDwUR) | the public-address arithmetic, the log volume and the counters segment |

# How to check

After installing, on the console:

* the self-test reports RAM, instruction set, VPP, restart counters, tuning state, FRR and configured pools;
* it also checks **the cores**: whether the dataplane is on the cores its plan names and whether the kernel is isolating those cores, and says how many were left for the control plane;
* it **distinguishes warning from failure** and always exits with code zero, because a diagnostic must not bring down the boot;
* the restart counter matters more than it seems: a looping service can be "active" at the instant you look, and only `NRestarts` tells the story.


:::success
Self-test saying ready, with no missing-instruction warning and no restart counter climbing: the machine is sized for what you asked of it.

:::

# See also

* [Getting started](/s/wiki-en/doc/getting-started-WksYlCtcGd) — the configuration once the hardware is right
* [Pool configuration](/s/wiki-en/doc/pool-configuration-wkJ1DcmG2Y) — where `block-size` and the mode are chosen
* [Expanding capacity without dropping subscribers](/s/wiki-en/doc/expanding-capacity-without-dropping-subscribers-R1zYvsfLCT) — when the math above changes
