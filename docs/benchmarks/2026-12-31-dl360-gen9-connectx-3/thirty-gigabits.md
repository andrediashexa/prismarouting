# What loses packets at 30 Gbps

## TL;DR

- **30 Gbps down and 5.2 up passes with fewer queues and no flow control**: 2 receive queues a port and 2 or 4 workers lost 0.078% to 0.084% in three runs of ten minutes. The line is 0.1%. As shipped, with 19 workers, it loses 0.36%.
- **Every lost download is lost in the card**, before the dataplane: VPP sent every packet it was given. Of 104,552 missing in one exact count, 28% are in the card's own drop counter and 72% are in no counter found.
- **The uploads that are lost have another cause, and it is ours, fixed since on a branch**: two commands that monitoring runs, `show bpa pool` and `show memory main-heap`, stop the workers long enough to lose about 4,000 packets each time.
- **The processor's cache is not the cause.** Giving the card two, four or eight times its share changed nothing, and giving it all of it doubled the loss.
- Fewer workers and fewer queues are what helped: [queues-and-rings.md](queues-and-rings.md#search-at-30-gbps-without-flow-control).

> The key words **MUST**, **MUST NOT**, **SHOULD** and **MAY** are to be read as in
> [RFC 2119](https://www.rfc-editor.org/rfc/rfc2119).

## 5W2H

| | |
|---|---|
| **What** | The loss at 30 Gbps down, taken apart: where, when and under which settings |
| **Why** | It is the first step that fails, and the card was blamed without knowing what in it |
| **Who** | Whoever wants more than 25 Gbps from this card |
| **Where** | The two servers of [README.md](README.md) |
| **When** | 2027-01-01, Prisma Routing 0.164.0 with the fixes of #774, #775 and #776 |
| **How** | The production mix of [production-profile.md](production-profile.md), 26,954 subscribers and 2.5 million sessions |
| **How much** | 16 trials of cache and clock, 78 timed commands, 5 holds of ten minutes (13 TB), and the exact counts |

## Ten minutes at 30 Gbps

29.7 to 29.8 Gbps down, 5.2 up, 4.9 million packets a second, both ways together. Each hold moved about 2.6 TB. The counts are exact: the card's counter on the generator, with nothing moving before and after, against what VPP sent.

| Workers | Each packet delivered to its owner ([#29](https://github.com/andrediashexa/prismarouting/issues/29)) | Generator obeys pause frames | Down lost | Up lost |
|---|---|---|---|---|
| 19, as shipped | no | no | 6,403,068 of 1,794,455,070, **0.357%** | 0.021% |
| 8 | no | no | 3,403,824 of 1,790,894,397, **0.190%** | 0.013% |
| 8 | yes | no | 3,620,186 of 1,790,971,615, **0.202%** | 0.007% |
| 19, as shipped | no | yes | 0 of 1,794,758,724 | 0.009% |
| 8 | yes | yes | 998 of 1,791,152,581 | 0.009% |

```mermaid
xychart-beta
    title "Downloads lost in ten minutes at 30 Gbps, no flow control (%)"
    x-axis ["19 workers", "8 workers", "8, aligned", "the line"]
    y-axis "% lost" 0 --> 0.4
    bar [0.357, 0.190, 0.202, 0.100]
```

One hold of each. The difference between the two rows of 8 workers is not a finding.

**The rows with pause frames explain, and are not a recommendation.** They show that the card only needs the sender to wait for moments: the loss comes in bursts, and the average rate is within what it does. The maintainer does not want flow control in the network, and a provider's switch may not obey it, so a figure for planning **MUST** come from the rows without it.

An earlier hold of ten minutes, with 19 workers and no pause, counted from samples of 30 s, lost 0.308% down and 0.036% up. Before #775 and #776 the same hold lost 0.597% and 0.192%.

### Ten minutes with fewer queues

2027-01-01, after the search of [queues-and-rings.md](queues-and-rings.md#search-at-30-gbps-without-flow-control). The same traffic, no flow control, receive ring of 4096, transmit ring of 1024. In this order:

| Workers | Receive queues a port | Down lost | Up lost | Card's `rx_fifo_errors` | Median delay, µs |
|---|---|---|---|---|---|
| 4 | 2 | 1,428,039 of 1,789,872,404, **0.080%** | 0.0045% | 417,009 | 171 |
| 2 | 2 | 1,390,728 of 1,790,152,748, **0.078%** | 0.0009% | 440,870 | 198 |
| 4 | 2 | 1,503,128 of 1,790,026,498, **0.084%** | 0.0018% | 445,479 | 176 |

```mermaid
xychart-beta
    title "Downloads lost in ten minutes at 30 Gbps, no flow control (%)"
    x-axis ["19w 8q, shipped", "8w 8q", "4w 2q", "2w 2q", "the line"]
    y-axis "% lost" 0 --> 0.4
    bar [0.357, 0.190, 0.082, 0.078, 0.100]
```

- All three pass, and **the margin is thin**. Ten minutes lost more than the 40 seconds of the search did (0.04% to 0.06%).
- 2 and 4 workers lose the same. What tells them apart is what is left for small packets, which is measured next.
- The price is 40 to 60 µs more of median delay.
- The loss is still in the card: fewer queues make it smaller and do not end it.

## Where the packets go

15 seconds, 19 workers, no pause frames. Every number is a counter's difference.

```mermaid
flowchart LR
    S["sent by the generator<br/>44,974,138"] --> P["counted by the card's port<br/>44,944,488"]
    S -. "29,650<br/>rx_fifo_errors" .-> X1["lost"]
    P --> V["received by VPP<br/>44,869,586"]
    P -. "74,902<br/>in no counter found" .-> X2["lost"]
    V --> O["sent by VPP<br/>44,869,586"]
```

| | Downloads | Uploads |
|---|---|---|
| Sent by the generator | 44,974,138 | 28,450,292 |
| The card had no room in its own memory (`rx_fifo_errors`) | 29,650 | 277 |
| Received by the card and never given to VPP | 74,902 | 8,786 |
| Of these, the queue had no free buffer (`rq_num_udsdprd`, both ports together) | | 8,757 |
| Received by VPP and not sent | 0 | 0 |

**Measured:** VPP loses nothing. **Inferred:** the card's counter of queues with no buffer is for both ports and nearly equals the uploads' loss, so the uploads are lost when a worker stops, and the downloads are not. **Not found:** what drops the 74,902.

With pause frames obeyed, the same 15 s lost nothing either way.

## Commands that stop the workers

The counter of queues with no buffer was read every 4 ms for 33 s: 16,550 packets in three bursts, and nothing between them. The bursts came 5 and 10 s apart, which is how often the box's own monitoring runs. Which of its programs caused those three was not traced. So each command was run alone, six times, under 30 Gbps:

| Command | Packets lost, each of the six times |
|---|---|
| `show memory main-heap` | 4,233, 4,308, 4,446, 4,223, 4,244, 4,161 |
| `show bpa pool` | 4,169, 3,119, 3,691, 4,485, 3,584, 3,685 |
| `show hardware-interfaces brief` | 0, 0, 0, 246, 0, 0 |
| `show version`, `show runtime`, `show runtime summary`, `show interface`, `show bpa logging`, `show bpa session`, `show errors`, `show bpa`, `show threads`, `show ip neighbors` | 0, all six |

Both stop every worker for about 10 ms, because VPP runs a command that is not marked safe with the workers held. The SNMP agent runs the first. Both are in [#777](https://github.com/andrediashexa/prismarouting/issues/777).

### After the fix of #777

`show bpa pool` now counts the subscribers in holds of 0.1 ms, and the free memory is read from the statistics segment. `show memory main-heap` is VPP's own and was not changed: it is the control. Same traffic, 4.8 Mpps, six runs of each:

| Command | 19 workers, ring of 1024 | 8 workers, ring of 1024 |
|---|---|---|
| `show memory main-heap`, the control | 239, 585, 587, 321, 259, 421 | 0, all six |
| `show bpa pool`, fixed | **0, all six** | 0, all six |
| The statistics segment's `/mem/` | 0, 0, 171, 0, 0, 0 | 0, all six |
| `show version` | 0, all six | 0, all six |
| Nobody asking, 33 s | 1,902, a burst of about 160 every 5 s and one of 1,096 | 16 |

- **The control lost less than the day before** (about 4,200 a run), and nothing with 8 workers. It also took less time, 7 to 8 ms against 10. Why the walk of the heap is shorter now was not found. So only the column of 19 workers proves the fix.
- VPP walks the same heap by itself every 10 s to fill the segment. With 8 workers that loses nothing that could be seen.
- **Not traced:** what loses 160 packets every 5 s with 19 workers. The 171 of the segment's row is the size of one of those.
- **One run is void:** the first with 8 workers did not write down the traffic, so its zeros proved nothing. It was repeated with the rate read before, between and after.

- A monitoring path **MUST NOT** run a command that holds the workers.
- On a release without that fix, `show bpa pool` and `show memory main-heap` **MUST NOT** be polled on a busy box.

## The cache and the clock

The card writes into a part of the processor's cache, 2 of its 20 ways by default, about 5 MB. The hypothesis was that at 30 Gbps the packets overflow it. 15 s a trial, three rounds, each in another order, 19 workers, no pause frames:

| Ways given to the card | Clock outside the cores | Down lost, three rounds | Mean |
|---|---|---|---|
| 2, as shipped | free | 0.296, 0.327, 0.312% | 0.31% |
| 4 | free | 0.268, 0.352, 0.305% | 0.31% |
| 8 | free | 0.301, 0.314, 0.337% | 0.32% |
| 20 | free | 0.569, 0.504, 0.810% | 0.63% |
| 2 | fixed at the top | 0.321, 0.361% | 0.34% |
| 8 | fixed at the top | 0.293, 0.307% | 0.30% |

The third round of the last two is missing: another test ran over it, and it is void.

**Refuted.** No share is better than the one the processor starts with. All the ways is worse, because the card then pushes the workers' own data out.

## Past 30 Gbps

With pause frames obeyed, 19 workers, 12 s each. Asking for 35 and 40 did not give more downloads: the generator ends near 30.

| Asked | Down | Up | Mpps, both | Up lost | Down lost |
|---|---|---|---|---|---|
| 25 | 24.8 | 4.3 | 4.09 | 0.038% | 0.0000% |
| 30 | 29.8 | 5.2 | 4.90 | 0.024% | 0.0000% |
| 35 | 29.8 | 6.1 | 5.21 | 0.050% | 0.0238% |
| 40 | 28.3 | 6.9 | 5.38 | 0.056% | 0.0197% |

So **how much the box would do past 30 is not known**. A faster generator is needed.

## What went wrong

- **A hold at 25 Gbps is void.** After 13 samples of 30 s, downloads fell from 24.8 Gbps to nothing for the rest of it, while uploads went on. The box had forgotten the generator's MAC address: the generator does not answer ARP while it sends. Every hold since sets the address by hand. It is a fault of the bench and not of the product.
- **Samples of 30 s show losses that are not there**, from -0.2% to +0.7%, because the two ends are not read at the same instant. Only totals with nothing moving before and after are used above.

## For the port to Rust

- No command that an operator or a monitor can run **MAY** hold the workers for longer than the card's queues last: at 30 Gbps, a few milliseconds.
- Count what the card received against what the dataplane received. This loss is in neither side's own error counters.

Every other test: [README.md](README.md).
