# Removing idle sessions without stopping the workers

## TL;DR

- **The groups of loss after the fifth minute came from the main thread stopping the workers to remove idle sessions**, up to 1,000 times in ten seconds.
- **Each worker now removes its own.** The same four minutes at 30 Gbps lost **0.126%** before and **0.042%** after.
- **The longest stop went from 0.96 ms to 0.06 ms**, under the 0.5 ms that [#772](https://github.com/andrediashexa/prismarouting/issues/772) asks for.
- **Ten minutes at 30 Gbps with the times the product ships: 0.045%, 0.042% and 0.037%**, three passes of three. Before it was 0.090% to 0.164%, three of five.
- The fix is on a branch and in no release yet: [#779](https://github.com/andrediashexa/prismarouting/issues/779).

> The key words **MUST**, **MUST NOT**, **SHOULD** and **MAY** are to be read as in
> [RFC 2119](https://www.rfc-editor.org/rfc/rfc2119).

## 5W2H

| | |
|---|---|
| **What** | How long the workers are stopped to remove what expired, and what it loses |
| **Why** | Three groups of loss took runs of ten minutes at 30 Gbps over the line of 0.1% |
| **Who** | The maintainer's bench |
| **Where** | The DL360 Gen9 with a ConnectX-3, and the generator of [generator.md](generator.md) |
| **When** | 2027-01-01 |
| **How** | The setting of 0.165.0, the production mix, no flow control. VPP's event log gives each stop, who asked for it and how long it was |
| **How much** | One run of four minutes for each of three versions, with UDP sessions idle for 120 s, then three of ten minutes with the 300 s the product ships |

## What was measured

| | 0.165.0 | Sessions by the workers | And the blocks looked for by them |
|---|---|---|---|
| Downloads lost | 0.1262% | 0.0443% | **0.0415%** |
| Uploads missing | 799,829 | 258,151 | 264,976 |
| Refused by the card on the way out | 4,082 | 2,624 | 1,180 |
| Lost inside the card, most in 20 s | 44,027 | 9,766 | **6,863** |
| Stops for this in 10 s, most | 999 | 10 | 10 |
| All of them together in 10 s, most | 235 ms | 8.9 ms | **0.3 ms** |
| The longest | 0.96 ms | 1.19 ms | **0.06 ms** |
| Latency, 99 in 100 | 765 us | 740 us | 664 us |

One run each, so the third column is not shown to be better than the second in packets lost. In stops it is.

```mermaid
xychart-beta
    title "Packets lost inside the card each 20 s, before (upper) and after (lower)"
    x-axis "seconds" [20, 40, 60, 80, 100, 120, 140, 160, 180, 200, 220, 240]
    y-axis "packets" 0 --> 45000
    line [5802, 9698, 12021, 13699, 12835, 11115, 39236, 44027, 24910, 27435, 17976, 20883]
    line [3448, 5603, 6863, 6117, 6843, 5118, 4811, 6762, 5663, 5644, 6764, 5615]
```

## Ten minutes at 30 Gbps, three times

UDP sessions idle for 300 s, as shipped, one run after another on the same dataplane.

| | First | Second | Third | 0.165.0 and the same setting before it, five runs |
|---|---|---|---|---|
| Downloads lost | 0.0452% | 0.0421% | **0.0374%** | 0.090% to 0.164% |
| Uploads missing, of 1,132 million | 1,745 | 23 | 146 | |
| Lost inside the card, most in 20 s | 19,252 | 7,509 | 6,755 | |
| Latency, 99 in 100 | 722 us | 668 us | 680 us | |

**One smaller group is left**, in the first run only, at about 440 to 500 s. It is the first time the sessions of a new dataplane reach their idle time, all of one age. Why it loses with no worker stopped was not measured.

```mermaid
xychart-beta
    title "Packets lost inside the card each 20 s: first run (the one that rises) and third"
    x-axis "twenties of seconds" 1 --> 30
    y-axis "packets" 0 --> 20000
    line [3976, 5456, 5901, 6883, 6160, 5240, 4976, 4890, 5415, 4042, 5102, 5273, 4291, 4212, 6112, 6639, 6160, 6890, 6971, 8360, 10384, 12777, 16609, 19252, 11886, 5798, 3806, 3200, 5001, 5268]
    line [4255, 5650, 6144, 5533, 6071, 6755, 5849, 6160, 6467, 6191, 6411, 5611, 5911, 5955, 5714, 4892, 5432, 4648, 3969, 4098, 5527, 5268, 4475, 4968, 5975, 5199, 5676, 5666, 4319, 3937]
```

## Why

Sessions opened together lie together in the table and reach their idle time together. The main thread walked that table with every worker stopped, in stops of about 0.2 ms, and had to make a thousand of them in ten seconds where a hundred are usual. The card kept receiving, and lost what did not fit.

```mermaid
flowchart LR
    subgraph before["0.165.0"]
        M["Main thread"] -->|"stops all four"| W1["Workers"] --> M
    end
    subgraph after["With the fix"]
        C["Main thread, once a second"] -->|"asks"| W2["Each worker: 64 sessions and 256 blocks between two bursts"]
        W2 -->|"writes down the blocks that are due"| C2["One stop of 0.06 ms to give them back"]
    end
```

After the first part, one stop of 0.85 ms a second was left. It walked every block of every pool to find the few past their hold-down. That look moved to the workers too.

## What it changes for an operator

- A block **MAY** go back to the pool up to a second later than before.
- ESP and GRE sessions are still removed by the main thread. Their entry is every worker's, and another worker can replace it between the look and the removal.

## A void run, and a server that reset itself

The first try of the third column is void. **The server reset itself at 14:38:03**, as the dataplane was being restarted with the new build, and the generator sent to a box that was not there.

| | |
|---|---|
| The lights-out board | Kept its power, and wrote "Server reset" |
| The kernel | Wrote no panic and no error. It is not set to restart on a panic, and systemd arms no watchdog |
| The next start | "1719-Slot 0 Drive Array - A controller failure event occurred prior to this power-up. (Previous lock up code = 0x12)": the disk controller, a P440ar with firmware 2.14 |
| The same build, installed again the same way | Started, and gave the third column |

**The cause is not known.** The disk controller is the only part that reported a failure, and whether it failed first or because of the reset was not measured. It **MUST** be written down if it happens again.

Every other test: [README.md](README.md). What is missing: [tests-to-do.md](tests-to-do.md).
