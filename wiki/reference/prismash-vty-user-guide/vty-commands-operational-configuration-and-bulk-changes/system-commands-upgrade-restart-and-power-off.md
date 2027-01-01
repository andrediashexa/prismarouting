# System commands: upgrade, restart and power off

This page brings together the operational mode commands that act on the whole machine: upgrade the version, restart the dataplane, reboot or power off the box, open a shell and install from the ISO.


:::info
**In short:** almost all of them require `root` or an account with `operator`. The ones that interrupt traffic warn you of the cost before acting. `system upgrade` without a version only checks, without changing anything.

:::

# Example

```
prisma> system upgrade
```

Without a version, the box says which version it runs and which is the newest published. With a version (`system upgrade <version>`), it downloads the package, checks the `sha256` and upgrades.

# The commands

| Command | What it does | Who can |
|---------|--------------|---------|
| `system upgrade [<version>]` | without a version, says which version the box runs and which is the newest published, without changing anything; with a version, downloads the package, refuses if the `sha256` does not match and runs the upgrade showing what it says. The version in use and earlier ones are refused | only `root` or an account with `operator`, like `system reboot` |
| `system dataplane restart` | stops and starts the dataplane again. It is what brings to DPDK a card added while the box was running. Says what it costs before acting | only `root` or an account with `operator`, like `system reboot` |
| `system reboot` | restarts the box (warnings below) | only `root` or an account with `operator` |
| `system shutdown` | powers the box off (warnings below) | only `root` or an account with `operator` |
| `start shell` | opens a shell as a child process; `exit` returns to the VTY | administrators only: a shell on this box is all the capability at once |
| `install` | installs Prisma Routing on a disk of this machine. **Only exists when running from the ISO** |         |


:::warning
`**system dataplane restart**` **stops forwarding and discards every subscriber's port block.**

:::

# `system reboot` and `system shutdown`

**Who can:** only `root` or an account with `operator` (the `prisma-operator` group, since 0.149.26). Being `administrator` is not enough: whoever lacks `operator` is refused before anything happens.

Before acting, the box warns you what it costs:

* every session on this box ends;
* the dataplane stops;
* **if something is in effect that the boot does not restore and was not saved, it is lost on boot** (`save` keeps it). Accounts, SSH and SNMP stay on the box and do not count; that is why a freshly installed appliance, with nothing saved, is not warned;
* **if there is an unconfirmed** `**commit confirmed**`**, the box comes back reverted** (`commit` confirms).

The last two warnings are measured on the spot and only appear when they are true.

| Command | Afterwards |
|---------|------------|
| `system reboot` | the box comes back on its own, taking its card; nothing needs to be typed on its console |
| `system shutdown` | the box stays off until someone powers it on again, and only then comes back taking its card on its own |

# See also

* [Operational mode commands](/s/wiki-en/doc/operational-mode-commands-p0NRnJZu4o)
* [Commit, rollback and save](/s/wiki-en/doc/commit-rollback-and-save-HVsz5GElE1): the `save` and `commit confirmed` mentioned in the warnings
