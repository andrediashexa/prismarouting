# Log volume and the records partition

This page shows how much log each CGNAT mode produces, and why the box keeps the records on a filesystem of their own.

# How much log

The assumptions, for order of magnitude and not precision: 200 thousand subscribers, dynamic mode, a block renegotiated \~5 times per day per active subscriber, \~40 bytes per record with IPFIX framing (the standard flow log format).

| Scenario | Records/day | Raw volume/day | One year |
|----------|------------:|---------------:|---------:|
| BPA (allocation + release) | \~2 million | \~80 MB        | tens of GB |
| Per-flow NAT (reference) | \~40 million | \~1.6 GB       | tens of TB |
| Deterministic | 0           | 0              | 0        |

This table is the business case for block-based CGNAT in one line: keeping a year of records goes from tens of terabytes to tens of gigabytes, or to nothing. It weighs on the disk of the **collector** (the server that receives and keeps the logs), not on this box's disk.

# The records have their own filesystem

The installer creates three partitions: ESP, root and `/var/log/prisma-routing`. The third volume holds the **configuration trail** and the exporter's **spill** (what is kept while the collector is not receiving).

This box does not store connection records: it exports them. What keeps them for the year the Marco Civil (Brazil's Law 12.965/2014; retention requirements differ by country) requires is the collector.


:::warning
If the log shared the filesystem with everything else, a full log would prevent the machine from writing its own configuration and its own trail, because it would be busy recording who connected to what. With its own volume, a full log is just a full log.

:::

## The volume size

* The default size is arithmetic, and the math appears on screen: \~80 MB per day for 200 thousand subscribers in dynamic mode, or about **29 GB per year**.
* Deterministic mode records no allocation at all and needs almost no space. That is why the size is an installer question, not a constant.
* The root never gets less than 8 GB.
* In an unattended install, `prisma-routing.log-gb=` answers this question on the kernel command line.

## If the volume does not mount

The volume is mounted with `nofail`. A machine that does not boot because the records volume disappeared is a machine nobody can get into to find out why.

That is why the boot self-test **reports where the records are**. Without it, a box whose volume did not mount would come up quietly writing to the root.

# Next step

[The counters segment](/s/wiki-en/doc/the-counters-segment-dV5KCYzGx1)
