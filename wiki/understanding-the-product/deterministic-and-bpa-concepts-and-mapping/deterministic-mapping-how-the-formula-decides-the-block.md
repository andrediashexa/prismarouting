# Deterministic mapping: how the formula decides the block

This page shows the math deterministic mode does to find each subscriber's public address and block, and the rules that come with it. Read it before touching prefixes, `block-size`, `policy` or `reserve`.


:::info
**In short:** the block is a **calculation**, not a table. The calculation works both ways (subscriber to port and port to subscriber). That is why there is no log, and that is why changing the pool definition changes the result for everyone.

:::

# The math

A pool defines two **address sets** (the inside ones, of the subscribers, and the public ones) and a block size. Each set is a list of prefixes, possibly non-contiguous. The box numbers the addresses of each set in sequence, from 0 to the count minus one: this is the **dense index** `[0, count)`.

In the drawing, notice that the subscriber's index becomes, through the `policy`, a public address index and a block index. The dashed arrow reminds you that the same math, done in reverse, goes from the port back to the subscriber.

```mermaid
%%{init: {"theme": "base", "themeVariables": {"fontSize": "15px", "primaryColor": "#FFFFFF", "primaryBorderColor": "#B9C8BE", "primaryTextColor": "#14211A", "lineColor": "#6F8277", "edgeLabelBackground": "#FFFFFF", "clusterBkg": "#F5F8F6", "clusterBorder": "#D5E0D8", "actorBkg": "#FFFFFF", "actorBorder": "#B9C8BE", "noteBkgColor": "#FFF6DF", "noteBorderColor": "#E5B84A", "signalColor": "#4F6157", "signalTextColor": "#14211A", "sequenceNumberColor": "#FFFFFF"}, "flowchart": {"curve": "basis", "padding": 14, "nodeSpacing": 36, "rankSpacing": 70}}}%%
flowchart TD
    A["Subscriber<br/><small>100.64.0.5</small>"]
    B["Dense index<br/><small>sub_idx = 5</small>"]
    C{"policy"}
    D["pub_idx = sub_idx mod n_pub<br/>blk_idx = sub_idx div n_pub"]
    E["pub_idx = sub_idx div blocks_per_ip<br/>blk_idx = sub_idx mod blocks_per_ip"]
    F(["<b>Public address<br/>+ port range</b>"])
    A -- "becomes a number" --> B
    B --> C
    C -- "interleaved" --> D
    C -- "blocked" --> E
    D -- "gives" --> F
    E -- "gives" --> F
    F -. "the same math, in reverse" .-> A
    classDef prisma fill:#2FB52F,stroke:#1E8F1E,color:#FFFFFF
    class F prisma
```

In BPA there is no such calculation for the subscriber: the block comes from a list of free blocks, and only the exported record links the block to whoever received it.

# Rules the math imposes

* **Prefixes within a set cannot overlap.** Overlap breaks the address↔index **bijection** (the one-to-one match). A broken bijection means **one subscriber logged as another**: a legal compliance failure, not just a bug. Overlapping prefixes are refused in the configuration.
* A `/0` prefix is refused: "all addresses" is not a pool.
* `block-size` **must be a power of two.**
* A pool's capacity cannot exceed 2^28 subscribers.

# `interleaved` or `blocked`

| `policy` | Where neighboring subscribers land | Why choose it |
|--------|------------------------------------|---------------|
| `interleaved` (default) | On **different** public addresses  | If a public address gets blacklisted, the damage spreads thin instead of taking down a whole neighborhood behind an OLT |
| `blocked` | On the **same** public address     | Useful when you want to concentrate, but it also concentrates the reputation risk |

# The reserve: the only exception

In deterministic mode, the formula hands **all** blocks to some subscriber. There is no block left for whoever fills theirs: with nothing else, the packet is dropped.

`reserve <n>` sets aside **n blocks from each public address** of the formula and hands them to subscribers who filled their own block.

* These blocks are exactly the ones the algorithm does **not** produce. The configuration does not answer for them, so each one is exported as an allocation, just like a BPA block.
* `reserve` is part of the pool definition. Changing it remaps the subscribers, because it takes capacity away from the formula.

# The consequence that brings down networks most often


:::warning
**The deterministic mapping is arithmetic, not a table.** There is no allocation record to look up, and that means **changing the pool definition changes the function**.

:::

Having no table is the whole point of the mode: it is what eliminates the allocation log and, along with that, what lets both traffic directions be split among workers without any lock.

Adding a public prefix moves **all** subscribers at that instant and ends all sessions of the pool. Nothing is corrupted and past answers remain resolvable, but:

* all customers drop at the same time;
* the machine reports nothing abnormal, because nothing abnormal happened.

That is why:

* `commit` refuses changes like this until they are asked for by name, with `commit remap`;
* the count (how many subscribers move, and where some of them go) comes out in `commit check`, before anything happens, and again in the `commit` refusal.

# Next step

* [Workers and handoff: why each subscriber has an owner](/s/wiki-en/doc/workers-and-handoff-why-each-subscriber-has-an-owner-60HacYOSFA)
