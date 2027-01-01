# Tests still to be done

## TL;DR

- **One is being worked on, eleven can be done with what is on the bench, and six wait for a card, a cable or a permission.**
- **The most important one is the long run at 15 Gbps**, the load this box is planned for. The longest run so far is ten minutes.
- **Nothing in this page has a result.** What has one is in [README.md](README.md).
- IPv6, LACP, TCP above 1.9 Gbps and any card other than the ConnectX-3 have **never been tested here**. Nobody **MAY** quote a figure for them from this benchmark.

> The key words **MUST**, **MUST NOT**, **SHOULD** and **MAY** are to be read as in
> [RFC 2119](https://www.rfc-editor.org/rfc/rfc2119).

## 5W2H

| | |
|---|---|
| **What** | Every test known to be missing from this benchmark |
| **Why** | A reader has to see what was not measured as easily as what was |
| **Who** | Group A: whoever runs this bench. Group B: the maintainer first |
| **Where** | The DL360 Gen9 under test and the DL380p Gen8 that generates |
| **When** | List of 2027-01-01, after 0.165.0. No dates are promised |
| **How** | No flow control, exact counts, and the line of 0.1% lost, as in every other report here |
| **How much** | Eighteen tests |

## The order

```mermaid
flowchart TD
    A1["A1. Removing idle sessions (now)"] --> A2["A2. Hours at 15 Gbps"]
    A1 --> A3["A3. 25 and 30 Gbps again"]
    A2 --> A4["A4 to A6. RFC 2544, recovery, RFC 9693"]
    A4 --> A7["A7. IPv6"]
    A7 --> A8["A8. A flood on the kernel's driver"]
    A8 --> A9["A9 to A12. Routing, commits, restarts, logging"]
    B1["B1. Two X520 and two cables"] --> B2["B1 TCP and B2 LACP"]
```

## Group A: with what is on the bench

| | Test | Why it is missing | Passes when | State |
|---|---|---|---|---|
| **A1** | Ten minutes at 30 Gbps while idle sessions are removed, before and after a fix ([#779](https://github.com/andrediashexa/prismarouting/issues/779)) | The removal loses packets in groups after the fifth minute | No group in the card's counter, and 0.1% lost or less in three runs of three | **Being worked on** |
| **A2** | At least four hours at 15 Gbps down and 2.6 up | The longest run is ten minutes, so nothing is known of memory that leaks or of a loss that comes once an hour | 0.01% lost or less, and the memory in use level after the first idle time | To do |
| **A3** | 15, 25 and 30 Gbps, ten minutes each, on a released version | The released 0.165.0 had 40 seconds at 30 Gbps. The rest was measured before the release | 15 and 25 pass in three runs of three | To do, after A1 |
| **A4** | The whole of RFC 2544 on the release: throughput, latency, loss by rate and back-to-back, at 64, 128, 256, 512, 1024, 1280 and 1518 bytes, 60 seconds a trial | The sizes were measured on 0.164.0, in short trials, with another setting | A figure for each size, with the trial's length said | To do |
| **A5** | Recovery: 110% of what the box carries for 60 seconds, then 50% | Nobody measured how long an attack is felt after it ends | The time until nothing is lost, in milliseconds | To do |
| **A6** | RFC 9693, for a NAT with state: new connections a second, connections removed a second, and the most it holds | New connections were only part of a mix | The three figures, at 1 and at 6 million sessions | To do |
| **A7** | IPv6, alone and mixed with IPv4, and NAT64 | **All the traffic so far was IPv4.** Whether each IPv6 packet reaches one worker evenly was only reasoned | The production mix with half in IPv6 passes at 15 Gbps | To do |
| **A8** | A flood of small packets on a port that is on the kernel's driver ([#766](https://github.com/andrediashexa/prismarouting/issues/766)) | It is known to stop the dataplane, and is not fixed | The dataplane stays up, and the other ports lose nothing | To do, needs code |
| **A9** | A full routing table received while 15 Gbps pass | The control plane was idle in every test | No packet lost beyond A2's | To do. The table can come from a daemon on the generator |
| **A10** | Commits, `show` commands and the API at work while 30 Gbps pass | Only the commands that monitoring runs were timed | Each command's loss is known, and none is over a thousand packets | To do |
| **A11** | The dataplane killed, and the box rebooted, with traffic passing | It was seen to come back, and the time was not measured | The seconds without traffic, for each | To do |
| **A12** | The CGNAT's log sent to a collector while blocks are given and taken at the evening's rate | The log was not part of these runs | Every block's record arrives, and the loss is that of A2 | To do |

## Group B: waiting for something

| | Test | Waits for | Passes when |
|---|---|---|---|
| **B1** | TCP near 10 Gbps a port, with TRex | Two X520-DA2 and two cables | 0.1% lost or less, with TCP's own retries reported |
| **B2** | LACP under load, and a member pulled out | The same cards | How evenly the ports fill, and the packets lost when one goes |
| **B3** | Two cards, one on each processor | A second ConnectX-3 in the box | Whether the ceiling near 30 Gbps is the card's or the slot's |
| **B4** | Four memory modules a processor | Six more modules | The same test before and after |
| **B5** | How much of production is in its heaviest sessions | The permission of whoever owns that box | The share of the bits in the top 1% and 10% |
| **B6** | The same cards over InfiniBand | The maintainer, who asked for it for later. First, whether VPP can use such a port at all | The answer to that, and then a figure |

NAT done by the card itself is a project and not a test: it is step 13 of [next-steps.md](next-steps.md).

## What a test here MUST have

- No flow control on either side, and the setting read from the box before the run.
- The traffic both ways, and the loss counted by the cards with nothing moving before and after.
- A length over the longest idle time in use, 300 seconds for UDP, when sessions come and go. Shorter runs did not see [#779](https://github.com/andrediashexa/prismarouting/issues/779).
- Its result in this folder, a failed or void one too, and its row here moved to [README.md](README.md).
