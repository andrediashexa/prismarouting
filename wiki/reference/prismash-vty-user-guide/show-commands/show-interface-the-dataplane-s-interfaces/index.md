# show interface: the dataplane's interfaces

This page shows what `show interface` says about each dataplane port, and how to read it. It is the first command to check whether a port is up, which address it has and which name routing sees it by. It is part of [show commands](/s/wiki-en/doc/show-commands-3WvebaLZkm).


:::info
**In short:** `show interface` answers from the **dataplane** (the part that forwards packets), with state, MTU, addresses and the Linux name. With an interface name, it gives that interface's report, with the counters. Each specialized reading (`terse`, `description`, `utilization`, `drops`, `transceiver`) has its own page.

:::

# Example

```
prisma> show interface
  Interface                  State  MTU    Address             Linux
  enp1s0                     up     9000   203.0.113.1/24      enp1s0
  enp2s0                     up     1500   -                   -

  2 interface(s) on the dataplane can forward
```

# How to read it

| Column | What it means |
|--------|---------------|
| `Interface` | The interface name in the dataplane |
| `State` | Whether it is up |
| `MTU`  | The maximum packet size |
| `Address` | The addresses; `-` when there are none |
| `Linux` | The name of its pair in Linux, which is the name FRR and `ip` use; `-` is an interface with no pair |

* The `Linux` column is there because whoever moves between `prismash` and the Linux tools needs both names side by side.
* **The number at the end of the list** is the number of interfaces that forward. It is the number to compare with the cards you installed.
* FRR's view remains in `show ip interface`.

For the report of a single interface (`show interface <name>`), see [Interface: how to check](/s/wiki-en/doc/interface-how-to-check-CWeiufJNil).

## The name of each card

**The card shows up with the name Linux gave it.** The box claims the cards on its own and names each one, in the dataplane, with the name it had in Linux: `enp1s0` remains `enp1s0`, and that is how it shows up here, at the prompt and in routing.

* A card with an `interface` block enters Linux with that same name, and that is what the **Linux** column shows. You only need `linux-name` to choose a different one.
* A port whose name has slashes is a card no one named. Routing refuses names longer than 16 characters, and `commit` says so before trying.


:::warning
This command used to be passed to `vtysh`, which sees only what `linux_cp` mirrored. On a box with a `GigabitEthernet0/12/0` configured, the answer was `lo`: the list without the interfaces that carry the traffic.

It is the same trap as `show ip route`: the question answered from the wrong side.

:::

## What goes into the list

**The list is of what you configured:** cards, VLAN sub-interfaces and loopbacks.

* `local0` does not appear: it is VPP's null interface and configures nothing.
* The `linux_cp` pair's `tap` does not appear either: this product creates and destroys it. Its name is also gone from the **Linux** column, which carries only the name Linux knows.
* A `tap` **named explicitly** still answers: `show interface tap4096` shows what exists on a box with a broken pair.

Up to 0.103.0, both appeared. The price was a wrong count of the number of cards: each one counted twice, once as itself and once as its `tap`.

# Page guide

| Page | What it answers |
|------|-----------------|
| [show running-config interface: one interface's block](/s/wiki-en/doc/show-running-config-interface-one-interfaces-block-lWsSoFdYC7) | How to see only one interface's configuration |
| [show interface terse and description](/s/wiki-en/doc/show-interface-terse-and-description-rX6ZIYT9cS) | Whether the port went down or someone typed `shutdown`, and what each port is for |
| [show interface utilization and monitor interface](/s/wiki-en/doc/show-interface-utilization-and-monitor-interface-cG9nwoI2aj) | How much is passing now, in a sample or live |
| [show interface drops: why the interface dropped](/s/wiki-en/doc/show-interface-drops-why-the-interface-dropped-xdADd0uYrZ) | What each interface's drop counter is made of |
| [show interface transceiver: the optical module](/s/wiki-en/doc/show-interface-transceiver-the-optical-module-GLGwiDOvps) | The light arriving, the module's temperature and thresholds, and the RX and CRC notes |

# See also

* [show commands](/s/wiki-en/doc/show-commands-3WvebaLZkm) — the page that brings this subject together
* [Interface configuration](/s/wiki-en/doc/interface-configuration-1Pq7NRieCn) — how to configure what these screens show
