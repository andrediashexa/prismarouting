# Pool: prefix-list, port range and reserve

This page groups the pool settings that need more explanation: sides given by prefix-list, the port range, how many ports a subscriber can reach, the reserve, and where extra blocks go. It is part of [Pool configuration](/s/wiki-en/doc/pool-configuration-wkJ1DcmG2Y).


:::info
**In short:** a subscriber starts with one block and, if it fills up, gets another. In **BPA** the extra block comes from the free list, and `block-stride` says where it lands. In **deterministic** mode there is no spare block; an extra block only exists if you keep a **reserve** with `reserve`.

:::

# Which setting applies in which mode

| Setting | `mode bpa` | `mode deterministic` |
|---------|----------|--------------------|
| `initial-allocation` | yes      | refused            |
| `block-stride` | yes      | refused            |
| `reserve` | refused  | yes                |

Each of these settings belongs to the mode where it has an effect. The box would rather refuse than store a setting that would never apply.

# Pages on this topic

| Page | What it answers |
|------|-----------------|
| [Pool: sides given by prefix-list](/s/wiki-en/doc/pool-sides-given-by-prefix-list-sRcriwE7zq) | How to use an `ip prefix-list` instead of typed prefixes, and how the box reads it |
| [Pool: the port range (`ports`)](/s/wiki-en/doc/pool-the-port-range-ports-ho38bOLR5e) | How the box checks both ends of `ports` and the range against the block size |
| [Pool: how many ports a subscriber can have](/s/wiki-en/doc/pool-how-many-ports-a-subscriber-can-have-VRAmArR8UK) | `block-size`, `max-blocks` and `initial-allocation` together, and the cost in log records |
| [Pool: the reserve of a deterministic pool](/s/wiki-en/doc/pool-the-reserve-of-a-deterministic-pool-GfWBUWkXgE) | How `reserve` gives extra blocks in a deterministic pool, and what it costs |
| [Pool: where extra blocks go (`block-stride`)](/s/wiki-en/doc/pool-where-extra-blocks-go-block-stride-rljroitVAw) | Blocks next to each other or spaced apart in a BPA pool, and the warning with several workers |

# See also

* [Pool configuration](/s/wiki-en/doc/pool-configuration-wkJ1DcmG2Y) — the page that groups this topic
