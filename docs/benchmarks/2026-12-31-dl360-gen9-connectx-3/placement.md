# Which processor does what

## TL;DR

- **The card, the workers and all of the dataplane's memory are on the same processor**, number 0.
- **The routing processes stay off the workers' cores**, and run almost wholly on processor 1.
- **One thing is wrong: the reservation of large pages** ([#775](https://github.com/andrediashexa/prismarouting/issues/775)). Half of it is on the processor that does not use it.
- **Memory traffic was low**: under 7 GB/s where the dataplane runs.

> The key words **MUST**, **MUST NOT**, **SHOULD** and **MAY** are to be read as in
> [RFC 2119](https://www.rfc-editor.org/rfc/rfc2119).

## 5W2H

| | |
|---|---|
| **What** | Where the card, the threads and the memory are, read on the running box |
| **Why** | A packet that crosses between processors costs more, and nothing on the screen says that it does |
| **Who** | Whoever sizes a box with two processors |
| **Where** | The DL360 Gen9: two Xeon E5-2698 v4, 20 cores each |
| **When** | 2026-12-31, Prisma Routing 0.164.0 with the fix of [#774](https://github.com/andrediashexa/prismarouting/issues/774) |
| **How** | Read from Linux, from VPP and from the memory controllers' counters |
| **How much** | One reading with the shipped profile, and five of the memory under load |

## Where everything is

```mermaid
flowchart TB
    subgraph P0["Processor 0: cores 0-19, second threads 40-59"]
        C["ConnectX-3"]
        M["core 0: VPP's main thread"]
        W["cores 1-19: one worker each"]
        B["20 GB of the dataplane's memory<br/>and every packet buffer"]
    end
    subgraph P1["Processor 1: cores 20-39, second threads 60-79"]
        R["zebra, bgpd, ospfd"]
        U["24 GB reserved and unused"]
    end
    C <--> W
    W <--> B
    R -.->|"may also use core 0"| M
```

| What | Where | Right? |
|---|---|---|
| ConnectX-3 | processor 0 | yes |
| VPP's main thread | core 0 | yes |
| 19 workers | cores 1 to 19, one each, nothing else allowed there | yes |
| Second threads of those cores, 41 to 59 | idle, and isolated | yes |
| Dataplane's large pages | 20,480 MB, all on processor 0 | yes |
| Packet buffers | processor 0 only | yes |
| zebra, bgpd, ospfd | allowed on core 0 and processor 1; all three were on processor 1 | yes |
| Memory of the routing processes | either processor | does not matter at this load |
| Large pages reserved | 24 on each processor, 4 free on 0 and 24 free on 1 | **no** |

The 24 on each side were set by hand for the tests. The defect is that the box, by itself, also reserves the same on both.

## Memory traffic under load

While the first step of the production mix ran, 26 Gbps down and 7 up:

| | Read | Written |
|---|---|---|
| Processor 0, the dataplane's | 2.0 GB/s | 4.7 GB/s |
| Processor 1 | under 0.1 GB/s | under 0.1 GB/s |

## Why the profiles that moved things changed nothing

- [D](D-control-cpu1.md) and [E](E-control-cpu1-mem.md) moved the control plane away. It was already away from the workers.
- [F](F-far-cpu.md) moved the dataplane to the wrong processor. The card gave up first, so the crossing did not show.
- [C](C-smt-off.md) switched off threads that nothing used.

## What to watch with a faster card

Each processor has **one memory module, on one channel of four**. At this load that is enough. At two or three times the traffic it can be the limit, and it **SHOULD** be four modules a processor before a card of 100 Gbps is tried.

Every other test: [README.md](README.md).
