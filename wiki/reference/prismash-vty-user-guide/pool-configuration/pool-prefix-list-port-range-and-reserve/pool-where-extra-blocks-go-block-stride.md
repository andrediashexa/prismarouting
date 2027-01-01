# Pool: where extra blocks go (block-stride)

This page explains `block-stride`: the distance between the blocks one subscriber holds in a BPA pool. It decides whether the subscriber gets a contiguous range of ports or a spread-out one.


:::info
**In short:** `0` (default) puts the extra block wherever there is a free one; `1` places the blocks next to each other; a larger number spaces them apart. It only applies in `mode bpa`. It never costs traffic: if the distance cannot be followed, the box hands out any other block.

:::

# The values

| Value | What happens |
|-------|--------------|
| `0` (default) | the extra block goes wherever the pool has a free one — the usual behavior |
| `1`   | the blocks are **next to each other**: the second starts where the first ends |
| `n`   | the blocks are `n × block-size` ports apart, on the same public address |

* **Next to each other (**`**1**`**)** gives the subscriber a contiguous range of ports. It is the choice if you answer court orders and investigations: one range instead of several, and the technician looking at a time does not need to cross three separate intervals.
* **Spaced apart (larger** `**n**`**)** spreads the subscriber across the port range of its own public address. It is the choice if you want an outside view of a port interval to say as little as possible about one customer.

Neither is obviously right; that is why it is a setting. The default is the old behavior: a configuration written before `stride` existed behaves the same when the box moves to a new version.

# Only in `mode bpa`

In a deterministic pool the extra block comes from the reserve, which is a separate set, and the distance does not apply to it. `commit` refuses the combination instead of storing a setting that would never take effect. The refusal text is in [What commit refuses, and what to do](/s/wiki-en/doc/what-commit-refuses-and-what-to-do-2MvPweAfAP).


:::info
`**stride**` **never costs a customer traffic.** If the block the distance points to is already held by another subscriber, or if the subscriber is at the end of the port range of its public address, the box hands out **any other block** instead of refusing. The customer keeps working; the only thing that changes is where the block landed.

:::

# How to know it worked

`show cgnat blocks` counts both cases:

```
  stride 1: 412 extensions placed where it says, 7 fell back to the free list
```

Only zeros in the first column, with numbers in the second, means the chosen distance **does not fit** on this box.

## Why the distance may not fit: several workers

This happens when the machine runs with several workers. The blocks are split among them, and a subscriber can only get blocks from its own worker's slice. The box warns the moment the pool is created and says which distance works:

```
warning: block-stride 1 on pool residencial cannot be honoured: blocks are sharded 4 ways and a stride step moves by 2, so every block the stride names belongs to another worker
         the nearest stride that can be: 2
         the setting is applied and extensions fall back to the free list; this is a warning, not a refusal
```

There are **three** lines, and the dataplane writes them whole: the first is over 170 columns and the last over 100, so on an 80-column console it is the terminal that wraps them. To find the text on screen, search for its beginning, not for a line that ends where your window ends.

It is a warning and not a refusal, on purpose. The number of workers is a startup setting, and a configuration refused because of it would leave the pool **unable to come up** after a restart — which drops everybody, just to honor a tidiness preference.

# See also

* [Pool: prefix-list, port range and reserve](/s/wiki-en/doc/pool-prefix-list-port-range-and-reserve-gg1yV8cijM) — the page that groups this topic
* [Pool configuration](/s/wiki-en/doc/pool-configuration-wkJ1DcmG2Y) — the overview
