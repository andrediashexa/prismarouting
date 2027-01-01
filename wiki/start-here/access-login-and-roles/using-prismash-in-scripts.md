# Using prismash in scripts

This page shows how to call `prismash` (the VTY) from outside an interactive session: one command at a time, a batch of commands or a configuration file.

# Ways to invoke it

```sh
prismash                       # interactive session
prismash -c "show cgnat pool"  # one command and exit
prismash -c "cmd1" -c "cmd2"   # several commands in sequence
prismash --load [file]         # applies a saved configuration file
```

* `--load` without an argument uses `/etc/prisma-routing/prisma-routing.conf`. It is what runs at boot, through `prisma-routing.service`.
* The exit code is **1** if any command failed, **0** otherwise. This lets you use `prismash -c` in a script without depending on matching text patterns in the output.
* `prismash -c`, `ssh <box> "<command>"` and output that does not go to a terminal never stop at `--More--`. Paging only exists in an interactive session.

# The whole batch goes in, or nothing does

If any command in the same `prismash -c` invocation is refused, that invocation's `commit` is refused with it. The box names the commands that did not go in and **applies nothing**:

```
error: invalid argument: block-size 16: expected 64-32768
error: refusing to commit: 1 statement(s) in this batch were refused
    block-size 16
    NOTHING was applied and this box is unchanged: the candidate this batch
    built is not the configuration it asked for
```

The reason is the same as for `--load`, which refuses a whole file instead of applying it without the line it did not understand. A batch applied without one of its commands leaves your script and the box describing different configurations, and that difference only shows up later, to whoever reads both.

The batch keeps running to the end, on purpose: that way all refusals show up at once and you fix them all before running again. Nothing that comes afterwards reaches the box, because the box only changes at `commit`, and the `commit` was refused.


:::info
This applies only to `prismash -c`. In an interactive session, whoever is reading the refusal decides what to do with it, and a `commit` typed afterwards is applied normally. A `prismash -c` that only asks questions is not affected either: there is no `commit` in it.

:::

# Paths

| Path | Content |
|------|---------|
| `/etc/prisma-routing/prisma-routing.conf` | Saved configuration, applied at boot |
| `/etc/prisma-routing/rollback/` | Committed revisions (the 20 most recent) |

The `PRISMA_CONFIG` and `PRISMA_ROLLBACK` environment variables override these paths.

In configuration files, `!` starts a comment: the rest of the line is ignored.

# How to know it worked

`prismash -c "show cgnat pool"; echo $?` shows the pool and ends with `0`.

# See also

* Go back to [Access, login and roles](/s/wiki-en/doc/access-login-and-roles-uVm2WUy5xB)
