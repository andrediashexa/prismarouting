# Each packet on the worker that owns its subscriber

## TL;DR

- **The card now delivers every packet to the right worker**: 2,927 million in ten minutes, none handed over. Before, 87% changed worker.
- **It saves processor time**: about 10% more packets when the workers are full.
- **It does not change what is lost at 30 Gbps.** That loss is in the card, before any worker ([thirty-gigabits.md](thirty-gigabits.md)).
- It needs 2, 4, 8 or 16 workers and one queue for each. Where it does not apply, packets are handed over as before, and nothing is translated wrongly.

> The key words **MUST**, **MUST NOT**, **SHOULD** and **MAY** are to be read as in
> [RFC 2119](https://www.rfc-editor.org/rfc/rfc2119).

## 5W2H

| | |
|---|---|
| **What** | The card's hash key chosen so that the queue is the owner |
| **Why** | A packet on the wrong worker costs a passage between two cores |
| **Who** | Asked for by the maintainer; an old idea of [#29](https://github.com/andrediashexa/prismarouting/issues/29) |
| **Where** | The two servers of [README.md](README.md) |
| **When** | 2027-01-01, 0.164.0 with #774, #775, #776, and then the branch of #29 |
| **How** | First the key written by hand into the running driver, then the real code |
| **How much** | 2 levels before and after, 14 trials with 2, 4 and 8 workers, 2 holds of ten minutes, 24 s of the real code |

## How it works

```mermaid
flowchart LR
    U["upload<br/>from 100.64.0.13"] -->|"low 3 bits of the<br/>subscriber's address: 5"| Q1["queue of worker 5"]
    D["download<br/>to 198.18.1.5"] -->|"low 3 bits of the<br/>public address: 5"| Q2["queue of worker 5"]
    Q1 --> W["worker 5<br/>owns the subscriber<br/>and the block"]
    Q2 --> W
```

The owner is the subscriber's index modulo the number of workers. A block of an interleaved pool belongs to the worker of its public address, modulo the same number. With a power of two both are the low bits of an address, and a hash key with a single bit set gives exactly those bits. `docs/architecture.md` has the arithmetic.

## Before and after

8 workers, 8 queues a port:

| | The driver's key | Aligned |
|---|---|---|
| Downloads on another worker, 25 and 30 Gbps, 12 s each | 57,850,629 of 66,084,250 (87.5%) | 0 of 66,088,450 |
| Uploads on another worker | 46,242,060 of 52,844,872 (87.5%) | 0 of 52,836,574 |
| Lost in those 24 s, pause frames obeyed | 0 | 0 |
| Packets a second of each worker | not read | 344 thousand, all eight within 0.1% |
| Ten minutes at 30 Gbps, no flow control: down lost | 0.190% | 0.202% |

With 19 workers and 8 queues, 94.7% of the packets change worker.

## What it is worth

64-byte uploads as fast as the generator sends, answered, both ways together. "Clocks" are what the workers spent for each packet.

| Workers | Spreading | Carried, Mpps | Clocks a packet |
|---|---|---|---|
| 2 | driver's key, first and last | 5.51, 5.67 | 779, 758 |
| 2 | aligned, between them | 6.21, 6.04 | 691, 712 |
| 4 | driver's key | 7.44 | 1,091 |
| 4 | aligned | 7.50 | 1,045 |
| 8 | driver's key | 7.54 | 1,962 |
| 8 | aligned | 7.57 | 1,921 |

```mermaid
xychart-beta
    title "Two workers, full: Mpps carried, both ways together"
    x-axis ["driver 1", "aligned 1", "aligned 2", "driver 2"]
    y-axis "Mpps" 0 --> 7
    bar [5.51, 6.21, 6.04, 5.67]
```

**Only the rows of two workers show the gain**, about 10%: with four and eight the generator ends first. And with two workers half the packets already landed right by chance. With eight, seven of eight did not, so the gain there should be larger. That is inferred and was not measured.

A worker that waits spends clocks too, so clocks are only to be compared between rows with full workers.

## The real code

The branch was installed on the same box, which came up by itself with 8 workers and both ports aligned.

| Check | Result |
|---|---|
| 25 and 30 Gbps, 12 s each, pause frames obeyed | 119,121,160 packets, all on their owner, none lost |
| A pool of 4 public addresses added | both ports went back to the driver's key and said why |
| That pool removed | both aligned again |
| Labs handoff, cgnat-workers, dynamic-workers, datapath, nat64 | passed |

Since then the subscribers' port stays aligned whatever the public addresses are. That change was compiled and not yet run on the box.

## Where it does not apply

- 3, 5, 6 or 7 workers, or a number of queues that is not the workers'.
- Subscribers and the Internet on one port.
- The members of a bundle (LACP).
- Cards other than the ConnectX-3: the drivers of the X520 and of newer ones have the call it needs, and none was tried.
- **IPv6 was checked by calculation only.** With the bare key it would all have landed on one queue, which the code avoids. IPv6 traffic was not sent.

## For the port to Rust

- The handoff between workers **MUST** stay. It is what makes the translation correct, and a borrowed block still needs it.
- Carry `bpa_rsskey.h` and its test, which computes the hash as a card does.
- The number of workers **SHOULD** be a power of two when the card allows one queue for each.

Every other test: [README.md](README.md).
