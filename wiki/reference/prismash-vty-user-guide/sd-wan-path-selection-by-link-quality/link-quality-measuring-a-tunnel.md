# Link quality: measuring a tunnel

This page shows how to turn on quality measuring on a tunnel and choose the thresholds that make a path count as bad.


:::info
**In short:** `quality probe stamp` for a Prisma box at the far end, `quality probe icmp` for another vendor. Loss, latency and jitter thresholds go in `quality threshold`. With no threshold at all, the tunnel is only measured.

:::

# Example, explained

On the branch, on each tunnel to the hub:

```
configure
 interface tun0
  quality probe stamp
  quality threshold loss 5 latency 60 jitter 30
  quality hold 5
  exit
 interface tun1
  quality probe stamp
  quality threshold loss 5 latency 60 jitter 30
  quality hold 5
  exit
 commit
```

Each tunnel is now measured with STAMP. It counts as bad with more than 5 % loss, 60 ms latency or 30 ms jitter, held for 5 seconds.

# The statements

**How to measure**

| Statement | What it does | Default |
|-----------|--------------|---------|
| `quality probe stamp` | measures with STAMP (RFC 8762): the round trip, and the loss and jitter of **each direction**. For a Prisma box at the far end | not measured |
| `quality probe icmp` | measures with ping (ICMP echo): **the round trip only**, no one-way figure. For a router of another vendor | not measured |
| `... destination <address>` | where the probes go; without it, the far end of the tunnel's /30 or /31 | the far end |

**When the path is bad**

| Statement | What it does | Default |
|-----------|--------------|---------|
| `quality threshold loss <1-100>` | the loss past which the path is bad, in % | none    |
| `quality threshold latency <1-60000>` | the mean round trip, in ms | none    |
| `quality threshold jitter <1-60000>` | the mean difference between two consecutive round trips, in ms | none    |

**When to move**

| Statement | What it does | Default |
|-----------|--------------|---------|
| `quality hold <0-3600>` | seconds the path must stay bad, or good again, before it moves | 10      |
| `quality hysteresis <0-90>` | how far under each threshold, in %, the path must be to come back | 20      |

The three thresholds may go on one line or on separate lines, and any of them may be left out.


:::info
**With no threshold, the tunnel is measured and never demoted.** This is useful to look at the figures before you decide the thresholds.

:::

# Who answers the probes

**Every box answers STAMP on every tunnel**, by itself. The hub needs no configuration for the branch to measure it, and the other way round. A device of another vendor that speaks STAMP or TWAMP Light is answered too, on a tunnel. On the WAN, never.

# What `commit check` checks

* It refuses `quality` statements with no `quality probe`.
* It refuses a tunnel with no address to probe (a /24 with no `destination`).
* It warns when a BGP session over the tunnel has no import policy: that is how the demotion reaches the routes.

# Next step

[Link quality: what demotion does to BGP](/s/wiki-en/doc/link-quality-what-demotion-does-to-bgp-FY53aQLJq4)
