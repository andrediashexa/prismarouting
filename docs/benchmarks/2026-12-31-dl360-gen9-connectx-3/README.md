# CGNAT benchmark: DL360 Gen9 with a ConnectX-3

## TL;DR

- **As shipped, the box carried 2.5 million packets a second each way: 23.2 Gbps down and 4.8 up, with 0.1% lost or less**, for 65,534 subscribers. In trials of 60 seconds the same load, with 6 million sessions, lost 0.11% and 0.12%: it is the ceiling, with nothing to spare.
- **Six million sessions cost no throughput** once their table has its room: 0.09% lost or less at the same load, with 40,000 new sessions a second. While the table grows, up to 1.7% is lost ([#776](https://github.com/andrediashexa/prismarouting/issues/776)).
- **No arrangement of cores, threads or memory beat what the tuner writes**, both ways. Four workers did as well as nineteen: the limit was not the processor.
- **A ConnectX-3 MUST NOT have 16 receive queues a port.** It lost up to half of what arrived ([#774](https://github.com/andrediashexa/prismarouting/issues/774)). Every figure here is with 8 or fewer.
- **With real TCP**, 15,500 new connections and flows a second at 1.9 Gbps, the box lost 0.003%. The traffic generator was the limit there.

> The key words **MUST**, **MUST NOT**, **SHOULD** and **MAY** are to be read as in
> [RFC 2119](https://www.rfc-editor.org/rfc/rfc2119).

## 5W2H

| | |
|---|---|
| **What** | Eleven profiles of the same box: cores, Hyper-Threading, memory, queues and rings |
| **Why** | To know what the box carries, and whether the tuner's choices are the right ones |
| **Who** | Whoever sizes a box, tunes one, or changes the tuner |
| **Where** | An HP DL360 Gen9 under test, an HP DL380p Gen8 generating, two 40G links |
| **When** | 2026-12-31, Prisma Routing 0.164.0 with the fix of #774 |
| **How** | Loads after RFC 2544, with subscribers' traffic both ways added; loss counted between the wire and what the box sent |
| **How much** | 33 runs both ways, 13 by packet size, three trials of 60 seconds, and a mix of TCP and UDP |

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

The box has two Xeon E5-2698 v4 and 128 GB, the generator two Xeon E5-2630. The CGNAT is BPA, 100.64.0.0/16 to 198.18.0.0/22, blocks of 256 ports, four a subscriber at most. The governor was `performance` on both. The CGNAT had 18 GB of memory: with the 1 GB it starts with, it refused sessions past 2.49 million ([#775](https://github.com/andrediashexa/prismarouting/issues/775)).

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

## Six million sessions

The same steps on the same dataplane: first while the session table grows, then twice with its room already made. Loss is the worse direction's.

| Sessions | New a second | Mpps each way | Table growing | Room made, first | Room made, second |
|---|---|---|---|---|---|
| 3.0 million | 20,000 | 2.0 | 0.58% | 0.00% | 0.07% |
| 3.0 million | 20,000 | 1.5 | 0.60% | 0.03% | 0.04% |
| 3.0 million | 20,000 | 1.0 | 0.00% | 0.00% | 0.00% |
| 6.0 million | 40,000 | 2.0 | 0.01% | 0.07% | 0.07% |
| 6.0 million | 40,000 | 2.5 | 1.67% | 0.08% | 0.09% |
| 6.0 million | 40,000 | 2.0 | 0.06% | 0.01% | 0.07% |

```mermaid
xychart-beta
    title "6 million sessions, 2.5 Mpps each way: % lost"
    x-axis ["table growing", "room made 1", "room made 2"]
    y-axis "%" 0 --> 2
    bar [1.67, 0.08, 0.09]
```

### Trials of 60 seconds

Six million sessions, 20,000 new a second, in the order they ran.

| Mpps each way | Gbps down | Gbps up | Lost, the worse direction |
|---|---|---|---|
| 2.5 | 22.7 | 4.8 | 0.11% |
| 2.5 | 22.7 | 4.8 | 0.12% |
| 2.0 | 18.2 | 3.8 | 0.36% |

The third lost more than the two before it at a lower load. By then the table may have been growing again; that was not confirmed.

## TCP and UDP mixed

TRex 3.08, with DNS, web, QUIC-like and video flows. TRex has no driver for this card and used the kernel's, so its ceiling is low.

| New flows a second | Gbps | Packets the box received | Lost in the box |
|---|---|---|---|
| 8,343 | 1.03 | 2,182,519 | 0 |
| 13,142 | 1.63 | 3,457,187 | 15 |
| 15,539 | 1.91 | 4,091,249 | 132 |

## What to do with this

- A box with a ConnectX-3 **MUST** have 8 receive queues a port at most. The tuner does it from the release that has #774.
- An operator **SHOULD** leave the cores and Hyper-Threading as the tuner sets them.
- Workers on both threads of a core **SHOULD NOT** be used: they won nothing, and lost at most sizes one way.
- Longer rings (4096) **MAY** be tried where traffic is mostly one way in small packets: 9.0 million a second against 5.1 at 64 bytes. Both ways they carried less, 2.0 against 2.5.
- A box with this card **SHOULD** be planned for less than 2.5 million packets a second each way.
- A benchmark of a CGNAT **MUST** send both ways and **MUST** open sessions never seen before in every trial. The first version of this one did neither, and missed the two worst defects.

## Limits of these tests

- **The generator's limits.** It sends about 13.6 million small packets a second when nothing comes back and about 9.2 when everything does. At 64 and 128 bytes one way, with four workers or more, the box forwarded nearly all it was sent: the flooded figures are the least it does.
- **UDP only at these rates.** TCP was measured apart, at 1.9 Gbps, where the traffic generator itself ended. Every subscriber behaves like every other.
- **Both ports are one card in one PCIe 3.0 x8 slot**, in both servers.
- **One memory module a processor** in the Prisma server, one channel of four. Filling the others was not tested.
- **Short trials**: 5 seconds one way and 4 both ways, not the 60 of RFC 2544. Three of 60 seconds are in the comparison, and lost slightly more.
- **Loss at the 0.1% line comes and goes.** Near it the same load passes once and fails the next time, so a difference between two profiles smaller than their spread means nothing.
- **One pass** for the sizes one way, except the profile as shipped, which has three. Both ways, three of every profile.
- **The generator sends in bursts of 32 packets, and part of the loss past the ceiling is theirs.** At 3 million packets a second each way, three trials lost 0.78% to 0.91% with bursts of 32 and 0.33% to 0.54% with bursts of 4. At 2.5 million there was no difference, and 3 million did not pass with either.
- **From 256 to 1024 bytes, flooded one way, 8% to 57% is lost before the dataplane sees it**, with four workers or more. The card is where it is dropped; why was not found.
- **These are not the figures of another card.** A card with its own DPDK driver was not tested.
