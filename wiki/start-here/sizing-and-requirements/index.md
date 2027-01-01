# Sizing and requirements

This page tells you how much machine and how many public addresses your case requires. Read it before buying hardware or settling on the IPv4 block. For just the quick math (the minimum machine, the addresses and the log), see [How much machine and how many IPs do I need?](/s/wiki-en/doc/how-much-machine-and-how-many-ips-do-i-need-mrhkywJ3gv). This page has the detail, with cores, memory and buffers.


:::info
**In short:** 6 GB of RAM is the floor for a box that forwards (16 GB if it receives the full BGP table), the CPU needs SSE4.2, one network card is enough and the disk needs an 8 GB root plus the log volume.

:::

# Machine requirements

| Resource | Minimum | Why |
|----------|---------|-----|
| RAM      | **6 GB** (8 GB recommended) | With less, the box boots and does not forward: measured with 4 GB, the dataplane ends up with no card at all |
| CPU      | **SSE4.2** | The VPP binary (the forwarding engine) assumes SSE4.2 and uses AVX when present |
| Network cards | **1**   | One is enough: the box hands that card to the dataplane, taking the management address with it. Two is the shape of a rack appliance |
| Disk     | **8 GB root, plus the log volume** | The installer never leaves the root with less than 8 GB. The log volume is 30 GB by default and can be smaller (see [Public addresses, log volume and the counters segment](/s/wiki-en/doc/public-addresses-log-volume-and-the-counters-segment-WC6kZZDwUR)) |


:::warning
**A CPU without SSE4.2 is not a slow problem, it is a silent problem.** VPP dies with `SIGILL` within milliseconds and, with `Restart=always`, the symptom becomes a restart loop that says nothing about the cause. That is why the boot self-test checks the instruction set **before** looking at VPP.

:::

## How much RAM, measured

Measured during validation: with 2 GB the ISO reports `Out of memory: Killed process (vpp)` with VPP holding only **19 MB resident**. It was not the glutton, it was the chosen victim. Installed on disk the consumption drops, because there is no RAM overlay, but the floor for a box that forwards is 6 GB.

Measured on a VM with 8 cores, after the reboot that applies the tuning:

| RAM | What the box does |
|-----|-------------------|
| 4 GB | Boots in the conservative profile, without hugepages (the dataplane's large memory pages): the dataplane gets no card and **forwards nothing** |
| 6 GB | Forwards, with a 1 GB heap: about 2.7 million sessions fit |
| 8 GB | Forwards, with a 2 GB heap |

Up to version 0.128 a 6 GB VM did not bring VPP up. Since 0.129 it does.

# Roadmap

| Page | What it answers |
|------|-----------------|
| [Public addresses, log volume and the counters segment](/s/wiki-en/doc/public-addresses-log-volume-and-the-counters-segment-WC6kZZDwUR) | The public-address math, the log volume and the counters segment |
| [Cores and memory: what the dataplane uses](/s/wiki-en/doc/cores-and-memory-what-the-dataplane-uses-Zg3LTaZhXh) | The dataplane's cores and memory, by structure |
| [How many network cards](/s/wiki-en/doc/how-many-network-cards-cC2zjrLxht) | One or two cards, and what changes for management |
| [Queues and MTU the box reads from the card](/s/wiki-en/doc/queues-and-mtu-the-box-reads-from-the-card-iCvO01YNjY) | What the boot report says about each card's queues and MTU |
| [IOMMU: with or without, and what changes](/s/wiki-en/doc/iommu-with-or-without-and-what-changes-5pDJ4xfJ0h) | Which driver the card gets, and what to do when the handover fails |
| [The kernel and the hardware it recognizes](/s/wiki-en/doc/the-kernel-and-the-hardware-it-recognizes-DgxBSsj4gu) | What the box's kernel includes and how it is updated |
| [Memory for the full BGP table](/s/wiki-en/doc/memory-for-the-full-bgp-table-x0qh0dsjfH) | How much extra RAM routing needs with a full table |

# How to know it worked

After installing, look at the console:

* The self-test reports RAM, instruction set, VPP, restart counters, tuning state, FRR and configured pools.
* It also checks **the cores**: whether the dataplane is on the cores its plan names and whether the kernel is isolating those cores. It also says how many were left for the control plane.
* It **distinguishes warning from failure** and always exits with code zero, because a diagnostic must not bring down the boot.
* The restart counter matters more than it seems. A looping service can be "active" at the instant you look, and only `NRestarts` tells the story.


:::success
Self-test saying ready, with no missing-instruction warning and no restart counter climbing: the machine is sized for what you asked of it.

:::

# See also

* [Getting started](/s/wiki-en/doc/getting-started-WksYlCtcGd): the configuration once the hardware is right
* [Pool configuration](/s/wiki-en/doc/pool-configuration-wkJ1DcmG2Y): where `block-size` and the mode are chosen
* [Expanding capacity without dropping subscribers](/s/wiki-en/doc/expanding-capacity-without-dropping-subscribers-R1zYvsfLCT): when the math above changes
