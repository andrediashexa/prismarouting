# Memory for the full BGP table

This page is for you if you will receive the full BGP table from one or more transits. In that case 6 GB is not enough: routing alone comes to take more than a gigabyte.


:::info
**In short:** a full IPv4 table takes about 1.4 GB. Use 16 GB of RAM with one full transit, and 32 GB with two transits plus IPv6.

:::

# How much routing takes

6 GB is the floor for a box that does **not** carry a full table. Receiving a full IPv4 table from a transit, routing alone comes to take about **1.4 GB** of RAM.

Measured with one session and one million prefixes: `bgpd` ended up with \~840 MB and `zebra` with \~550 MB, against 37 MB combined on a box that only receives a default route. Each additional transit with a full table adds again, and IPv6 adds on top.

| Peering scenario | RAM for routing alone | Recommended machine floor |
|------------------|----------------------:|--------------------------:|
| Default route only | \~40 MB               | 6 GB                      |
| One full IPv4 table | \~1.4 GB              | 16 GB                     |
| Two transits with full tables, plus IPv6 | more than that        | 32 GB                     |

# Why 8 GB is tight

The dataplane reserves most of the RAM in hugepages (large memory pages for its use only). Without tuning, it leaves `máx(2, RAM/4)` GB for everything else. `system memory control-plane <GB>` changes that number (see [Cores and memory: what the dataplane uses](/s/wiki-en/doc/cores-and-memory-what-the-dataplane-uses-Zg3LTaZhXh), section *Memory by role*).

On a 6 GB box that is 2 GB, and a full table alone already takes almost all of it. That is why 8 GB is already tight and 16 GB is the sensible number.


:::info
**There is no memory limit configured for routing, and that is deliberate.** A tight limit does not make BGP slower: it kills `bgpd` in the middle of convergence, the service restarts five seconds later, converges again and dies again.

What protects the box is the other side. The dataplane is outside the choice of the OOM killer (the kernel mechanism that kills a process when memory runs out). When memory runs out, the kernel picks the routing process itself that grew, and the box keeps forwarding with what it has already learned. The boot self-test says on screen whether that protection is in effect.

:::

# See also

* [BGP configuration](/s/wiki-en/doc/bgp-configuration-ykey7SaE44)
* Back to [Sizing and requirements](/s/wiki-en/doc/sizing-and-requirements-IHPnUSMSom)
