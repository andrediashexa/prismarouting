# How many public addresses

This page shows how many public addresses your subscriber count needs, in each CGNAT mode.

# In deterministic mode

In **deterministic mode** each subscriber has a fixed port block, calculated by a formula. Every subscriber occupies its block, whether online or not. The math is direct:

```
public addresses = subscribers × block-size ÷ 64512
```

(64512 is the usable port range, from 1024 to 65535.)

| Subscribers | Block | Addresses | Prefix |
|------------:|------:|----------:|--------|
| 50,000      | 512   | \~397     | `/23`  |
| 100,000     | 512   | \~794     | `/22`  |
| 200,000     | 512   | \~1,588   | `/21`  |
| 200,000     | 256   | \~794     | `/22`  |
| 200,000     | 1024  | \~3,175   | `/20`  |

# In dynamic mode

**Dynamic mode** allocates only for those who are using it. So oversubscription fits and the need for addresses drops considerably, in exchange for generating logs again.

## Size by the number the box guarantees

The **workers** are the cores the dataplane uses to process packets. On a box with more than one worker, the blocks of a dynamic pool are **split among the workers**:

* each block belongs to a single worker;
* each subscriber goes out through a single worker.

The two splits are calculated in different ways, so they do not always match. A subscriber can get "no free block" while there are blocks left in another worker's slice.

That is why `show cgnat pool` shows **two** numbers for a dynamic pool:

```
capacity     768 subscribers (usable 768)
             384 whatever the addresses are: blocks are sharded 2 ways and a subscriber draws only from its own worker's slice
```

* The first is the **ceiling**: what the pool serves if subscribers are spread perfectly across the workers.
* The second is the **guaranteed floor**: what the pool serves regardless of which internal addresses are online.

**Size by the second.** The first depends on luck in the addressing plan, and luck is not a number you can buy against.

The second line only appears when there is something to lose. A pool with blocks to spare for every internal address loses nothing to the split, and in that case the box prints only the ceiling.

## How much you lose in practice

The gap between the two numbers shrinks quickly as the pool grows relative to the number of workers. Measured, with subscribers spread randomly across the internal range:

| Blocks in the pool | Workers | Guaranteed | Served in practice | Loss |
|-------------------:|--------:|-----------:|-------------------:|-----:|
| 12                 | 2       | 6          | \~10.6             | 11%  |
| 48                 | 4       | 12         | \~43.3             | 10%  |
| 192                | 4       | 48         | \~183              | 4\.5% |
| 768                | 8       | 96         | \~742              | 3\.4% |
| 7,936              | 8       | 992        | \~7,848            | 1\.1% |

The loss **disappears** when internal addresses are handed out in sequence from the start of the range. That is the case of a DHCP pool filling from the bottom up. A contiguous addressing plan loses nothing; a patchy plan loses what the rightmost column says.


:::warning
In dynamic mode, **a small pool with many workers is the worst case**. A 12-block pool with 8 workers guarantees a single subscriber. If the pool is small by choice (and in dynamic mode it usually is, since it exists precisely to save IPv4), prefer fewer workers or a larger pool over finding this out with the customer on the line.

:::

# The block size


:::info
A smaller block saves addresses and squeezes the subscriber. 512 ports serve ordinary residential use with room to spare. Below 256, applications that open many simultaneous connections (a browser with many tabs, a torrent client) start hitting the limit. Watch with `show cgnat top` before reducing.

:::

# Next step

[Log volume and the records partition](/s/wiki-en/doc/log-volume-and-the-records-partition-QQhSkoFkKs)
