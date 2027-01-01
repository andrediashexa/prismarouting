# Pool: the reserve of a deterministic pool

This page explains `reserve`: the only extra blocks a deterministic pool has to give to whoever fills theirs. Read it before choosing the number, because it reduces the pool's capacity.


:::info
**In short:** in a deterministic pool the formula hands out every block, and whoever fills theirs is dropped. `reserve <n>` keeps `n` blocks of each public address out of the formula to serve as extras. The price is serving fewer subscribers.

:::

# The problem

In a `mode deterministic` pool **there is no spare block**: the formula hands every block to some subscriber. Whoever fills their block is dropped — the customer's internet stops while the box is healthy. Any block handed out as an extra would be someone else's block, and their mapping would break silently.

`reserve <n>` keeps **n blocks of each public address** out of the formula. Those, and only those, are the blocks a deterministic pool has to give.

# Example

```
reserve 1
```

The math changes with it, and that is the price:

```
blocks per address       = ports per address / block-size
blocks the formula uses  = blocks per address - reserve
capacity                 = public addresses x blocks the formula uses
```

`show cgnat pool` shows both counts side by side, and the capacity already has the reserve taken out:

```
  reserve      1 block(s) per public IP -> 3 mapped, 1 held for extensions
  capacity     3 subscribers (usable 3)
```

`reserve` is a mapping field: changing or removing the reserve rebuilds the pool and re-maps subscribers.

# What is logged

Each block handed out from the reserve becomes **its own record** in the block log, and so does its return. It is the only thing deterministic mode logs per subscriber, and it has to be: it is the only block the formula does not produce, so the dated configuration cannot answer for it on its own.

# How to keep track

`show cgnat blocks` shows the reserve and counts the refusals:

```
  reserve exhausted 3 time(s): a subscriber filled its block, was under
  max-blocks 2, and the reserve had nothing left
```

This count is **separate** from a subscriber hitting `max-blocks`, because the fix is different:

| What happened | What to do |
|---------------|------------|
| the reserve ran out (`reserve exhausted`) | increase the reserve or add public addresses |
| the subscriber hit `max-blocks` | raise the per-subscriber limit |

# Three things before choosing the number

* **A reserve smaller than the number of workers leaves some workers with nothing.** The box warns when the pool is created and creates the pool anyway. Refusing would make a pool accepted today fail to come up after the machine gains workers, which drops everybody.
* **The box prefers a block from the subscriber's own public address**, so that whoever is on the other side keeps seeing a single host. It is a preference, not a guarantee: if there is none free in that worker's slice, it hands out another one instead of refusing.
* `**reserve**` **does not apply in** `**mode bpa**` and is refused there. A dynamic pool already has spare blocks — the free list is exactly where the extra block comes from —, so a reserve would take blocks out of the very list they come from.

# Next step

* [Pool: where extra blocks go (`block-stride`)](/s/wiki-en/doc/pool-where-extra-blocks-go-block-stride-rljroitVAw)
