# Physical server, step 3: where to put the network card

On a server with two CPUs, the slot the network card sits in changes performance. This page explains why and how to choose.


:::info
**In short:** use a PCIe x8 slot or larger, and put every traffic card on the same CPU.

:::

# Why the slot matters

On a server with two CPUs, each one has **its own** memory and **its own** PCIe slots. This arrangement is called **NUMA**. One CPU can use the other's memory and slots, but pays a toll: the data crosses a bridge between the two.

Prisma knows this. It puts the workers on the CPU the card is attached to, so no packet pays the toll. For that to work:


1. **Every traffic card on the same CPU.** With cards on different CPUs, half the traffic crosses the bridge.
2. **Memory in every channel of that CPU.** That memory holds the sessions and the packets.
3. **A PCIe x8 slot or larger** (Gen3 or newer). An x4 slot limits a dual-port 10 or 25 Gb card.

# How to find out which slot belongs to which CPU

* The **motherboard manual** has a drawing with this; look for "CPU1" and "CPU2" next to the slots.
* Once installed, Prisma itself shows which CPU each card ended up on, in `show system tuning advice`.

A single-CPU server? Just use an x8 slot or larger.

# Next step

[Step 4: writing the ISO and installing](/s/wiki-en/doc/physical-server-step-4-writing-the-iso-and-installing-ioV1PWQieX)
