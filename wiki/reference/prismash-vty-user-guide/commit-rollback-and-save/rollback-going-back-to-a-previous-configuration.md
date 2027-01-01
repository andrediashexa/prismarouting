# rollback: going back to a previous configuration

This page shows how to go back to a configuration that was once in effect, or discard what you edited. Use it after a commit that went wrong.


:::info
**In short:** `rollback <n>` loads an old revision into the candidate, but **does not apply it**. You review it and apply it with `commit`, like any other edit. `rollback 1` is the way back from the last commit.

:::

# Example: undo the last commit

```
prisma# [edit] rollback 1
prisma# [edit] show configuration compare
prisma# [edit] commit
```


1. `rollback 1` loads into the candidate the revision of the commit before the last one. The box answers `load complete (revision 1)`.
2. `show configuration compare` shows what will change.
3. `commit` applies the rollback.

# The commands

```
rollback <0-19>
```

| Command | What it does |
|---------|--------------|
| `rollback 0`, or `rollback` with no number | discards what you edited and resets the candidate to what is in effect now (`candidate reset to the running configuration`) |
| `rollback 1` | the revision of the commit before the last one — it is the way back from a commit that went wrong |
| `rollback <2-19>` | older revisions, one per commit |
| `show rollback` | the stored revisions: number, date and time of the commit in UTC, how many commits ago, and the `comment` when there was one |

* After loading a revision, the box answers `load complete (revision <n>)` and suggests the next step: `show configuration compare` to review, `commit` to apply.
* A number that has no revision is refused with `revision <n> does not exist`.

# How many revisions, and where they are kept

The **20 most recent revisions** are kept, in `/etc/prisma-routing/rollback/`. Each `commit` that applies something records one and pushes the others back one position.

# Where `rollback` works

* In operational mode: there it already **enters configuration mode**, with the revision as the candidate.
* At any level of configuration mode, **except** inside a pool, an account (`user`) or an SNMP user (`snmp-user`). In those three, `exit` first. It is not even offered there, because it would replace the candidate the block is editing.

When `rollback` cannot read a revision, the message shows the full path and line, with the reason wrapped below (the same format as the boot refusal, in [What happens at boot](/s/wiki-en/doc/what-happens-at-boot-oafwyRi1X7)).

# How to know it worked

After `commit`, `show configuration compare` answers `no differences`, and `show rollback` shows the new revision at the top.

# Next step

* [save: writing so it survives a reboot](/s/wiki-en/doc/save-writing-so-it-survives-a-reboot-YyaLSkU29j)
