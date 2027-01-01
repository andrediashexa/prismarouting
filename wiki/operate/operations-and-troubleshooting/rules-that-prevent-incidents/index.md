# Rules that prevent incidents

The operating rules on this page exist because something once took a box down. It is part of [Operations and troubleshooting](/s/wiki-en/doc/operations-and-troubleshooting-kql3GmIqmX).


:::info
**In short:** a remote change goes with `commit confirmed`; `commit` is not `save`; and a change to a pool prefix is a decision with a window. The roadmap pages cover the dataplane card and what each `[FAIL]` of the self-test asks for.

:::

# A remote change goes with a safety net

```
commit confirmed 5
```

It applies now and undoes itself in 5 minutes if you do not confirm. If the change cuts your own access, the machine recovers.

* **The deadline belongs to the equipment, not the session.** Leaving the VTY, losing SSH, closing the console or restarting the machine does not cancel the undo. Only `commit` cancels it.
* **Three changes become** `**commit confirmed 10**` **even without you asking:** anything in `ssh`, anything in `user`, and a `commit cutoff`. Those are the ones that can cut the session you are typing in.

Handing the card the box is reached through to the dataplane is **not** among them. The box reads the way back from the card at the boot that takes it, and there is no window at all to confirm that handover.


:::warning
**A procedure that says to restart, log back in and type** `**commit**` **to keep the card no longer applies.** The extra `commit` does nothing.

:::

# `commit` is not `save`

`commit` makes it take effect now. `save` writes it to disk. A configuration that was committed and not saved **disappears at the next boot**.

# Before touching a pool prefix

```
show configuration compare    what changes
commit check                  validates without touching the equipment
commit                        applies, or refuses if there is re-mapping
```

`commit check` reports the **re-mapping** (subscribers who would change address or block): the exact count and two example subscribers, without touching the equipment.


:::warning
**If re-mapping appears, applying drops every subscriber of that pool.** That is expected, but it has to be a decision, with a window. The plain `commit` refuses the change until it is asked for by name, with `commit remap`.

:::

# Roadmap

| Page | What it answers |
|------|-----------------|
| [Rules: which card the dataplane takes](/s/wiki-en/doc/rules-which-card-the-dataplane-takes-xer07WolTW) | Which cards go to the dataplane, which stays with Linux, and how to choose by hand |
| [Rules: recovering a box that became unreachable](/s/wiki-en/doc/rules-recovering-a-box-that-became-unreachable-gsDzwbqCDh) | From the console, when the box left the network as the dataplane came up, and the `linux_cp` pair `[FAIL]` |
| [Rules: a disk died under the records mirror](/s/wiki-en/doc/rules-a-disk-died-under-the-records-mirror-2U1rM5N78Y) | The mirror `[FAIL]` and how to give the new disk back to the array |
| [Rules: SSH keys that were not born on the box](/s/wiki-en/doc/rules-ssh-keys-that-were-not-born-on-the-box-GxTFuwot41) | Why this is a security failure and how to generate new keys |
| [Rules: files that are not from the reported version](/s/wiki-en/doc/rules-files-that-are-not-from-the-reported-version-oKQ87MTtcG) | What the self-test checks in the installed files, and the fix |

# See also

* [Operations and troubleshooting](/s/wiki-en/doc/operations-and-troubleshooting-kql3GmIqmX): the page that brings this subject together
