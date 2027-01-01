# Many sessions, and a table that grows

## TL;DR

- **The number of sessions does not cost throughput.** Six million were carried at 2.5 million packets a second each way with 0.09% lost or less, once their room was made.
- **Making the room does.** While the table grows, the same load lost up to 1.67% ([#776](https://github.com/andrediashexa/prismarouting/issues/776)).
- **A box with two processors gets less session memory than it was told** ([#775](https://github.com/andrediashexa/prismarouting/issues/775)). With 1 GB it refused new sessions past 2.49 million.

> The key words **MUST**, **MUST NOT**, **SHOULD** and **MAY** are to be read as in
> [RFC 2119](https://www.rfc-editor.org/rfc/rfc2119).

## 5W2H

| | |
|---|---|
| **What** | 3 and 6 million sessions, with new ones opening all the time, on a table that grows and on one that already grew |
| **Why** | Earlier loads reused the same ports, so few sessions were really new, and this defect did not show |
| **Who** | Whoever sizes the CGNAT's memory, or works on its session table |
| **Where** | The DL360 Gen9 with one ConnectX-3, against the DL380p Gen8 that generates |
| **When** | 2026-12-31, Prisma Routing 0.164.0 with the fix of [#774](https://github.com/andrediashexa/prismarouting/issues/774) |
| **How** | The same steps three times on the same dataplane. The sessions expire between them and the table keeps its memory |
| **How much** | 18 trials of 4 seconds and three of 60 |

## The same steps, three times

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

## 60 seconds

Six million sessions, 20,000 new a second, in the order they ran.

| Mpps each way | Gbps down | Gbps up | Lost, the worse direction |
|---|---|---|---|
| 2.5 | 22.7 | 4.8 | 0.11% |
| 2.5 | 22.7 | 4.8 | 0.12% |
| 2.0 | 18.2 | 3.8 | 0.36% |

## Why these results

```mermaid
sequenceDiagram
    participant C as Card
    participant Q as Worker's queue
    participant W as Worker
    C->>Q: packets
    Q->>W: packets
    Note over W: a new session, and the table is full
    W->>W: moves its whole table to a larger place
    C->>Q: packets go on arriving
    Note over Q: the queue fills, and drops
    W->>Q: takes packets again
```

- **Why it loses while it grows (measured where, the cause read in the code).** The packets are counted as dropped by congestion in the queue between workers: a worker had stopped taking from it. In the code, a full table is moved whole, by the worker, in the middle of a packet. Which part of that takes the time was not measured.
- **Why the second and third time are clean.** The table does not give its memory back when sessions expire. The room is there, so nothing moves.
- **Why the number itself is free.** A session is found by its hash, and that costs about the same with one million as with six.
- **Why the third trial of 60 seconds lost more at a lower load.** Not confirmed. The table may have been growing again.
- **Why the CGNAT had less memory than it was given.** Linux divides the large pages it reserves between the two processors, and the dataplane uses only its own. Of 14 pages it found 7, and settled for a heap of 1 GB where 8 had been asked for.

For these tests the pages were added by hand, and the heap was 18 GB.

## Who notices

A box whose sessions climb: after a restart, after a failover, or on the first evening that passes every one before it. A box whose table already grew does not lose anything here.

## What to do

- `memory <GB>` under `nat`, `cgnat` **SHOULD** be checked after a reboot on a box with two processors, until [#775](https://github.com/andrediashexa/prismarouting/issues/775) is fixed.
- A benchmark of a CGNAT **MUST** open sessions it never opened before. Reusing ports hides this completely.

Every other test: [README.md](README.md).
