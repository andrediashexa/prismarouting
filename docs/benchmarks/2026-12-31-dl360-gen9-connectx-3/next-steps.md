# Next steps

## TL;DR

- **Every test that is missing, with its state, is in [tests-to-do.md](tests-to-do.md).** This page is the work as a whole, code included.
- The defects found before 0.165.0 are fixed in it. **The one found in it is fixed in 0.165.1, step 17**, [#779](https://github.com/andrediashexa/prismarouting/issues/779).
- **A second X520-DA2 and two cables are needed** for TCP and LACP. One is on the bench, and where the others are is in [tests-to-do.md](tests-to-do.md#the-x520-cards).
- Nothing here is started unless its issue says so.

> The key words **MUST**, **MUST NOT**, **SHOULD** and **MAY** are to be read as in
> [RFC 2119](https://www.rfc-editor.org/rfc/rfc2119).

## 5W2H

| | |
|---|---|
| **What** | What these tests leave to do, in order |
| **Why** | A result nobody acts on is a file |
| **Who** | The maintainer decides; the order is a proposal |
| **Where** | This repository, and the same two servers |
| **When** | From 2026-12-31; no dates are promised |
| **How** | Each piece of work with an issue of its own, opened before it starts |
| **How much** | Seventeen steps: 1 to 3, 7, 14 to 16 and the SNMP part of 10 are done, in 0.165.0; the rest are open |

## The order

```mermaid
flowchart TD
    A["1. Memory on two processors"] --> R["4. Tests again, on the release"]
    B["2. Table that grows"] --> R
    C["3. Eight queues"] --> R
    R --> T["5. TRex at 10 Gbps"] --> L["6. LACP under load"]
    R --> E["7. Small packets, done"]
    R --> M["8. Four memory modules"]
    R --> F["11. Full routing table"]
    H["9. Heaviest sessions in production"] --> D["13. NAT in the card"]
    P["10. Packets a second in the panel"]
    I["12. InfiniBand"]
```

## Each step

| | What | Issue | Why | Needs | Done when |
|---|---|---|---|---|---|
| 1, **done** in 0.165.0 | Give the CGNAT its memory on two processors | [#775](https://github.com/andrediashexa/prismarouting/issues/775) | The figure an operator gives is accepted and not obtained | Reboots of this box | `memory 8` gives a heap of 8 GB or more after a reboot; a box with one processor is as before |
| 2, **done** in 0.165.0 | No loss while the session table grows | [#776](https://github.com/andrediashexa/prismarouting/issues/776) | The largest loss found that is the product's own | Code, then this bench | From empty to 6 million sessions at 2.5 Mpps each way, no trial over 0.1%; the refusal when the memory ends still works |
| 3, **done** in 0.165.0 | Release the ceiling of 8 receive queues | [#774](https://github.com/andrediashexa/prismarouting/issues/774) | A ConnectX-3 loses up to half without it | A release | Both ways at 2 Mpps, 0.1% lost or less, on the released version |
| 4 | Repeat the main tests on the release that has 1, 2 and 3 | to be opened | These figures are of 0.164.0 with one fix applied by hand | The release | The production mix at 15, 25 and 30 Gbps, ten minutes each |
| 5 | TRex with TCP near 10 Gbps a port | to be opened | TCP was only measured to 1.9 Gbps | A second X520-DA2 and two cables | 0.1% lost or less, and TCP's own retries reported |
| 6 | LACP under load | to be opened | Two of the arrangements in [capacity.md](capacity.md) rest on it | The same cards | How evenly the ports fill, and the loss, at 80% of the cable |
| 7, **done** | Fewer workers against small packets ([queues-and-rings.md](queues-and-rings.md#what-is-left-for-small-packets)) | [#768](https://github.com/andrediashexa/prismarouting/issues/768) | It is what keeps the best setting from being used | This bench | 64 bytes both ways and one way, against 19 workers |
| 8 | Four memory modules a processor | to be opened | One channel of four is in use | Six more modules | The same test before and after; expected to change nothing with this card |
| 9 | How much of production is in its heaviest sessions | to be opened | It decides whether NAT in the card is worth anything | The owner's permission, and a way that costs that box nothing | The share of the bits in the top 1% and 10% of the sessions |
| 10, **done** for SNMP in 0.165.0 | Keep packets a second in the monitoring | [#778](https://github.com/andrediashexa/prismarouting/issues/778) | It is what limits the card, and only bits were kept | For the web panel, a change in prisma-web | A graph of packets a second beside the one of bits |
| 11 | The control plane under a full routing table | to be opened | It was idle in every test here | A BGP neighbour that sends a full table | Which cores bgpd and zebra use, for how long, and whether the workers lose anything meanwhile |
| 12 | The same pair of cards over InfiniBand | to be opened | Asked for by the maintainer, for later | To find out first whether VPP can use such a port at all | The answer to that, and then a figure |
| 13 | A card with NAT of its own | to be opened | A project, for 100 Gbps and more | 9 first, then one ConnectX-6 Dx | The card takes the rule, how many it holds, and how fast |
| 14, **done** in 0.165.0 | Each packet to the worker that owns it | [#29](https://github.com/andrediashexa/prismarouting/issues/29) | 87% changed worker | IPv6 traffic, a bundle and an X520 are still to be tried | None handed over, both ways |
| 15, **done** in 0.165.0 | Monitoring that loses no packet | [#777](https://github.com/andrediashexa/prismarouting/issues/777) | About 4,000 packets a run of two commands | Code, then this bench | Neither adds to the card's counter at 30 Gbps |
| 16, **done** in 0.165.0 | The most this card carries with 0.1% lost and no flow control | [#768](https://github.com/andrediashexa/prismarouting/issues/768) | 30 passed only with a setting the tuner did not write | The ceiling in small packets, then the tuner | The tuner writes the setting chosen. It passed three runs of ten minutes in five: step 17 |
| 17, **done** in 0.165.1 | The groups of loss after the fifth minute | [#779](https://github.com/andrediashexa/prismarouting/issues/779) | They take 30 Gbps over the line | Code: removing idle sessions is what makes them | Ten minutes at 30 Gbps with no group |

## Questions these tests leave open

- Why 256, 512 and 1024 bytes, flooded one way, lose 8% to 57% before the dataplane when smaller and larger ones do not.
- Why 16 receive queues break this card.
- Whether the ceiling near 30 Gbps is the card or its slot. A second ConnectX-3 in another slot, one port used on each, would tell.
- Why longer rings lose more with 19 workers. Giving the card more of the processor's cache changed nothing.
- What drops 74,902 of 44,974,138 downloads inside the card and counts them nowhere.
- Why one pass of three was lower in profiles B, D, F and K.

Every other test: [README.md](README.md).
