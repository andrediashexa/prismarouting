# Restarting the dataplane and reading show version

This page explains the last step of an upgrade through the package: restarting the dataplane so it starts running the new version, and how to tell from `show version` whether that has already happened.


:::info
**In short:** the package replaces the dataplane on disk, but the box keeps forwarding with the old one until the restart. Compare the `plugin` line of `show version` with the first line. When you are ready, `save` and `system dataplane restart`. This drops every session.

:::

# The old dataplane keeps running

The package replaces the dataplane **on disk** and restarts nothing. Until the next dataplane restart, the box keeps translating with the old dataplane, which was already loaded in memory.

This is the step that costs something, and the timing is yours.

# How to read `show version`

What tells this story is the `plugin` line, and **not** the `dataplane` line. The screen has, in this order:

| Line | What it shows |
|------|---------------|
| the first | the version of the installed Prisma Routing |
| `dataplane:` | the version of VPP itself (the dataplane engine); it does not move on a Prisma Routing version change |
| `plugin:` | the build the dataplane was loaded with at the last boot; this is the one that lags behind |
| `routing:` | the FRR version |
| `daemons:` | the routing daemons that are running |

Compare the `plugin` line with the number on the **first** line:

* when the two disagree, the box says so out loud, with a paragraph under the `plugin` line explaining that only a dataplane restart makes them match;
* when they agree, it says nothing, which is the normal state.

The `plugin` line answers in four ways, and three of them are not a divergence: that the build is such-and-such, that the dataplane is not responding, that the dataplane responded and reports no build, or that there is nothing to compare against.

While the `plugin` line is behind the first, the box is running a new product with an old dataplane. It is a valid and expected state, but it is not where the box should spend the week.

# Restarting the dataplane


:::warning
**Restarting the dataplane drops all sessions and all port blocks.** Every subscriber behind the box is translated again from scratch. It is fast, but it is not free, and that is why the package does not do it on its own.

A reboot of the box does the same thing. In both cases the shutdown is orderly: before exiting, the dataplane closes in the log every block it was holding.

:::


1. At the chosen time, save and restart from the VTY itself:

   ```
   prisma> save
   prisma> system dataplane restart
   ```
2. The command says what it costs before acting and then acts, without asking. It runs the tuning adjustment again, brings the dataplane up on the new version's images and plugin, and reapplies the **saved** configuration when it comes back. Hence the `save` first.
3. When it finishes, `show interface` says when the box resumed forwarding.

The end of `upgrade` itself lists the same options, with the cost of each.

# How to know it worked

* `show version`: the `plugin` line matches the first, and the divergence paragraph is gone.
* `show running-config` brings back what was already in effect.
* A real subscriber browses, and `show cgnat subscriber` with their IP answers with the public address and the port range.

# See also

* [Taking the box to a new version](/s/wiki-en/doc/taking-the-box-to-a-new-version-spJOdnrvOD) — the overview
* [When the box stops or crashes](/s/wiki-en/doc/when-the-box-stops-or-crashes-fTlPNVmk0j) — what happens to the records on an orderly shutdown
