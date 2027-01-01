# A. As shipped

## TL;DR

With subscribers' traffic both ways and 262 thousand sessions, this profile carried 2.5 million packets a second each way (23.2 Gbps down and 4.8 up) with 0.1% lost or less, the median of three passes.

> The key words **MUST**, **MUST NOT**, **SHOULD** and **MAY** are to be read as in
> [RFC 2119](https://www.rfc-editor.org/rfc/rfc2119).

## 5W2H

| | |
|---|---|
| **What** | No change: what the tuner writes on this box |
| **Why** | What does the box do as installed? |
| **Who** | Whoever sizes or tunes a Prisma Routing box |
| **Where** | An HP DL360 Gen9, two Xeon E5-2698 v4, one ConnectX-3 with two 40G ports |
| **When** | 2026-12-31, Prisma Routing 0.164.0 with the fix of [#774](https://github.com/andrediashexa/prismarouting/issues/774) |
| **How** | A DPDK generator against the BPA CGNAT, 100.64.0.0/16 to 198.18.0.0/22, blocks of 256 ports, four a subscriber at most |
| **How much** | 3 passes by packet size, 3 both ways |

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
| 262 thousand | 0 | 2.0 | 0.04%, 0.00%, 0.09% | 18.6 | 3.9 | 37 |
| 262 thousand | 0 | 2.5 | 0.06%, 0.06%, 0.06% | 23.2 | 4.8 | 68 |
| 262 thousand | 0 | 3.0 | 1.27%, 1.20%, 0.95% | 27.3 | 5.8 | 317 |
| 3.0 million | 20,000 | 2.0 | 0.38%, 0.36%, 0.51% | 18.6 | 3.9 | 38 |
| 3.0 million | 20,000 | 1.5 | 0.60%, 0.57%, 0.62% | 14.0 | 2.9 | 30 |
| 3.0 million | 20,000 | 1.0 | 0.00%, 0.00%, 0.00% | 9.6 | 2.0 | 28 |
| 6.0 million | 40,000 | 2.0 | 0.05%, 0.06%, 0.06% | 18.6 | 3.9 | 38 |
| 6.0 million | 40,000 | 2.5 | 1.76%, 1.93%, 1.73% | 22.8 | 4.8 | 70 |

A step missing from a pass was not reached: the pass goes up until it loses more than 0.1%.

> [!NOTE]
> **With 3 and 6 million sessions the loss is mostly not the profile's.** While a worker's session table grows it stops taking packets
> ([#776](https://github.com/andrediashexa/prismarouting/issues/776)). With the room already made, the shipped profile carried 6 million sessions at 2.5 Mpps each way with 0.09% lost or less.

## Why this result

All the steps with 262 thousand sessions, 3 passes together:

| Where | Packets |
|---|---|
| Lost going up, before VPP received them | 87,010 |
| Lost going up, inside VPP | 0 |
| Lost coming down, anywhere | 424,969 |
| Refused by the card when VPP sent them, either way | 0 |

The steps past the ceiling are included: they are where most of it is lost. The way down was not split between before VPP and inside it.

- **What stopped it (measured): the way in, not the processor.** VPP forwarded every packet it was given on the way up. Nineteen workers handled this load in small batches, 1.5 packets a call where a call takes 256, which is what a worker with time to spare looks like.
- **Why small packets one way do not pass the 0.1% line higher (measured in part).** Flooded, the box forwards 9.2 million of 64 bytes, which is what the generator sends. The 0.1% figure is lower and moves between passes, because one short stop anywhere is enough to lose 0.1%.
- **Why it ends near 2.5 million each way (inferred).** Both directions share one card and one x8 slot. The same ceiling appears with 4, 8 and 19 workers, so what they share is where to look.

## By packet size, one way

Million packets a second, subscribers to Internet, 262 thousand sessions.

| Bytes | Flooded: forwarded | Lost | 0.1% lost or less | Gbps |
|---|---|---|---|---|
| 64 | 9.18 (9.18 to 9.19) | 0.4% | 5.06 (3.93 to 5.61) | 3.4 |
| 128 | 9.44 (9.40 to 9.44) | 0.5% | 5.46 (4.61 to 5.48) | 6.5 |
| 256 | 7.26 (7.24 to 7.28) | 34.5% | 4.63 (3.30 to 5.26) | 10.2 |
| 512 | 4.03 (4.02 to 4.03) | 56.7% | 2.52 (2.51 to 2.52) | 10.7 |
| 1024 | 4.37 (4.37 to 4.38) | 8.3% | 3.34 (2.01 to 3.48) | 27.9 |
| 1280 | 3.83 (3.83 to 3.83) | 0.1% | 3.75 (3.75 to 3.83) | 39.0 |
| 1518 | 3.23 (3.23 to 3.24) | 0.1% | 3.23 (3.23 to 3.24) | 39.8 |
| IMIX | 7.89 (7.88 to 7.89) | 11.4% | 3.37 (3.13 to 3.37) | 10.3 |

Gbps are on the wire, preamble and gap included. IMIX is 7 of 64, 4 of 594 and 1 of 1518 bytes.

```mermaid
xychart-beta
    title "Mpps, one way: bars with 0.1% lost or less, line when flooded"
    x-axis ["64", "128", "256", "512", "1024", "1280", "1518", "IMIX"]
    y-axis "Mpps" 0 --> 12
    bar [5.06, 5.46, 4.63, 2.52, 3.34, 3.75, 3.23, 3.37]
    line [9.18, 9.44, 7.26, 4.03, 4.37, 3.83, 3.23, 7.89]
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
