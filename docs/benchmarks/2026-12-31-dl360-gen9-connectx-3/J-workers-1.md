# J. One worker

## TL;DR

With subscribers' traffic both ways and 262 thousand sessions, this profile carried 1.0 million packets a second each way (9.5 Gbps down and 2.0 up) with 0.1% lost or less, the median of three passes. As shipped, the same box carries 2.5.

> The key words **MUST**, **MUST NOT**, **SHOULD** and **MAY** are to be read as in
> [RFC 2119](https://www.rfc-editor.org/rfc/rfc2119).

## 5W2H

| | |
|---|---|
| **What** | 1 worker, 1 queue |
| **Why** | What does one core forward? |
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

VPP's main thread on CPU 0, workers on 1, 1 receive queue a port. The card is on processor 0 (CPUs 0-19 and 40-59). Governor `performance` on both servers.

## Subscribers' traffic, both ways

65,534 subscribers. Up: 80 bytes three times in four, else 250 or 1200. Down: a full frame three times in four. With 3 and 6 million sessions, a tenth of them carries nine tenths of the packets. Each row is one step, in the order it ran; loss is the worse direction's.

| Sessions | New a second | Mpps each way | Lost, each pass | Gbps down | Gbps up | Round trip, median, µs |
|---|---|---|---|---|---|---|
| 262 thousand | 0 | 2.0 | 8.15%, 8.18%, 8.07% | 16.9 | 3.6 | 1024 |
| 262 thousand | 0 | 1.5 | 0.38%, 0.03%, 0.13% | 14.1 | 2.9 | 104 |
| 262 thousand | 0 | 1.0 | 0.10%, 0.16% | 9.5 | 2.0 | 53 |
| 262 thousand | 0 | 0.5 | 0.07% | 5.0 | 1.0 | 42 |
| 3.0 million | 20,000 | 2.0 | 34.58%, 34.77%, 35.07% | 12.0 | 2.5 | 1024 |
| 3.0 million | 20,000 | 1.5 | 13.38%, 13.59%, 13.32% | 12.1 | 2.6 | 1024 |
| 3.0 million | 20,000 | 1.0 | 0.11%, 0.00%, 0.11% | 9.5 | 2.0 | 82 |
| 3.0 million | 20,000 | 0.5 | 0.00%, 0.00% | 5.0 | 1.0 | 47 |
| 6.0 million | 40,000 | 2.0 | 38.36%, 37.44%, 38.06% | 11.4 | 2.4 | 1024 |
| 6.0 million | 40,000 | 1.5 | 13.27%, 15.50%, 13.22% | 12.1 | 2.6 | 1024 |
| 6.0 million | 40,000 | 1.0 | 0.46%, 0.41%, 0.43% | 9.5 | 2.0 | 80 |
| 6.0 million | 40,000 | 0.5 | 1.10%, 0.26%, 1.27% | 5.0 | 1.0 | 51 |

A step missing from a pass was not reached: the pass goes up until it loses more than 0.1%.

## Why this result

All the steps with 262 thousand sessions, 3 passes together:

| Where | Packets |
|---|---|
| Lost going up, before VPP received them | 2,046,623 |
| Lost going up, inside VPP | 0 |
| Lost coming down, anywhere | 307,395 |
| Refused by the card when VPP sent them, either way | 0 |

The steps past the ceiling are included: they are where most of it is lost. The way down was not split between before VPP and inside it.

- **The processor is the limit, and the only profile where it plainly is (measured).** Flooded, the worker took 255 packets a call, which is a full one: there was always more waiting.
- **What it gives: the size of a core.** One worker forwarded 3.9 million packets a second of 64 bytes one way. Both ways it held 1.0 million each way, with every packet handled by the same core.

## By packet size, one way

Million packets a second, subscribers to Internet, 262 thousand sessions.

| Bytes | Flooded: forwarded | Lost | 0.1% lost or less | Gbps |
|---|---|---|---|---|
| 64 | 3.90 | 66.7% | 1.17 | 0.8 |
| 128 | 3.90 | 67.0% | 1.18 | 1.4 |
| 256 | 3.85 | 69.0% | 0.47 | 1.0 |
| 512 | 3.79 | 59.4% | 1.16 | 5.0 |
| 1024 | 3.87 | 18.8% | 1.06 | 8.9 |
| 1280 | 3.82 | 0.4% | 1.28 | 13.4 |
| 1518 | 3.23 | 0.3% | 1.18 | 14.6 |
| IMIX | 3.85 | 63.4% | 0.92 | 2.8 |

Gbps are on the wire, preamble and gap included. IMIX is 7 of 64, 4 of 594 and 1 of 1518 bytes.

```mermaid
xychart-beta
    title "Mpps, one way: bars with 0.1% lost or less, line when flooded"
    x-axis ["64", "128", "256", "512", "1024", "1280", "1518", "IMIX"]
    y-axis "Mpps" 0 --> 12
    bar [1.17, 1.18, 0.47, 1.16, 1.06, 1.28, 1.18, 0.92]
    line [3.90, 3.90, 3.85, 3.79, 3.87, 3.82, 3.23, 3.85]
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
