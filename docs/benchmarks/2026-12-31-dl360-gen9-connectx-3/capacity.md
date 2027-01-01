# How much to plan for

## TL;DR

- **Plan this box, with this card, for 15 Gbps down and 2.6 up at the evening peak**: about 10,000 subscribers like those of the production box.
- **25 Gbps down is the most that passed as shipped.** From 0.165.0 the tuner writes fewer queues, and 30 is then the edge: three runs of ten minutes in five passed ([thirty-gigabits.md](thirty-gigabits.md)). Neither is a figure to plan for.
- **Watch packets, not only bits.** The same card carries far fewer bits when the packets are small.
- Everything about another card here is **an estimate, not a measurement**.

> The key words **MUST**, **MUST NOT**, **SHOULD** and **MAY** are to be read as in
> [RFC 2119](https://www.rfc-editor.org/rfc/rfc2119).

## 5W2H

| | |
|---|---|
| **What** | From the results to a number of subscribers, for this card and for others |
| **Why** | A ceiling measured in a laboratory is not what a network should be given |
| **Who** | Whoever buys or sizes a box |
| **Where** | This DL360 Gen9 |
| **When** | 2026-12-31 |
| **How** | The measured ceiling with room left, divided by what a subscriber uses in production |
| **How much** | One card measured, five arrangements estimated |

## With the ConnectX-3

| | Down | Up | Packets, both ways together |
|---|---|---|---|
| **Plan for, at the peak** | **15 Gbps** | **2.6 Gbps** | **2.4 million a second** |
| Time to add capacity | 18 Gbps | 3.1 Gbps | 2.9 million |
| The most that passed | 24.8 Gbps | 4.3 Gbps | 4.1 million |
| Did not pass | 29.5 Gbps | 5.2 Gbps | 4.9 million |

**Why 15 when 25 passed.** 15 was held for ten minutes, 25 for two. This traffic is UDP and regular; real traffic has bursts, attacks, and evenings above the mean: the highest minute in production was 1.4 times the mean of its peak. 15 times 1.4 is 21, still under what passed.

### In subscribers

Per 1,000 subscribers at the peak: 1.11 Gbps down, 94,000 sessions, 0.18 million packets a second.

| Subscribers | Down, mean of the peak | Down, highest minute | Sessions |
|---|---|---|---|
| 5,000 | 5.6 Gbps | 7.7 Gbps | 0.47 million |
| **10,000** | **11.1 Gbps** | **15.5 Gbps** | **0.94 million** |
| 13,500 | 15.0 Gbps | 20.9 Gbps | 1.27 million |

A network whose subscribers use more than these **MUST** be sized by its own figures.

### Conditions

- 8 receive queues a port at most, [#774](https://github.com/andrediashexa/prismarouting/issues/774). A release without that fix writes 16 on this box, and **SHOULD NOT** be given more than 1 million packets a second each way.
- Enough memory for the sessions, checked after the reboot ([#775](https://github.com/andrediashexa/prismarouting/issues/775)).
- In a pair, each box **MUST** carry the whole load alone.

## Another card in the same server

**None of this was measured.** Each row is arithmetic on the cable, or an inference from the results above.

A packet of a CGNAT crosses the box's ports twice. When subscribers and Internet share the same ports, each direction of the cable carries down **and** up:

```mermaid
flowchart LR
    I["Internet"] -->|"down"| IN["IN, 20 Gbps"]
    S["Subscribers"] -->|"up"| IN
    IN --> G["CGNAT"] --> OUT["OUT, 20 Gbps"]
    OUT -->|"down"| S
    OUT -->|"up"| I
```

| Card | Most the cable allows, down | To plan for, down | What it rests on |
|---|---|---|---|
| One X520-DA2, a port for each side | 10 Gbps | 7 to 8 | the cable |
| One X520-DA2, both ports in LACP | 17, with 3 up | 14 to 15 | the cable, and up at 17% of down |
| Two X520-DA2, four ports in LACP | 34, with 6 up | 20 | the cable; the box passed 25 with another card |
| ConnectX-6 Lx, two ports of 25 in LACP | 42 | 30 to 35 | the cable; needs more than was measured |
| ConnectX-6 Dx, 100 Gbps | 85, with 15 up, by the PCIe 3.0 slot | about 40 | the slot, and 11.4 million packets a second, the most this box was seen to forward |

- LACP was tested in a laboratory for how it joins and leaves, **not under this load**.
- No ConnectX-4 or newer was ever run by this project. The first ConnectX-3 needed several fixes ([#768](https://github.com/andrediashexa/prismarouting/issues/768)), and a new card **SHOULD** be expected to find some too.

## NAT done by the card

A ConnectX-6 Dx can, by its maker's description, translate addresses and follow connections itself. **Prisma Routing does not use it**, and would forward with the processor on that card as on any other.

```mermaid
flowchart LR
    P["First packet"] --> V["VPP chooses address and port"] --> R["Writes a rule to the card"]
    N["Next packets"] --> K["Card translates and sends"]
    R -.-> K
```

| Why it is not there | |
|---|---|
| Hardware | the cards in use, X520 and ConnectX-3, do not have it |
| Software | nothing in the code sends a rule to a card; the CGNAT is a plugin of this project and it would have to be written |
| Need | production carries about 4 Gbps, and this box passed 25 |
| Reach | it would work with a few cards only |
| Trust | sessions, counters, expiry, capture and the pair would have to be read from the card, and be right |

Not known: how many connections the card holds, and how many rules a second it takes with NAT. At 100 Gbps this mix has about 8.5 million sessions, with a rule for each way.

If it is ever built, it **MUST** be optional, and the processor **MUST** take over when the card refuses or is full.

Every other test: [README.md](README.md).
