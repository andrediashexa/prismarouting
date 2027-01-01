# commit at and system reboot at: scheduling

This page shows how to let the box apply a change or reboot at a set time, for example at 03:00, with nobody awake.


:::info
**In short:** `commit at 03:00` validates now and applies at 03:00. The **box** carries it out: leaving the VTY does not cancel it. If someone changes the configuration before that time, the box refuses to apply the old candidate.

:::

# Example

```
prisma# [edit] commit at 03:00
prisma# [edit] show schedule
```


1. `commit at 03:00` validates the candidate now and applies it at 03:00 — today, if that time has not passed yet; otherwise, tomorrow.
2. `show schedule` shows what is scheduled, when, and by whom.

# The commands

| Typed | What the box does |
|-------|-------------------|
| `commit at 03:00` | validates the candidate now and applies it at 03:00 — today, if that time has not passed yet, otherwise tomorrow |
| `commit at tomorrow 03:00` | the same, on the next day (also `today`, a weekday in English or `2026-12-20 03:00`) |
| `system reboot at 04:30` | reboots the box at that moment; sessions end and it comes back on its own |
| `show schedule` | what is scheduled, when, and by whom |
| `clear schedule [commit \| reboot]` | cancels the schedule, or both |

# How it works

Whoever schedules a change for 03:00 is asleep at 03:00, and the session that typed the command has already ended. That is why the **box** carries it out, not the session: the schedule is a file, and a system unit checks it every 15 seconds. Leaving the VTY cancels nothing.

* The time is the box's clock.
* From 1 minute to 30 days ahead is accepted. Beyond that the box refuses, so that a forgotten schedule does not stay forever.
* There is one `commit at` and one `system reboot at` at a time. Scheduling again replaces the previous one.
* Every schedule, execution, refusal and cancellation goes to the event history.

# When the schedule is not carried out

**A** `**commit at**` **is only carried out on a box that has not changed.** It keeps the configuration in effect that the candidate was written against. At the set time, if the configuration in effect is already a different one, someone changed the box in the meantime, and applying the old candidate would undo that person's work. The box **refuses**, records the reason in the event history and deletes the schedule.

**A box that is off at the set time does not "catch up".** Ten minutes after the time, the action is discarded and the event says so. A reboot set for 03:00 that finds the box coming up at 09:00 is the reboot it just did.

# How to know it worked

Before the set time, `show schedule` shows the schedule. Afterwards, the event history records whether it was carried out, refused or discarded.

# See also

* [commit and its variants](/s/wiki-en/doc/commit-and-its-variants-pq4NdufAng) — the page that brings this topic together
