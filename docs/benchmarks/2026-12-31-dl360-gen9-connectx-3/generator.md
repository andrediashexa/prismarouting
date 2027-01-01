# What the generator can and cannot do

## TL;DR

- **The generator ends near 29.5 Gbps down with 5 to 7 up.** 40 Gbps down with the production mix was never offered to the box.
- **It also drops part of what comes back.** So loss is counted where the box sends, never where the generator receives.
- **Its bursts cause part of the loss past the ceiling**, and none of it at the ceiling.

> The key words **MUST**, **MUST NOT**, **SHOULD** and **MAY** are to be read as in
> [RFC 2119](https://www.rfc-editor.org/rfc/rfc2119).

## 5W2H

| | |
|---|---|
| **What** | The limits of the server that makes the traffic, and how the count avoids them |
| **Why** | A benchmark that blames the box for the generator's losses is wrong |
| **Who** | Whoever repeats these tests, or reads them with doubt |
| **Where** | The DL380p Gen8: two Xeon E5-2630, a ConnectX-3 on a PCIe 3.0 x8 slot |
| **When** | 2026-12-31 |
| **How** | A generator written for this on DPDK, with the packets counted on both ends of both cables |
| **How much** | Three rates counted packet by packet, three layouts of its cores, two sizes of burst |

## How loss is counted

```mermaid
flowchart LR
    A["Generator's card<br/>counts what left it"] -->|cable| B["Box"] --> C["Box<br/>counts what it sent"] -->|cable| D["Generator's card<br/>drops some"]
    A -. "loss = the difference between these two" .-> C
```

Counting at the end of the second cable would charge the box with what the generator dropped. The counts, six seconds of traffic at each rate:

| Rate up | Way | Generator sent | Box sent on | Lost in the box | Generator received | Generator says it dropped |
|---|---|---|---|---|---|---|
| 0.9 Mpps | up | 5,599,832 | 5,599,727 | 0.002% | 5,598,566 | 1,134 |
| 0.9 Mpps | down | 8,760,764 | 8,759,841 | 0.011% | 8,694,882 | 59,357 |
| 1.5 Mpps | up | 9,199,712 | 9,176,699 | 0.250% | 9,175,285 | 1,379 |
| 1.5 Mpps | down | 14,432,544 | 14,429,095 | 0.024% | 13,982,632 | 407,288 |
| 2.2 Mpps | up | 13,399,332 | 13,385,550 | 0.103% | 13,385,550 | 0 |
| 2.2 Mpps | down | 18,503,212 | 17,778,091 | 3.919% | 12,288,384 | 5,015,599 |

- At 2.2 Mpps the generator received a third less than it sent down, and the box had lost 4% of it.
- **A gap that is not explained in full.** What the box sent on is more than what the generator received and dropped together, by 0.06%, 0.27% and 2.7%. The gap is always between 9% and 10% of the drops the generator admits, and there is none where it drops nothing. That points at the generator counting its own drops short. It was not proven, because the box's card was not read in the same run.
- These runs are six seconds straight after other tests, some with sessions still opening. They show where packets are lost and are not a result for the box.

## Asking for 40 Gbps

| Down asked | Down sent, first generator |
|---|---|
| 40 | 26.0 |
| 35 | 27.8 |
| 30 | 29.4 |


Asking for more gave less. What was tried:

| Change | Result |
|---|---|
| Send the same buffer twice instead of copying it | from 26 to about 29 Gbps down at the load of 40 |
| Read the way back on the other processor's cores | much worse: 12 Gbps down |
| The card's largest read request on the bus | already 4096, the most there is |

**Why it ends there (measured, cause inferred).** The transmit queue of its card fills, and trying again 200 times does not empty it. Its card sends both ways at once, about 35 Gbps in all. One way alone, with 1518 bytes, the same card sent 39.8. It is the same card in the same kind of slot as the box's, and they end at about the same place.

## Bursts

The generator sends 32 packets at a time. With 4 at a time, both ways, three trials each, the worse direction:

| Mpps each way | Bursts of 32 | Bursts of 4 |
|---|---|---|
| 2.5 | 0.08%, 0.10%, 0.01% | 0.01%, 0.08%, 0.10% |
| 3.0 | 0.78%, 0.91%, 0.80% | 0.54%, 0.33%, 0.46% |

A burst fills a ring faster than the mean rate says. Past the ceiling, spreading the packets takes off about half of the loss; at the ceiling it changes nothing. The production mix was sent in bursts of 4.

## Mistakes of these tests, and what they cost

- **The first loads reused the same ports**, so few sessions were new. It hid [#776](https://github.com/andrediashexa/prismarouting/issues/776). Every load was made again.
- **Packets the card refused to send were counted as sent**, until the end. It hid how bad a long transmit ring is, and changed nothing at the shipped setting. See [queues-and-rings.md](queues-and-rings.md).
- **The first loads went one way.** It hid [#774](https://github.com/andrediashexa/prismarouting/issues/774).
- **The first figure for the most sessions, 2.49 million, was taken for the product's.** It was the memory the box had been given ([#775](https://github.com/andrediashexa/prismarouting/issues/775)).

What would give more traffic is in [next-steps.md](next-steps.md).

Every other test: [README.md](README.md).
