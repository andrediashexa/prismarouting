# Interface: the dataplane cards

This page explains which physical card the dataplane receives, and what happens to a card added while the box is up. Use it on a new box that has no data card yet, or after you add a card in the hypervisor.


:::info
**In short:** `interface <name>` configures an interface the dataplane **already has**. To hand a card to the dataplane, use `system` > `dataplane` > `interface <card>`. A card added while the box is running comes in right away through AF_XDP, and moves to DPDK at the next `system dataplane restart` or reboot.

:::

# Handing a card to the dataplane

Which physical card the dataplane receives is another decision, one level below `interface <name>`. It lives at the top of configuration mode:

```
prisma> configure
prisma# [edit] system
prisma# [edit system] dataplane
prisma# [edit system / dataplane] interface enp2s0
prisma# [edit system / dataplane] commit
```

**Why it lives in a separate place.** On a box that has not yet received any card, the dataplane has no interface at all. There is no `interface <name>` to enter, and `show interface` is empty precisely when you need to choose. That is why the name here is the one **Linux** gives the card, and `?` itself lists the candidates.

| Command | Argument | What it does |
|---------|----------|--------------|
| `interface`, under `system` > `dataplane` | `<card>` | Hands this card to the dataplane at its next start |
| `no interface`, at the same level |          | The box stops taking cards: a safe state, reachable over the network |


:::warning
`commit` stores the choice, recomputes the boot tuning and **does not restart the dataplane**. The handover drops every session on the box, including yours, so the window is yours to choose.

:::

* A name Linux does not have is refused as you type, with the list of the cards it has. The case, with what the box prints, is in [Getting started](/s/wiki-en/doc/getting-started-WksYlCtcGd).
* The card that carries the default route is **not** refused. A new box is configured at the console, and it is the boot tuning that, at the boot that hands over the card, reads the return path through it and refuses the card if it cannot read it.
* `system dataplane restart`, in operational mode, is something else: it restarts the dataplane that already exists, without changing cards.

# Card added while the box is running

The dataplane only takes cards through **DPDK** (the fast mode, in which the dataplane talks directly to the card) when it **starts**. For a card added in the hypervisor with the box up, the box does not wait for the next boot. It also does not restart the dataplane on its own: a restart brings down the whole CGNAT, with the port blocks and sessions of every subscriber.

Instead, it **attaches the card to the running dataplane through AF_XDP**, which reads the card through the kernel driver. The card forwards right away, and nobody loses a session.

## What the box does on its own

Seconds after the card appears, the box:

* checks whether the boot rule would take that card. The card reserved for management, `PRISMA_DATAPLANE_IF` and the card that has an address or the default route remain Linux's, exactly as at boot;
* attaches the card with the **same name** Linux gave it (`enp5s0`, for example) and with its own MAC.

## What you do

Configure the card like any other: `interface enp5s0`, the address and `no shutdown`. It enters Linux and routing with its own name, like the others.

`show interface` warns, below the count, that it is on AF_XDP and what takes it to DPDK.

## Moving the card to DPDK

This is your decision, in the window you choose:

```
prisma> system dataplane restart
```


:::warning
**Run** `save` **first.** What comes back after the restart is the **saved** configuration, and the command warns if there is something committed and not saved.

:::

The command says what it costs and restarts the dataplane. The card comes back through DPDK, with the same name and the same configuration, together with the other data cards. Measured on a VM: forwarding stopped for 18 seconds and came back without loss. A reboot does the same.


:::info
**The cost of AF_XDP is speed, not correctness.** On a virtio card with a single queue, the kernel itself warns that transmit falls back to a slower mode. For a card that is going to carry subscribers in volume, leave it on AF_XDP only until the next window.

:::

# How to know it worked

* `show interface` lists the card. While it is on AF_XDP, the warning below the count says so, and says what takes it to DPDK.

# See also

* [Interface: IPv6, box pair, OSPF and IS-IS](/s/wiki-en/doc/interface-ipv6-box-pair-ospf-and-is-is-Tu532lp6ew) — the overview of these topics
* [Getting started](/s/wiki-en/doc/getting-started-WksYlCtcGd) — the first card of a new box
