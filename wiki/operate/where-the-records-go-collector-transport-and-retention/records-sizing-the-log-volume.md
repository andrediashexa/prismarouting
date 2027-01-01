# Records: sizing the log volume

This page helps you choose the size of the log volume. **The size of the volume is how long the box can hold out against an unreachable collector.**


:::info
**In short:** on the default 30 GB, with one transport enabled and 200 thousand subscribers in BPA, the box holds out for about 267 days of collector outage over IPFIX over TCP, or 53 days over syslog. Nothing on the volume is the connection history: it only covers collector outages.

:::

# Where you choose it

The installer asks how many gigabytes to give the trail and spill volume. The default is 30 GB. In an unattended installation, the answer goes in `prisma-routing.log-gb=<n>` or `log-gb` in the answer file.

# How the ceiling is computed

Each transport's spill stops at a ceiling taken from the volume:


1. It starts from the size the filesystem reports.
2. It takes off the larger of 1 GB and a tenth. That is kept back for the configuration trail and, on a box that is the BNG, the PPPoE session history.
3. It divides the rest between the TCP transports enabled (IPFIX over TCP and syslog: half each when both are on).
4. It is never less than 256 MB.

What goes past the ceiling is discarded and counted.

On the default 30 GB the filesystem reports 30,065 MB, and one transport gets 27,059 MB.


:::warning
**Without a volume of its own, the ceiling drops to 256 MB.** If the spill is not on a volume of its own (the volume did not mount at boot, for example), a larger spill would fill the system's own disk and stop the box saving its configuration. `show cgnat logging` says which of the two it is, under each transport's `file` line, and how many days its ceiling holds.

:::

# How long the ceiling holds

The sum starts from about 2 million records a day for 200 thousand subscribers in BPA mode. The spill holds what goes on the wire: IPFIX over TCP sends each record as a message of its own, about 53 bytes, and a syslog line takes about 267.

On the default 30 GB, with one transport enabled (27,059 MB):

| Subscribers in BPA mode | IPFIX over TCP per day | What 27,059 MB holds | syslog per day | What 27,059 MB holds |
|-------------------------|-----------------------:|----------------------|---------------:|----------------------|
| 50 thousand             | 27 MB                  | about 3 years        | 134 MB         | about 7 months       |
| 200 thousand            | 106 MB                 | about 267 days       | 534 MB         | about 53 days        |
| 1 million               | 530 MB                 | about 53 days        | 2\.7 GB        | about 10 days        |

* With both transports enabled, each holds half of that.
* At the fixed 256 MB ceiling, 200 thousand subscribers hold about 2 days over IPFIX and half a day over syslog.

It is an order-of-magnitude estimate, with a block renegotiated about five times a day per active subscriber. Your block churn, and the length of your subscribers' identities in syslog, change the number. In deterministic mode without `reserve` almost nothing is exported, and the volume serves practically only the trail.


:::warning
**A collector down for longer than the ceiling holds is record loss**, and so is a full volume. The spill starts being discarded (counted, but discarded), and those records never reach the collector. Monitor the collector, not just the box: the spill is there to cover a short outage, not to replace the collector.

:::

# Two-disk mirror

If the box has a second disk, the installer offers to mirror this volume onto it. What is there are records the collector has not yet received. A disk that takes them with it opens a hole in the year of retention that nothing on the box can rebuild.

# Next step

[Records: checking the export](/s/wiki-en/doc/records-checking-the-export-Toy7hNCk2a)
