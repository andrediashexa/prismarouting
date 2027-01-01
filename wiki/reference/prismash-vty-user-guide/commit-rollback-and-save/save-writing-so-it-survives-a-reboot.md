# save: writing so it survives a reboot

This page explains `save`, the second step people forget. Without it, what you applied disappears at the next boot.


:::info
**In short:** `commit` makes the configuration take effect now. `save` writes the configuration **in effect** to disk. Neither implies the other. Inside a `commit confirmed` window, confirm first and save afterwards.

:::

# Example

```
prisma# [edit] commit
prisma# [edit] save
configuration saved to /etc/prisma-routing/prisma-routing.conf
```

`save` writes to `/etc/prisma-routing/prisma-routing.conf`, which is the file the box loads at boot.

# What `save` writes

* It writes the configuration **in effect**, not the candidate.
* It works at the `prisma>` prompt **and at any level of configuration mode**: you do not need to leave the block you are in. `?` and TAB offer it at every level, along with `commit` and `rollback`, and `save ?` answers `<Enter>`.
* If the candidate has changes that are not committed yet, `save` **warns you and writes only what is in effect**, without them:

```
the candidate holds changes that are not committed: what is saved is what is in effect, without them; 'commit' first to include them
```

It does not refuse, so that what is already in effect still gets written. And it does not write the candidate, so that you do not save by mistake something that is not in effect yet.

# `commit` and `save` are different things

| Situation | What happens |
|-----------|--------------|
| committed and not saved | disappears at the next boot |
| saved, but with the candidate still modified | the file does not have what is in the candidate; the candidate is not what is in effect |

The separation is intentional: *"take effect now"* and *"keep taking effect after restarting"* are two decisions. `commit confirmed` only makes sense if the second one is not automatic.


:::warning
`**save**` **inside a** `**commit confirmed**` **window writes to disk a change that has not been confirmed yet.** The undo restores what is **in effect** and does not rewrite the file. So the box would undo now and bring the change back at the next boot. That is why `save` warns you:

```
warning: what you just saved has NOT been confirmed
    this box rolls the running configuration back at 2026-02-11T14:32:07Z, and
    does not touch the file you just wrote - so a reboot after that would bring
    the unconfirmed change back. Type 'commit' to confirm, then 'save' again
```

Confirm first, save afterwards.

:::

While there is pending configuration for a card that disappeared at boot, `save` is refused (`save: refused, nothing was written`); see [What commit refuses, and what to do](/s/wiki-en/doc/what-commit-refuses-and-what-to-do-2MvPweAfAP).

# How to know it worked

The box answers `configuration saved to /etc/prisma-routing/prisma-routing.conf`, without the unconfirmed-change warning.

# Next step

* [What happens at boot](/s/wiki-en/doc/what-happens-at-boot-oafwyRi1X7)
