# commit check: check before you apply

This page explains `commit check`, the command that answers *"does this pass validation?"* before you apply. Always use it before a `commit` in a maintenance window.


:::info
**In short:** `commit check` checks the whole candidate without touching the device. It tells you how many subscribers would be remapped and what it could not check. A passing `check` **does not guarantee** that `commit` will pass: routing still decides some things at `commit`.

:::

# Example

```
prisma# [edit] commit check
```

Only read commands go to the dataplane. Nothing changes on the box.

# It tells you who would be remapped

This is the reason to ask first:

```
configuration check succeeds
  this change RE-MAPS subscribers that already have mappings
    194 of 256 subscribers move
    100.64.0.1 -> 200.150.0.9 port 1536-2047
    100.64.0.2 -> 200.150.0.10 port 1024-1535
  'commit' refuses this until it is asked for by name, with 'commit remap'
```

* The count is not an estimate: the dataplane does it, with both definitions and the same arithmetic it would run afterwards.
* It is not a refusal — `check` applied nothing, so there is nothing to refuse. It is the warning the command exists to give. The plain `commit` is what refuses (see [commit remap and commit diverge](/s/wiki-en/doc/commit-remap-and-commit-diverge-changes-that-move-subscribers-zU5eBXyczB)).
* A change that moves nobody prints none of this. A warning that always appears is a warning nobody reads.

# It tells you what it did not verify

```
configuration check succeeds for CGNAT and the box's own configuration
  2 routing statement(s) have no grammar in this VTY and were not read at all
    'show configuration' marks them; they go to FRR exactly as typed
  routing statements are checked for structure only; FRR validates them at
  commit, and can still refuse one
```

* The count is of the statements the box passed on to routing without reading them.
* `show configuration` and `show this` show **which** ones they are, marked with `<- not checked`.
* The plain `commit` says nothing about this, on purpose. Passing statements on is the normal case here, and a warning on every commit becomes a warning nobody reads — including the warning that matters, that routing did not keep what was applied.

Before, this command said only *"configuration check succeeds"*, which promised more than it had checked. In a maintenance window, that sentence is what decides whether the person goes ahead.

# What `check` does not guarantee: routing

Each routing statement — prefix-list, route-map, BGP neighbors — is checked by routing's own grammar **at the moment you type it**, inside the block you are in. A statement routing does not accept is refused right there, in its own words, and nothing enters the candidate.

What this check does not see is what only makes sense against the whole configuration, and routing only decides that at `commit`.


:::warning
**A passing** `**commit check**` **does not guarantee that the next** `**commit**` **will pass.**

:::

The `commit` refusals are not all the same:

| Type of refusal | What stays applied |
|-----------------|--------------------|
| Most of them — the SSH lockout, a route-map that does not exist, a pool the dataplane would refuse | nothing: the box stays exactly as it was, and so does the candidate |
| The read-back from routing (FRR received it and did not keep it) | **the rest of the commit is in effect** — CGNAT and the box's own configuration; the way back is `rollback 1`, and the message itself says so |
| A **route-map** or **list** line (prefix-list, community-list, as-path) the daemon refused | nothing: the commit **rolls back on its own** |

**Why route-maps and lists roll back on their own.** A line the daemon refused after the syntax check accepted it stays in the text of the routing configuration, word for word, but the clause runs without it — without the `set`, or matching more than was written — on real routes. That is why `commit` reads what each daemon that applies the route-map is actually running. If none of them runs the line, it refuses, names the line and puts the previous state back. This holds for the route-map you type and for the one the policy compiles:

```
error: FRR refused 1 line(s) of your route-maps and lists
      route-map OP permit 10: set extcommunity rt 65000:100 additive
error: commit failed; rolling back to the previous state
```

A route-map used at the same time by a BGP neighbor and by an OSPF redistribution can have `set community`: OSPF does not run that line, BGP does, and the commit passes.

# Next step

* [commit remap and commit diverge: changes that move subscribers](/s/wiki-en/doc/commit-remap-and-commit-diverge-changes-that-move-subscribers-zU5eBXyczB)
