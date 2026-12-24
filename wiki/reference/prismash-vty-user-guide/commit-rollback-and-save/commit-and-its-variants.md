# commit and its variants

`commit`, `commit check`, `commit confirmed` and the rest. This page is part of [commit, rollback and save](/s/wiki/doc/commit-rollback-and-save-HVsz5GElE1).

## `commit` and its variants

| Command | Argument | What it does |
|---------|----------|--------------|
| `commit` |          | applies the candidate |
| `commit check` |          | validates without applying |
| `commit remap` |          | applies a change that moves existing subscribers to new public addresses and blocks |
| `commit cutoff` |          | applies a change that stops advertising the prefix this session arrived through |
| `commit diverge` |          | applies a change that maps subscribers differently from the peer this box shares a service address with |
| `commit confirmed [<1-60>]` | minutes; with no number, 10 | applies, and undoes itself unless it is confirmed |
| `commit at <when>` | `03:00`, `tomorrow 03:00`, a weekday, `YYYY-MM-DD HH:MM` or `in <n> minutes\|hours` | the box itself applies the candidate at that moment; nothing is applied now |
| `commit comment <text>` | free text; surrounding quotes are removed | records a note with this commit, which `show rollback` shows beside the revision |

`commit` works at any level of configuration mode — inside `nat`, `cgnat`, a pool, an account, a routing block — and after it you stay at the level you were at. In operational mode it is refused: enter with `configure` first.

**How the words combine.** `remap`, `cutoff` and `diverge` combine with each other, in any order, and come **before** `confirmed` or `comment`: `commit remap comment "ampliação do pool residencial"` and `commit cutoff remap confirmed 5` work. Each one acknowledges only the consequence it names — `diverge` does not let through a cutoff that called for `cutoff`. `confirmed` and `comment` go together, in that order:

| Typed | What the box does |
|-------|-------------------|
| `commit confirmed 5 comment "teste"` | 5-minute window, and the comment `teste` recorded with the revision |
| `commit comment teste confirmed 5` | refuses: `'confirmed' comes first` — nothing is applied |
| `commit comment "teste confirmed 5"` | records the comment `teste confirmed 5`, with no window: inside quotes it is text |

The refusal on the second line exists because whoever types that expects an automatic undo; it used to record everything as a comment and open no window at all.

### Scheduling: `commit at` and `system reboot at`

Whoever schedules a change for 03:00 is asleep at 03:00, and the session that typed it is long gone. So the **box** carries it out, not the session: the schedule is a file, and a system unit polls it every 15 seconds. Logging out cancels nothing.

| Typed | What the box does |
|-------|-------------------|
| `commit at 03:00` | validates the candidate now and applies it at 03:00 - today if that is still ahead, otherwise tomorrow |
| `commit at tomorrow 03:00` | the same, the next day (also `today`, an English weekday, or `2026-12-20 03:00`) |
| `system reboot at 04:30` | restarts the box then; sessions end and it comes back by itself |
| `show schedule` | what is scheduled, when, and by whom |
| `clear schedule [commit \| reboot]` | cancels one, or both |

The time is the box's clock. From one minute to 30 days ahead is accepted; beyond that the box refuses, so a forgotten schedule does not wait forever.

**A** `**commit at**` **is only carried out on a box that did not change.** It records the running configuration the candidate was written against. At the moment, if the running configuration is another one, somebody changed the box in between and applying the old candidate would undo their work: the box **refuses**, records why in the event history, and clears the schedule.

**A box that was off at the moment does not catch up.** Past 10 minutes the action is dropped and the event says so: a reboot scheduled for 03:00 that finds the box coming up at 09:00 is the reboot it has just done.

There is one `commit at` and one `system reboot at` at a time; scheduling again replaces the earlier one. Every schedule, execution, refusal and cancellation goes to the event history.

`commit check` stands alone: it is a question, it applies nothing, and whatever comes after `check` does not change the answer.

### `commit check` before anything else

It is the command that answers *"does this pass validation?"* before applying. It checks the whole candidate without touching the equipment — only read commands go to the dataplane.

**It says who would be re-mapped**, which is the whole reason for asking first:

```
configuration check succeeds
  this change RE-MAPS subscribers that already have mappings
    194 of 256 subscribers move
    100.64.0.1 -> 200.150.0.9 port 1536-2047
    100.64.0.2 -> 200.150.0.10 port 1024-1535
  'commit' refuses this until it is asked for by name, with 'commit remap'
```

The count is not an estimate: the dataplane makes it, with both definitions and the same arithmetic it would run afterwards. It is not a refusal — `check` applied nothing, so there is nothing to refuse; it is the warning the command exists to give. The one that refuses is the plain `commit`, described in `*commit remap*`, just below.

A change that moves nobody prints none of this. A warning that always appears is a warning nobody reads.

### `commit diverge`, when the box forms a pair with another

On a box that **holds a service address with a peer** — meaning it has `vrrp` on an interface — `commit` checks the candidate against the peer's configuration, the one you copied to `/etc/prisma-routing/peer.conf`, and **refuses** a change that would make the two map subscribers differently:

```
error: this change maps subscribers differently from the peer
    this box stands for a service address with another one, so a takeover would
    translate them there
error: pool 'business' is on this box and not on the peer, so after a failover
    its subscribers are translated by nothing at all
    nat / cgnat / pool business
    a takeover would put subscribers on blocks the other box never used, and
    neither box would log anything unusual, because nothing unusual happened to
    either of them
    if that is what you mean, type: commit diverge
```

**Why this is a refusal and not a warning.** In deterministic mode the mapping is a function of the configuration: two boxes with the same pool agree without exchanging a byte, and two boxes with different pools **fail silently** — the failover starts mapping subscribers to blocks the other box never used, and both record a perfectly normal day. There is no symptom to notice afterwards.

**Why the overriding word exists.** Two boxes are not committed at the same instant. Every correct capacity expansion diverges the pair between the first commit and the second, so a refusal with no way out would fire on every correct procedure — and the way out would become "stop copying the peer's configuration", which removes the check instead of the divergence. `commit diverge` is you saying you know, and the commit goes ahead.

**On a box that does not form a pair, none of this happens.** Without `vrrp` on any interface, a `peer.conf` there is comparison material and nothing more: the box **warns** about the difference and applies, as it always did. No file in `/etc` creates a relationship the configuration does not declare.

It also says **what it did not verify**:

```
configuration check succeeds for CGNAT and the box's own configuration
  2 routing statement(s) have no grammar in this VTY and were not read at all
    'show configuration' marks them; they go to FRR exactly as typed
  routing statements are checked for structure only; FRR validates them at
  commit, and can still refuse one
```

The count is of the statements the box passed to routing without reading. `show configuration` and `show this` show **which** they are, marked with `<- not checked`. The plain `commit` says nothing about this, on purpose: passing statements through is the normal case here, and a warning on every commit becomes a warning nobody reads - including the warning that matters, the one that routing did not keep what was applied.


:::warning
Each routing statement — prefix-list, route-map, BGP neighbors — is checked by routing's own grammar **at the moment it is typed**, inside the block you are in: a statement routing does not accept is refused right there, in its words, and nothing enters the candidate. What this check does not see is what only makes sense against the whole configuration — and that routing only decides at `commit`.

That means an approved `commit check` **does not guarantee** that the following `commit` will pass.

And the refusals are not all the same. Most are decided **before** anything is applied — the SSH lockout, a route-map that does not exist, a pool the dataplane would refuse — and in those nothing is applied: the box stays whole as it was and so does the candidate.

The read-back refusal is the exception, and it is the one that matters here. It can only be decided **after** routing has already received the configuration, because it is precisely the discovery that it received it and did not keep it. In that one **the rest of the commit is in effect** — CGNAT and the box's own configuration — and the way back is `rollback 1`. The message itself says so.

A **route-map** or **list** line (prefix-list, community-list, as-path) is different, and there the commit **rolls back on its own**. A line the daemon refused after the syntax check accepted it stays in the text of the routing configuration, word for word, but the clause runs without it — without the `set`, or matching more than was written — on real routes. That is why `commit` reads what each daemon applying the route-map is actually running and, if none of them runs the line, refuses, names the line and puts the previous state back. This applies to the route-map you type and to the one the policy compiles:

```
error: FRR refused 1 line(s) of your route-maps and lists
      route-map OP permit 10: set extcommunity rt 65000:100 additive
error: commit failed; rolling back to the previous state
```

A route-map used at the same time by a BGP neighbor and by an OSPF redistribution can have `set community`: OSPF does not run that line, BGP does, and the commit passes.

:::

This command used to say only *"configuration check succeeds"*, which promised more than it had checked — and in a maintenance window that is the sentence that decides whether the person goes ahead.

### `commit remap` — the lock against the silent disaster

A plain `commit` **refuses** changes that alter the mapping of existing subscribers. They must be asked for by name, with `commit remap`.

The reason is that this is the worst possible kind of failure on this equipment: adding a public prefix drops the **entire** subscriber base at the same time, and the machine reports nothing abnormal — because, from its point of view, nothing abnormal happened. The refusal turns a silent accident into an explicit decision.

**It is in this refusal that the numbers appear.** The dataplane holds both definitions and runs the same arithmetic it would run afterwards, so the count is exact and not an estimate — and it comes with two example subscribers, from where to where:

```
error: this change re-maps subscribers that already have mappings
    1024 of 1024 subscribers change public address or port block; 512 hold live
    state right now
    100.64.0.5 moves from 200.150.0.17:1536-2047 to 200.150.0.33:2048-2559
    100.64.0.9 moves from 200.150.0.17:2048-2559 to 200.150.0.34:1536-2047
    every session on this pool ends when it is applied. Past answers stay
    resolvable - the configuration trail records which definition was in force
    - but the subscribers do not.
    if that is what you mean, type: commit remap
```

Record that first number in the change ticket: it is how many customers are going to call.

### `commit cutoff` — the same lock for the prefix that carries your session

The other change the equipment does not apply without hearing the word: the one that stops advertising the prefix through which **your own session** arrived. Withdrawing a prefix on purpose is routine — a maintenance drain, a customer who left —, and the box cannot tell that apart from a policy mistake. So it does not refuse forever: it asks for the name.

Two forms, depending on what the change does:

```
error: 200.150.0.0/24: this change stops originating it, and it covers 200.150.0.7 - the address this session arrived on
    nothing here would advertise a route back to this box's end of your own session
    if that is what you mean, type: commit cutoff
```

```
error: 200.150.0.0/24: no neighbour would be sent it after this change, and it covers 200.150.0.7 - the address this session arrived on
    the outbound policy denies it to every neighbour that has one, so nothing would advertise a route back to this box's end of your own session
    if that is what you mean, type: commit cutoff
```

It **stays silent** when it cannot be sure: when this box does not originate today a prefix covering the address, when nothing would advertise it anyway, when some neighbor's outbound policy cannot be read through to the end, or when there is `redistribute` and `aggregate-address` in the middle. On a serial console session there is no address to check against, and the box says so instead of letting you believe the check ran.

And `commit cutoff` is **not** a license to lock yourself out: it is applied as `commit confirmed 10` — see just below.

### `commit confirmed` — the safety net for remote changes

```
prisma# [edit] commit confirmed 5
```

It applies now, and undoes automatically in 5 minutes unless you confirm. It is what lets you touch routing on a remote machine: if the change cuts your own access, the machine recovers on its own.

Without a number, the window is 10 minutes. The deadline goes from 1 to 60; outside that the commit is refused and nothing is applied:

```
error: commit confirmed 0: expected 1-60 minutes
    the window has to outlast a reconnection and end while somebody is still at
    the console
```

Zero is refused on purpose: it would be a window that never arms, under a `commit complete` that looks like it worked.

The box answers by saying where the undo is armed:

```
rollback at 2026-02-11T14:32:07Z, in 5 minute(s)
    unless you type 'commit' to confirm
    the revert is armed on the box, not in this session: logging out, losing
    this session or rebooting does not cancel it, and confirming does
```

**The machine undoes it, not your session.** The deadline is stored on the equipment. Leaving the VTY, losing SSH, closing the serial console or restarting the machine does **not** cancel anything — only `commit` cancels. That is what makes the command useful: the failure it protects against is exactly the one that drops the session you are typing in.

#### Confirming

Any `commit` confirms the open window — the bare `commit`, and also one that already carries the next change:

```
prisma# [edit] commit
confirmed: the box will not roll this change back
```

The exception is another `commit confirmed`: it does not confirm the previous window, it opens a new one, with the new deadline.

While the window is open, anyone who logs in to the VTY is warned right in the banner:

```
A 'commit confirmed' is waiting: this box rolls the last change back at 2026-02-11T14:32:07Z
unless you type 'commit' to confirm it.
```

#### Reboot within the window

* Restarted **after** confirming: nothing is undone. The confirmation is recorded at the moment you give it, not at the end of the window.
* Restarted **before** the deadline: the deadline still holds, and it is a time of day — not a countdown that starts over. A box that stayed off past its own deadline comes back and undoes immediately, because nobody confirmed.


:::warning
The machine does not distinguish "I restarted because the change went wrong" from "I restarted in the middle of maintenance". In both cases it undoes. That is the safe side: confirming costs a word, and recovering an unreachable box does not cost a word — it costs a trip.

:::

#### The changes that become `commit confirmed` on their own

Three cases become `commit confirmed 10` **even if you do not ask**: any change in `ssh`, any change in `user`, and the `commit cutoff` you just typed. All three can cut the session you are typing in, and the box says why:

```
this commit can cut off the session you are using
    it changes SSH or accounts, or stops advertising the prefix this session
    runs over
    applying it as 'commit confirmed 10' rather than as a plain commit
```

There are **three**, not four. Handing the card the box is reached through to the dataplane used to be the fourth case, with a thirty-minute window and a confirming `commit` after the restart. It no longer is: the box claims its own card when it starts, and the state that undo produced — the empty setting, on a single-card box — is exactly the state that claims that card. Those who confirmed and those who did nothing ended up in the same place, and the second paid a restart to get there.


:::warning
**If you have a written procedure saying "restart, log back in and type** `**commit**` **to keep the card", delete that step.** There is no window to confirm. The `commit` is harmless and does nothing, and no undo restarts the box. `commit confirmed <minutes>` stays the same for any change where you want a window.

:::

#### When the promise cannot be made

If the equipment cannot store the deadline — full disk, permission denied on `/etc/prisma-routing` —, it does **not** pretend:

```
warning: the revert could NOT be armed on the box
    /etc/prisma-routing: Permission denied
    it will run in 10 minute(s) IF THIS SESSION LASTS THAT LONG, and not
    otherwise
    which is not the case it exists for: keep a second session open, and use
    'rollback 1' there if this one stops answering
```

In that state the undo only holds as long as the session lasts. Open a second session before making changes.

# See also

* [commit, rollback and save](/s/wiki/doc/commit-rollback-and-save-HVsz5GElE1) — the page that brings this subject together
