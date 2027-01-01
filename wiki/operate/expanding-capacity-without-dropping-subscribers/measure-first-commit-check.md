# Measure first: commit check

This page shows how to find out, before you apply, how many subscribers of a deterministic pool a change will move.


:::info
**In short:** `commit check` makes the exact count without touching the equipment. The plain `commit` refuses the change and shows the same count. The first number in the count is the number of customers who are going to call: record it in the ticket.

:::

# Measuring


1. Make the change and, instead of `commit`, run `commit check`:

   ```
   configure
    nat
     cgnat
      pool residencial
       prefix-outside 45.170.16.0/26
       exit
      exit
     exit
    commit check
   ```
2. Read the result. `commit check` measures without touching the equipment: it warns that the change re-maps subscribers, prints the count and up to two example subscribers, and reminds you that `commit` will refuse.

The plain `commit` prints the same count when it **refuses** the change, and only applies it when you ask for it by name. Both also work from inside the pool block, without having to leave it.

# The count is not an estimate

The dataplane holds both definitions and runs the same arithmetic it would run afterwards. It answers:

* how many subscribers move;
* how many hold live state at that instant;
* where two of them go.

A subscriber the new definition no longer serves counts as moved. The example says that subscriber is now served by no block at all: the same outage for the customer and worse for you, because nothing will record it.

# The commit refusal

At the plain `commit`, the refusal is this:

```
error: this change re-maps subscribers that already have mappings
    1024 of 1024 subscribers change public address or port block; 61 hold live
    state right now
    100.64.0.0 moves from 200.150.0.16:1024-1535 to 45.170.16.0:1024-1535
    100.64.0.1 moves from 200.150.0.17:1024-1535 to 45.170.16.1:1024-1535
    every session on this pool ends when it is applied. Past answers stay
    resolvable - the configuration trail records which definition was in force
    - but the subscribers do not.
    if that is what you mean, type: commit remap
```


:::info
The difference between an operator who hears *"this changes the mapping"* and one who reads the line above is knowing what they are about to do.

Record that first number in the change ticket: **it is the number of customers who are going to call.**

:::

# Next step

[Dynamic pool: capacity is per worker](/s/wiki-en/doc/dynamic-pool-capacity-is-per-worker-e63gAyw9eX)
