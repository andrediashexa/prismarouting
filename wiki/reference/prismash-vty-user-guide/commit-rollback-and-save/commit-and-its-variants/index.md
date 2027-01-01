# commit and its variants

This page lists every form of `commit` and tells you when to use each one. It is part of [commit, rollback and save](/s/wiki-en/doc/commit-rollback-and-save-HVsz5GElE1).


:::info
**In short:** `commit` applies. `commit check` only checks. `commit confirmed` applies and undoes itself if you do not confirm — use it when you work remotely. `remap`, `cutoff` and `diverge` are words you must say for dangerous changes to go through. `commit at` schedules.

:::

# Example: a safe remote change

```
prisma# [edit] commit check
prisma# [edit] commit confirmed 5 comment "teste"
prisma# [edit] commit
```


1. `commit check` checks the candidate without touching the device.
2. `commit confirmed 5 comment "teste"` applies, records the comment `teste` with the revision and arms an automatic undo in 5 minutes.
3. You check that you can still reach the box and type `commit`, which confirms. Without it, the box goes back on its own to what it had before.

# All the variants

| Command | Argument | What it does |
|---------|----------|--------------|
| `commit` |          | applies the candidate |
| `commit check` |          | validates without applying |
| `commit remap` |          | applies a change that moves existing subscribers to new public addresses and blocks |
| `commit cutoff` |          | applies a change that stops advertising the prefix this session arrived over |
| `commit diverge` |          | applies a change that maps subscribers differently from the peer this box shares a service address with |
| `commit confirmed [<1-60>]` | minutes; with no number, 10 | applies, and undoes itself unless it is confirmed |
| `commit at <when>` | `03:00`, `amanhã`/`tomorrow 03:00`, a weekday, `YYYY-MM-DD HH:MM` or `in <n> minutes\|hours` | the box itself applies the candidate at that moment; nothing is applied now |
| `commit comment <text>` | free text; surrounding quotes are removed | records a note with this commit, which `show rollback` shows next to the revision |

`commit` works at any level of configuration mode — inside `nat`, `cgnat`, a pool, an account, a routing block — and after it you stay at the level you were at. In operational mode it is refused: enter `configure` first.

# How the words combine

* `remap`, `cutoff` and `diverge` combine with each other, in any order, and come **before** `confirmed` or `comment`. Examples that work: `commit remap comment "ampliação do pool residencial"` and `commit cutoff remap confirmed 5`.
* Each one acknowledges only the consequence it names: `diverge` does not let through a cutoff that asked for `cutoff`.
* `confirmed` and `comment` go together, in that order.
* `commit check` stands alone: it is a question, it applies nothing, and whatever comes after `check` does not change the answer.

| Typed | What the box does |
|-------|-------------------|
| `commit confirmed 5 comment "teste"` | a 5-minute window, and the comment `teste` recorded with the revision |
| `commit comment teste confirmed 5` | refused: `'confirmed' comes first` — nothing is applied |
| `commit comment "teste confirmed 5"` | records the comment `teste confirmed 5`, with no window: inside quotes it is text |

The refusal in the second row exists because whoever types that expects an automatic undo. Before, the box recorded it all as a comment and opened no window at all.

# Pages on this topic

| Page | What it answers |
|------|-----------------|
| [commit check: check before you apply](/s/wiki-en/doc/commit-check-check-before-you-apply-lsF1Jnzznf) | What `check` checks, what it warns about and what it does not guarantee |
| [commit remap and commit diverge: changes that move subscribers](/s/wiki-en/doc/commit-remap-and-commit-diverge-changes-that-move-subscribers-zU5eBXyczB) | Why `commit` refuses to remap subscribers, and the check against the HA peer |
| [commit cutoff: the prefix that carries your session](/s/wiki-en/doc/commit-cutoff-the-prefix-that-carries-your-session-D96U3tHi4W) | The lock against withdrawing the advertisement you yourself came in over |
| [commit confirmed: the safety net for remote changes](/s/wiki-en/doc/commit-confirmed-the-safety-net-for-remote-changes-6KyqQWzlwa) | The window that undoes itself, how to confirm, a reboot inside the window |
| [commit at and system reboot at: scheduling](/s/wiki-en/doc/commit-at-and-system-reboot-at-scheduling-0g1LuanL0U) | How to let the box apply or reboot at a set time |

# See also

* [commit, rollback and save](/s/wiki-en/doc/commit-rollback-and-save-HVsz5GElE1) — the page that brings this topic together
* [What commit refuses, and what to do](/s/wiki-en/doc/what-commit-refuses-and-what-to-do-2MvPweAfAP) — each refusal and the way out
