# show log: actions and restarts

This page shows what `show log` records when someone acts on the box, and how it keeps the cause of each restart. Use it to answer "who changed this?" and "why did the dataplane restart?".


:::info
**In short:** every commit, rollback, upgrade and requested restart goes into the record, with who did it and from where. A dataplane or routing start that no one asked for comes out as `unexpected`, at `warning` level: that is the one worth investigating.

:::

# Example

```
prisma> show log since 1d source vty | match rollback
```

This command shows the rollbacks made through the VTY in the last day. Each line says who did it and from where, like `rollback to revision 1 committed (by ana, from ssh 192.0.2.7)`.

# What is recorded

| Event | Example |
|-------|---------|
| commit, with comment and confirmation window | `configuration committed: first pool (by ana, from ssh 192.0.2.7)` |
| rollback applied | `rollback to revision 1 committed (by ana, from ssh 192.0.2.7)` |
| `commit confirmed` confirmed or expired | `a commit confirmed 1 was not confirmed in time: the configuration before it was put back (from the box)` |
| requested restart, upgrade, reboot and shutdown | `system dataplane restart asked (by ana, from ssh 192.0.2.7)` |
| upgrade completed | `upgraded from 0.151.13 to 0.151.14 (from the box)` |
| the boot | `the box booted; the reason recorded: system reboot by ana` |
| each dataplane and routing start, **with the cause** | `the dataplane started again: system dataplane restart asked by ana from ssh 192.0.2.7` |

# The cause of a restart

**The cause is recorded before the restart.**


1. Whoever asks (`system dataplane restart`, `system upgrade`, `system reboot`, through the VTY or the API) writes the request first.
2. When the box sees the dataplane or routing up again, it looks for the most recent request before that start.
3. That request becomes the cause of the start in the record.

**With no request, and far from boot**, the start comes out as `unexpected`, at `warning` level. It means that **no one asked**, and that is what is worth investigating. The file `/var/log/prisma-routing/why-the-dataplane-stopped` usually tells you the rest.

A box that has just arrived at 0.151.14 does not know the cause of the starts before it, and does not make one up.

# Next step

* [show log: what the box sees happen](/s/wiki-en/doc/show-log-what-the-box-sees-happen-cPxeFsUGeT) — links, sessions and everything else the box watches
