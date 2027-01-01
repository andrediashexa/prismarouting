# Production's evening, multiplied

## TL;DR

- **25 Gbps down passed: 24.8 delivered with 4.3 up, and at most 0.04% lost**, in two trials of two minutes with new sessions opening all the time.
- **30 Gbps down did not pass.** For ten minutes the box delivered 29.5 down and 5.2 up without stopping, and lost 0.60% of the way down.
- **15 Gbps down was held for ten minutes** with 0.01% lost down and 0.07% up.
- **40 Gbps down was asked for and never offered.** The generator ends near 29.5 with this traffic; see [generator.md](generator.md).

> The key words **MUST**, **MUST NOT**, **SHOULD** and **MAY** are to be read as in
> [RFC 2119](https://www.rfc-editor.org/rfc/rfc2119).

## 5W2H

| | |
|---|---|
| **What** | The traffic of a box in production at its evening peak, with everything multiplied together: subscribers, sessions, packets and bits |
| **Why** | The earlier loads had few sessions for their traffic, and a mix nobody had measured on a real network |
| **Who** | Whoever decides how many subscribers a box takes |
| **Where** | The DL360 Gen9 with one ConnectX-3, against the DL380p Gen8 that generates |
| **When** | 2026-12-31, Prisma Routing 0.164.0 with the fix of [#774](https://github.com/andrediashexa/prismarouting/issues/774) |
| **How** | Per 1,000 subscribers: 94,000 sessions, 70,000 packets a second up and 111,000 down, 1.11 Gbps down and 0.19 up, 200 new sessions a second |
| **How much** | Steps of 15 seconds from 40 Gbps down to 10, two holds of ten minutes, and four trials of two minutes at the shipped setting |

## Where the figures come from

The first production box, with about 3,270 subscribers active in the evening, read from the monitoring panel over three evenings between 20:00 and 23:00. Nothing was run on that box.

| Per 1,000 subscribers | Mean of the peak | Highest minute | Source |
|---|---|---|---|
| Sessions | 94,070 | 101,287 | measured, one reading a minute |
| Down | 1.11 Gbps | 1.55 Gbps | measured, one reading a minute |
| Up | 0.19 Gbps | not computed | measured, one reading a minute |
| Packets, both ways together | about 0.18 million a second | 0.20 | **estimated**: 485,000 a second at 3.5 Gbps and 667,000 on another evening, scaled |

```mermaid
xychart-beta
    title "Sessions for each 1,000 subscribers, by hour of the day"
    x-axis "Hour" 0 --> 23
    y-axis "Thousand sessions" 0 --> 100
    line [76, 64, 57, 53, 50, 51, 60, 66, 73, 80, 86, 90, 84, 86, 87, 85, 85, 86, 87, 89, 93, 95, 94, 86]
```

Three things are assumptions, because production does not record them: how the packets divide between up and down (1.58 down for each one up), how many sessions open a second (0.2 for each subscriber), and how the traffic divides between sessions (a tenth of them with nine tenths of the packets).

## Steps of 15 seconds

The first three rows are the first attempt, with the generator as it was. The rest are after it was made faster.

| Pass | Target, Gbps down | Subscribers | Sessions | Mpps sent, up + down | Gbps down sent | Gbps delivered, down + up | Lost down | Lost up | Round trip, median, µs |
|---|---|---|---|---|---|---|---|---|---|
| first | 40 | 35,938 | 3.38 million | 2.52 + 2.62 | 26.0 | 25.8 + 6.9 | 0.632% | 0.104% | over 1000 |
| first | 35 | 31,446 | 2.96 million | 2.20 + 2.80 | 27.8 | 27.6 + 6.0 | 0.622% | 0.325% | over 1000 |
| first | 30 | 26,954 | 2.53 million | 1.89 + 2.96 | 29.4 | 29.3 + 5.1 | 0.440% | 0.456% | 913 |
| 1 | 30 | 26,954 | 2.53 million | 1.89 + 2.97 | 29.5 | 29.4 + 5.1 | 0.342% | 0.338% | 140 |
| 1 | 25 | 22,461 | 2.11 million | 1.57 + 2.48 | 24.6 | 24.6 + 4.3 | 0.037% | 0.325% | 59 |
| 1 | 20 | 17,969 | 1.69 million | 1.26 + 1.98 | 19.7 | 19.7 + 3.4 | 0.018% | 0.138% | 27 |
| 1 | 15 | 13,477 | 1.27 million | 0.94 + 1.49 | 14.7 | 14.7 + 2.6 | 0.015% | 0.045% | 22 |
| 1 | 10 | 8,984 | 0.84 million | 0.63 + 0.99 | 9.8 | 9.8 + 1.7 | 0.002% | 0.000% | 20 |
| 2 | 30 | 26,954 | 2.53 million | 1.89 + 2.98 | 29.6 | 29.3 + 5.2 | 0.892% | 0.138% | 268 |
| 2 | 25 | 22,461 | 2.11 million | 1.57 + 2.48 | 24.6 | 24.6 + 4.3 | 0.028% | 0.125% | 59 |
| 2 | 20 | 17,969 | 1.69 million | 1.26 + 1.98 | 19.7 | 19.7 + 3.4 | 0.018% | 0.166% | 26 |
| 2 | 15 | 13,477 | 1.27 million | 0.94 + 1.49 | 14.7 | 14.7 + 2.6 | 0.010% | 0.057% | 22 |
| 2 | 10 | 8,984 | 0.84 million | 0.63 + 0.99 | 9.8 | 9.8 + 1.7 | 0.005% | 0.000% | 20 |

```mermaid
xychart-beta
    title "% lost, the worse direction, second pass"
    x-axis ["10", "15", "20", "25", "30"]
    y-axis "%" 0 --> 1
    bar [0.01, 0.06, 0.17, 0.13, 0.89]
```

## Ten minutes

| | 30 Gbps down | 15 Gbps down |
|---|---|---|
| Subscribers | 26,954 | 13,477 |
| Sessions | 2.5 million | 1.3 million |
| New sessions a second | 5,391 | 2,695 |
| Delivered while it ran, Gbps down + up | **29.5 + 5.2** | **14.9 + 2.6** |
| Forwarded, Mpps, both ways together | 4.85 | 2.44 |
| Packets sent, down | 1,791,485,932 | 897,001,645 |
| Packets lost, down | 10,695,073 | 101,131 |
| **Lost, down** | **0.60%** | **0.01%** |
| **Lost, up** | **0.19%** | **0.07%** |
| Round trip, median | 165 µs | 23 µs |
| Round trip, 99 in 100 | over 1000 µs | 310 µs |

Loss is over the whole run, from before the first packet to after the last. The rates are the mean of the full samples of 30 seconds.

```mermaid
xychart-beta
    title "30 Gbps asked: Gbps down delivered, each 30 seconds"
    x-axis ["60", "90", "120", "150", "180", "210", "240", "270", "300", "330", "360", "390", "420", "450", "480", "510", "540", "570"]
    y-axis "Gbps" 0 --> 35
    line [29.63, 29.45, 29.46, 29.46, 29.47, 29.49, 29.41, 29.54, 29.53, 29.52, 29.56, 29.58, 29.61, 29.61, 29.60, 29.58, 29.62, 29.60]
```

The throughput did not sag as the minutes passed. The loss of one sample of 30 seconds is not shown: the counters of the two servers are not read at the same instant, and a sample can come out up to 0.9 of a point wrong either way. Over ten minutes that error is gone.

## Two minutes, with new sessions

From the shipped rows of [queues-and-rings.md](queues-and-rings.md):

| Gbps down asked | Delivered | Lost down | Lost up |
|---|---|---|---|
| 25 | 24.8 | 0.036% | 0.014% |
| 25 | 24.8 | 0.022% | 0.006% |
| 30 | 29.7 | 0.302% | 0.019% |
| 30 | 29.7 | 0.299% | 0.045% |

## Why these results

- **Why 30 Gbps loses and 25 does not (measured, cause inferred).** At 30 the card carries 34.7 Gbps out on its two ports together, and at 25 it carries 29.1. The equal-packets load of the [profiles](A-shipped.md) shows the same thing: 28.0 Gbps out passed and 33.1 did not. In both, the ceiling is between 29 and 35 Gbps for the card. The workers had time to spare in the profiles, and more of them changed nothing.
- **Why the delay jumps before the loss does.** The median round trip goes from about 26 µs at 20 Gbps to 59 at 25 and over 130 at 30. Packets are waiting in a queue: it is the first sign that the ceiling is near, and it is visible before any subscriber loses a packet.
- **Why the steps of 15 seconds lost more going up, 0.12% to 0.34% at 20 and 25 Gbps, than the two minutes did (likely, not proven).** Before each step the sessions were opened again on new ports, so tables were still growing when the count began. That is the defect of [#776](https://github.com/andrediashexa/prismarouting/issues/776). The trials of two minutes made their table once, at the start.
- **Why 15 seconds is not enough to decide.** The same 30 Gbps lost 0.34%, 0.89% in the steps, 0.60% in ten minutes and 0.30%, 0.30% in two. The order is the same every time; the figure is not.

## What it means

- A box like this one **SHOULD** be planned for 15 Gbps down and 2.6 up at the evening peak. See [capacity.md](capacity.md).
- An operator **SHOULD** treat a median delay that doubles as the time to add capacity.

## What it does not say

- UDP only. TCP slows down when it loses, and this traffic does not.
- Every subscriber behaves like every other. Real ones do not.
- No full routing table was loaded, and no logs were being sent to a collector under this load.

Every other test: [README.md](README.md).
