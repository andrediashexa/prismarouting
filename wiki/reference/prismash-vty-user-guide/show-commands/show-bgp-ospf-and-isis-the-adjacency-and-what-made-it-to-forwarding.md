# show bgp, ospf and isis: the adjacency and what made it to forwarding

This page shows how to check the BGP, OSPF and IS-IS sessions and whether their routes made it to the dataplane. Use it when an adjacency does not come up, or when routing looks healthy and traffic does not pass.


:::info
**In short:** there are five commands: `show bgp summary`, `show ospf neighbor`, `show ospf interface`, `show isis adjacency` and `show isis interface`. What they add to what routing already answers is the **last line**: how many prefixes from that protocol are in the table that actually forwards.

:::

**Why the last line matters.** A route that routing has and the dataplane never received is invisible in any command that answers from routing. Looked at separately, the two halves both look healthy.

# Example: `show ospf neighbor`

```
prisma> show ospf neighbor
  Neighbour         Interface      State            Dead       Up
  10.0.0.2          vppwan0        Full/DR          38         00:12:41

  1 adjacency(ies), 1 full
  all 3 OSPF prefix(es) are in the forwarding table
```

| Column | What it means |
|--------|---------------|
| `Neighbour` | The neighbor  |
| `Interface` | The interface, with the name routing sees |
| `State` | The state of the adjacency; `Full` is the complete adjacency |
| `Dead` | Seconds until the neighbor is declared down, if nothing arrives |
| `Up`   | How long the adjacency has been up |

**What is normal:** the adjacency count matches the `full` count, and the last line says `all ... prefix(es) are in the forwarding table`.

**What points to a problem:** when some prefix did not make it, the line says **how many** and names up to five:

```
  2 of 7 OSPF prefix(es) are NOT in the forwarding table
    10.20.0.0/24
    10.20.1.0/24
    'show route verbose' compares the two tables in full
```

# `show bgp summary`

It has one line per session: neighbor, AS, state, prefixes received and how long it has been up. Then come the count of established sessions and the same last line about the table that forwards. The rest of `show bgp` is passed to routing unchanged.

# The adjacency that stops at `Exchange`

`show ospf neighbor` is where the box says something routing does not: **an adjacency that does not leave** `**Exchange**` **is almost always MTU**.

* OSPF carries the interface MTU inside the database description packets.
* The receiver discards those that announce an MTU larger than its own **without logging anything, on either side**.
* It is the failure that costs an afternoon instead of a minute.

The box has no way of knowing the other side's MTU, but it knows what **it** is announcing, and that is the number to compare. On this box, what announces is the system-side interface, which starts at the MTU of the dataplane interface: 1500 since 0.152.1, 9000 on a box installed before. Check both sides before anything else. If you cannot make them equal, `ip ospf mtu-ignore` on the interface is the way out.

# `show ospf interface` and `show isis interface`

They show what each protocol believes about each interface, next to what the dataplane has.

```
prisma> show isis interface
  Interface      Area       Circuit   State      Level   Metric   Neighbours
  vppwan0        CORE       0x1       Up         L2      10       0
```

In IS-IS, this screen answers a specific question: a circuit that is `Up` with **zero** neighbors, and why.

**Zero neighbors on a circuit that is** `**Up**` is the symptom of IS-IS not being delivered to the system. IS-IS frames do not ride on IP: they ride directly on the link, and they need to be delivered explicitly. Without that, the box boots, commits clean, the IS-IS process comes up, the configuration reads back correctly **and the adjacency never forms**. The screen tells you so, instead of leaving you with a counter.

`show isis adjacency` is the same reading per neighbor, with the same last line about the table that forwards.

# See also

* [show route: the table that forwards](/s/wiki-en/doc/show-route-the-table-that-forwards-36y4ccKUdi) — `show route verbose` compares the two tables in full
* [Interface: OSPF and IS-IS on the port](/s/wiki-en/doc/interface-ospf-and-is-is-on-the-port-uqsfzqBdgd) — the OSPF and IS-IS lines on the interface
* [show commands](/s/wiki-en/doc/show-commands-3WvebaLZkm) — the overview and the roadmap
