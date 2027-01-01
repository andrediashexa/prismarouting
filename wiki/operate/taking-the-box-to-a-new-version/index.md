# Taking the box to a new version

This page shows how to put a new version of Prisma Routing on a box that is already in production. There are two paths, and they cost very different things: here you see which one is yours, what each one costs and in what order to do it.


:::info
**In short:** the normal path is the **upgrade package** (`system upgrade <version>`): it replaces the product files, does not touch the disk and only asks for a dataplane restart, at the time you choose. **Reinstallation from the medium** wipes the entire disk and is only used when the package refuses or the machine is new. In both cases: `save` before restarting.

:::

# Which of the two is yours

|     | The upgrade package | Reinstallation from the medium |
|-----|---------------------|--------------------------------|
| When | Whenever the package accepts the box | When the package refuses, or when the machine is new |
| The disk | Untouched           | **Wiped**                      |
| Configuration, accounts, SNMP communities | Kept                | Gone                           |
| Configuration trail and exporter spill | Kept                | Gone                           |
| Downtime | Only the dataplane restart, at the time you choose | The whole window, booting from the medium |
| Published for | Every version, from 0.79.0 | Only the full versions (those that change the first or second number) |
| Download size | Close to 200 MB, with the container images | Hundreds of megabytes          |

**The package is the normal path.** Reinstallation exists for the new machine and for the case where the new version changes the platform underneath the product. You do not need to guess: the package checks this on its own and **refuses before writing anything**, saying what the box has and what the new version needs.


:::warning
**Run** `**save**` **after upgrading and before restarting.** Two changes of form make an upgraded box refuse its own saved file at boot and come up **with no configuration at all**:

* from 0.125.2, CGNAT lives at the `nat` > `cgnat` levels, and the one-line form (`nat cgnat pool ...`, `nat cgnat interface ...`) is no longer accepted. **This applies to every box that has CGNAT configured**;
* from 0.122.10, the form `route <prefix> <next-hop>` inside `router static` is no longer accepted.

The configuration remains in effect after the package, because it restarts nothing, and `save` writes what is in effect already in the new form. That is all: `save`, and only then restart. To check beforehand, `show running-config` already shows the `nat` > `cgnat` block that `save` will write.

Rollback revisions from before the upgrade remain in the old form, and `save` does not reach them. Going back to one of them after upgrading is refused: `commit check` points to the line in the old form and nothing is applied. If you need to go back to the configuration from before, first take the box back to the previous version.

:::

# The pages on this topic

| Page | What it covers |
|------|----------------|
| [Upgrading from the VTY: system upgrade](/s/wiki-en/doc/upgrading-from-the-vty-system-upgrade-Atq8lRWPoH) | the short path, with the box reaching the internet |
| [Upgrading by hand, without internet](/s/wiki-en/doc/upgrading-by-hand-without-internet-Lfh2EaSvaW) | downloading, checking and running the package; what it touches and what it does not |
| [Restarting the dataplane and reading show version](/s/wiki-en/doc/restarting-the-dataplane-and-reading-show-version-fPbJnV7FR8) | the step that costs something, and how to know whether the box already runs the new version |
| [Reinstalling from the medium](/s/wiki-en/doc/reinstalling-from-the-medium-CryhmX3lKx) | when the package refuses: the reinstallation, step by step |

## When the package refuses

The refusal comes with both platform versions written out: the one the box has and the one the new version needs. It happens when the new version also brings a new platform underneath. The package carries only the product files: it installs no system package and does not access the network.

In that case the path is the medium, and it wipes the disk. **Read** [**Reinstalling from the medium**](/s/wiki-en/doc/reinstalling-from-the-medium-CryhmX3lKx) **in full before starting.**

# How to know it worked

**After the upgrade package:**

* `show version` shows the new version on the first line, that of the installed Prisma Routing. The `plugin` line only follows after the dataplane is restarted (`system dataplane restart` or a reboot); until then it stays on the old build, on purpose.
* After the dataplane restart, the `plugin` line matches the first, and the divergence paragraph disappears.
* The configuration is still there: `show running-config` brings back what was already in effect, without anyone typing anything.
* A real subscriber browses, and `show cgnat subscriber` with their IP answers with the public address and the port range.

**After reinstallation:**

* The first boot's self-test comes out **without any** `**[FAIL]**` **line**.
* `show version` answers with the new version, and the `plugin` line matches it from the first boot: the whole box came up new, so there is no old build loaded.
* `show running-config` brings back what you typed, comparable line by line with the copy from step 2, except for the masked values.
* A real subscriber browses, and `show cgnat subscriber` with their IP answers with the public address and the port range.


:::success
Self-test without `[FAIL]`, `show version` on the new version and a subscriber translating: the change is complete.

If the path was reinstallation, what does **not** come back is what did not leave the box beforehand. That is why steps 2 and 3 come before 4, and not after.

:::

# See also

* [Appliance installation](/s/wiki-en/doc/appliance-installation-gliHrNahhB) - the installer in detail, the records volume and the two-disk mirror
* [IPFIX logging and audit trail](/s/wiki-en/doc/ipfix-logging-and-audit-trail-mrQPyuvc8g) - what the trail keeps and how to check it was not tampered with
* [Expanding capacity without dropping subscribers](/s/wiki-en/doc/expanding-capacity-without-dropping-subscribers-R1zYvsfLCT) - the other change that costs downtime, and how to measure it beforehand
* [Access, login and roles](/s/wiki-en/doc/access-login-and-roles-uVm2WUy5xB) - the accounts and roles that step 6 of the reinstallation recreates
