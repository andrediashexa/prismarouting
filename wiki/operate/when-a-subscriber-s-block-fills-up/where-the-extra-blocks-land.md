# Where the extra blocks land

This page explains on which public address and in which port range a subscriber's extra block lands, and how to adjust that with `block-stride`.


:::info
**In short:** whenever possible, the extra block lands on the subscriber's **same public address**. Within that address, `block-stride` decides whether the blocks sit next to each other or apart.

:::

# The same public address, whenever possible

The extra block lands, whenever possible, **on the subscriber's same public address**. This is the **address pairing** that RFC 4787 REQ-2 describes and that RFC 6888 REQ-2 requires as a CGNAT default.

Why it matters: a customer going out through two addresses at the same time appears as two computers to whoever is on the other side. It is what makes a SIP call connect and have no audio: the media is announced on one address and the signaling came from another.

It is a **preference, not a rule**. If there is no free block on that address, the box hands out any other one instead of leaving the customer without traffic. How much of that held on your pool is in `show cgnat blocks`:

```
  RFC 4787 REQ-2 paired: 412 of 419 extension(s) on the holder's own address
```

# The distance between blocks: `block-stride`

`block-stride` decides the distance between the blocks of the same subscriber **within** that address:

```
configure
 nat
  cgnat
   pool residencial
    block-stride 1
    exit
   exit
  exit
 commit
```

| Value | What happens | Why choose it |
|-------|--------------|---------------|
| `0` (default) | the nearest free block on the subscriber's address | works well without thinking about it |
| `1`   | adjacent: the second block starts where the first ends | the subscriber gets one contiguous range, good for answering court orders and investigations |
| `n`   | `n × block-size` ports apart, on the same public address | spreads the subscriber out, so that observing a range from outside says little about a customer |

Rules:

* it only applies to a **dynamic** pool and is refused on a deterministic one. There, the extension comes from the reserve, which has its own placement rule, and the distance would never be read;
* changing the distance is applied **in place**: nobody drops and no block already handed out moves. It applies from the next block onward;
* it never costs traffic: if the targeted block is already held by another subscriber, the box hands out any other one.

# How to know it worked

`show cgnat blocks` counts both cases:

```
  stride 1: 412 extensions placed where it says, 7 fell back to the free list
```

Only zeros in the first column means the chosen distance does not fit this box. The box warns at the moment the pool is created and says which distance works.

# Next step

[Per-subscriber limits](/s/wiki-en/doc/per-subscriber-limits-taL61qbA17)
