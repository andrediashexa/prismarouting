# CGNAT configuration

This page shows where each CGNAT command lives in the VTY and how to move between levels. It is for anyone who will create or adjust a box's CGNAT from the command line.


:::info
**In short:** you enter `nat`, then `cgnat`. That is where the pools, the logging and the timeouts live. The side of each port (`inside` or `outside`) lives in the interface's own block.

:::

# First, the concepts

* **CGNAT** is the translation that puts many subscribers with private addresses behind a few public addresses.
* A **pool** is the set you define: which private addresses (the subscribers) go out through which public addresses, and with what rules.
* A **port block** is a contiguous range of ports on a public address (for example, 1024 to 1535) handed to one subscriber. Instead of logging each connection, the box logs the block.
* The **dataplane** is the part of the box that forwards packets. A **worker** is a processor core dedicated to that work.

The fields inside a pool, and the difference between the BPA and deterministic modes, are in [Pool configuration](/s/wiki-en/doc/pool-configuration-wkJ1DcmG2Y).

# Complete example

You create a pool and mark the subscribers' port. Notice that the prompt always shows which level you are at:

```
prisma> configure
prisma# [edit] nat
prisma# [edit nat] cgnat
prisma# [edit nat / cgnat] pool residencial
prisma# [edit nat / cgnat / pool residencial] prefix-inside 100.64.0.0/22
prisma# [edit nat / cgnat / pool residencial] exit
prisma# [edit nat / cgnat] top
prisma# [edit] interface enp1s0
prisma# [edit interface enp1s0] cgnat inside
```


1. `configure` enters configuration mode.
2. `nat` and then `cgnat` go down to the CGNAT level.
3. `pool residencial` creates the pool (or enters it, if it already exists).
4. `prefix-inside` says who the pool's subscribers are.
5. `exit` goes back to `cgnat`; `top` goes straight to the top.
6. In the interface block, `cgnat inside` says the subscribers arrive through it.

`?` and TAB offer only what is valid at the level you are at. Under `nat` you see `cgnat` and `nat64`. Under `cgnat` you see `pool`, `interface`, `logging`, `timeout` and the rest of this page.

# Moving between levels

| Command | Where you end up |
|---------|------------------|
| `exit`  | one level up: from the pool to `cgnat`, from `cgnat` to `nat`, from `nat` to the top |
| `up`    | one level up, same as `exit` |
| `up <n>` | `n` levels up at once |
| `top` or `end` | the top of configuration mode, from any level |

* `commit` (with all its variants) and `show` work at any level, including inside a pool. You do not need to leave to apply. After `commit` you stay at the level you were at.
* `rollback` works under `nat` and `cgnat`. Inside a pool, `exit` first.
* `ping`, `traceroute` and `mtr` also answer at any level.

Under `nat` there are only two levels: `cgnat`, for pools with IPv4 inside, and `nat64`, for NAT64 pools (IPv6 inside). Anything else is refused:

```
prisma# [edit nat] pool x
error: under 'nat' there is 'cgnat' and 'nat64'
    each enters its level; 'exit' leaves 'nat'
```


:::warning
**The one-line form no longer exists.** `nat cgnat pool residencial`, `nat cgnat interface enp1s0 inside` and the older spelling `cgnat pool ...` are refused at the prompt and also in a saved file:

```
prisma# [edit] nat cgnat pool residencial
error: the one-line CGNAT form is gone
    enter 'nat', then 'cgnat', and type the rest there: 'pool <name>',
    'interface <name> inside', 'logging ...'
```

A box whose saved file still has this form refuses the whole file at boot. After upgrading, and **before restarting**, run `save`: it writes what is running already in the new form. [Taking the box to a new version](/s/wiki-en/doc/taking-the-box-to-a-new-version-spJOdnrvOD) explains.

:::

# What lives under `cgnat`

## Pools and interfaces

| Command | Argument | What it does |
|---------|----------|--------------|
| `pool <name>` | `<word>` | creates or edits a pool (enters the pool) |
| `no pool <name>` |          | removes a pool |
| `interface <if> inside\|outside` |          | enables CGNAT on an interface, on the inside or outside (the old form; today you write it in the interface block) |
| `no interface <name>` |          | disables CGNAT on the interface (the old form; today it is `no cgnat` in the interface block) |

## Blocks, sessions and memory

| Command | Argument | What it does |
|---------|----------|--------------|
| `block-holddown <s>` | `<1-4294967295>` | seconds a block stays reserved after going idle |
| `rebalance enable\|disable` |          | lets a worker whose slice of a dynamic pool ran out borrow a block from another worker's slice; off by default |
| `session-table buckets <n> memory <MB>` |          | how many buckets (the "drawers" of the session table) the table has; the `memory` number sizes nothing. Valid only before the first pool: with the table already created, the dataplane refuses |
| `memory` | `<GB>`   | the memory given to CGNAT sessions, in whole GB; takes effect from the next reboot, and `show cgnat memory` says whether it is already in effect |

## Timeouts, logging and identity

| Command | What it does |
|---------|--------------|
| `timeout <type> <seconds>` | global timeouts ([CGNAT: global timeouts](/s/wiki-en/doc/cgnat-global-timeouts-gkXZvoGXRC)) |
| `logging ...` | export of block events (IPFIX or syslog) |
| `identity ...` | where the box reads who was at a private address, to put in the record |

# Pages on this topic

| Page | What it answers |
|------|-----------------|
| [CGNAT: enabling it on the interface and how the box saves it](/s/wiki-en/doc/cgnat-enabling-it-on-the-interface-and-how-the-box-saves-it-6I2DhLJBru) | How to mark the subscribers' port and the outgoing port, and how the block shows up in `show running-config` |
| [CGNAT: exporting the record (IPFIX and syslog)](/s/wiki-en/doc/cgnat-exporting-the-record-ipfix-and-syslog-ZJROP9Rlra) | How to send block events to a collector, over UDP, TCP or syslog |
| [CGNAT: who was at the address (identity)](/s/wiki-en/doc/cgnat-who-was-at-the-address-identity-Sy7zPX83nO) | How to put the subscriber's identity inside the record |
| [CGNAT: global timeouts](/s/wiki-en/doc/cgnat-global-timeouts-gkXZvoGXRC) | How long an idle session stays in the table, and the RFC floors |
| [CGNAT: lending blocks between workers (rebalance)](/s/wiki-en/doc/cgnat-lending-blocks-between-workers-rebalance-wGqWUISA0v) | When to turn on `rebalance` and what it costs |

# See also

* [Pool configuration](/s/wiki-en/doc/pool-configuration-wkJ1DcmG2Y) — the fields inside the pool
* [Configure CGNAT step by step](/s/wiki-en/doc/configure-cgnat-step-by-step-jU9hEJYMch) — from zero to the first translated subscriber
* [commit, rollback and save](/s/wiki-en/doc/commit-rollback-and-save-HVsz5GElE1) — how to apply what you configured here
