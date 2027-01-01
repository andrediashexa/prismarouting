# Queues and MTU the box reads from the card

This page explains what the boot tuning asks each card (how many queues it has and what its maximum MTU is) and how to read what the boot report says about it.


:::info
**In short:** the box reads the card before writing its configuration. If the card limits the box, the boot report says so, in one line per card.

:::

# Queues: how many workers receive packets

The **workers** are the cores the dataplane uses to process packets. Each queue on the card delivers packets to one worker.

The boot tuning asks **the card** how many queues it has, instead of deducing from the processor. Before, it asked for one queue per worker. On a virtual card, which has **one** queue, that made the device be refused: the box came up owning a card it could not start. Today the number of queues is corrected from the card.

**The limit is stated, not applied silently.** One queue with seven workers means one worker receiving packets. That is a fraction of the capacity that processor would have. Hiding the cap would trade a box that does not come up for a slow box with no explanation.

# MTU: what size the interfaces start at

The **MTU** is the largest packet an interface accepts. It is also read from the card and **corrected**.

* Since 0.152.1 every interface without `mtu` starts at **1500**, the box's default. Before, it started at VPP's own 9000, and with that `tcp-mss auto` gave 8960 and lowered nothing on a 1500 path.
* A card that does not accept even the default refuses the device: the port goes into error and forwards nothing.
* So, when some claimed card has a maximum below 1500, the box makes interfaces start at the **smallest maximum** among the cards it claims.
* The value applies to all of them. On a box with a 1400 card next to a 9000 one, the 9000 one also starts at 1400. `mtu <n>` in the interface block raises that port afterwards.


:::info
**A box installed before 0.152.1 stays at 9000.** The upgrade writes `mtu 9000` on every interface in the saved configuration that had no `mtu` and leaves the file `/etc/prisma-routing/mtu-9000-kept`. With it, the boot tuning writes no `default-mtu` at all, as before.

:::

# How to read the boot report

**Eight-core machine with a virtual card** `**enp1s0**` **with a maximum of 1500:**

```
# NIC queues, enp1s0: 1, and this box has 7 worker(s). Capped at 1: only that many workers receive packets, so expect a fraction of the forwarding this CPU could do.
# interfaces start at: 1500, this box's default. 'mtu <n>' under
```

**Card with a maximum of 1400:** its line appears and the paragraph starts at the card's maximum:

```
# NIC max MTU, enp1s0: 1400, below the box's default of 1500
```

followed by a paragraph that starts with `# interfaces start at: 1400` and says why that value applies to all cards.

**Box installed before 0.152.1:**

```
# interfaces start at: VPP's 9000, kept on a box installed before
```

**A card with queues to spare** gets a short line. A card that handles the default does **not** get any MTU line:

```
# NIC queues, enp1s0: 8, enough for 7 worker(s)
```

**When the box cannot read the card's queues**, it says so:

```
# NIC queues, enp1s0: could not be read, so this asks for 7, one per worker. A card with fewer will refuse the device.
```


:::warning
In that case it goes back to asking for one queue per worker, which is the number that used to fail. A box about to refuse its own card cannot look the same as a healthy box.

:::

A box **without** a dataplane card says nothing about queues: a queue count is not a fact about a machine that has no card to count.

# See also

* [VM: MTU and queues of the virtual card](/s/wiki-en/doc/vm-mtu-and-queues-of-the-virtual-card-gcCGv6xtgb): how to enable several queues in the hypervisor
* Back to [Sizing and requirements](/s/wiki-en/doc/sizing-and-requirements-IHPnUSMSom)
