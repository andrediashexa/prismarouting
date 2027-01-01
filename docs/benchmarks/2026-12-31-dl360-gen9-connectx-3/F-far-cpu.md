# F. Dataplane on the wrong processor

## TL;DR

With subscribers' traffic both ways and 262 thousand sessions, this profile carried 2.5 million packets a second each way (23.2 Gbps down and 4.8 up) with 0.1% lost or less, the median of three passes. As shipped, the same box carries 2.5.

> The key words **MUST**, **MUST NOT**, **SHOULD** and **MAY** are to be read as in
> [RFC 2119](https://www.rfc-editor.org/rfc/rfc2119).

## 5W2H

| | |
|---|---|
| **What** | Main thread and workers on processor 1, the card on processor 0 |
| **Why** | What does crossing the link between the processors cost? |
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

VPP's main thread on CPU 20, workers on 21-39, 8 receive queues a port. The card is on processor 0 (CPUs 0-19 and 40-59). Governor `performance` on both servers.

## Subscribers' traffic, both ways

65,534 subscribers. Up: 80 bytes three times in four, else 250 or 1200. Down: a full frame three times in four. With 3 and 6 million sessions, a tenth of them carries nine tenths of the packets. Each row is one step, in the order it ran; loss is the worse direction's.

| Sessions | New a second | Mpps each way | Lost, each pass | Gbps down | Gbps up | Round trip, median, µs |
|---|---|---|---|---|---|---|
| 262 thousand | 0 | 2.0 | 0.05%, 0.02%, 0.08% | 18.6 | 3.9 | 39 |
| 262 thousand | 0 | 2.5 | 0.01%, 0.11%, 0.03% | 23.2 | 4.8 | 74 |
| 262 thousand | 0 | 3.0 | 0.76%, 0.87% | 27.4 | 5.8 | 434 |
| 3.0 million | 20,000 | 2.0 | 0.35%, 0.35%, 0.33% | 18.6 | 3.9 | 40 |
| 3.0 million | 20,000 | 1.5 | 0.53%, 0.54%, 0.52% | 14.0 | 2.9 | 32 |
| 3.0 million | 20,000 | 1.0 | 0.01%, 0.02%, 0.02% | 9.6 | 2.0 | 30 |
| 6.0 million | 40,000 | 2.0 | 0.03%, 0.05%, 0.09% | 18.6 | 3.9 | 41 |
| 6.0 million | 40,000 | 2.5 | 1.60%, 1.62%, 1.72% | 22.8 | 4.8 | 76 |

A step missing from a pass was not reached: the pass goes up until it loses more than 0.1%.

> [!NOTE]
> **With 3 and 6 million sessions the loss is mostly not the profile's.** While a worker's session table grows it stops taking packets
> ([#776](https://github.com/andrediashexa/prismarouting/issues/776)). With the room already made, the shipped profile carried 6 million sessions at 2.5 Mpps each way with 0.09% lost or less.

## Why this result

All the steps with 262 thousand sessions, 3 passes together:

| Where | Packets |
|---|---|
| Lost going up, before VPP received them | 54,442 |
| Lost going up, inside VPP | 163 |
| Lost coming down, anywhere | 220,985 |
| Refused by the card when VPP sent them, either way | 0 |

The steps past the ceiling are included: they are where most of it is lost. The way down was not split between before VPP and inside it.

- **Crossing between the processors was not the first limit (measured).** The card gave up at the same load as in profile A, so the cost of the crossing did not show in throughput.
- **It is still the wrong place.** One pass of three gave 2.0, and in every pass a few packets were dropped between workers, which profile A never had. Every packet crosses the link between the processors at least twice.
- **With a faster card this result MUST NOT be reused.** Once the card is not the limit, the crossing can become one.

## By packet size, one way

Million packets a second, subscribers to Internet, 262 thousand sessions.

| Bytes | Flooded: forwarded | Lost | 0.1% lost or less | Gbps |
|---|---|---|---|---|
| 64 | 9.20 | 0.4% | 4.78 | 3.2 |
| 128 | 9.47 | 0.4% | 4.63 | 5.5 |
| 256 | 7.26 | 34.6% | 5.06 | 11.2 |
| 512 | 4.02 | 56.8% | 2.52 | 10.7 |
| 1024 | 4.36 | 8.5% | 3.46 | 28.9 |
| 1280 | 3.83 | 0.1% | 3.28 | 34.1 |
| 1518 | 3.23 | 0.1% | 3.23 | 39.8 |
| IMIX | 7.95 | 10.7% | 4.85 | 14.8 |

Gbps are on the wire, preamble and gap included. IMIX is 7 of 64, 4 of 594 and 1 of 1518 bytes.

```mermaid
xychart-beta
    title "Mpps, one way: bars with 0.1% lost or less, line when flooded"
    x-axis ["64", "128", "256", "512", "1024", "1280", "1518", "IMIX"]
    y-axis "Mpps" 0 --> 12
    bar [4.78, 4.63, 5.06, 2.52, 3.46, 3.28, 3.23, 4.85]
    line [9.20, 9.47, 7.26, 4.02, 4.36, 3.83, 3.23, 7.95]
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
