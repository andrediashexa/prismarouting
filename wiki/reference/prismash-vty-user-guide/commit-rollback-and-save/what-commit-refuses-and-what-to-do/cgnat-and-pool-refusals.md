# CGNAT and pool refusals

These refusals appear when CGNAT or a pool is incomplete or contradictory. In all of them, nothing is applied.

# `cgnat logging enable: UDP export has no collector`

**What it means:** logging is on and there is nowhere to send it. A box in this state looks like it records everything and delivers nothing — and the record is exactly what needs to exist a year later.

**What to do:** add `logging udp <collector> src <source>` inside `nat` > `cgnat`, or export over TCP with `logging tcp <collector>`, at the same level.

Notice where this is refused: **here**, and not in the dataplane. Refused there, the rest of the change would already have been applied.

# `pool '<name>': no prefix-inside` / `no prefix-outside`

**What it means:** a pool missing one of the two sides translates nothing. It is not a setting you complete later: a pool like that, if accepted, would be a pool that exists and is no use.

**What to do:** the refusal says which of the two is missing and shows the statement that completes it:

```
error: pool 'RFC6598': no prefix-inside and no prefix-outside
    e.g. 'prefix-inside 100.64.0.0/10', 'prefix-outside 203.0.113.0/28'
```

These are the **pool prefixes** — who arrives (`prefix-inside`) and what they are translated to (`prefix-outside`) —, not the interface role (`interface <name> inside|outside`), which is something else. Up to version 0.148.2 the message said `inside and outside required`.

# `pool '<name>' would be refused`

**What it means:** the dataplane looked at the whole definition — block size, prefix overlap, capacity, and whether the public range collides with a local address — and said no.

**What to do:** read the next line. It carries the dataplane's reason, in its own words.

# `block-stride applies to bpa pools only, not to pool <name>`

**What it means:** the pool is in `mode deterministic` and has `block-stride`, which only applies in BPA.

`block-stride` says how far away the **second** block of a subscriber that filled the first one is, counted along the **mapped** blocks of its public address. In a `deterministic` pool the extra block does not come from there: it comes from the **reserve**, which is a separate set with its own selection rule. It is a free reserve block on the subscriber's own address, if that worker's slice has one; otherwise, any free block that worker's slice has in the reserve, on any address (see [Pool configuration](/s/wiki-en/doc/pool-configuration-wkJ1DcmG2Y)). That path never goes through the mapped blocks, so `block-stride` is never read there — at no size, and on no machine.

**What to do:** the refusal shows the two conflicting lines, the `mode` and the `block-stride`. Either one fixes it, and the choice is yours: remove the `block-stride`, or put the pool in `mode bpa`.

It is the same symmetry as `reserve`, which only exists in a deterministic pool: each of the two settings belongs to one mode only, and the equipment would rather say so than store a setting that would never take effect. A pool that **was** dynamic, had `block-stride` and moves to `deterministic` lands exactly here. This is the moment to find out what it is losing, not months later, looking at a screen that promises a distribution the box does not do.

## A file saved by an earlier version

An old file may have both in the same pool, because the combination used to be accepted and `block-stride` simply never applied there.

* **At boot the box does not refuse this file.** It brings the pool up without `block-stride`, exactly as it was already running, and leaves the line `note: block-stride <n> dropped from pool <name>` in the boot log. The next `save` writes the file without the line.
* **A** `**rollback**` to a revision that still has both loads the revision into the candidate and applies nothing, like any `rollback`. It is the following `commit` that hits the refusal above.
* On a box that came up this way, the pool is already running **without** `block-stride`. So what this `commit` refuses is the line added to a pool that stays where it is, not a new pool.

The difference between boot and the prompt is deliberate. At boot nobody is watching, and a box that comes up with no pool at all because of a setting that never had an effect is a price nobody asked to pay.

# See also

* [What commit refuses, and what to do](/s/wiki-en/doc/what-commit-refuses-and-what-to-do-2MvPweAfAP) — all the messages
