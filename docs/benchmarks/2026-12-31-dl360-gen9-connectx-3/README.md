# CGNAT benchmark: DL360 Gen9 with a ConnectX-3

## TL;DR

- **Plan this box, with this card, for 15 Gbps down and 2.6 up at the evening peak**: about 10,000 subscribers like those of the first production box. It held that for ten minutes with 0.01% lost down and 0.07% up.
- **30 Gbps down and 5.2 up is the edge of this card**, with no flow control. What the tuner writes from 0.165.0 lost 0.090% to 0.164% in five runs of ten minutes, three of them under the line of 0.1%; before, it lost 0.357%. Up to 28 Gbps it loses 0.015% or less in 40 seconds. With 2 receive queues, four runs of ten minutes lost 0.064% to 0.084% ([thirty-gigabits.md](thirty-gigabits.md)). 40 was never reached, because the generator ends near 29.5.
- **The card is the limit, not the processor.** Four workers carried as much as nineteen, and at 25 Gbps the busiest was about 60% busy.
- **The settings the tuner writes are the right ones** for it, with one exception already fixed: a ConnectX-3 **MUST NOT** have 16 receive queues a port ([#774](https://github.com/andrediashexa/prismarouting/issues/774)).
- **Two defects of the product were found, and are fixed in 0.165.0**: packets were lost while the session table grew ([#776](https://github.com/andrediashexa/prismarouting/issues/776)), and a box with two processors got less session memory than it was told ([#775](https://github.com/andrediashexa/prismarouting/issues/775)). [memory-and-growth.md](memory-and-growth.md) has the before and after.
- **Two commands that monitoring runs lost about 4,000 packets each time** at 30 Gbps ([#777](https://github.com/andrediashexa/prismarouting/issues/777)). Fixed in 0.165.0 and measured here.
- **Fewer queues on the card lose less**, and that is what brought 30 within reach ([queues-and-rings.md](queues-and-rings.md#search-at-30-gbps-without-flow-control)). From 0.165.0 the tuner writes 4 workers, 4 receive queues, one transmit queue that they share, and rings of 4096 and 2048. The figure to plan with stays at 15: 30 is where the card ends, and a network needs room.
- **The card can deliver each packet to the worker that owns its subscriber**, and then a full box carries about 10% more ([owner-worker.md](owner-worker.md)). In 0.165.0.
- **With idle sessions removed by each worker, 30 Gbps pass ten minutes three times of three**, at 0.045% lost or less. That fix is in no release yet ([removing-sessions.md](removing-sessions.md)).
- **Fifteen tests are still to be done**, NAT64, LACP and a run of hours among them. They are listed one by one in [tests-to-do.md](tests-to-do.md).

> The key words **MUST**, **MUST NOT**, **SHOULD** and **MAY** are to be read as in
> [RFC 2119](https://www.rfc-editor.org/rfc/rfc2119).

## Where to read what

| Question | Report |
|---|---|
| How many subscribers can this box take? What about another card? | [capacity.md](capacity.md) |
| What happens with production's traffic, multiplied? | [production-profile.md](production-profile.md) |
| Do queues and rings give more? | [queues-and-rings.md](queues-and-rings.md) |
| What loses packets at 30 Gbps? | [thirty-gigabits.md](thirty-gigabits.md) |
| Does each packet reach the worker that owns it? | [owner-worker.md](owner-worker.md) |
| Did the fixes for memory and for the session table work? | [memory-and-growth.md](memory-and-growth.md) |
| Do the cores share the work? What about vectors? | [balance.md](balance.md) |
| Which processor does what? Is the memory on the right side? | [placement.md](placement.md) |
| Do millions of sessions cost anything? | [sessions.md](sessions.md) |
| Does it work with real TCP? | [tcp-and-udp.md](tcp-and-udp.md) |
| Can the numbers be trusted? What went wrong? | [generator.md](generator.md) |
| What did removing idle sessions lose, and what does it lose now? | [removing-sessions.md](removing-sessions.md) |
| Does it hold for hours? | [long-runs.md](long-runs.md) |
| And with IPv6? | [ipv6.md](ipv6.md) |
| What does a flood do to a card with no DPDK driver? | [kernel-path-flood.md](kernel-path-flood.md) |
| What does RFC 2544 say, size by size, and how fast does it recover? | [rfc2544.md](rfc2544.md) |
| **What was not tested yet?** | [tests-to-do.md](tests-to-do.md) |
| What comes next? | [next-steps.md](next-steps.md) |
| How does each arrangement of cores do? | the eleven profiles, [A](A-shipped.md) to [K](K-ring-4096.md), below |

Each report says why its result came out as it did, and marks what was **measured**, what was **inferred**, and what was **not found**.

## Every result in one table

| Test | Load | Result | Why |
|---|---|---|---|
| Profiles A to K | both ways, equal packets, 262 thousand sessions | 2.5 million packets a second each way, from 4 workers on | the card |
| One worker | the same | 1.0 million each way | the processor |
| Six million sessions, room made | 2.5 million each way, 40,000 new a second | 0.09% lost or less | sessions are found by hash |
| Six million sessions, table growing | the same | 1.67% lost | a worker stops while its table is moved |
| Production's mix | 15 Gbps down, ten minutes | passed | far from the ceiling |
| Production's mix | 25 Gbps down, two minutes, twice | passed | under the ceiling |
| Production's mix | 30 Gbps down, ten minutes | 0.6% lost | past the card's ceiling |
| 16 receive queues a port | both ways | a quarter to a half lost | the card; the reason inside it was not found |
| Both rings at 4096 | 30 Gbps down | 27% lost | the card refuses to send |
| 8 workers, 4 queues, receive ring 4096 | 30 Gbps down | 0.13%, 0.14% lost | less for the card to visit |
| Receiving spread over 16 workers | 30 Gbps down | no fewer lost | the processor was not the limit |
| Both defects fixed, 19 workers | 30 Gbps down, ten minutes, no flow control, two holds | 0.31%, 0.36% lost | the card |
| 2 receive queues a port, ring of 4096, 4 workers | 30 Gbps down, ten minutes, no flow control, twice | **passed**: 0.080%, 0.084% lost | fewer queues for the card to serve |
| 2 receive queues a port, ring of 4096, 2 workers | 30 Gbps down, ten minutes, no flow control | **passed**: 0.078% lost | the same |
| 2 receive queues and 1 transmit queue a port, 4 workers | the same, one hold | **passed**: 0.064% lost | fewer queues of both kinds |
| **4 and 1, each packet to its owner: what 0.165.0 writes** | the same, five holds | 0.090%, 0.095%, 0.095%, 0.104%, 0.164% lost | the card, and the removal of idle sessions after the fifth minute |
| The same, and with 2 receive queues | 20, 25 and 28 Gbps, 40 seconds, twice | 0.002% to 0.015% lost, equal | under the ceiling |
| Packets a second over SNMP | under 30 Gbps | within 0.03%, and 1.7% high once | |
| 8 workers | the same, one hold | 0.19% lost | less for the card to visit |
| 8 workers, each packet to its owner | the same, one hold | 0.20% lost | the processor was not the limit |
| The same with the sender obeying pause frames | 8 and 19 workers, ten minutes | 0.0001% and 0% lost | the loss comes in bursts; an explanation, not a recommendation |
| Each packet to its owner, 2 workers, full | 64 bytes, answered | 6.0 and 6.2 Mpps against 5.5 and 5.7 | no passage between cores |
| More of the processor's cache for the card | 30 Gbps down | no fewer lost; twice as many with all of it | the cache was not the cause |
| Table growing, fixed | up to 6 million sessions | 0.09% lost or less, from 1.86% | the room is there from the start |
| `show bpa pool`, `show memory main-heap` | under 30 Gbps | about 4,000 packets lost each time | the workers are held for 10 ms |
| 25 Gbps down, ten minutes | | void | the box forgot the generator's MAC address |
| TCP with TRex | 1.9 Gbps | 0.003% lost | the generator ended first |

## 5W2H

| | |
|---|---|
| **What** | Eleven profiles of the same box, and then production's traffic multiplied, queues and rings, many sessions, TCP, and the work of each core |
| **Why** | To know what the box carries, and whether the tuner's choices are the right ones |
| **Who** | Whoever sizes a box, tunes one, or changes the tuner |
| **Where** | An HP DL360 Gen9 under test, an HP DL380p Gen8 generating, two 40G links |
| **When** | 2026-12-31, Prisma Routing 0.164.0 with the fix of #774; and 2027-01-01, with those of #775, #776 and #29 |
| **How** | Loads after RFC 2544, with subscribers' traffic both ways added; loss counted between the wire and what the box sent |
| **How much** | 33 runs both ways, 13 by packet size, 96 trials of queues and rings, fourteen holds of ten minutes, five shorter, and the rest in each report |

## Setup

```mermaid
flowchart LR
    subgraph G["Generator: DL380p Gen8, 2x E5-2630"]
        A["port 1<br/>65,534 subscribers<br/>100.64.0.0/16"]
        Z["port 2<br/>the Internet<br/>198.19.0.0/20"]
    end
    subgraph X["Prisma: DL360 Gen9, 2x E5-2698 v4"]
        I["inside port<br/>ConnectX-3, 40G"] --> W["VPP workers<br/>CGNAT, BPA"] --> E["outside port<br/>ConnectX-3, 40G"]
    end
    A -->|40G| I
    E -->|40G| Z
```

The box has two Xeon E5-2698 v4 and 128 GB, the generator two Xeon E5-2630. The CGNAT is BPA, 100.64.0.0/16 to 198.18.0.0/22, blocks of 256 ports, four a subscriber at most. The governor was `performance` on both. The bus, the processors and the memory are in [placement.md](placement.md). The CGNAT had 18 GB of memory: with the 1 GB it starts with, it refused sessions past 2.49 million ([#775](https://github.com/andrediashexa/prismarouting/issues/775)). From 2027-01-01 on it has 8 GB, written by the tuner with that fixed.

## Every profile

Million packets a second with 0.1% lost or less. "Both ways" is subscribers' traffic with 262 thousand sessions, the median of three passes. The others are one way, by size in bytes: the median of three passes for A, one pass for the rest.

| Profile | What changes | Both ways, Mpps each | Its passes | 64 | 128 | 512 | IMIX | 1518 |
|---|---|---|---|---|---|---|---|---|
| [A](A-shipped.md) | As shipped | **2.5** | 2.5, 2.5, 2.5 | 5.06 | 5.46 | 2.52 | 3.37 | 3.23 |
| [B](B-ht-workers.md) | Workers on both threads of a core | **2.5** | 2.5, 1.5, 2.5 | 3.37 | 2.02 | 2.27 | 1.69 | 2.76 |
| [C](C-smt-off.md) | Hyper-Threading off | **2.5** | 2.5, 2.5, 2.5 | 3.93 | 4.90 | 2.28 | 3.36 | 3.23 |
| [D](D-control-cpu1.md) | Control plane on the other processor | **2.5** | 2.5, 2.0, 2.5 | 3.93 | 4.90 | 2.52 | 3.85 | 3.23 |
| [E](E-control-cpu1-mem.md) | Control plane and its memory on the other processor | **2.5** | 2.5, 2.5, 2.5 | 4.77 | 3.17 | 2.64 | 4.58 | 2.97 |
| [F](F-far-cpu.md) | Dataplane on the wrong processor | **2.5** | 2.5, 2.0, 2.5 | 4.78 | 4.63 | 2.52 | 4.85 | 3.23 |
| [G](G-workers-8.md) | Eight workers | **2.5** | 2.5, 2.5, 2.5 | 6.47 | 9.27 | 2.67 | 5.14 | 3.24 |
| [H](H-workers-4.md) | Four workers | **2.5** | 2.5, 2.5, 2.5 | 6.17 | 4.89 | 2.43 | 4.64 | 3.23 |
| [I](I-workers-2.md) | Two workers | **1.5** | 1.5, 1.0, 1.5 | 1.46 | 2.70 | 2.07 | 1.43 | 2.18 |
| [J](J-workers-1.md) | One worker | **1.0** | 1.0, 1.5, 0.5 | 1.17 | 1.18 | 1.16 | 0.92 | 1.18 |
| [K](K-ring-4096.md) | Longer rings | **2.0** | 2.5, 1.5, 2.0 | 9.04 | 9.27 | 3.49 | 6.50 | 3.16 |

```mermaid
xychart-beta
    title "Both ways, 262 thousand sessions: Mpps each way with 0.1% lost or less"
    x-axis ["A", "B", "C", "D", "E", "F", "G", "H", "I", "J", "K"]
    y-axis "Mpps" 0 --> 3
    bar [2.50, 2.50, 2.50, 2.50, 2.50, 2.50, 2.50, 2.50, 1.50, 1.00, 2.00]
```

**Read one way with care.** Profile A's own three passes at 64 bytes went from 3.9 to 5.6. A difference of that size between two profiles says nothing.

### By number of workers

```mermaid
xychart-beta
    title "64 bytes one way, flooded: Mpps by workers"
    x-axis ["1", "2", "4", "8", "19"]
    y-axis "Mpps" 0 --> 10
    line [3.90, 6.88, 9.17, 9.21, 9.18]
```

From four workers on, 64 bytes one way is the generator's ceiling and not the box's. One worker forwarded 3.9 million packets a second, and two 6.9.

## What to do with this

- A box with a ConnectX-3 **MUST** have 8 receive queues a port at most. The tuner does it from the release that has #774.
- An operator **SHOULD** leave the cores and Hyper-Threading as the tuner sets them.
- Workers on both threads of a core **SHOULD NOT** be used: they won nothing, and lost at most sizes one way.
- The transmit ring **MUST NOT** be made longer than 1024 on this card. The receive ring **SHOULD** be left alone with 19 workers.
- A figure for planning **MUST** come from a test without flow control: pause frames hide the loss on this bench and may not be obeyed in a network.
- Nothing that polls the box **MAY** run `show bpa pool` or `show memory main-heap` on a release without the fix of #777.
- A box with this card **SHOULD** be planned for 15 Gbps down at the peak, and its packets a second watched: 2.4 million, both ways together.
- A benchmark of a CGNAT **MUST** send both ways and **MUST** open sessions never seen before in every trial. The first version of this one did neither, and missed two of its three worst findings.

## Limits of these tests

- **The generator's limits.** It sends about 13.6 million small packets a second when nothing comes back and about 9.2 when everything does. At 64 and 128 bytes one way, with four workers or more, the box forwarded nearly all it was sent: the flooded figures are the least it does.
- **UDP only at these rates.** TCP was measured apart, at 1.9 Gbps, where the traffic generator itself ended. Every subscriber behaves like every other.
- **Both ports are one card in one PCIe 3.0 x8 slot**, in both servers.
- **One memory module a processor** in the Prisma server, one channel of four. Filling the others was not tested.
- **Short trials**: 5 seconds one way and 4 both ways, not the 60 of RFC 2544. Three of 60 seconds are in [sessions.md](sessions.md), and ten minutes in [production-profile.md](production-profile.md).
- **Loss at the 0.1% line comes and goes.** Near it the same load passes once and fails the next time, so a difference between two profiles smaller than their spread means nothing.
- **One pass** for the sizes one way, except the profile as shipped, which has three. Both ways, three of every profile.
- **From 256 to 1024 bytes, flooded one way, 8% to 57% is lost before the dataplane sees it**, with four workers or more. The card is where it is dropped; why was not found.
- **These are not the figures of another card.** A card with its own DPDK driver was not tested.
