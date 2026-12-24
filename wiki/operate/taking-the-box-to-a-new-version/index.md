# Taking the box to a new version

How to put a new version of Prisma Routing on a box that is already in production. There are two paths and they cost very different things: the **upgrade package**, which replaces the product files and does not touch the disk, and the **reinstallation from the medium**, which wipes the entire disk. This page says which of the two is yours, what each one costs and in what order to do it.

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

**The package is the normal path.** Reinstallation exists for the new machine and for the case where the new version changes the platform underneath the product. You do not need to guess which it is: the package checks this on its own and **refuses before writing anything**, saying what the box has and what the new version needs.

# The upgrade package

**The short path is through the VTY itself**, with the box reaching the internet (and resolving names: `dns server`, if the management network has no DNS):

```
prisma> system upgrade
prisma> system upgrade <version>
```

Without a version, it says which version the box runs and which is the newest published, and changes nothing. With the version, it downloads the package and the `sha256` from the public releases directory (the same one as in step 2), refuses the package before opening anything if the checksum does not match, and runs the same `upgrade` as the steps below, showing everything it says. A version equal to or older than the box's is refused: going back a version is the manual path.

Three things to know about it:

* **Only** `**root**` **or an account with** `**operator**` **can run it** (the `prisma-operator` group, since 0.149.26), like `system reboot`. The query, without a version, any account can do.
* **Ctrl-C does not interrupt** while `upgrade` runs: a half-upgraded box is worse than a slow upgrade.
* **If** `**upgrade**` **stops midway**, the VTY says with what status it exited and in which directory the package was kept, for whoever reads what happened.

**The download shows progress and does not get stuck on a bad connection.** Every few seconds the VTY says how much has arrived, out of how much, at what rate and how much is left (`downloaded 45.2 of 189.0 MB at 9.7 MB/s, about 15 s left`). A connection that goes 30 s without receiving anything, that stays below 125 KB/s (1 Mbit/s) for 30 s, or that drops midway is abandoned, and the rest is requested on a new connection, from where it stopped, with the name resolved again and the previous address tried last; the VTY reports each one (`resuming at 14.1 MB on a new connection, 2 of 6`). There are up to six connections, and the sixth is not abandoned for being slow: a box with a slow link finishes anyway. If the downloaded package does not match the `sha256`, it is downloaded once more from scratch, and the VTY says so; if the second one does not match either, it is refused and nothing has been changed.

At the end it says `upgraded to <version>` and reminds you of `save`. What applies to the manual path applies here: `save` before restarting, and the dataplane stays the old one until you choose the time for step 4.

From version 0.148.0, the VTY itself moves to the new version right afterwards, without a reboot: a few seconds after `upgraded to`, the management container is recreated with the new image, the session that did the upgrade drops and the next login is already on the new version. A login made in those seconds waits for the VTY to come back, up to 20 seconds, instead of failing. The container that exports the CGNAT records also moves to the new image at that moment; until it is back, the dataplane itself takes over the sending. The dataplane and the routing daemons are **not** touched in this step and stay on the previous images until the reboot or a `system dataplane restart`. Before 0.148.0, the VTY stayed on the previous version until the reboot, even with the box reporting the new version.

**Images from old versions are deleted.** Each upgrade brings four new images, and before this fix none was deleted: a test box reached 96% of the root filesystem after a series of patches. Now, right after the upgrade and at every boot, the box deletes the `prisma-*` images that no container uses and that are neither from the installed version nor from the version before it — that one stays, as a way back. The boot log (and that of `refresh-the-vty`) says what was deleted and how much space was recovered. Images from other repositories are never touched, and if the box cannot say for certain which version it is, it deletes nothing and says why.

The steps below are the same process by hand, for a box that does not reach the internet.


:::info
**The package carries neither the kernel nor system packages.** It carries the product's files and the container images, and nothing that the Debian underneath installs: a box upgraded by the package keeps the kernel it was installed with. A Debian kernel security update reaches a box only through the medium of a full version. For the same reason, the `qemu-guest-agent` the medium installs since 0.156.0 does not arrive through the package: on an upgraded virtual machine, install it with `apt-get install qemu-guest-agent`, in a shell on the box.

:::


:::info
**Since 0.125.0 the package carries the container images**, which is why it is close to 200 MB and not a few megabytes. A box that was upgraded instead of installed, and still runs the dataplane and routing as systemd services, **moves to the containers at the next boot**, just like a box installed from the medium. A box that already runs in the containers starts using the new version's images, and no longer those of the previous version.

:::

## 1. Note the running version

```
prisma> show version
```

Keep the whole output in the change ticket. It is what says where the box came from, and it is what you compare against at the end.

## 2. Download the new version's package

Each version has its own folder at <https://prismarouting.com.br/releases/>, with the package and its `sha256` side by side. The `latest/` folder always offers the newest upgrade package and, next to it, the newest ISO, each with its `sha256`. The installation medium exists only for full versions: a version that changes only the third number publishes only the upgrade package, and then the ISO in `latest/` is that of the latest full version. That is what the numbers mean: a version that changes only the third number changes only what the package carries; the kernel, VPP, FRR and the medium itself change only in a version that changes the first or the second. On the box itself, replacing `<version>` with the number:

```
curl -fO https://prismarouting.com.br/releases/<version>/prisma-routing-<version>-upgrade.tar.gz
curl -fO https://prismarouting.com.br/releases/<version>/prisma-routing-<version>-upgrade.tar.gz.sha256
sha256sum -c prisma-routing-<version>-upgrade.tar.gz.sha256
```

Only continue if the last line ends in `OK`. Any other answer means the file that arrived is not the one that was published. Download it again and do not run the package.

The folder has every version that still knows how to upgrade a box, from 0.79.0, which was the first with the current name. For versions 0.79.0 to 0.82.0 the `sha256` was computed when the file was copied there, because those versions were published without it.


:::warning
**Run** `**save**` **after upgrading and before restarting.** Two changes of form make an upgraded box refuse its own saved file at boot and come up **with no configuration at all**:

* from 0.125.2, CGNAT lives at the `nat` > `cgnat` levels, and the one-line form (`nat cgnat pool ...`, `nat cgnat interface ...`) is no longer accepted. **This applies to every box that has CGNAT configured**;
* from 0.122.10, the form `route <prefix> <next-hop>` inside `router static` is no longer accepted.

The configuration remains in effect after the package, because it restarts nothing, and `save` writes what is in effect already in the new form. That is all: `save`, and only then restart. To check beforehand, `show running-config` already shows the `nat` > `cgnat` block that `save` will write.

Rollback revisions from before the upgrade remain in the old form, and `save` does not reach them. Going back to one of them after upgrading is refused: `commit check` points to the line in the old form and nothing is applied. If you need to go back to the configuration from before, first take the box back to the previous version.

:::

## 3. Extract and run

```
tar xzf prisma-routing-<version>-upgrade.tar.gz
cd prisma-routing-<version>-upgrade
sudo sh upgrade
```

The package checks the box's platform, replaces the product files and says, file by file, what it wrote. If the platform does not match, it stops right there and **nothing was written**: the box remains exactly what it was before the command.


:::info
**The configuration is not touched.** `/etc/prisma-routing/prisma-routing.conf`, the rollback revisions and the tuning settings you edited stay where they were. The package rewrites the product's files, not yours.

**With one exception, done once, so that nothing changes on its own: the MTU, when moving to 0.152.1 from an earlier version.** Up to 0.152.1 an interface without `mtu` came up at 9000; from then on it comes up at 1500. For the box to stay as it was, the package writes `mtu 9000` on every interface in the saved configuration that had no `mtu` (and in the rollback revisions, keeping their dates), says which ones in the output — the `==> interface MTUs` block — and records in `show log` the line "interfaces with no mtu pinned at 9000, the default before 0.152.1: ..." with the list. It also leaves `/etc/prisma-routing/mtu-9000-kept`: with this file, the card keeps accepting frames of up to 9000, as before. A `no mtu` of yours after that is respected and does not come back: the interface goes to 1500.

:::

## 4. Choose when to restart the dataplane

This is the step that costs something, and it is yours.

The package replaces the dataplane **on disk** and restarts nothing. Until the next dataplane restart, the box keeps translating with the old dataplane, which was already loaded in memory.

What tells this story is the `plugin` line of `show version`, and **not** the `dataplane` line. The screen has, in this order: the version of the installed Prisma Routing, on the first line; `dataplane:`, the version of VPP itself; `plugin:`, the build the dataplane was loaded with; `routing:`, that of FRR; and `daemons:`, the routing daemons that are running.

The `dataplane` line is VPP's and does not move on a Prisma Routing version change. The one that lags behind is `plugin`: it is the build the dataplane was loaded with at the last boot. Compare it with the number on the **first** line - and when the two disagree the box says so out loud, with a paragraph under the `plugin` line explaining that only a dataplane restart makes them match. When they agree it says nothing, which is the normal state.

The `plugin` line answers in four ways, and three of them are not a divergence: that the build is such-and-such, that the dataplane is not responding, that the dataplane responded and reports no build, or that there is nothing to compare against.

When it is time, the restart is done from the VTY itself:

```
prisma> save
prisma> system dataplane restart
```

It says what it costs before acting and then acts, without asking. It runs the tuning adjustment again, brings the dataplane up on the new version's images and plugin, and reapplies the **saved** configuration when it comes back — hence the `save` first. When it finishes, `show interface` says when the box resumed forwarding. The end of `upgrade` itself lists the same options, with the cost of each.


:::warning
**Restarting the dataplane drops all sessions and all port blocks.** Every subscriber behind the box is translated again from scratch. It is fast, but it is not free, and that is why the package does not do it on its own.

A reboot of the box does the same thing. In both cases the shutdown is orderly: before exiting, the dataplane closes in the log every block it was holding.

:::

While the `plugin` line is behind the first, the box is running a new product with an old dataplane. It is a valid and expected state, but it is not where the box should spend the week.

# When the package refuses

The refusal comes with both platform versions written out, the one the box has and the one the new version needs. It happens when the new version also brings a new platform underneath, and the package carries only the product files: it installs no system package and does not access the network.

In that case the path is the medium, and it wipes the disk. **Read the whole section below before starting.**

The reinstallation has its own page:

| Page | What it covers |
|------|----------------|
| [Reinstalling from the medium](/s/wiki/doc/reinstalling-from-the-medium-CryhmX3lKx) | reinstalling from the medium, step by step |

# How to check

**After the upgrade package:**

* `show version` shows the new version on the first line, that of the installed Prisma Routing. The `plugin` line only follows after the dataplane is restarted (`system dataplane restart` or a reboot), and until then it stays on the old build on purpose.
* After the dataplane restart the `plugin` line matches the first, and the divergence paragraph disappears.
* The configuration is still there: `show running-config` brings back what was already in effect, without anyone typing anything.
* A real subscriber browses, and `show cgnat subscriber` with their IP answers with the public address and the port range.

**After reinstallation:**

* The first boot's self-test comes out **without any** `**[FAIL]**` **line**.
* `show version` answers with the new version, and the `plugin` line matches it from the first boot: the whole box came up new, so there is no old build loaded.
* `show running-config` brings back what you typed, comparable line by line with the copy from step 2, except for the masked values.
* A real subscriber browses, and `show cgnat subscriber` with their IP answers with the public address and the port range.


:::success
Self-test without `**[FAIL]**`, `show version` on the new version and a subscriber translating: the change is complete.

If the path was reinstallation, what does **not** come back is what did not leave the box beforehand. That is why steps 2 and 3 come before 4, and not after.

:::

# See also

* [Appliance installation](/s/wiki-en/doc/appliance-installation-gliHrNahhB) - the installer in detail, the records volume and the two-disk mirror
* [IPFIX logging and audit trail](/s/wiki-en/doc/ipfix-logging-and-audit-trail-mrQPyuvc8g) - what the trail keeps and how to check it was not tampered with
* [Expanding capacity without dropping subscribers](/s/wiki-en/doc/expanding-capacity-without-dropping-subscribers-R1zYvsfLCT) - the other change that costs downtime, and how to measure it beforehand
* [Access, login and roles](/s/wiki-en/doc/access-login-and-roles-uVm2WUy5xB) - the accounts and roles that step 6 recreates
