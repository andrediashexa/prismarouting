# Pools and drops

This page describes the Prisma MIB objects for each CGNAT pool and for drops.


:::info
**In short:** one row per pool in `prPoolTable`. Size by `prPoolGuaranteed` (what the pool guarantees on any worker), not by the ceiling. The drop reasons are in `prDropTable`, in the same words as `show cgnat drops`.

:::

# `prPoolTable`: one row per pool

It sits at `.10.1.1.<column>.<pool>`.

| Object | What it returns |
|--------|-----------------|
| `prPoolName`, `prPoolMode` | the name and the mode: `deterministic(1)` or `dynamic(2)`, which is the BPA pool. The MIB keeps the old word, and the number has not changed |
| `prPoolBlockSize`, `prPoolInsideAddresses`, `prPoolOutsideAddresses` | the block size and how many subscriber and public addresses the pool has |
| `prPoolBlocksTotal`, `prPoolCapacity`, `prPoolGuaranteed` | how many blocks the pool hands out, how many subscribers it holds at the ceiling and how many it **guarantees** on any worker. This is the one you size by |
| `prPoolSubscribers`, `prPoolBlocksHeld`, `prPoolUtilisation` | how many subscribers and blocks are in use right now, and the percentage of blocks handed out |
| `prPoolSessions`, `prPoolPortsInUse`, `prPoolSubscribersNearFull` | open sessions, allocated ports and subscribers at 90% or more |
| `prPoolRefusals` | ports refused since the pool was created |
| `prPoolBlocksFree`, `prPoolPortsFree` | what is still **left to hand out**: blocks no subscriber holds, and their ports |

About `prPoolBlocksFree` and `prPoolPortsFree`:

* a block in **hold-down** (the waiting time before a returned block can be handed out again) still counts as in use;
* the reserve is not counted;
* idle ports inside a block a subscriber already holds are not free ports.

# Drops and sessions

* `**prDropTable**` (`.10.2`): one row per reason, with the node and the reason in the same words as `show cgnat drops`.
* `**prSessions**` (`.10.3.0`): the box's session total.

# Next step

[Connection records, capacity and HA](/s/wiki-en/doc/connection-records-capacity-and-ha-9GuzYi4nSh)
