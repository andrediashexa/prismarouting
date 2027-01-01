# TCP and UDP mixed, with TRex

## TL;DR

- **With real TCP the box lost 132 packets of 4.1 million**, at 1.9 Gbps and 15,500 new flows a second.
- **This is not the box's ceiling.** TRex stopped first.

> The key words **MUST**, **MUST NOT**, **SHOULD** and **MAY** are to be read as in
> [RFC 2119](https://www.rfc-editor.org/rfc/rfc2119).

## 5W2H

| | |
|---|---|
| **What** | DNS, web, QUIC-like and video flows, with TCP that answers and retries |
| **Why** | The fast generator sends UDP only, and never slows down when it loses |
| **Who** | Whoever doubts a benchmark made of UDP |
| **Where** | The DL360 Gen9 with one ConnectX-3, against the DL380p Gen8 that generates |
| **When** | 2026-12-31, Prisma Routing 0.164.0 with the fix of [#774](https://github.com/andrediashexa/prismarouting/issues/774) |
| **How** | TRex 3.08 in its advanced stateful mode, both sides on the generator |
| **How much** | Three rates |

## Results

| New flows a second | Gbps | Packets the box received | Lost in the box |
|---|---|---|---|
| 8,343 | 1.03 | 2,182,519 | 0 |
| 13,142 | 1.63 | 3,457,187 | 15 |
| 15,539 | 1.91 | 4,091,249 | 132 |

## Why these results

- **Why only 1.9 Gbps (measured).** TRex has no driver of its own for a ConnectX-3 and went through the Linux kernel. That path ended there; the box carried thirteen times more in the UDP tests.
- **Why it still matters.** It shows the CGNAT carrying whole TCP connections, opened and closed, and not only packets that look like them.

## What would settle it

A pair of Intel X520 cards, which TRex drives itself: up to 10 Gbps a port. It is in [next-steps.md](next-steps.md).

Every other test: [README.md](README.md).
