# Queues and rings

## TL;DR

- **Keep what the tuner writes: 19 workers, 8 receive queues a port, rings of 1024.** It passes 25 Gbps down, and no setting passes 30.
- **The best setting was smaller, not larger**: 8 workers, 4 queues and a receive ring of 4096 lost 0.13%, 0.14% at 30 Gbps down, against 0.30%, 0.30%. Half the loss, and still over the 0.1% line.
- **A longer transmit ring MUST NOT be used.** With both rings at 4096, 27% of the way down was lost at 30 Gbps: the card refused to send it.
- **16 receive queues a port MUST NOT be used on this card.** They lost up to half of the traffic ([#774](https://github.com/andrediashexa/prismarouting/issues/774)).

> The key words **MUST**, **MUST NOT**, **SHOULD** and **MAY** are to be read as in
> [RFC 2119](https://www.rfc-editor.org/rfc/rfc2119).

## 5W2H

| | |
|---|---|
| **What** | Ten combinations of workers, receive queues, receive ring and transmit ring |
| **Why** | To know whether a setting alone gives this box more capacity |
| **Who** | Whoever changes the tuner, or sets the rings by hand |
| **Where** | The DL360 Gen9 with one ConnectX-3, against the DL380p Gen8 that generates |
| **When** | 2026-12-31, Prisma Routing 0.164.0 with the fix of [#774](https://github.com/andrediashexa/prismarouting/issues/774) |
| **How** | The production mix of [production-profile.md](production-profile.md). The dataplane is restarted for each combination and the sessions made before the count |
| **How much** | 60 trials of 8 seconds, in two rounds, then 8 trials of two minutes for the best against the shipped |

## What was changed

```mermaid
flowchart LR
    N["Card"] -->|"receive ring<br/>1024, 2048, 4096"| Q["Receive queues<br/>2, 4, 8 a port"]
    Q --> W["Workers<br/>8 or 19"]
    W -->|"transmit ring<br/>1024 or 4096"| T["One transmit queue<br/>a worker, on each port"]
    T --> N
```

A ring is where packets wait: the receive ring for a worker to take them, the transmit ring for the card to send them.

## First round: ten settings, 8 seconds a trial

No new sessions while counting. Two results in a cell are the two rounds. **These do not include the packets the card refused to send**, which were only counted later; see below. For the last ring of 4096 out, the real loss is far higher than this table says.

| Setting | 25 Gbps, down | 25 Gbps, up | 30 Gbps, down | 30 Gbps, up | Median delay at 30, µs |
|---|---|---|---|---|---|
| **19 workers, 8 queues, 1024 in, 1024 out** (shipped) | 0.016%, 0.032% | 0.041%, 0.021% | 0.224%, 0.198% | 0.005%, 0.005% | 135, 134 |
| 19 workers, 8 queues, 2048 in, 1024 out | 0.037%, 0.048% | 0.008%, 0.000% | 0.304%, 0.319% | 0.000%, 0.000% | 135, 137 |
| 19 workers, 8 queues, 4096 in, 1024 out | 0.060%, 0.072% | 0.000%, 0.000% | 0.425%, 0.462% | 0.000%, 0.000% | 140, 141 |
| 19 workers, 8 queues, 4096 in, 4096 out | 0.162%, 0.130% | 0.004%, 0.000% | 0.777%, 0.964% | 0.000%, 0.000% | over 1000, over 1000 |
| 19 workers, 4 queues, 1024 in, 1024 out | 0.027%, 0.028% | 0.084%, 0.111% | 0.218%, 0.257% | 0.082%, 0.089% | 139, 139 |
| 19 workers, 4 queues, 4096 in, 1024 out | 0.018%, 0.023% | 0.009%, 0.003% | 0.294%, 0.258% | 0.000%, 0.000% | 138, 140 |
| 19 workers, 2 queues, 4096 in, 1024 out | 0.025%, 0.022% | 0.007%, 0.027% | 0.217%, 0.196% | 0.005%, 0.006% | 148, 148 |
| 8 workers, 8 queues, 1024 in, 1024 out | 0.013%, 0.011% | 0.000%, 0.000% | 0.190%, 0.123% | 0.009%, 0.007% | 137, 140 |
| 8 workers, 8 queues, 4096 in, 1024 out | 0.003%, 0.005% | 0.000%, 0.000% | 0.122%, 0.119% | 0.000%, 0.000% | 140, 140 |
| 8 workers, 4 queues, 4096 in, 1024 out | 0.003%, 0.007% | 0.000%, 0.000% | 0.088%, 0.104% | 0.000%, 0.000% | 142, 144 |

```mermaid
xychart-beta
    title "30 Gbps down: % lost on the way down, mean of two rounds"
    x-axis ["19w 8q 1k/1k", "19w 8q 2k/1k", "19w 8q 4k/1k", "19w 8q 4k/4k", "19w 4q 1k/1k", "19w 4q 4k/1k", "19w 2q 4k/1k", "8w 8q 1k/1k", "8w 8q 4k/1k", "8w 4q 4k/1k"]
    y-axis "%" 0 --> 1
    bar [0.21, 0.31, 0.44, 0.87, 0.24, 0.28, 0.21, 0.16, 0.12, 0.10]
```

`w` is workers, `q` receive queues a port, and then the receive and the transmit ring, in thousands.

### The steps at 20 Gbps are not used

| Setting | 20 Gbps, down | 20 Gbps, up |
|---|---|---|
| 19 workers, 8 queues, 1024 in, 1024 out | 0.088%, 0.083% | 0.150%, 0.164% |
| 19 workers, 8 queues, 2048 in, 1024 out | 0.065%, 0.058% | 0.111%, 0.106% |
| 19 workers, 8 queues, 4096 in, 1024 out | 0.053%, 0.053% | 0.136%, 0.131% |
| 19 workers, 8 queues, 4096 in, 4096 out | 0.080%, 0.157% | 0.124%, 0.009% |
| 19 workers, 4 queues, 1024 in, 1024 out | 0.050%, 0.050% | 0.194%, 0.176% |
| 19 workers, 4 queues, 4096 in, 1024 out | 0.035%, 0.048% | 0.032%, 0.135% |
| 19 workers, 2 queues, 4096 in, 1024 out | 0.059%, 0.045% | 0.103%, 0.182% |
| 8 workers, 8 queues, 1024 in, 1024 out | 0.095%, 0.106% | 0.483%, 0.399% |
| 8 workers, 8 queues, 4096 in, 1024 out | 0.012%, 0.014% | 0.109%, 0.111% |
| 8 workers, 4 queues, 4096 in, 1024 out | 0.080%, 0.063% | 0.211%, 0.221% |

They lost more going up than the same setting did at 25. They were always the first trial after a restart, so they measured the start and not the setting. The confirmation below changes the order for that reason.

## Confirmation: two minutes a trial, new sessions opening

In the second round 30 Gbps came before 25.

| Setting | Gbps down asked | Delivered, down | Lost down, each trial | Lost up, each trial | Median delay, µs |
|---|---|---|---|---|---|
| 19 workers, 8 queues, 1024 in, 1024 out | 25 | 24.8 | 0.036%, 0.022% | 0.014%, 0.006% | 59, 59 |
| 19 workers, 8 queues, 1024 in, 1024 out | 30 | 29.7 | 0.302%, 0.299% | 0.019%, 0.045% | 136, 136 |
| 8 workers, 4 queues, 4096 in, 1024 out | 25 | 24.8 | 0.009%, 0.017% | 0.018%, 0.039% | 66, 66 |
| 8 workers, 4 queues, 4096 in, 1024 out | 30 | 29.7 | 0.127%, 0.139% | 0.038%, 0.022% | 142, 140 |

## What the card refused to send

When the transmit ring is full, VPP drops the packet and counts it as refused, after having counted it as sent. The two tables above do not see it. Four settings were run again with that count, 15 seconds a trial, new sessions opening:

| Setting | Gbps down asked | Refused, down | Of that sent | Lost down, refusals included | Lost up, refusals included |
|---|---|---|---|---|---|
| 19 workers, 8 queues, 1024 in, 1024 out | 30 | 1,943 | 0.004% | 0.44% | 0.24% |
| 19 workers, 8 queues, 1024 in, 1024 out | 25 | 0 | 0.000% | 0.03% | 0.00% |
| 19 workers, 8 queues, 1024 in, 1024 out | 15 | 0 | 0.000% | 0.00% | 0.00% |
| 8 workers, 4 queues, 4096 in, 1024 out | 30 | 10,694 | 0.024% | 0.26% | 0.20% |
| 8 workers, 4 queues, 4096 in, 1024 out | 25 | 0 | 0.000% | 0.01% | 0.00% |
| 8 workers, 4 queues, 4096 in, 1024 out | 15 | 0 | 0.000% | 0.00% | 0.00% |
| 19 workers, 8 queues, 4096 in, 1024 out | 30 | 88,839 | 0.198% | 0.74% | 0.35% |
| 19 workers, 8 queues, 4096 in, 1024 out | 25 | 0 | 0.000% | 0.09% | 0.00% |
| 19 workers, 8 queues, 4096 in, 1024 out | 15 | 0 | 0.000% | 0.03% | 0.00% |
| 19 workers, 8 queues, 4096 in, 4096 out | 30 | 11,559,967 | 25.764% | 27.04% | 0.45% |
| 19 workers, 8 queues, 4096 in, 4096 out | 25 | 3 | 0.000% | 0.13% | 0.00% |
| 19 workers, 8 queues, 4096 in, 4096 out | 15 | 0 | 0.000% | 0.05% | 0.00% |

- At the shipped setting it is next to nothing, here and in the trials of two minutes before: 12,271 of 654 million. The results of that setting stand.
- With both rings at 4096 it is most of the loss.
- At 30 Gbps every setting lost more in these 15 seconds than in two minutes. They come right after a restart, when the session table is still growing.

## Why these results

- **Why a longer receive ring alone made 19 workers worse (measured, cause inferred).** With 8 queues, 1024, 2048 and 4096 lost 0.21%, 0.31% and 0.44% at 30 Gbps: worse at each step. A ring that is too short loses bursts, and this was not that. The likely cause is the processor's cache: a longer ring makes the card write over more memory before it reuses any, and what does not fit is read back from memory. No cache counter was read, so it stays a guess.
- **Why the transmit ring is the harmful one (measured, cause inferred).** Changing only it from 1024 to 4096 took the refusals at 30 Gbps from 0.2% to 26%, and the median delay to over 1000 µs. There is one transmit queue for each worker on each port, so 19 workers with 4096 can hold 155,648 packets waiting. The card falls behind with them, and when the rings are full nothing more goes in.
- **Why fewer workers lost less (measured, cause inferred).** Eight workers have 16 transmit queues in all, against 38. The workers were not the limit, so taking some away cost nothing and gave the card less to visit.
- **Why the number of receive queues hardly matters from 2 to 8, and matters at 16 (measured, cause not found).** At 16 queues on each of two ports the card drops packets before the dataplane sees them.

The measurement behind the ceiling of 8, from [#774](https://github.com/andrediashexa/prismarouting/issues/774), loss up and down:

| Each way | 16 queues | 8 queues |
|---|---|---|
| 128 bytes, 3 Mpps | 48.7% / 1.5% | 0.0% / 0.0% |
| 512 bytes, 2 Mpps | 30.5% / 1.9% | not run |
| 1518 bytes, 1 Mpps | 0.3% / 0.4% | 0.0% / 0.0% |
| IMIX, 2 Mpps | 25.8% / 1.0% | 0.0% / 0.0% |
| small up, full frames down, 2 Mpps | 0.05% / 49.7% | 0.08% / 0.03% |
| small up, full frames down, 3 Mpps | not run | 0.20% / 0.91% |

## Why the best setting is not the default

- It passes where the shipped one passes, 25 Gbps, and fails where it fails, 30.
- Eight workers have less left for an attack of small packets. That was not measured with this ring.
- It **MAY** be used on a box that lives near 30 Gbps down on this card, after that test. It **MUST NOT** be carried to another card without measuring.

## Search at 30 Gbps without flow control

2027-01-01. 40 seconds a trial, the production mix with new sessions opening, 26,954 subscribers, flow control off at both ends. Exact counts: the generator's card against what VPP sent, with nothing moving before and after. The second round ran in the reverse order. 29.7 Gbps down and 5.2 up in every trial. Best first.

**First search**, 16 trials:

| Workers | Receive queues a port | Receive ring | Transmit ring | Down lost, each round | Up lost, each round | Card's `rx_fifo_errors` | Refused to send | Median delay, µs |
|---|---|---|---|---|---|---|---|---|
| 8 | 2 | 4096 | 1024 | 0.100%, 0.069% | 0.008%, 0.000% | 33,760, 22,610 | 0, 0 | 146, 143 |
| 4 | 4 | 4096 | 1024 | 0.125%, 0.099% | 0.000%, 0.000% | 50,459, 29,480 | 60, 0 | 139, 139 |
| 8 | 4 | 2048 | 1024 | 0.108%, 0.124% | 0.009%, 0.001% | 33,670, 38,657 | 0, 0 | 138, 137 |
| 8 | 4 | 4096 | 1024 | 0.117%, 0.121% | 0.004%, 0.000% | 36,772, 38,148 | 1,505, 2,859 | 138, 137 |
| 8 | 8 | 1024 | 1024 | 0.152%, 0.147% | 0.000%, 0.001% | 45,728, 45,420 | 0, 2,651 | 133, 128 |
| 8 | 8 | 4096 | 1024 | 0.138%, 0.162% | 0.000%, 0.000% | 40,704, 48,969 | 0, 8,674 | 135, 130 |
| 8 | 8 | 2048 | 1024 | 0.175%, 0.133% | 0.000%, 0.000% | 53,560, 40,726 | 0, 4,319 | 132, 127 |
| 12 | 4 | 4096 | 1024 | 0.173%, 0.200% | 0.000%, 0.000% | 53,779, 64,257 | 0, 0 | 132, 130 |

**Second search**, 12 trials, around the best of the first:

| Workers | Receive queues a port | Receive ring | Transmit ring | Down lost, each round | Up lost, each round | Card's `rx_fifo_errors` | Refused to send | Median delay, µs |
|---|---|---|---|---|---|---|---|---|
| 3 | 2 | 4096 | 1024 | 0.044%, 0.035% | 0.001%, 0.002% | 15,097, 11,999 | 0, 0 | 192, 194 |
| 2 | 2 | 4096 | 1024 | 0.038%, 0.050% | 0.000%, 0.000% | 14,000, 19,957 | 0, 0 | 195, 198 |
| 4 | 2 | 2048 | 1024 | 0.049%, 0.053% | 0.069%, 0.057% | 15,947, 17,445 | 0, 0 | 166, 166 |
| 4 | 2 | 4096 | 1024 | 0.045%, 0.063% | 0.004%, 0.000% | 15,364, 20,994 | 0, 0 | 170, 168 |
| 4 | 2 | 4096 | 512 | 0.056%, 0.055% | 0.001%, 0.000% | 19,079, 17,607 | 291, 826 | 170, 165 |
| 8 | 2 | 4096 | 1024 | 0.081%, 0.077% | 0.000%, 0.000% | 25,161, 24,259 | 0, 0 | 148, 148 |

```mermaid
xychart-beta
    title "30 Gbps down, no flow control: % lost, mean of two rounds"
    x-axis ["12w 4q", "8w 8q", "8w 4q", "4w 4q", "8w 2q", "4w 2q", "2w 2q", "3w 2q"]
    y-axis "% lost" 0 --> 0.2
    bar [0.186, 0.150, 0.119, 0.112, 0.079, 0.054, 0.044, 0.040]
```

All with a receive ring of 4096. `8w 2q` is the mean of the second search.

- **Measured:** fewer queues lose less, of both kinds. From 8 receive queues a port to 2 the loss halves, and from 8 workers to 4 or fewer, which also takes transmit queues away, it falls by a third more.
- **Measured:** the receive ring does not change the downloads' loss. It changes the uploads': with 2 queues, 2048 lost 0.06% of them and 4096 next to none.
- **Measured:** the median delay grows from 130 to 195 µs on the way.
- **Inferred:** the card keeps the state of each queue, and with fewer of them it fetches less. No counter of the card shows it, so this is a guess.
- These are trials of 40 seconds. They choose what to run for ten minutes and are not a figure to plan with.

## Fewer transmit queues, shared by the workers

2027-01-01. VPP gives each worker a transmit queue of its own, and lets several share one when told a smaller number. The question is whether each packet can reach its owner, which needs as many receive queues as workers, and the card still serve few queues. 4 workers, receive ring of 4096, 30 Gbps, no flow control, 40 seconds, two rounds, the second reversed.

| Receive queues a port | Transmit queues a port | Transmit ring | Handed to another worker | Down lost in the card, each round | Refused to send, both ways | Down lost, all refusals included, mean | Median delay, µs |
|---|---|---|---|---|---|---|---|
| 2 | 1 | 1024 | 75% | 0.028%, 0.032% | 6,647, 7,857 | **0.036%** | 159, 158 |
| 2 | 1 | 2048 | 75% | 0.030%, 0.044% | 0, 0 | **0.037%** | 160, 158 |
| 2 | 2 | 1024 | 75% | 0.036%, 0.040% | 0, 0 | **0.038%** | 177, 177 |
| 2 | 4 | 1024 | 75% | 0.063%, 0.049% | 0, 0 | **0.056%** | 168, 168 |
| 4 | 1 | 2048 | 0% | 0.050%, 0.068% | 919, 1,223 | **0.060%** | 147, 150 |
| 4 | 2 | 1024 | 0% | 0.076%, 0.071% | 3,304, 1,672 | **0.076%** | 149, 147 |
| 4 | 2 | 2048 | 0% | 0.083%, 0.082% | 1,000, 0 | **0.083%** | 146, 147 |
| 4 | 1 | 1024 | 0% | 0.048%, 0.095% | 20,835, 27,891 | **0.092%** | 150, 149 |
| 4 | 4 | 1024 | 0% | 0.093%, 0.095% | 780, 87 | **0.094%** | 142, 141 |

- **Measured:** fewer transmit queues lose less inside the card.
- **Measured:** with one transmit queue a port the card begins to refuse packets, because one ring of 1024 takes what four took. VPP counts a refused packet as sent, so refusals **MUST** be added to the loss. The last mean counts every refusal as a lost download, which is the worst case: they were not told apart by direction.
- **Measured:** a transmit ring of 2048 ends nearly all the refusals of the single queue. That was a second search, 8 trials, the same way.
- **The setting that joins both is 4 receive queues, 1 transmit queue and both rings longer, 4096 and 2048.** Every packet reaches its owner, and it loses 0.060%. The two rounds were 0.050% and 0.068%, and this card's rounds differ by as much as that, so the ten minutes decide.
- 2 receive queues still lose less, 0.036% to 0.038%. The price is three packets in four handed to another worker.
- A first start of this search is void: the change that sets the number of transmit queues had not been applied. It was stopped before it counted anything.

## The two finalists below 30 Gbps

2027-01-01. 4 workers, one transmit queue a port, rings of 4096 and 2048, no flow control, 40 seconds a level, two rounds, the second reversed. Downloads lost, refusals included:

| Receive queues a port | 20 Gbps | 25 Gbps | 28 Gbps | Median delay at 20, 25, 28, µs |
|---|---|---|---|---|
| 4, each packet to its owner | 0.0025%, 0.0052% | 0.0040%, 0.0033% | 0.0149%, 0.0154% | 38, 75, 83 |
| 2, 75% handed over | 0.0035%, 0.0031% | 0.0048%, 0.0031% | 0.0129%, 0.0100% | 41, 80, 90 |

- **Equal at 20 and 25 Gbps**: the rounds of one setting differ by more than the two settings do. At 28, 2 queues lose a little less, and both are far under the 0.1% line.
- **The loss grows late**: 0.015% at 28 Gbps and 0.06% to 0.10% at 30. That is the card's ceiling arriving.

## What is left for small packets

2027-01-01. 64-byte packets both ways, 26,954 subscribers, no flow control, 6 seconds a step, exact counts. 2 workers with 2 queues and 4 workers with 2 queues were run twice, early and late. Packets the card refused to send are not in these figures.

| Workers | Receive queues a port | Receive ring | Handed to another worker | 4.1 Mpps, lost | 6.0 | 8.0 | All the generator sends, lost (delivered) |
|---|---|---|---|---|---|---|---|
| 2 | 2 | 4096 | 0% | 0.000% up, 0.000% down; 0.000% up, 0.000% down | 0.012% up, 0.000% down; 0.023% up, 0.000% down | 11.612% up, 0.000% down (7.10 of 7.56); 11.399% up, 0.000% down (7.12 of 7.57) | 35.527% up, 0.000% down (7.14 of 9.11); 35.774% up, 0.000% down (7.13 of 9.11) |
| 4 | 2 | 4096 | 75% | 0.000% up, 0.000% down; 0.000% up, 0.000% down | 0.010% up, 0.000% down; 0.010% up, 0.000% down | 0.117% up, 0.028% down; 0.050% up, 0.002% down | 0.204% up, 0.000% down (8.66 of 8.67); 0.520% up, 0.006% down (8.66 of 8.68) |
| 4 | 4 | 4096 | 0% | 0.000% up, 0.000% down | 0.000% up, 0.000% down | 0.000% up, 0.000% down | 0.073% up, 0.000% down (8.75 of 8.75) |
| 8 | 2 | 4096 | 88% | 0.000% up, 0.000% down | 0.014% up, 0.000% down | 0.023% up, 0.000% down | 0.291% up, 0.000% down (8.68 of 8.69) |
| 8 | 8 | 1024 | 0% | 0.000% up, 0.000% down | 0.027% up, 0.000% down | 0.022% up, 0.000% down | 0.214% up, 0.000% down (8.84 of 8.85) |

- **2 workers end at 7.1 Mpps, and 4 do not end before the generator does**, near 8.7. An evening at 30 Gbps is already 4.9 Mpps, so 2 workers **MUST NOT** be the default: an attack of small packets would fill them.
- From 4 workers on, this bench cannot tell them apart. The generator or the card ends first.
- With as many queues as workers, each packet arrives on the worker that owns it. With 2 queues and 4 workers, three in four are handed over, and nothing was lost by it here.

The production mix's sizes, pushed past the card's ceiling on purpose, one step:

| Workers | Receive queues a port | Sent, Mpps | Lost down |
|---|---|---|---|
| 2 | 2 | 5.47 | 2.3%, 2.2% |
| 4 | 2 | 5.47 | 2.7%, 2.8% |
| 4 | 4 | 5.49 | 3.7% |
| 8 | 2 | 5.48 | 3.7% |
| 8 | 8 | 5.49 | 4.6% |

All lose: this is more than the card carries. Fewer queues lose less here too.

The same with the transmit queues shared, one round each. This time the refusals were counted:

| Receive queues a port | Transmit queues a port | Transmit ring | 64 bytes, 6.0 Mpps, lost up | 8.0 | All the generator sends | The mix past the ceiling, lost down | Refused there |
|---|---|---|---|---|---|---|---|
| 2 | 1 | 1024 | 0.011% | 0.038% | 0.166% of 8.68 | 2.671% of 5.47 | 22,233 |
| 4 | 1 | 1024 | 0.000% | 0.000% | 0.075% of 8.73 | 2.868% of 5.47 | 47,822 |
| 4 | 2 | 1024 | 0.000% | 0.000% | 0.181% of 8.74 | 3.174% of 5.48 | 11,310 |
| 4 | 1 | 2048 | 0.000% | 0.000% | 0.076% of 8.75 | 3.222% of 5.48 | 12,210 |
| 4 | 4 | 1024 | 0.000% | 0.000% | 0.067% of 8.75 | 3.468% of 5.48 | 3,111 |

- Sharing one transmit queue between four workers costs nothing that this bench can see: at 8.0 Mpps nothing is lost with every packet on its owner.

## What was already at its best

- The card's largest read request on the bus was 4096 bytes, the most there is.
- The slot ran at PCIe 3.0 x8, which is what the card has.

Every other test: [README.md](README.md).
