# Public addresses, log volume and the counters segment

How many public addresses your subscriber count needs, how much log that produces, and the counters segment. This page is part of [Sizing and requirements](/s/wiki/doc/sizing-and-requirements-IHPnUSMSom).

# The counters segment, which brings down the dataplane when it fills

The dataplane publishes all its counters in a memory segment of **fixed** size. Each interface it carries takes a share of that segment — about 2.4 kB, plus 200 bytes per dataplane thread —, and the segment does not grow.

When it fills up, the dataplane **does not refuse the next interface: it aborts**. The box loses all forwarding, at once, and writes no explanation before going down.

The factory size is the dataplane's own: **32 MB**. How much fits in it depends on the number of threads, because each thread adds counters to every interface. Measured with VLAN subinterfaces: a single-thread box aborted after **7,800**, a three-thread box after **5,100**, and an eight-thread box — what an eight-core machine gets — after **3,300**. With the segment at 1 GB, a box reached 40,000 interfaces, which is where the measurement stopped and not where it hit a limit.

**An ordinary CGNAT box does not come close to this.** A subscriber is not an interface: 200 thousand subscribers behind a pool share a handful of ports. Who comes close is whoever creates **one interface per customer** - one QinQ subinterface per subscriber, for example, or a PPPoE session, which is an interface too.


:::info
**The box sizes this segment by itself, from what its configuration makes the dataplane carry.** At boot it counts the interfaces the configuration file names, the Linux side of each pair the dataplane keeps with Linux, and the maximum of PPPoE sessions the configuration allows, and reserves for each one **three times what its counters weigh** on the threads the box is going to run: about 7.9 kB on one thread, 12.1 kB on eight. Three times because growing the counters table needs the old copy and the new one at the same time, and the measured abort reached 2.5 times the weight.

If those interfaces fit in the factory 32 MB, it **writes nothing** - reserving less than what the dataplane already gives for free would only take counters away from your box. And it never gives the segment more than a quarter of the memory the control plane keeps: a configuration that would ask for more gets that ceiling, and the boot tuning says how many interfaces it holds.

:::

Apart from PPPoE sessions, whose maximum the configuration declares, what no configuration file has is the interface created **while the box is running**. If your topology creates interfaces at runtime, the number is yours and is in the next section.

**The new size only takes effect on the next dataplane start.** The segment is read when it comes up and never grows afterwards: if you create thousands of subinterfaces on a box that is already running, they consume the segment that box came up with. The calculation goes into the dataplane configuration file on the next boot, and takes effect from there.

The boot self-test prints how much of the segment is used, over how many interfaces, and **who chose the size**:

```
  [ ok ] statistics segment: 4.20M of 31.99M used, 3 interface(s)
        size: VPP's own default, which this product does not set
```

There are three possible answers on that last line: the dataplane default, `chosen by prisma-routing-tune from this box's configuration` when the box calculated it, and `set in /etc/prisma-routing/vpp-base.conf` when it was you.

Past half, this becomes a warning. Past three quarters it becomes a **failure**, with what happens when it fills up and what to do about it. Three quarters, and not ninety percent, because the last piece is not usable: the counters table is a single block of memory, and growing means copying it whole, which requires the old copy and the new one at the same time.

## How to choose the size yourself

In `/etc/prisma-routing/vpp-base.conf`, which is the base file you edit:

```
statseg {
  size 256M
}
```

Reboot the box afterwards. The automatic boot tuning **never overwrites** this section: it appends the blocks it calculates **after** what is in this file, and when a `statseg` of yours exists it writes none - the number becomes entirely yours, even if it is smaller than its own calculation would ask for.


:::warning
**This segment is RAM taken from everything else.** Do not ask for 1 GB on a 6 GB box as a precaution. Ask for what your topology's number of interfaces calls for, and check in the next boot's self-test how much of it is actually being used.

:::

# How many public addresses

In **deterministic mode** every subscriber occupies its block whether online or not. The math is direct:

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

**Dynamic mode** allocates only for those who are using it, so oversubscription fits and the need drops considerably — in exchange for generating logs again.

## In dynamic mode, size by the number the box guarantees

On a box with more than one worker, the blocks of a dynamic pool are **split among the workers**: each block belongs to a single worker, and each subscriber goes out through a single worker. The two splits are calculated in different ways, so they do not always match - a subscriber can get "no free block" while there are blocks left in another worker's slice.

That is why `show cgnat pool` shows **two** numbers for a dynamic pool:

```
capacity     768 subscribers (usable 768)
             384 whatever the addresses are: blocks are sharded 2 ways and a subscriber draws only from its own worker's slice
```

* the first is the **ceiling**: what the pool serves if subscribers are spread perfectly across the workers;
* the second is the **guaranteed floor**: what the pool serves regardless of which internal addresses are online.

**Size by the second.** The first depends on luck in the addressing plan, and luck is not a number you can buy against.

The second line only appears when there is something to lose. A pool with blocks to spare for every internal address loses nothing to the split, and in that case the box prints only the ceiling.

The gap between the two shrinks quickly as the pool grows relative to the number of workers. Measured, with subscribers spread randomly across the internal range:

| Blocks in the pool | Workers | Guaranteed | Served in practice | Loss |
|-------------------:|--------:|-----------:|-------------------:|-----:|
| 12                 | 2       | 6          | \~10.6             | 11%  |
| 48                 | 4       | 12         | \~43.3             | 10%  |
| 192                | 4       | 48         | \~183              | 4\.5% |
| 768                | 8       | 96         | \~742              | 3\.4% |
| 7,936              | 8       | 992        | \~7,848            | 1\.1% |

And the loss **disappears** when internal addresses are handed out in sequence from the start of the range, which is the case of a DHCP pool filling from the bottom up. A contiguous addressing plan loses nothing; a patchy plan loses what the rightmost column says.


:::warning
The practical conclusion: in dynamic mode, **a small pool with many workers is the worst case**. A 12-block pool with 8 workers guarantees a single subscriber. If the pool is small by choice - and in dynamic mode it usually is, since it exists precisely to save IPv4 - prefer fewer workers or a larger pool over finding this out with the customer on the line.

:::


:::info
A smaller block saves addresses and squeezes the subscriber. 512 ports serve ordinary residential use with room to spare; below 256, applications that open many simultaneous connections (a browser with many tabs, a torrent client) start hitting the limit. Watch with `show cgnat top` before reducing.

:::

# Log volume

Explicit assumptions, for order of magnitude and not precision: 200 thousand subscribers, dynamic mode, a block renegotiated \~5 times per day per active subscriber, \~40 bytes per record with IPFIX framing.

| Scenario | Records/day | Raw volume/day | One year |
|----------|------------:|---------------:|---------:|
| BPA (allocation + release) | \~2 million | \~80 MB        | tens of GB |
| Per-flow NAT (reference) | \~40 million | \~1.6 GB       | tens of TB |
| Deterministic | 0           | 0              | 0        |

## The records have their own filesystem

The installer creates three partitions — ESP, root and `/var/log/prisma-routing` — instead of putting everything together. What lives on the third volume is the **configuration trail** and the exporter's **spill**: this box does not store connection records, it exports them, and what keeps them for the year the Marco Civil (Brazil's Law 12.965/2014; retention requirements differ by country) requires is the collector.


:::warning
Sharing the filesystem with everything else, a log that fills up prevents the machine from writing its own configuration and its own trail, because it is busy recording who connected to what. With its own volume, a full log is just a full log.

:::

The default size is arithmetic and the math appears on screen: \~80 MB per day for 200 thousand subscribers in dynamic mode, or about **29 GB per year**. Deterministic mode records no allocation at all and needs almost no space — which is why this is a question and not a constant. The root never gets less than 8 GB.

In an unattended install, `prisma-routing.log-gb=` answers this question on the kernel command line.

The volume is mounted with `nofail`: a machine that does not boot because the records volume disappeared is a machine nobody can get into to find out why. That is why the boot self-test **reports where the records are** — without it, a box whose volume did not mount comes up quietly writing to the root.

This table is the business case for block-based CGNAT in one line: keeping a year of records goes from tens of terabytes to tens of gigabytes — or to nothing. It is an argument about the **collector's** disk, not this box's.

# See also

* [Sizing and requirements](/s/wiki/doc/sizing-and-requirements-IHPnUSMSom) — the page that brings this subject together
