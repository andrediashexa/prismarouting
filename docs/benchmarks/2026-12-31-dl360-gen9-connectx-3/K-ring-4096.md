# K. Longer rings

## TL;DR

With subscribers' traffic both ways and 262 thousand sessions, this profile carried 2.0 million packets a second each way (18.6 Gbps down and 3.9 up) with 0.1% lost or less, the median of three passes. As shipped, the same box carries 2.5.

> The key words **MUST**, **MUST NOT**, **SHOULD** and **MAY** are to be read as in
> [RFC 2119](https://www.rfc-editor.org/rfc/rfc2119).

## 5W2H

| | |
|---|---|
| **What** | 4096 descriptors a queue where VPP's default is 1024 |
| **Why** | Do longer rings lose less, and what do they cost in latency? |
| **Who** | Whoever sizes or tunes a Prisma Routing box |
| **Where** | An HP DL360 Gen9, two Xeon E5-2698 v4, one ConnectX-3 with two 40G ports |
| **When** | 2026-12-31, Prisma Routing 0.164.0 with the fix of [#774](https://github.com/andrediashexa/prismarouting/issues/774) |
| **How** | A DPDK generator against the BPA CGNAT, 100.64.0.0/16 to 198.18.0.0/22, blocks of 256 ports, four a subscriber at most |
| **How much** | 1 pass by packet size, 3 both ways |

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

VPP's main thread on CPU 0, workers on 1-19, 8 receive queues a port. The card is on processor 0 (CPUs 0-19 and 40-59). Governor `performance` on both servers.

## Subscribers' traffic, both ways

65,534 subscribers. Up: 80 bytes three times in four, else 250 or 1200. Down: a full frame three times in four. With 3 and 6 million sessions, a tenth of them carries nine tenths of the packets. Each row is one step, in the order it ran; loss is the worse direction's.

| Sessions | New a second | Mpps each way | Lost, each pass | Gbps down | Gbps up | Round trip, median, µs |
|---|---|---|---|---|---|---|
| 262 thousand | 0 | 2.0 | 0.09%, 0.15%, 0.10% | 18.6 | 3.9 | 40 |
| 262 thousand | 0 | 2.5 | 0.07%, 0.16% | 23.2 | 4.8 | 73 |
| 262 thousand | 0 | 3.0 | 2.66% | 25.3 | 5.8 | 1024 |
| 262 thousand | 0 | 1.5 | 0.07% | 14.1 | 2.9 | 31 |
| 3.0 million | 20,000 | 2.0 | 0.28%, 0.26%, 0.24% | 18.6 | 3.9 | 40 |
| 3.0 million | 20,000 | 1.5 | 0.36%, 0.18%, 0.41% | 14.0 | 2.9 | 32 |
| 3.0 million | 20,000 | 1.0 | 0.03%, 0.04%, 0.03% | 9.6 | 2.0 | 29 |
| 6.0 million | 40,000 | 2.0 | 0.14%, 0.12%, 0.14% | 18.6 | 3.9 | 41 |
| 6.0 million | 40,000 | 1.5 | 1.36%, 1.30%, 1.38% | 13.9 | 2.9 | 32 |
| 6.0 million | 40,000 | 1.0 | 0.02%, 0.04%, 0.01% | 9.6 | 2.0 | 29 |

A step missing from a pass was not reached: the pass goes up until it loses more than 0.1%.

> [!NOTE]
> **With 3 and 6 million sessions the loss is mostly not the profile's.** While a worker's session table grows it stops taking packets
> ([#776](https://github.com/andrediashexa/prismarouting/issues/776)). With the room already made, the shipped profile carried 6 million sessions at 2.5 Mpps each way with 0.09% lost or less.

## Why this result

All the steps with 262 thousand sessions, 3 passes together:

| Where | Packets |
|---|---|
| Lost going up, before VPP received them | 576 |
| Lost going up, inside VPP | 0 |
| Lost coming down, anywhere | 360,484 |
| Refused by the card when VPP sent them, either way | 627,328 |

The steps past the ceiling are included: they are where most of it is lost. The way down was not split between before VPP and inside it.

- **The longer receive ring cured the way in (measured).** With 262 thousand sessions, all three passes together lost 576 packets going up, against 87,010 for profile A.
- **The way down then lost more (measured).** It passed 0.1% at 2.0 or 2.5 million each way, a step or two before profile A. In the one trial that reached 3.0, the card also refused 627,328 packets that VPP asked it to send. Profile A had none refused.
- **Why small packets one way got better.** A longer receive ring holds a burst while a worker is busy, and one way nothing competes for the way out.
- **Why both ways got worse (inferred).** The transmit ring was 4096 too, for 19 queues on each port. The later test separated the two rings: the long transmit ring is the harmful one. See [queues-and-rings.md](queues-and-rings.md).

## By packet size, one way

Million packets a second, subscribers to Internet, 262 thousand sessions.

| Bytes | Flooded: forwarded | Lost | 0.1% lost or less | Gbps |
|---|---|---|---|---|
| 64 | 9.24 | 0.2% | 9.04 | 6.1 |
| 128 | 9.47 | 0.2% | 9.27 | 11.0 |
| 256 | 7.22 | 35.2% | 7.25 | 16.0 |
| 512 | 4.04 | 56.6% | 3.49 | 14.8 |
| 1024 | 4.38 | 8.3% | 3.74 | 31.3 |
| 1280 | 3.82 | 0.2% | 3.39 | 35.3 |
| 1518 | 3.23 | 0.2% | 3.16 | 38.9 |
| IMIX | 7.89 | 11.7% | 6.50 | 19.8 |

Gbps are on the wire, preamble and gap included. IMIX is 7 of 64, 4 of 594 and 1 of 1518 bytes.

```mermaid
xychart-beta
    title "Mpps, one way: bars with 0.1% lost or less, line when flooded"
    x-axis ["64", "128", "256", "512", "1024", "1280", "1518", "IMIX"]
    y-axis "Mpps" 0 --> 12
    bar [9.04, 9.27, 7.25, 3.49, 3.74, 3.39, 3.16, 6.50]
    line [9.24, 9.47, 7.22, 4.04, 4.38, 3.82, 3.23, 7.89]
```

## Limits of this test

- **The generator's limits.** It sends about 13.6 million small packets a second when nothing comes back and about 9.2 when everything does. At 64 and 128 bytes one way, with four workers or more, the box forwarded nearly all it was sent: the flooded figures are the least it does.
- **UDP only at these rates.** TCP was measured apart, at 1.9 Gbps, where the traffic generator itself ended. Every subscriber behaves like every other.
- **Both ports are one card in one PCIe 3.0 x8 slot**, in both servers.
- **One memory module a processor** in the Prisma server, one channel of four. Filling the others was not tested.
- **Short trials**: 5 seconds one way and 4 both ways, not the 60 of RFC 2544. Three of 60 seconds are in [sessions.md](sessions.md), and ten minutes in [production-profile.md](production-profile.md).
- **Loss at the 0.1% line comes and goes.** Near it the same load passes once and fails the next time, so a difference between two profiles smaller than their spread means nothing.
- **One pass** for the sizes one way, except the profile as shipped, which has three. Both ways, three of every profile.

Every profile side by side, and the other tests: [README.md](README.md).
