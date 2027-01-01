# commit confirmed: the safety net for remote changes

This page explains `commit confirmed`: it applies now and undoes itself if you do not confirm. It is what lets you change routing, SSH or accounts on a remote box without the risk of losing it.


:::info
**In short:** `commit confirmed 5` applies and arms an undo in 5 minutes. If the change cuts off your access, the box goes back on its own. If it worked, type `commit` to confirm. The box does the undo, not your session: logging out or rebooting does not cancel it.

:::

# Full example

```
prisma# [edit] commit confirmed 5
```

The box applies and answers with where the undo is armed:

```
rollback at 2026-02-11T14:32:07Z, in 5 minute(s)
    unless you type 'commit' to confirm
    the revert is armed on the box, not in this session: logging out, losing
    this session or rebooting does not cancel it, and confirming does
```

You check that you can still reach the box and confirm:

```
prisma# [edit] commit
confirmed: the box will not roll this change back
```

# The deadline

* With no number, the window is 10 minutes.
* The deadline goes from 1 to 60 minutes. Outside that the commit is refused and nothing is applied:

```
error: commit confirmed 0: expected 1-60 minutes
    the window has to outlast a reconnection and end while somebody is still at
    the console
```

Zero is refused on purpose: it would be a window that never arms, under a `commit complete` that looks like it worked.

# The machine does the undo, not your session

The deadline is stored on the device. Leaving the VTY, losing SSH, closing the serial console or rebooting the machine does **not** cancel anything — only `commit` cancels. That is what makes the command useful: the failure it protects against is exactly the one that drops the session you are typing in.

# Confirming

* Any `commit` confirms the open window: the bare `commit`, and also one that already carries the next change.
* The exception is another `commit confirmed`: it does not confirm the previous window, it opens a new one, with the new deadline.

While the window is open, anyone who enters the VTY is warned right in the banner:

```
A 'commit confirmed' is waiting: this box rolls the last change back at 2026-02-11T14:32:07Z
unless you type 'commit' to confirm it.
```

# Reboot inside the window

* Rebooted **after** confirming: nothing is undone. The confirmation is recorded the moment you give it, not at the end of the window.
* Rebooted **before** the deadline: the deadline still holds, and it is a point in time — not a countdown that starts over. A box that stayed off past its own deadline comes back and undoes right away, because nobody confirmed.


:::warning
The machine cannot tell "I rebooted because the change went wrong" from "I rebooted in the middle of maintenance". In both cases it undoes. That is the safe side: confirming costs one word, and recovering an unreachable box costs no words at all — it costs a trip.

:::

Do not run `save` inside the window: confirm first, save afterwards (see [save: write it to survive a reboot](/s/wiki-en/doc/save-writing-so-it-survives-a-reboot-YyaLSkU29j)).

# The changes that become `commit confirmed` on their own

Three cases become `commit confirmed 10` **even if you do not ask**:

* any change to `ssh`;
* any change to `user`;
* the `commit cutoff` you just typed.

All three can cut off the session you are typing in, and the box says why:

```
this commit can cut off the session you are using
    it changes SSH or accounts, or stops advertising the prefix this session
    runs over
    applying it as 'commit confirmed 10' rather than as a plain commit
```

There are **three**, not four. Handing the dataplane the card the box is reached through used to be the fourth case, with a thirty-minute window and a confirming `commit` after the reboot. It no longer is: the box claims its own card at startup, and the state that undo produced — the empty setting, on a single-card box — is exactly the state that claims that card. Those who confirmed and those who did nothing ended up in the same place, and the second group paid a reboot to get there.


:::warning
**If you have a written procedure saying "reboot, log in again and type** `**commit**` **to keep the card", delete that step.** There is no window to confirm. The `commit` is harmless and does nothing, and no undo reboots the box. `commit confirmed <minutes>` stays the same for any change where you want a window.

:::

# When the promise cannot be made

If the device cannot store the deadline — full disk, permission denied on `/etc/prisma-routing` —, it does **not** pretend:

```
warning: the revert could NOT be armed on the box
    /etc/prisma-routing: Permission denied
    it will run in 10 minute(s) IF THIS SESSION LASTS THAT LONG, and not
    otherwise
    which is not the case it exists for: keep a second session open, and use
    'rollback 1' there if this one stops answering
```

In that state the undo only holds while the session lasts. Open a second session before you change anything.

# How to know it worked

After you confirm, the box answers `confirmed: the box will not roll this change back`, and the banner for anyone entering the VTY no longer shows the pending `commit confirmed` warning.

# Next step

* [commit at and system reboot at: scheduling](/s/wiki-en/doc/commit-at-and-system-reboot-at-scheduling-0g1LuanL0U)
