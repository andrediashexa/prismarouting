# Tests still to be done

## TL;DR

- **Eleven can be done with what is on the bench, and six wait for a card, a cable or a permission.**
- **The most important one is the long run at 15 Gbps**, the load this box is planned for. The longest run so far is 37 minutes.
- **The bench is off since the evening of 2027-01-01**, and has to be prepared again before the next test: [the bench today](#the-bench-today).
- **Nothing in this page has a result.** What has one is in [README.md](README.md).
- NAT64, LACP, TCP above 1.9 Gbps and any card other than the ConnectX-3 have **never been tested here**. Nobody **MAY** quote a figure for them from this benchmark.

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
| **How much** | Seventeen tests. Done since the list was made: A1, [removing-sessions.md](removing-sessions.md); A5, [rfc2544.md](rfc2544.md#recovery); A8, [kernel-path-flood.md](kernel-path-flood.md) |

## The order

```mermaid
flowchart TD
    A1["A1. Removing idle sessions, done"] --> A2["A2. Hours at 15 Gbps"]
    A1 --> A3["A3. 25 and 30 Gbps again"]
    A2 --> A4["A4 to A6. RFC 2544, recovery, RFC 9693"]
    A4 --> A7["A7. IPv6"]
    A7 --> A8["A8. A flood on the kernel's driver, done"]
    A8 --> A9["A9 to A13. Routing, commits, restarts, logging, no container"]
    A9 --> A14["A14. On Proxmox, the last"]
    X["The X520 cards arrive"] --> B2["B1 TCP and B2 LACP"]
```

## The bench today

Both servers were turned off on 2027-01-01 at 17:46 to put an X520 in the box under test. There was no X520 to put in. They were turned on again at 18:31 and 18:35 with the cards they had, and off again between 19:13 and 19:36.

The box under test has the published 0.165.1 installed. Before any test of group A:

- Its clock **MUST** be checked. It lost the date when it was without power, and nothing corrects it: [#780](https://github.com/andrediashexa/prismarouting/issues/780).
- Its static neighbours and counters **MUST** be put back. They do not survive a start.
- The generator **MUST** have its driver, hugepages, filter and pause frames set again. One script on it now does all of that.

## The X520 cards

**There is none on the bench.** The card of 10 Gbps in the generator was taken for an X520-DA2. Read from the server on 2027-01-01, it is a Broadcom BCM57810, and it carries that server's own network.

| Card | Where | Can it be used |
|---|---|---|
| Two X520 | In servers in another city | Once somebody brings them. Their exact model was not checked |

B1 and B2 need one X520-DA2 in each server, so those two are enough, with two cables.

With only one of them there is a way, and it was not tried: put it in the box under test, and have the generator reach its two ports with the ConnectX-3. That needs a QSFP to SFP+ adapter for each port, or a switch with ports of 40 and of 10 Gbps. It would measure the X520 in this box. It **MUST NOT** be taken for B1, because TRex would still not drive its own card.

A cable that splits 40 Gbps in four of 10 **SHOULD NOT** be counted on: the ConnectX-3 does not split a port.

## Group A: with what is on the bench

| | Test | Why it is missing | Passes when | State |
|---|---|---|---|---|
| **A2** | At least four hours at 15 Gbps down and 2.6 up | The longest run is 37 minutes, so nothing is known of memory that leaks or of a loss that comes once an hour | 0.01% lost or less, and the memory in use level after the first idle time | To do again. It stopped at 25 minutes, at 37, and a third time in less than half an hour: [long-runs.md](long-runs.md) |
| **A3** | 15, 25 and 30 Gbps, ten minutes each, on a released version | The released 0.165.0 had 40 seconds at 30 Gbps. The rest was measured before the release | 15 and 25 pass in three runs of three | To do, on 0.165.1, which carries the fix of A1 |
| **A4** | RFC 2544's back-to-back and reset, and a second pass | The rest and the recovery are done: [rfc2544.md](rfc2544.md) | A figure for each | To do |
| **A6** | RFC 9693, for a NAT with state: new connections a second, connections removed a second, and the most it holds | New connections were only part of a mix | The three figures, at 1 and at 6 million sessions | To do |
| **A7** | NAT64, and IPv6 with a route for each subscriber | IPv6 itself is done: [ipv6.md](ipv6.md) | The production mix with half through NAT64 passes at 15 Gbps | To do |
| **A9** | A full routing table received while 15 Gbps pass | The control plane was idle in every test | No packet lost beyond A2's | To do. The table can come from a daemon on the generator |
| **A10** | Commits, `show` commands and the API at work while 30 Gbps pass | Only the commands that monitoring runs were timed | Each command's loss is known, and none is over a thousand packets | To do |
| **A11** | The dataplane killed, and the box rebooted, with traffic passing | It was seen to come back, and the time was not measured | The seconds without traffic, for each | To do |
| **A12** | The CGNAT's log sent to a collector while blocks are given and taken at the evening's rate | The log was not part of these runs | Every block's record arrives, and the loss is that of A2 | To do |
| **A13** | The dataplane outside its container, at 25 and 30 Gbps | Whether Docker costs capacity was never measured. It is not expected to: the card is read by DPDK, the container uses the host's network and has no limit of processor or memory, and the loss is in the card | The same loss, within the spread of three runs, or the difference | To do |
| **A14**, the last | The product as a virtual machine, on Proxmox VE on this same DL360, with the card given to the machine | Every figure here is of the product on the hardware itself. Nobody knows what a virtual machine costs, nor which settings give it back | The same runs at 15, 25 and 30 Gbps lose what the hardware's do, and **every** setting it took is written down, with what each one gained. What could not be recovered **MUST** be said | To do after all the others, because it changes the system of the box |

## Group B: waiting for something

| | Test | Waits for | Passes when |
|---|---|---|---|
| **B1** | TCP near 10 Gbps a port, with TRex | Two X520-DA2 and two cables. [Where they are](#the-x520-cards) | 0.1% lost or less, with TCP's own retries reported |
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
