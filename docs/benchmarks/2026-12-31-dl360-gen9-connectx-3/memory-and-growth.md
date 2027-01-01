# The two defects, before and after

## TL;DR

- **The memory given to the CGNAT is now obtained** on a box with two processors: 8 GB asked, 8 GB there ([#775](https://github.com/andrediashexa/prismarouting/issues/775)).
- **The session table no longer stops a worker while it grows**: the worst trial went from 1.86% lost to 0.09% ([#776](https://github.com/andrediashexa/prismarouting/issues/776)).
- Both are on branches, tested, and **not released**.
- **The second has a price**: with one worker and 1 GB, 17.5% fewer sessions fit.

> The key words **MUST**, **MUST NOT**, **SHOULD** and **MAY** are to be read as in
> [RFC 2119](https://www.rfc-editor.org/rfc/rfc2119).

## 5W2H

| | |
|---|---|
| **What** | The same loads before and after the fixes of #775 and #776 |
| **Why** | A fix nobody measured is a guess |
| **Who** | Whoever runs a box with two processors, or many sessions |
| **Where** | The two servers of [README.md](README.md), and the labs |
| **When** | 2026-12-31 and 2027-01-01 |
| **How** | The plugin changed and nothing else, on the same box |
| **How much** | 12 steps of growth, a hold of ten minutes, 6 labs |

## Memory on two processors

Linux divides the pages asked for on the command line between the processors, and the dataplane only uses its own.

| Asked on the command line | Processor 0 | Processor 1 | Heap obtained |
|---|---|---|---|
| `hugepages=14`, before | 7 | 7 | 1 GB |
| `hugepages=0:14`, after | 14 | 0 | 8 GB |

## Sessions opened from an empty table

The worse direction, in percent lost. Two runs after the fix:

| Sessions | Each way | Before | After |
|---|---|---|---|
| 3 million | 1.5 Mpps | 0.65% | 0.00%, 0.02% |
| 3 million | 2.0 Mpps | 0.43% | 0.04%, 0.04% |
| 6 million | 2.5 Mpps | 1.86% | 0.08%, 0.07% |

```mermaid
xychart-beta
    title "Worst direction, % lost: before (bars), after (line)"
    x-axis ["3M, 1.5 Mpps", "3M, 2.0 Mpps", "6M, 2.5 Mpps"]
    y-axis "% lost" 0 --> 2
    bar [0.65, 0.43, 1.86]
    line [0.02, 0.04, 0.08]
```

The worst of the twelve steps lost 0.09%. Each worker now has room for its sessions from the start: 12,201,610 in all with 8 GB, and no table was moved under traffic.

**Why it was lost:** a worker copied its whole table to a larger place when it filled, and received nothing meanwhile.

## What it costs

Sessions that fit in 1 GB:

| Workers | Before | After |
|---|---|---|
| 4 | 2,305,926 | 2,287,804 |
| 1 | 1,574,800 | 1,298,432 |

## Ten minutes at 30 Gbps, both fixes in

| | Before | After |
|---|---|---|
| Down lost | 0.597% | 0.308% |
| Up lost | 0.192% | 0.036% |

It still fails the 0.1% line. What is left is in [thirty-gigabits.md](thirty-gigabits.md).

## What went wrong

- The first version asked a VPP function that counts reserved room as free, so the guard for a full heap never acted, and VPP aborted in a lab with 150 thousand routes. It now counts the free list. The lab holds it.
- A first "after" run used the old plugin: the box reloads its images at each start. It was counted as a second "before".

Every other test: [README.md](README.md).
