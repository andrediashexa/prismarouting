# How evenly the cores work

## TL;DR

- **The CGNAT itself is divided almost perfectly**: each of the 19 workers translated the same number of packets, within 0.3%.
- **Receiving is not.** Eight workers take everything from the card and were about 60% busy at 25 Gbps down. The other eleven were about 20%.
- **Vectors are small, about 1.3 to 1.5 packets a call of 256**: no worker is near its limit.
- **The control plane is idle** and off the workers' cores. How it divides under a full routing table was not measured.
- **Spreading the receiving over 16 workers took the busiest from 63% to 52%, and lost no fewer packets.** The card is the limit, not the cores.

> The key words **MUST**, **MUST NOT**, **SHOULD** and **MAY** are to be read as in
> [RFC 2119](https://www.rfc-editor.org/rfc/rfc2119).

## 5W2H

| | |
|---|---|
| **What** | The work of each core of the dataplane and of the control plane, one by one |
| **Why** | A mean hides a core that is full, and Linux shows every worker at 100% whatever it does |
| **Who** | Whoever looks for more capacity in the processor |
| **Where** | The DL360 Gen9 with one ConnectX-3, against the DL380p Gen8 that generates |
| **When** | 2026-12-31, Prisma Routing 0.164.0 with the fix of [#774](https://github.com/andrediashexa/prismarouting/issues/774), the shipped setting |
| **How** | VPP's own counters, cleared before each window of 9 or 30 seconds, and Linux's for everything else |
| **How much** | One window of 30 seconds and 22 of 9, at 25 and 30 Gbps down with the production mix |

## How a packet crosses the workers

```mermaid
flowchart LR
    C["Card<br/>8 queues a port"] --> R["8 workers receive<br/>0 to 6, and 18"]
    R -->|"95% of the packets<br/>belong to another worker"| H["Queue between workers"]
    H --> T["All 19 workers<br/>translate and send"]
    T --> C
```

A subscriber belongs to one worker, which keeps its blocks and its sessions. The card does not know which, so the worker that receives a packet hands it over.

## The dataplane, worker by worker

25 Gbps down and 4.3 up, medians of the windows:

| Worker | Core | Receives from the card | Packets received a second | Packets translated and sent a second | Packets a call | Busy |
|---|---|---|---|---|---|---|
| 0 | 1 | yes | 506 thousand | 214 thousand | 1.48 | 57% |
| 1 | 2 | yes | 508 thousand | 214 thousand | 1.49 | 57% |
| 2 | 3 | yes | 506 thousand | 214 thousand | 1.48 | 57% |
| 3 | 4 | yes | 509 thousand | 214 thousand | 1.48 | 57% |
| 4 | 5 | yes | 508 thousand | 214 thousand | 1.50 | 57% |
| 5 | 6 | yes | 508 thousand | 214 thousand | 1.49 | 57% |
| 6 | 7 | yes | 511 thousand | 214 thousand | 1.49 | 57% |
| 7 | 8 | no | 0 thousand | 214 thousand | 1.28 | 19% |
| 8 | 9 | no | 0 thousand | 214 thousand | 1.28 | 19% |
| 9 | 10 | no | 0 thousand | 214 thousand | 1.28 | 19% |
| 10 | 11 | no | 0 thousand | 214 thousand | 1.27 | 29% |
| 11 | 12 | no | 0 thousand | 214 thousand | 1.27 | 19% |
| 12 | 13 | no | 0 thousand | 214 thousand | 1.27 | 19% |
| 13 | 14 | no | 0 thousand | 214 thousand | 1.27 | 19% |
| 14 | 15 | no | 0 thousand | 214 thousand | 1.27 | 19% |
| 15 | 16 | no | 0 thousand | 214 thousand | 1.27 | 19% |
| 16 | 17 | no | 0 thousand | 214 thousand | 1.27 | 19% |
| 17 | 18 | no | 0 thousand | 214 thousand | 1.28 | 19% |
| 18 | 19 | yes | 510 thousand | 214 thousand | 1.50 | 63% |

```mermaid
xychart-beta
    title "25 Gbps down: % busy, by worker"
    x-axis ["0", "1", "2", "3", "4", "5", "6", "7", "8", "9", "10", "11", "12", "13", "14", "15", "16", "17", "18"]
    y-axis "%" 0 --> 100
    bar [57.35, 56.90, 56.85, 56.55, 57.10, 56.80, 56.80, 18.65, 18.65, 18.60, 29.10, 18.60, 19.30, 18.90, 18.70, 18.60, 18.90, 18.90, 62.90]
```

"Busy" is the time spent on calls that had packets, over the time there was. A call that finds nothing is not work, but part of its cost is charged to the packets of the next one: the figure of the eight that receive is an upper bound.

### Vectors

| | The eight that receive | The eleven that do not |
|---|---|---|
| Packets a call, all steps together | about 1.5 | about 1.3 |
| Translating going up | 1.1 to 1.2 a call, about 1,420 clocks a packet | 1.1 a call, about 1,530 clocks |
| Translating coming down | 1.5 a call, about 910 clocks a packet | 1.4 a call, about 960 clocks |
| Handing over | about 300 to 390 clocks a packet | none |

VPP takes up to 256 packets a call. Small vectors are a sign of spare time: the worker comes back before the packets pile up. They also make each packet dearer, because the cost of a call is shared by one packet and not by many. As the load grows the vectors grow and the packet gets cheaper, so **busy does not rise in a straight line**, and 60% at 25 Gbps does not mean full at 42.

### Between the workers

No packet was dropped in the queues between workers at 25 Gbps, in any window. They drop while the session table grows ([#776](https://github.com/andrediashexa/prismarouting/issues/776)), not in this state.

## Can the receiving be spread?

Both ports' queues are given to the same eight workers. The second port's were moved to workers 7 to 14 while the box ran, then back, twice:

| | Ports on the same 8 workers (shipped) | Ports on 16 workers |
|---|---|---|
| Busiest worker, 25 Gbps down | 63% | 52% |
| Least busy worker, 25 Gbps down | 19% | 19% |
| Mean of the 19, 25 Gbps down | 36% | 39% |
| Lost down, 25 Gbps down | 0.034%, 0.031% | 0.038%, 0.025% |
| Lost up, 25 Gbps down | 0.003%, 0.001% | 0.040%, 0.002% |
| Busiest worker, 30 Gbps down | 68% | 56% |
| Least busy worker, 30 Gbps down | 22% | 22% |
| Mean of the 19, 30 Gbps down | 40% | 44% |
| Lost down, 30 Gbps down | 0.326%, 0.327% | 0.385%, 0.373% |
| Lost up, 30 Gbps down | 0.031%, 0.027% | 0.026%, 0.026% |

- **It works as meant for the processor.** The busiest worker has more room.
- **It does nothing for the loss.** At 30 Gbps it was slightly worse both times.
- **All the cores together work more**, because the same packets come in smaller vectors.

So it is **not** proposed as a change for this card. With a card that is not the limit it **SHOULD** be measured again: then the busiest worker is what ends first.

## The control plane, core by core

| Core | What it does | Busy |
|---|---|---|
| 0 | VPP's main thread, and a few management processes | 13.5% |
| 40, the second thread of core 0 | management processes | 4.0% |
| 20 to 39 | routing, logging, management | 0.0% to 2.7% each |
| 60 to 79 | the same | 0.0% to 1.8% each |
| 41 to 59, the second threads of the workers' cores | nothing, by design | 0.0% |

- **Nothing of the control plane ran on a worker's core.** zebra, bgpd and ospfd may use core 0 and processor 1, and nothing else.
- **Linux divides it, not the box.** It has 42 threads to use and almost nothing to do.
- **The busiest process after VPP's main thread used 3.8% of a core**, and the bench's own reader of counters is among them.
- **Interrupts stayed off the workers**, but for 31 a second on core 13 and under 10 on a few idle second threads. At that rate they cost nothing that can be measured.

This is a box with no full routing table and a quiet BGP. A full routing table is where a control plane works. **That was not measured here.**

## Why these results

- **Why the translating is even.** Subscribers are divided among the workers by address, and here there are thousands that all behave alike. In production they do not: an earlier measurement on the first production box found its busiest worker 32% above the mean ([#699](https://github.com/andrediashexa/prismarouting/issues/699)).
- **Why the receiving is not.** This card takes 8 queues a port at most ([#774](https://github.com/andrediashexa/prismarouting/issues/774)), and there are 19 workers.
- **Why worker 18 is a few points above the other seven.** Not found.
- **Why one worker at a time shows ten points more in some windows.** Not found. It moves from one to another.

## What to do

- Nothing at this load. The busiest worker has about a third of its time left at 30 Gbps down.
- To see the same on any box, `show system load` gives each worker's load. An operator **SHOULD** read the busiest one and not the mean.

Every other test: [README.md](README.md).
