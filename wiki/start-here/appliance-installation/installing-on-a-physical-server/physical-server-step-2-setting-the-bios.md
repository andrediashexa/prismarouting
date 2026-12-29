# Physical server, step 2: setting the BIOS

A few BIOS options make a big difference to a router's performance. This page says which ones to change and why, in plain language.


:::info
**In short:** turn on I/O virtualisation (VT-d), set the power profile to maximum performance and turn off deep power saving.

:::

# What to change

Names vary between vendors; look for the closest one.

| Option | Set to | Why, in one sentence |
|--------|--------|----------------------|
| **VT-d** (Intel) or **IOMMU / AMD-Vi** (AMD) | on     | lets the network card be handed to Prisma safely |
| **Power profile** (*Power Profile*, *System Profile*) | **Performance** | the CPU always stays at full speed |
| **C-states** (C3, C6) and **C1E** | off    | the CPU does not "nap" between one packet and the next |
| **Turbo Boost** | on     | cores run as fast as the server can take |
| **Hyper-Threading** | on     | Prisma knows how to use and separate logical cores |
| **Sub-NUMA Clustering** or **NPS** | off (1 per CPU) | avoids splitting memory into small pieces |
| **SR-IOV** | on only if you will use it | it only serves to split a card between VMs |

# Two terms explained

**C-states** are power-saving modes: when the CPU is idle for an instant, it "sleeps". Waking up takes a few microseconds, and on a router that shows up as lost packets when a burst of traffic arrives.

**VT-d / IOMMU** is a feature that controls what each card can reach in memory. With it on, Prisma uses the safest way of driving the network card. Without it, the box still works with most cards, but without that protection.

# Next step

[Step 3: where to put the network card](/s/wiki-en/doc/physical-server-step-3-where-to-put-the-network-card-gNRYHarXKD)
