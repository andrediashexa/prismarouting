# Pool: how many ports a subscriber can have

This page shows how `block-size`, `max-blocks` and `initial-allocation` define how many ports each subscriber gets and how far they can grow. With them, one pool serves a smart meter and a heavy household at the same time.


:::info
**In short:** the subscriber starts with one block and gets another each time the ones it has fill up, up to `max-blocks`. In a BPA pool, `initial-allocation` makes it start with more than one block. A small block costs more records in the log.

:::

# Example: start small and grow

`block-size` and `max-blocks` together **are already a range**:

```
block-size 64
max-blocks 8
```

* A subscriber **starts with 64 ports**.
* It only gets a second block when it fills the first, and only then a third — up to 8 blocks, 512 ports.
* The meter never asks for the second and costs the pool 64 ports. The heavy household reaches 512 on its own, without anyone configuring anything for it.

`show cgnat pool` shows the range in ports, which is the unit you sell in:

```
  per sub      64-512 ports (1-8 blocks, grown one at a time as each fills)
```

# A first allocation larger than the step

In a `mode bpa` pool, the first allocation can be larger than the step the subscriber grows by. To start with 512 ports and grow 256 at a time, up to 2560:

```
block-size 256
max-blocks 10
initial-allocation 512
```


1. The block is 256 ports, and that is the step.
2. `initial-allocation 512` gives a new subscriber **two** blocks on its very first packet.
3. From then on it gets one 256-port block each time the ones it has fill up, up to the 10 blocks of `max-blocks`.

`show cgnat pool` shows the range starting from the first allocation:

```
  per sub      512-2560 ports (starts at 2 blocks, grown one at a time to 10 as each fills)
```

## What `commit` refuses in `initial-allocation`

In none of these cases would the number do what it says:

* **ports that do not make a whole number of blocks** (`initial-allocation 300` with `block-size 256`);
* **more than** `**max-blocks**` **allows** (`initial-allocation 4096` with 10 blocks of 256);
* **a** `**mode deterministic**` **pool**, where the subscriber's first block is the one from the formula.

## How it behaves

* Each block of the first allocation becomes its own record in the block log, exactly as if they had been handed out one at a time.
* Changing `initial-allocation` applies to the **next** new subscribers and does not touch those who already have blocks. That is why it is applied in place, without dropping sessions.
* A subscriber left with no sessions that comes back before its block is released gets the same first block back, and grows from there by the normal steps. The full first allocation is for those who arrive with no block at all.

# The cost of a small block: log volume

Each block handed to a subscriber becomes its own record in the block log. A household that reaches 8 blocks generates 8 records; with `block-size 512` and a single block, it generates 1.

Choose the smallest block that still keeps most subscribers within **one** block, and use `max-blocks` for the few who need more.

# Next step

* [Pool: the reserve of a deterministic pool](/s/wiki-en/doc/pool-the-reserve-of-a-deterministic-pool-GfWBUWkXgE)
