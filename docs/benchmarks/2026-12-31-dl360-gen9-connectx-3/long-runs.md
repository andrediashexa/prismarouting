# Long runs

## TL;DR

- **25 minutes at 15 Gbps lost 169 packets of 2,266 million** on the way down and none on the way up.
- **It was meant to be four hours, and the generator stopped it.** Its clock counts microseconds in 32 bits, which is 71 minutes, and 14,400 s became 1,515. The box did nothing wrong.
- **So nothing is known yet of a loss that comes once an hour, nor of memory that leaks.** The run is to be done again.

> The key words **MUST**, **MUST NOT**, **SHOULD** and **MAY** are to be read as in
> [RFC 2119](https://www.rfc-editor.org/rfc/rfc2119).

## 5W2H

| | |
|---|---|
| **What** | The production mix at the load this box is planned for, for hours |
| **Why** | Ten minutes do not show what happens once an hour, nor a slow leak |
| **Who** | The maintainer's bench |
| **Where** | The DL360 Gen9 with a ConnectX-3, and the generator of [generator.md](generator.md) |
| **When** | 2027-01-01, from 15:26 |
| **How** | 13,477 subscribers, 15 Gbps down and 2.6 up, no flow control, on the build with the fix of [removing-sessions.md](removing-sessions.md). The card's counters each minute and the memory each two |
| **How much** | Three runs, of 1,515 s, of 2,226 s and one with no result |

## First run, 1,515 s

| | |
|---|---|
| Downloads | 169 lost of 2,265,689,890 |
| Uploads | 0 lost of 1,429,431,512 |
| Lost inside the card, most in a minute | 34 |
| Refused by the card on the way out | 0 |
| Latency | 29 us at the middle, 81 us for 99 in 100 |
| The dataplane's own memory, of 8 GB | 2.27 GB at the start, 2.40 GB at about 1,000 s, as the sessions changed |
| The containers' memory | Level |

Two readings of the dataplane's memory are not a trend. The next run **MUST** have it for hours.

## Second run, 37 minutes, stopped

It was to be ten hours, from 17:06. It was stopped at 17:43 because both servers were turned off to put in another card. So it **MUST NOT** be read as the long run, which is still to be done.

| In the 2,226 s between the first and the last reading | |
|---|---|
| Downloads | 220 lost of 3,317,676,934 |
| Lost inside the card | 53 |
| Refused by the card on the way out | 167 |
| Uploads | 0 lost of 2,097,581,825 |
| The dataplane restarted | No |
| The dataplane's own memory, of 8 GB | 1.36 GB with the first 200,000 sessions, 1.80 GB after 18 minutes, 1.81 GB at the end |

## Third run, stopped in less than half an hour

Ten hours on the published 0.165.1, from 19:08 on 2027-01-01. Both servers were turned off between 19:13 and 19:36, because the supply that feeds them gave an alarm. **It has no result.** What it wrote is on the servers' disks and was not read.

Before the next one, the supply **MUST** be known to hold both servers under load: the generator took about 260 W and the box under test about 180 W.

Every other test: [README.md](README.md). What is missing: [tests-to-do.md](tests-to-do.md).
