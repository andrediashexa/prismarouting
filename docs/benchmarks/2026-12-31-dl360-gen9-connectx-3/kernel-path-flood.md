# A flood on a card the kernel reads

## TL;DR

- **A card with no DPDK driver could take a worker's core from it.** In 38 s of flood one worker waited **24.6 s** for its core and ran 36% of the time.
- **With the card's interrupts kept off the workers' cores it waited nothing** and ran all the time. The same flood, the same flow.
- **The dataplane did not abort this time, without the fix either.** It did on 2026-12-31, with 19 workers and the generator on the same box. So the cause is shown to be gone, and the abort was not reproduced.
- The fix is on a branch and in no release yet: [#766](https://github.com/andrediashexa/prismarouting/issues/766).

> The key words **MUST**, **MUST NOT**, **SHOULD** and **MAY** are to be read as in
> [RFC 2119](https://www.rfc-editor.org/rfc/rfc2119).

## 5W2H

| | |
|---|---|
| **What** | One flow of small packets into a card that the dataplane reads through the kernel's driver |
| **Why** | VPP aborts when a worker does not answer for a second, and then the whole box forwards nothing because of one port |
| **Who** | The maintainer's bench |
| **Where** | The DL360 Gen9 with its ConnectX-3 put on the kernel's path, as a card with no DPDK driver is |
| **When** | 2027-01-01 |
| **How** | The kernel's `pktgen` on the other server, one flow of 60 bytes, 6.2 Mpps, with the source port that puts its interrupt on core 2. Each worker's running and waiting time from the kernel's scheduler |
| **How much** | Ten flows of 4 s to find the core, one of 60 s, then 38 s before and 38 s after |

## Results

| | 0.165.0 | With the fix |
|---|---|---|
| The worker on core 2 waited for it | **24.6 s of 40** | **0.0 s** |
| It ran | 36% | 100% |
| The other three waited | 0.0 s | 0.0 s |
| Interrupts on the workers' cores and their siblings | 20 | 0 |
| Who empties the card | Core 2 | Cores 16 and 17, 92% and 84% busy |
| The dataplane | Up | Up |
| The other port answered a ping | 38 of 38 s | 38 of 38 s |

The kernel took 1.1 to 2.3 Mpps of the 6.2 on the one core. The rest was lost by the card, with or without the fix.

## Why

```mermaid
flowchart LR
    F["Flood on one port"] --> I["Interrupt"]
    I -->|"before"| C2["Core 2: the kernel first, then the worker"]
    I -->|"after"| C16["A core with no worker"]
    C2 --> W["Worker waits 24.6 s of 40"]
    C16 --> R["Every worker runs"]
```

The workers' cores are isolated from the scheduler, and that does not keep interrupts away. The driver had put its own on cores 1 to 4 and 41 to 44. The ban that the tuner writes for `irqbalance` acted on nothing, because the box has no `irqbalance`.

The box now moves them when a card is attached, and looks again every five seconds, because a driver asks for its interrupts again when its link or its rings change.

Every other test: [README.md](README.md). What is missing: [tests-to-do.md](tests-to-do.md).
