# Pool: prefix-list, port range and reserve

Sides given by prefix-list, a subscriber's port range, the reserve block, and where extra blocks go. This page is part of [Pool configuration](/s/wiki/doc/pool-configuration-wkJ1DcmG2Y).

# Sides given by prefix-list

A side of the pool can come from an `ip prefix-list` instead of typed prefixes: the same list used by routing, with `seq`, `permit`/`deny`, `ge`/`le` and a description per entry.

| Command | Argument | What it defines |
|---------|----------|-----------------|
| `prefix-list-inside <list>` | `<prefix-list>` | the subscribers: a source that matches a `permit` is translated; a source that matches a `deny` **leaves without NAT**, with its own address; a source that matches nothing does not belong to this pool |
| `prefix-list-outside <list>` | `<prefix-list>` | the public addresses: the `permit` entries **minus** the `deny` entries |

Each side is **one or the other**: `prefix-inside` or `prefix-list-inside`, `prefix-outside` or `prefix-list-outside`. `commit` refuses a pool with both on the same side and says which pool and which side.

```
prisma# [edit] ip prefix-list CGN-IN seq 5 deny 100.64.1.0/24 description "faixa de gerência"
prisma# [edit] ip prefix-list CGN-IN seq 10 permit 100.64.0.0/22 le 32
prisma# [edit] ip prefix-list CGN-OUT seq 5 deny 203.0.113.129/32
prisma# [edit] ip prefix-list CGN-OUT seq 10 permit 203.0.113.128/28
prisma# [edit] nat
prisma# [edit nat] cgnat
prisma# [edit nat / cgnat] pool residencial
prisma# [edit nat / cgnat / pool residencial] prefix-list-inside CGN-IN
prisma# [edit nat / cgnat / pool residencial] prefix-list-outside CGN-OUT
```

With this the pool translates `100.64.0.0/24` and `100.64.2.0/23`, lets `100.64.1.0/24` through untranslated, and uses the fifteen addresses of `203.0.113.128/28` that remain after removing `.129`.

**How a list becomes a set of addresses.** In routing, an entry matches a **route** by its length: `permit 203.0.113.128/28` matches only the `/28` route. A pool reads the same list as **addresses**, and so the rule here is different:

* an entry with neither `ge` nor `le` covers **all** addresses of the prefix;
* with `ge` or `le`, each address counts as a `/32`, and the entry covers the prefix when 32 is inside the window - `le 32` or a `ge` alone cover everything;
* an entry whose window leaves `/32` out (`le 24`, for example) matches no address at all, and `commit` refuses the pool that uses the list, naming the entry.

The first matching entry wins, in `seq` order, as in routing. Where the same list is used by a BGP neighbor or by a route-map, it still applies by the route rule: only the pool reads it as addresses.

**What** `**commit**` **refuses:** a list that does not exist or has no entries; an entry that matches no address; a `prefix-list-inside` that translates nobody; a `deny` in the `prefix-list-outside` that leaves the pool **with no public address**; a source `deny` that another pool translates (a source belongs to a pool or leaves untranslated, not both); and a list that expands to more than 255 prefixes, the maximum the dataplane receives in one message. A NAT64 pool does not accept a prefix-list.

**Changing the list reapplies the pool.** The set the list yields is the mapping: if it changes, the pool is rebuilt at `commit`, as if the prefix had been typed again - and, in a deterministic pool, that remaps subscribers. `show configuration compare` shows the list line that changed and, under the pool, what it now translates, in `!` lines:

```
prisma# [edit] ip prefix-list CGN-OUT seq 10 permit 203.0.113.128/27
prisma# [edit] show configuration compare
```

Only the list name and what it leaves out (the untranslated sources, the excluded public addresses) change **in place**; swapping the list for another that yields the same addresses drops nobody.

**Moving entries, as in Junos.** `ip prefix-list <list> insert seq <n> before|after seq <m>` moves entry `n` before or after `m`; if there is no free number between the two, the whole list is renumbered in steps of 10 in the new order, and the box warns. `ip prefix-list <list> resequence` renumbers in steps of 10. Each entry's description goes along.

```
prisma# [edit] ip prefix-list CGN-IN insert seq 10 before seq 5
prisma# [edit] ip prefix-list CGN-IN resequence
```

**The per-entry description** is kept by the box itself - routing only has a description for the whole list - and appears in `show configuration` at the end of the entry's line. An entry with a description needs a `seq`; typed without one, the box gives it the `seq` routing would give.

**What the pool actually uses:** `show cgnat pool <name>` shows the dataplane lines for the pool and, below, each side with its origin (`prefix-list CGN-IN` or `typed`), what it translates (`translated`, `public`) and what the lists left out (`untranslated`, `excluded`). The dated trail (`show cgnat history`) records the same sets and the list names, so that a deterministic mapping can be recalculated knowing which addresses were left out.

```
prisma> show cgnat pool <name>
```

## Both ends of `ports` are checked as you type, and the range at `commit`

A port is a 16-bit number on both sides: if `ports 70000 80000` were accepted, what would reach the dataplane would be `4464-14464`, and from there on no refusal could name the 70000 - the number would no longer exist. So each end is refused where you type it, and the refusal says **which of the two**:

```
error: invalid argument: ports min 70000: expected 1-65535
```

```
error: invalid argument: ports max 70000: expected 1-65535
```

Something that is not a number gets a spelled-out answer, because the action is different - it is not choosing another value, it is writing a number:

```
error: invalid argument: ports min 'x': expected a number 1-65535
```

Two legitimate ports in the wrong order are a different refusal, on purpose: the range is not what is wrong there.

```
error: invalid argument: ports 9000 100: the max is below the min
```

The third thing that can be wrong only shows up at `commit`, not on the line: a range too narrow to fit **one block**. It depends on `block-size`, which you may type after `ports` - checking it on the line would refuse a legitimate editing order. So the question is asked once, of the finished pool:

```
error: pool 'residencial': block-size 512 exceeds the 177 usable ports
    ports 1024 1200
    block-size 512
    a pool whose port range is smaller than its block has no block to give
    anyone: widen the range, or make the block smaller
```

Both statements come out whole, each on its own line, for the usual reason: it is one of them you will edit, and both carry numbers you will compare.

# The port range a subscriber can reach

`block-size` and `max-blocks` together **are already a range**, and that is how a pool serves a smart meter and a heavy household at the same time:

```
block-size 64
max-blocks 8
```

A subscriber **starts with 64 ports**. It only receives a second block when it fills the first, and only then a third - up to 8 blocks, 512 ports. The meter never asks for the second and costs the pool 64 ports; the heavy household reaches 512 on its own, without anyone configuring anything for it.

`show cgnat pool` shows the range in ports, which is the unit it is sold in:

```
  per sub      64-512 ports (1-8 blocks, grown one at a time as each fills)
```

## A first allocation larger than the step

In a `mode bpa` pool, the first allocation can be larger than the step by which the subscriber grows. To start with 512 ports and grow 256 at a time, up to 2560:

```
block-size 256
max-blocks 10
initial-allocation 512
```

The block is 256 ports, and that is the step. `initial-allocation 512` makes the new subscriber receive **two** blocks on the very first packet. From then on it gains a 256 block every time it fills the ones it has, up to the 10 blocks of `max-blocks`. `show cgnat pool` shows the range starting from the first allocation:

```
  per sub      512-2560 ports (starts at 2 blocks, grown one at a time to 10 as each fills)
```

`commit` refuses three things, because in none of them would the number do what it says:

* **ports that do not make a whole number of blocks** (`initial-allocation 300` with `block-size 256`);
* **more than** `**max-blocks**` **allows** (`initial-allocation 4096` with 10 blocks of 256);
* **a** `**mode deterministic**` **pool**, in which the subscriber's first block is the formula's.

Each block of the first allocation becomes its own record in the block log, exactly as if they had been handed out one at a time. Changing `initial-allocation` applies to the **next** new subscribers and does not touch anyone who already has blocks, so it is applied in place, without dropping sessions.

A subscriber that ends up with no sessions at all and comes back before its block is released gets the same first block back, and grows from there by the normal steps. The full first allocation is for whoever arrives with no block at all.

The price of a small block is **logging volume**: each block handed to a subscriber becomes its own record in the block log. A household that reaches 8 blocks generates 8 records; with `block-size 512` and a single block, it generates 1. Choose the smallest block that still keeps most subscribers within **one** block, and use `max-blocks` for the minority that needs more.

# The reserve block of a deterministic pool

In a `mode deterministic` pool **there is no spare block**: the formula hands every block to some subscriber. Whoever fills their block is dropped - the customer's internet stops while the box is healthy - because any block handed out as an extra would be someone else's block, and their mapping would break silently.

`reserve <n>` keeps **n blocks of each public address** out of the formula. Those, and only those, are the blocks a deterministic pool has to give.

```
reserve 1
```

The math changes too, and that is the price:

```
blocks per address       = ports per address / block-size
blocks the formula uses  = blocks per address - reserve
capacity                 = public addresses x blocks the formula uses
```

`show cgnat pool` shows both calculations side by side, and the capacity already comes discounted:

```
  reserve      1 block(s) per public IP -> 3 mapped, 1 held for extensions
  capacity     3 subscribers (usable 3)
```

Each block handed out from the reserve becomes **its own record** in the block log, and so does its return. It is the only thing deterministic mode records per subscriber, and it has to be: it is the only block the formula does not produce, so the dated configuration cannot answer for it on its own.

`show cgnat blocks` shows the reserve and counts the refusals:

```
  reserve exhausted 3 time(s): a subscriber filled its block, was under
  max-blocks 2, and the reserve had nothing left
```

This count is **separate** from a subscriber hitting `max-blocks`, because the action is different: against one, enlarge the reserve or add public addresses; against the other, raise the per-subscriber limit.

Three things worth knowing before choosing the number:

* **A reserve smaller than the number of workers leaves workers with nothing.** The box warns when the pool is created and creates the pool anyway - refusing would make a pool accepted today fail to come up after the machine gains workers, which drops everyone.
* **The box prefers a block from the subscriber's own public address**, so that whoever is on the other side keeps seeing a single host. It is a preference, not a guarantee: if there is no free one in that worker's slice, it hands out another instead of refusing.
* `**reserve**` **does not apply in** `**mode bpa**` and is refused there. A dynamic pool already has spare blocks - the free list is exactly where the extra block comes from - so a reserve would take blocks out of the very list they come from.

# Where a subscriber's extra blocks go

`block-stride <n>` decides the distance between the blocks a single subscriber holds. It applies only in `mode bpa`: in a deterministic pool the extra block comes from the reserve, which is a separate set, and the distance does not apply to it - and `commit` refuses the combination, instead of keeping a setting that would never take effect; the message is in [commit, rollback and save](/s/wiki-en/doc/commit-rollback-and-save-HVsz5GElE1).

| Value | What happens |
|-------|--------------|
| `0` (default) | the extra block goes wherever the pool has a free one - the usual behavior |
| `1`   | the blocks are **adjacent**: the second starts where the first ends |
| `n`   | the blocks are `n × block-size` ports apart, on the same public address |

**Adjacent (**`**1**`**)** leaves the subscriber with a contiguous port range. It is the option for those who handle court orders and investigations: one range instead of several, and the technician looking at a timestamp does not need to cross-check three separate intervals.

**Spread out (larger** `**n**`**)** spreads the subscriber across the port range of its own public address. It is the option for those who want observing a port interval from outside to reveal as little as possible about a customer.

Neither is obviously right - that is why it is a setting, and why the default is the old behavior: a configuration written before `stride` existed behaves the same when the box starts running a new version.


:::info
`**stride**` **never costs a customer traffic.** If the block the distance points to is already held by another subscriber, or if the subscriber is at the end of its public address's port range, the box hands out **any other block** instead of refusing. The customer keeps working; the only thing that changes is where the block landed.

:::

`show cgnat blocks` counts both cases, and it is where you check whether the setting is actually taking effect:

```
  stride 1: 412 extensions placed where it says, 7 fell back to the free list
```

Only zeros in the first column with numbers in the second means the chosen distance **does not fit** this box. That happens when the machine runs with several workers: the blocks are split among them, and a subscriber can only receive blocks from its own worker's slice. The box warns at the moment the pool is created and says which distance works:

```
warning: block-stride 1 on pool residencial cannot be honoured: blocks are sharded 4 ways and a stride step moves by 2, so every block the stride names belongs to another worker
         the nearest stride that can be: 2
         the setting is applied and extensions fall back to the free list; this is a warning, not a refusal
```

These are **three** lines, and the dataplane writes them whole: the first exceeds 170 columns and the last 100, so on an 80-column console it is the terminal that wraps them. Anyone searching the screen for the whole sentence should look for its beginning, not for a line that ends where their window ends.

It is a warning and not a refusal on purpose: the number of workers is a startup setting, and a configuration refused because of it would leave the pool **failing to come up** after a restart - which drops everyone, to satisfy a tidiness preference.

# See also

* [Pool configuration](/s/wiki/doc/pool-configuration-wkJ1DcmG2Y) — the page that brings this subject together
