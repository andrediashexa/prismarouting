# Recipe: growing the pool without dropping everyone

**There is a path that drops no one**, and it is not growing the current pool. This recipe shows that path and, when there is no choice, how to grow the existing pool in a window.

# Why not grow the current pool

Adding a prefix to `prefix-outside` changes the mapping calculation and moves **all** subscribers at the same time. A **second pool**, on the other hand, serving a different slice of the subscriber space, has its own mapping and does not touch the existing one.

# The path with no outage: a second pool

```
configure
 nat
  cgnat
   pool residencial-2
    prefix-inside 100.64.4.0/22
    prefix-outside 45.170.16.0/26
    block-size 512
    policy interleaved
    mode deterministic
    exit
   exit
  exit
 commit
 exit
save
```

New subscribers are provisioned in the new pool's inside range. The two pools coexist indefinitely, and each has its own audit record.

# When growing the existing pool is unavoidable: a window

```
show configuration compare
commit check                 validates without touching the equipment
commit                       refuses, and prints how many move and where to
commit remap                 actually applies it
```

The numbers come from `commit check`, before applying, and a plain `commit` prints the same ones when it refuses. They are not an estimate: the dataplane runs the same arithmetic it would run afterwards, so the count is exact and comes with two example subscribers.


:::info
**Record that number in the ticket:** it is how many customers are going to call.

:::

The full procedure for both paths, with what changes and what does not, is in [Expanding capacity without dropping subscribers](/s/wiki-en/doc/expanding-capacity-without-dropping-subscribers-R1zYvsfLCT).
