# Dynamic pool: capacity is per worker

This page explains why a dynamic (BPA) pool can refuse a subscriber even with free blocks, and how to size the pool with that in mind.


:::info
**In short:** on a dynamic pool, blocks are split among the **workers** and each subscriber only takes blocks from their own worker's slice. Size by the `show cgnat pool` line that says how many subscribers the pool serves whatever the address. Lending between slices (`rebalance enable`) exists, but ships off.

:::

# The count is per worker

A **worker** is a processor core dedicated to forwarding packets. On a dynamic pool, blocks are split among the dataplane workers, and each subscriber takes blocks only from their own worker's slice. Which slice is theirs is arithmetic on the inside address, not a counter.

That is why:

* a subscriber can be refused with free blocks in the slice next door;
* the capacity the pool can promise is smaller than the total number of blocks.

# Size by the right line

`show cgnat pool` gives that number when it is smaller than the total: a line with how many subscribers the pool serves **whatever their address**, and the reason (the blocks split among the workers). Size by it, not by the total.

* The loss is **zero** when your DHCP hands out inside addresses in sequence from the start of the range.
* The loss **weighs** on a small pool with many workers.

To see how many blocks of each slice are in use, use `show cgnat blocks`.

# Lending between slices: `rebalance`

The dataplane knows how to lend a block from one slice to another, but that ships **off**. `rebalance enable`, under `nat` > `cgnat`, turns it on. [CGNAT configuration](/s/wiki-en/doc/cgnat-configuration-MXpSfxcJsb) says when it is worth it.

The demand the lending reads is the number of **distinct** subscribers the slice refused in the last five seconds that still hold no block, not a count of refused packets.

What was measured on a bench with an uneven load across three workers:

| With `rebalance` on | Result |
|-------------------|--------|
| crowded slice     | from 13-15% of sessions unserved to 0.4% |
| slices that lend  | 7-9% of sessions refused at first (served after 6-9 seconds, median) and about 1% unserved |

On an even load it does not help and can make things slightly worse. That is why it stays off by default.

# When the answer is capacity

If your dynamic pool refuses with free blocks and you would rather not lend, or if every slice is full, the answer is capacity: more public addresses or a second pool, through the paths on the next pages.

# Next step

[Growing the pool with an outage: commit remap](/s/wiki-en/doc/growing-the-pool-with-an-outage-commit-remap-PilprC4iDP)
