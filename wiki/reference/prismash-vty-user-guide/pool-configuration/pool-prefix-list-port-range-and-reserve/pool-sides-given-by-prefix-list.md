# Pool: sides given by prefix-list

This page shows how one side of the pool can come from an `ip prefix-list` instead of typed prefixes. It is for you if you want to take ranges out of the pool (management, a reserved public address) without breaking the prefix into pieces.


:::info
**In short:** use `prefix-list-inside` and `prefix-list-outside`. On the inside, `permit` is translated and `deny` leaves **without NAT**. On the outside, the public addresses are the `permit` entries minus the `deny` entries. Changing the list can rebuild the pool.

:::

A **prefix-list** is the same list routing uses, with `seq` (the entry number), `permit`/`deny`, `ge`/`le` and a description per entry.

# Complete example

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

With this, the pool:

* translates `100.64.0.0/24` and `100.64.2.0/23`;
* lets `100.64.1.0/24` through without translation;
* uses the fifteen addresses of `203.0.113.128/28` that remain after taking out `.129`.

# The commands

| Command | Argument | What it defines |
|---------|----------|-----------------|
| `prefix-list-inside <list>` | `<prefix-list>` | the subscribers: a source that matches a `permit` is translated; a source that matches a `deny` **leaves without NAT**, with its own address; a source that matches nothing does not belong to this pool |
| `prefix-list-outside <list>` | `<prefix-list>` | the public addresses: the `permit` entries **minus** the `deny` entries |

Each side is **one or the other**: `prefix-inside` or `prefix-list-inside`, `prefix-outside` or `prefix-list-outside`. `commit` refuses a pool with both on the same side and says which pool and which side. A NAT64 pool does not accept a prefix-list.

# How a list becomes a set of addresses

In routing, an entry matches a **route** by its length: `permit 203.0.113.128/28` matches only the `/28` route. A pool reads the same list as **addresses**, so the rule here is different:

* an entry without `ge` or `le` covers **all** the addresses of the prefix;
* with `ge` or `le`, each address counts as a `/32`, and the entry covers the prefix when 32 is inside the window — `le 32` or a `ge` alone cover everything;
* an entry whose window leaves `/32` out (`le 24`, for example) matches no address at all, and `commit` refuses the pool that uses the list, naming the entry.

The first entry that matches wins, in `seq` order, as in routing. Where the same list is used by a BGP neighbor or a route-map, it still works by the route rule there: only the pool reads it as addresses.

# What `commit` refuses

* a list that does not exist or has no entries;
* an entry that matches no address;
* a `prefix-list-inside` that translates nobody;
* a `deny` in the `prefix-list-outside` that leaves the pool **with no public address**;
* a source `deny` that another pool translates (a source belongs to a pool or leaves untranslated, not both);
* a list that expands to more than 255 prefixes, the maximum the dataplane receives in one message.

# Changing the list reapplies the pool

The set the list gives is the mapping. If it changes, the pool is rebuilt at `commit`, as if the prefix had been typed again — and, in a deterministic pool, this re-maps subscribers.

`show configuration compare` shows the list line that changed and, under the pool, what it will now translate, in `!` lines:

```
prisma# [edit] ip prefix-list CGN-OUT seq 10 permit 203.0.113.128/27
prisma# [edit] show configuration compare
```

Some changes apply **in place**, dropping nobody: only the list name and what it leaves out (the untranslated sources, the excluded public addresses). Swapping the list for another one that gives the same addresses drops nobody.

# Moving and renumbering entries

| Command | What it does |
|---------|--------------|
| `ip prefix-list <list> insert seq <n> before\|after seq <m>` | moves entry `n` before or after entry `m`, as in Junos; if there is no free number between the two, the whole list is renumbered in steps of 10 in the new order, and the box warns you |
| `ip prefix-list <list> resequence` | renumbers in steps of 10 |

Each entry's description moves with it.

```
prisma# [edit] ip prefix-list CGN-IN insert seq 10 before seq 5
prisma# [edit] ip prefix-list CGN-IN resequence
```

**The per-entry description** is stored by the box itself — routing only has a description for the whole list — and appears in `show configuration` at the end of the entry's line. An entry with a description needs a `seq`; if you type it without one, the box gives it the `seq` routing would give.

# How to know it worked

```
prisma> show cgnat pool <name>
```

The screen shows the dataplane lines for the pool and, below them, each side with its source (`prefix-list CGN-IN` or `typed`), what it translates (`translated`, `public`) and what the lists left out (`untranslated`, `excluded`).

The dated trail (`show cgnat history`) records the same sets and the list names. That way a deterministic mapping can be recalculated knowing which addresses were left out.

# Next step

* [Pool: the port range (`ports`)](/s/wiki-en/doc/pool-the-port-range-ports-ho38bOLR5e)
