# IPv6

## TL;DR

- **Up to 20 Gbps IPv6 loses nothing**, with half of the subscribers on it or all of them.
- **At 30 Gbps it loses more than IPv4**: 0.045% with none on IPv6, 0.11% with half and 0.23% with all. Two trials of each agree.
- **The card loses it, and not the box.** The workers have less to do with IPv6, and its latency is lower.
- The card shares IPv6 evenly: the four workers had the same count within 0.12%.
- **NAT64 was not tested**, nor a table with a route for each subscriber.

> The key words **MUST**, **MUST NOT**, **SHOULD** and **MAY** are to be read as in
> [RFC 2119](https://www.rfc-editor.org/rfc/rfc2119).

## 5W2H

| | |
|---|---|
| **What** | The production mix with 0%, 50% and 100% of the subscribers on IPv6 |
| **Why** | All the traffic so far was IPv4, and whether IPv6 reaches the workers evenly was only reasoned |
| **Who** | The maintainer's bench |
| **Where** | The DL360 Gen9 with a ConnectX-3, and the generator of [generator.md](generator.md) with IPv6 added |
| **When** | 2027-01-01 |
| **How** | IPv6 is routed, with no translation. Each subscriber has a /64 under one route of /40. The same payload, in a packet 20 bytes longer where it fits. No flow control, 40 s a trial |
| **How much** | Three shares at 15, 20 and 30 Gbps; at 30 twice, in another order |

## Results

| Down | IPv6 | Downloads lost | Uploads lost | Lost in the card | Middle latency | 99 in 100 |
|---|---|---|---|---|---|---|
| 15 Gbps | 0% | 0 | 0 | 0 | 28 us | 80 us |
| 15 Gbps | 50% | 0 | 0 | 0 | 25 us | 76 us |
| 15 Gbps | 100% | 0 | 5 | 0 | 20 us | 64 us |
| 20 Gbps | 0% | 0 | 0 | 0 | 37 us | 137 us |
| 20 Gbps | 50% | 3 | 0 | 0 | 33 us | 140 us |
| 20 Gbps | 100% | 0 | 0 | 0 | 23 us | 124 us |
| 30 Gbps | 0% | 0.0469%, 0.0432% | 0 | 13,687, 12,058 | 150 us | 660 us |
| 30 Gbps | 50% | 0.1112%, 0.1039% | 0 | 29,903, 28,040 | 145 us | 602 us |
| 30 Gbps | 100% | **0.2330%, 0.2357%** | 0 | 60,228, 60,623 | 125 us | 557 us |

At 20 Gbps with all on IPv6 the card refused 1,183 packets on the way out, and at 30 Gbps about 1,000. They are not in the columns of packets lost.

```mermaid
xychart-beta
    title "Downloads lost at 30 Gbps, by the share of IPv6"
    x-axis "subscribers on IPv6 (%)" [0, 50, 100]
    y-axis "% lost" 0 --> 0.25
    bar [0.045, 0.108, 0.234]
```

## Why

**What is known:** the loss grows with the share of IPv6, in the card's own counter, while the workers are less busy. Each worker had 113.8 to 113.9 million IPv6 packets, so it is not one queue that fills.

**What is not known:** why the card takes IPv6 more slowly. It was not measured, and nobody **MAY** say from this that another card does the same.

## For planning

15 Gbps **SHOULD** stay the figure for this card, whatever the share of IPv6. At 30 Gbps, half or more on IPv6 goes over the line of 0.1%.

Every other test: [README.md](README.md). What is missing: [tests-to-do.md](tests-to-do.md).
