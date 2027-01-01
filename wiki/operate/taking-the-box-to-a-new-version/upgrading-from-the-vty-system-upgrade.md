# Upgrading from the VTY: system upgrade

This page shows the short path to upgrade the box: the `system upgrade` command, straight from the VTY, with the box reaching the internet.


:::info
**In short:** `system upgrade` shows the current version and the newest one; `system upgrade <version>` downloads, checks the `sha256` and installs. Then, `save`. The dataplane stays the old one until you restart it.

:::

# Before you start

* The box needs to reach the internet and resolve names (`dns server`, if the management network has no DNS).
* **Only** `**root**` **or an account with** `**operator**` can upgrade (the `prisma-operator` group, since 0.149.26), like `system reboot`. The query, without a version, any account can do.

# Step by step


1. See which version the box runs and which is the newest published (changes nothing):

   ```
   prisma> system upgrade
   ```
2. Upgrade to the chosen version:

   ```
   prisma> system upgrade <version>
   ```

   It downloads the package and the `sha256` from the public releases directory, refuses the package before opening anything if the checksum does not match, and runs the same `upgrade` as the [manual path](/s/wiki-en/doc/upgrading-by-hand-without-internet-Lfh2EaSvaW), showing everything it says.
3. At the end, it says `upgraded to <version>` and reminds you of `save`. Run `save`.
4. Choose the time to restart the dataplane: see [Restarting the dataplane and reading show version](/s/wiki-en/doc/restarting-the-dataplane-and-reading-show-version-fPbJnV7FR8).

A version equal to or older than the box's is refused: going back a version is the manual path.


:::warning
* **Ctrl-C does not interrupt** while `upgrade` runs: a half-upgraded box is worse than a slow upgrade.
* **If** `**upgrade**` **stops midway**, the VTY says with what status it exited and in which directory the package was kept, for whoever reads what happened.

:::

# The download

The download shows progress and does not get stuck on a bad connection.

* Every few seconds, the VTY says how much has arrived, out of how much, at what rate and how much is left (`downloaded 45.2 of 189.0 MB at 9.7 MB/s, about 15 s left`).
* A connection that goes 30 s without receiving anything, that stays below 125 KB/s (1 Mbit/s) for 30 s, or that drops midway is abandoned. The rest is requested on a new connection, from where it stopped, with the name resolved again and the previous address tried last. The VTY reports each one (`resuming at 14.1 MB on a new connection, 2 of 6`).
* There are up to six connections, and the sixth is not abandoned for being slow: a box with a slow link finishes anyway.
* If the downloaded package does not match the `sha256`, it is downloaded once more from scratch, and the VTY says so. If the second one does not match either, it is refused and nothing has been changed.

# What changes right afterwards

From version 0.148.0 on, the VTY itself moves to the new version right afterwards, without a reboot:

* a few seconds after `upgraded to`, the management container is recreated with the new image;
* the session that did the upgrade drops, and the next login is already on the new version;
* a login made in those seconds waits for the VTY to come back, up to 20 seconds, instead of failing;
* the container that exports the CGNAT records also moves to the new image at that moment; until it is back, the dataplane itself takes over the sending.

The dataplane and the routing daemons are **not** touched in this step and stay on the previous images until the reboot or a `system dataplane restart`. Before 0.148.0, the VTY stayed on the previous version until the reboot, even with the box reporting the new version.

## Images from old versions are deleted

Each upgrade brings four new images. Before this fix, none was deleted: a test box reached 96% of the root filesystem after a series of patches.

Now, right after the upgrade and at every boot, the box deletes the `prisma-*` images that no container uses and that are neither from the installed version nor from the version before it. That one stays, as a way back.

* The boot log (and that of `refresh-the-vty`) says what was deleted and how much space was recovered.
* Images from other repositories are never touched.
* If the box cannot say for certain which version it is, it deletes nothing and says why.

# What the package does not carry


:::info
**The package carries neither the kernel nor system packages.** It carries the product's files and the container images, and nothing that the Debian underneath installs: a box upgraded by the package keeps the kernel it was installed with. A Debian kernel security update reaches a box only through the medium of a full version. For the same reason, the `qemu-guest-agent` the medium installs since 0.156.0 does not arrive through the package: on an upgraded virtual machine, install it with `apt-get install qemu-guest-agent`, in a shell on the box.

:::


:::info
**Since 0.125.0 the package carries the container images**, which is why it is close to 200 MB and not a few megabytes. A box that was upgraded instead of installed, and still runs the dataplane and routing as systemd services, **moves to the containers at the next boot**, just like a box installed from the medium. A box that already runs in the containers starts using the new version's images, and no longer those of the previous version.

:::

# Next step

[Restarting the dataplane and reading show version](/s/wiki-en/doc/restarting-the-dataplane-and-reading-show-version-fPbJnV7FR8)
