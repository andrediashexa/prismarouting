# What happens at boot

This page explains how the box applies the saved file when it starts, what makes it refuse the whole file, and what it tolerates. Read it before upgrading or restarting a box.


:::info
**In short:** at boot, one line the VTY does not understand makes the box **refuse the whole file**. Three cases are tolerated: a card that disappeared, a `block-stride` with no effect, and old words that were renamed.

:::

# How the file is loaded

`prisma-routing.service` runs `prismash --load /etc/prisma-routing/prisma-routing.conf` after VPP (the dataplane) accepts commands.

`--load` **refuses the whole file** if there is a line the VTY cannot interpret, instead of applying the rest. This is deliberate. Running with nobody watching, applying a file *minus one line* would leave the configuration on disk and the running one different, and someone would find out by reading both much later.

# What `--load` does not refuse, and why

| Case | What the box does |
|------|-------------------|
| **A card the box does not have** | what depends on it waits, the rest comes up, and `show configuration pending` lists what was left out (see `this box has no interface <name>` in [What commit refuses, and what to do](/s/wiki-en/doc/what-commit-refuses-and-what-to-do-2MvPweAfAP)) |
| **The** `**block-stride**` **of a** `**deterministic**` **pool**, which never took effect there | the pool comes up as it was already running, and the boot log says `note: block-stride <n> dropped from pool <name>`; until the next `save`, the file on disk and the running configuration differ by that line. The `block-stride applies to bpa pools only` refusal explains why |
| **Old words that were renamed** | `mode dynamic` is read as `mode bpa`, with the note `note: 'mode dynamic' is now 'mode bpa' in pool <name>`, and `radius` inside `pppoe` is read as `aaa` > `radius`; the file is written back in the new form |

A NAT64 pool written inside `cgnat`, on the other hand, is refused: it goes under `nat` > `nat64`, and the move is not automatic.

# How the refusal looks

The refusal is read at boot, on an 80-column console, so it is broken into parts that fit. The file path and the refused line come out **whole**, each on its own line, so you can copy and search for them. The reason comes as running text below.

```
error: refusing to load this file, these lines are not understood:
    /etc/prisma-routing/prisma-routing.conf
    line 2: password 6$Xq7kPz2r$4Pv3cJ9sQm2WdT1hRfLb8XkY6nAeUoZgC5iMt...
        (password: expected a crypt hash such as $y$... or $6$... (openssl
        passwd -6), not a plaintext password)
```

The same format applies when the automatic undo of a `commit confirmed` finds a line like that in what it was going to restore, and when `rollback` cannot read a revision.


:::warning
**Before restarting a freshly upgraded box, run** `**save**`**.** Old forms the new version no longer accepts (such as the one-line CGNAT form) make the boot refuse the whole file. `save` rewrites the file in the new form.

:::

# See also

* [commit, rollback and save](/s/wiki-en/doc/commit-rollback-and-save-HVsz5GElE1) — the overview
* [Operations and troubleshooting](/s/wiki-en/doc/operations-and-troubleshooting-kql3GmIqmX) — the boot order that applies what was saved
