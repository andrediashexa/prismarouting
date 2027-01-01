# CGNAT: lending blocks between workers (rebalance)

This page explains `rebalance`: when a worker runs out of blocks in a BPA pool, it can borrow from another worker's slice. Read it before turning it on: it ships off for a measured reason.


:::info
**In short:** turn on `rebalance` only when `show cgnat blocks` shows one worker refusing subscribers beside another with free blocks. If every slice is full, the problem is capacity, and `rebalance` does not solve it.

:::

# The problem it solves

In a BPA pool, the pool is split into **slices**, one per worker (a processor core that forwards packets). Each worker hands out blocks only from its own slice, and a subscriber always lands on the same worker.

So a subscriber can be refused while another worker's slice still has free blocks. With `rebalance enable`, the box lends a free block from one slice to another. It does this in the one-second cycle in which it already expires idle blocks: the refused subscriber is served on the next attempt, about a second later.

# Example

```
prisma# [edit nat / cgnat] rebalance enable
prisma# [edit nat / cgnat] commit
```

| Command (in `nat` > `cgnat`) | What it does |
|--------------------------|--------------|
| `rebalance enable`       | turns on lending blocks between slices |
| `rebalance disable`      | turns it off; blocks already lent stay where they are |

# Why it ships off

It is measurement, not caution. The bench numbers:

* **Uneven load across three workers, on:** the crowded slice went from 13-15% of its sessions unserved to 0.4%. In exchange, 7-9% of the sessions of the lending slices were refused at first (served after 6-9 seconds, median) and about 1% went unserved.
* **Even load, with room to spare:** it lent blocks at peaks and left 4 to 6 sessions unserved in about a thousand, against 1 to 2 when off.
* **Even load, with every slice full:** it only moved the shortage to another worker, and the box served 0.7% to 2.7% less.

# When to turn it on

Turn it on when your dynamic pool refuses subscribers while `show cgnat blocks` shows free blocks in another worker's slice. When every slice is full, the answer is capacity: see [Expanding capacity without dropping subscribers](/s/wiki-en/doc/expanding-capacity-without-dropping-subscribers-R1zYvsfLCT).

# How it behaves in the configuration

It is a setting like any other:

* it appears in `show running-config` while it is on;
* `save` writes it, and `rollback` undoes it;
* the box applies it again after a reboot and after `system dataplane restart`.

# How to know it worked

`show cgnat blocks` opens with the state. When off, the line is:

```
rebalance off: a worker serves its subscribers from its own slice only
```

On a box with a single worker, the line says `rebalance on, and idle`: there is no other slice to borrow from.

# See also

* [CGNAT configuration](/s/wiki-en/doc/cgnat-configuration-MXpSfxcJsb) — the overview
