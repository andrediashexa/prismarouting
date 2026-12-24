# commit, rollback and save

The model is Juniper's: you edit a **candidate configuration**, review it, and only then apply it. Nothing you type reaches the equipment before `commit`.

```mermaid
flowchart LR
    E["edit"] --> C["candidate"]
    C -->|"show configuration compare"| C
    C -->|"commit check"| C
    C -->|commit| R["running<br/><i>in effect now</i>"]
    R -->|save| D["on disk<br/><i>survives the boot</i>"]
    R -->|"rollback N"| C
    R -.->|"commit confirmed:<br/>without confirmation, reverts on its own"| C
```

`commit` has two pages of its own:

| Page | What it covers |
|------|----------------|
| [commit and its variants](/s/wiki/doc/commit-and-its-variants-pq4NdufAng) | the forms of `commit` and what each does |
| [What commit refuses, and what to do](/s/wiki/doc/what-commit-refuses-and-what-to-do-2MvPweAfAP) | the refusals and the way out of each |

## `rollback`

```
rollback <0-19>
```

Loads a committed revision into the candidate. **It is not applied** — it becomes your candidate, which you review and apply with `commit`, like any other edit.

| Command | What it does |
|---------|--------------|
| `rollback 0`, or `rollback` with no number | discards what you edited and resets the candidate to what is in effect now (`candidate reset to the running configuration`) |
| `rollback 1` | the revision of the commit before the last one — it is the way back from a commit that went wrong |
| `rollback <2-19>` | older revisions, one per commit |
| `show rollback` | the stored revisions: number, date and time of the commit in UTC, how many commits ago, and the `comment` when there was one |

After loading a revision the box answers `load complete (revision <n>)` and suggests the next step: `show configuration compare` to review, `commit` to apply. A number that has no revision is refused with `revision <n> does not exist`.

The **20 most recent revisions** are kept, in `/etc/prisma-routing/rollback/`; each `commit` that applies something records one and pushes the others back one position.

It works in operational mode — and there it already **enters configuration mode**, with the revision as the candidate — and at any level of configuration mode, except inside a pool, an account (`user`) or an SNMP user (`snmp-user`): in those three, `exit` first.

## `save` — the second step people forget

`commit` makes the configuration take effect. `save` writes it to `/etc/prisma-routing/prisma-routing.conf` so that it survives the reboot, and answers `configuration saved to /etc/prisma-routing/prisma-routing.conf`.

`save` is an **operational mode** command. It writes the **running** configuration, not the candidate, and that is why it does not exist inside configuration mode: leave with `exit` (from any level, `top` and then `exit`) and type `save` at the `prisma>` prompt.

**They are different things and neither implies the other.** A configuration that was committed and not saved disappears at the next boot. A configuration that was saved but with the candidate still modified is not what is in effect.

The separation is intentional: *"take effect now"* and *"keep taking effect after restarting"* are two decisions, and `commit confirmed` only makes sense if the second is not automatic.


:::warning
`save` within a `commit confirmed` window writes to disk a change that has not yet been confirmed. The undo restores what is **in effect** and does not rewrite the file — so the box would undo now and bring the change back at the next boot. That is why `save` warns:

```
warning: what you just saved has NOT been confirmed
    this box rolls the running configuration back at 2026-02-11T14:32:07Z, and
    does not touch the file you just wrote - so a reboot after that would bring
    the unconfirmed change back. Type 'commit' to confirm, then 'save' again
```

Confirm first, save afterwards.

:::

## Inspecting before applying

```
show configuration            the whole candidate
show configuration compare    only what changes relative to what is in effect
commit check                  validates without touching the equipment
```

`show configuration compare` answers `no differences` when the candidate is the same as what is in effect — it is the way to know, before leaving, whether there is anything left to apply.

Who would be re-mapped comes out of `commit check` and, with the same numbers, out of the refusal of the plain `commit` that asks for `commit remap`.

A change across many lines can be seen before it enters the candidate: `replace pattern <regex> with <replacement> | compare` shows the difference and says whether the result would pass, without storing anything. `replace pattern` and `rename` change only the candidate, so everything on this page — `show configuration compare`, `commit check`, `commit confirmed`, `rollback 0` — applies to the result as it does to typed lines. Both are in [prismash VTY — user guide](/s/wiki-en/doc/prismash-vty-user-guide-9xi8OdzKV3).

## Leaving without applying

`exit` at the top of configuration mode returns to operational mode and **discards** the candidate. If it had anything that was not applied, the box warns on the way out — and what was discarded does not come back:

```
warning: uncommitted changes were discarded (use 'commit' to apply them)
```

After a `commit` that applied everything, this warning does not appear.

## At boot

`prisma-routing.service` runs `prismash --load /etc/prisma-routing/prisma-routing.conf` after VPP accepts commands.

`--load` **refuses the whole file** if there is a line the VTY cannot interpret, instead of applying the rest. That is deliberate: running with nobody watching, applying a file *minus one line* would leave the configuration on disk and the running one different, and someone would discover it by reading both much later.

What `--load` does **not** refuse, and why:

* **A card the box does not have.** What depends on it waits, the rest comes up, and `show configuration pending` lists what was left out — see `this box has no interface <name>`, above.
* **The** `**block-stride**` **of a** `**deterministic**` **pool**, which never took effect there. The pool comes up as it was already running, the boot log says `note: block-stride <n> dropped from pool <name>`, and until the next `save` the file on disk and the running configuration differ by that line. The `block-stride applies to bpa pools only` refusal, above, explains why.
* **Old words that were renamed.** `mode dynamic` is read as `mode bpa`, with the note `note: 'mode dynamic' is now 'mode bpa' in pool <name>`, and `radius` inside `pppoe` is read as `aaa` > `radius`; the file is written back in the new form. A NAT64 pool written inside `cgnat`, on the contrary, is refused: it goes under `nat` > `nat64`, and the move is not automatic.

The refusal is read at boot, on an 80-column console, so it is broken into parts that fit: the file path and the refused line come out **whole**, each on its own line, so you can copy and search for them; the reason comes as running text below.

```
error: refusing to load this file, these lines are not understood:
    /etc/prisma-routing/prisma-routing.conf
    line 2: password 6$Xq7kPz2r$4Pv3cJ9sQm2WdT1hRfLb8XkY6nAeUoZgC5iMt...
        (password: expected a crypt hash such as $y$... or $6$... (openssl
        passwd -6), not a plaintext password)
```

The same applies when the automatic undo of a `commit confirmed` finds a line like that in what it was going to restore, and when `rollback` cannot read a revision: the path and the line stay whole, the reason is wrapped.

# See also

* [Pool configuration](/s/wiki-en/doc/pool-configuration-wkJ1DcmG2Y) — which changes require `commit remap`
* [Operations and troubleshooting](/s/wiki-en/doc/operations-and-troubleshooting-kql3GmIqmX) — the boot order that applies what was saved
