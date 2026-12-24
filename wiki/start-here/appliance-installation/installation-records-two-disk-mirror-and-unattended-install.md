# Installation: records, two-disk mirror and unattended install

Where the connection records go, the two-disk mirror of the log volume, and the unattended installation. This page is part of [Appliance installation](/s/wiki/doc/appliance-installation-gliHrNahhB).

## Where the connection records live

The disk is split into **three** partitions, not two:

| Partition | Content |
|-----------|---------|
| ESP       | 512 MB  |
| root      | the rest, minus the records |
| `/var/log/prisma-routing` | what the operator asked for |

**This box does not keep connection records.** It **exports** them — IPFIX over UDP or TCP, or syslog — and keeps none: whoever keeps them for the year the Marco Civil (Brazil's Law 12.965/2014; retention requirements differ by country) requires is the collector. What stays on this volume is the **configuration trail**, which is small and is the dated proof of what the box was configured to do, and the **spill** the exporter writes while the collector is unreachable.

On the root filesystem, either of the two shares space with everything the box needs to work — a collector unreachable for a week stops the box from writing its own configuration. With its own filesystem, a full log volume is just a full log volume.

The default is arithmetic, not a guess:

```
  The configuration trail and the export spill go on their own
  filesystem, so that a full log cannot stop the box working. This box
  does not keep connection records: it exports them, and whoever keeps
  them for the year the law asks for is the collector. What this size
  buys is how long the box can spill while a collector is unreachable.
  The arithmetic is in
  /usr/share/doc/prisma-routing/logging.md once this box is installed.
  This disk is 240 GB; at most 231 GB can go to this volume.
Gigabytes for the trail and the export spill [30]:
```

The *spill* ceiling is this volume, less the larger of 1 GB and a tenth, kept back for the trail: 30 GB give about 267 days of collector outage over IPFIX on TCP at 200 thousand subscribers in dynamic mode (about 106 MB/day on that wire), or about 53 days over syslog; with both enabled, half each. **Deterministic mode exports almost nothing** and needs almost none of this — that is why it is a question and not a constant. The root never gets less than 8 GB, and a size that would leave it with less is refused with the arithmetic, instead of accepted and discovered later.


:::info
The volume is mounted with `nofail`. A box that does not come up because this volume went missing is a box nobody can get into to find out why — it comes up and complains. That is why the boot self-test **reports where the volume is**: without that, a box whose volume did not mount goes back to writing on root silently.

:::

## Mirroring the log volume on two disks

With a single disk, a single hardware failure loses **what is on that volume**, and that is not the same as being down: an outage ends with a reinstall, and this loss does not end. The configuration trail is the dated proof of what the box was configured to do — in deterministic mode, half of the answer to a court order, the algorithm being the other half — and the spill is records the collector **has not received yet**, so a disk that takes them with it opens a hole in someone else's year of retention that nothing on this box can rebuild.

That is why, when the machine has a second disk, the installer asks:

```
  This machine has another disk. The log volume - the configuration
  trail, and the records the collector has not received yet - can be
  kept on BOTH, so that one disk failing does not take it with it,
  which is a loss no reinstall undoes.
  The system is NOT mirrored: a dead system disk is a reinstall, and
  what is on the survivor can still be read on another machine.
  EVERYTHING ON THE DISK YOU CHOOSE IS DESTROYED.
  a) /dev/sdc         932G  WD Black 1TB
  none) one disk, no mirror   <- default

Mirror the log volume onto which disk [none]:
```


:::info
**The default is** `**none**`**, and an empty Enter accepts the default.** A second disk inside the machine is not authorization to destroy what is on it. The final confirmation repeats **both** disks, because both are erased by the same `yes`.

:::

**It is this volume that is mirrored, not the system.** The asymmetry is the mirror's reason for existing, and both sides of it were measured on a box that was installed and then powered on with that disk removed:

| Disk that dies | What was observed |
|----------------|-------------------|
| the mirror     | the box comes up normally, the volume stays mounted on the array running on one leg, what was written before the failure is still there, and the self-test says `[FAIL] the records mirror is DEGRADED: 1 of 2 disks` without anyone logged in |
| the system     | the machine does not get to load anything: it stays in the firmware. It is a reinstall. **The content of the surviving disk was read on another machine**, with that box powered off |

A box with **a single disk** is not asked, gets no array at all, and its self-test does not mention a mirror. Nothing changes for those with one disk.

The second disk is refused when it is the target disk, when it is the boot medium, when it is a partition instead of a whole disk, or when it is smaller than the size requested for the log volume - a mirror is the size of its smallest disk.

### What the box says afterwards

The boot self-test reports the mirror state at **every** boot. A mirror nobody watches silently becomes one disk - and then none.

| Line in the self-test | Meaning |
|-----------------------|---------|
| `[ ok ] records mirrored on 2 disks (...)` | both disks, up to date |
| `[ ok ] ... synchronising 20.0%` | both disks, still copying. Already protected |
| `[warn] the records mirror is REBUILDING` | disk replaced, copy in progress |
| `[FAIL] the records mirror is DEGRADED` | **a disk died.** The next failure loses the year |
| `[FAIL] ... installed with a records mirror and is not using it` | the box was installed with a mirror and is not using any |

Right after installation the mirror is still synchronizing, in the background. The box can already be used: writes go to both disks from the first instant.

## Unattended installation

For lab, boot testing and PXE, the answers come from the kernel command line:

| Parameter | Effect |
|-----------|--------|
| `prisma-routing.install` | asks everything at the console |
| `prisma-routing.install=/dev/vda` | uses that disk, still asking the rest |
| `prisma-routing.hostname=<name>` | answers the hostname question |
| `prisma-routing.timezone=<zone>` | answers the timezone question |
| `prisma-routing.password=<password>` | answers the root password question |
| `prisma-routing.log-gb=<n>` | gigabytes for the connection records |
| `prisma-routing.mirror=<disk>` | mirrors the records onto that second disk |
| `prisma-routing.mgmt-interface=<card>` | card through which the box is managed |
| `prisma-routing.mgmt-address=<a>` | `dhcp`, `a.b.c.d/nn`, or `none` |
| `prisma-routing.mgmt-gateway=<ip>` | only with a static address |
| `prisma-routing.mgmt-dns=<ip>[,<ip>]` | only with a static address |
| `prisma-routing.answers[=<file>]` | reads the answers from a file (next section) |
| `prisma-routing.yes` | skips the confirmations and then **powers the machine off** |


:::warning
**Careful with** `prisma-routing.password`**:** the kernel command line stays readable by everyone in `/proc/cmdline` for the whole life of the booted system. It does not survive into the installed machine, but anyone logged in on the medium during installation can read it. For an in-person installation, leave it out and answer at the prompt. For an unattended installation, use the answers file.

:::

With `prisma-routing.yes`, the management network is `none` and the installer says so: an unattended installation that wants a management network passes `prisma-routing.mgmt-address=`, and then the installer uses the card through which the medium is reaching the network - or `prisma-routing.mgmt-interface=` to choose another.

With `prisma-routing.yes` and without `prisma-routing.log-gb`, the installer takes the default **and says that it did**. An unattended installation has no console to answer from, and a question nobody can answer is a hung installation.

The power-off at the end is not a convenience: without it the machine sits at a login prompt until someone turns it off, and the completion message comes out truncated.

### Answers in a file

This is the recommended way for an unattended installation: the same answers, the password among them, read from a file instead of published to every process on the medium.

```
disk     = /dev/sda
hostname = cgnat01
timezone = America/Sao_Paulo
log-gb   = 30
password = <this box's root password>
yes      = yes
```

`prisma-routing.answers` without a value reads `prisma-routing.answers` at the root of the medium; with a value, the given path. The keys are `disk`, `hostname`, `timezone`, `log-gb`, `mirror`, `password`, `mgmt-interface`, `mgmt-address`, `mgmt-gateway`, `mgmt-dns` and `yes`, with the same meaning as the parameters above.

| Rule | Why |
|------|-----|
| An unknown key is **refused**, not ignored | a mistyped `password` would be an installation stuck on a question with no console to answer it |
| A file that does not exist is refused | falling back to the questions is the same hang by another route |
| An answer given on the command line **wins** over the file | the line is typed for this boot; the file travels with the medium to every installation |
| `#` only starts a comment at the **beginning** of the line | a password can contain `#`, and cutting it there would install a box with a piece of the password |
| The password is never printed, not even in an error | a line that was not understood is cited by number, not by content |


:::warning
**The file is a credential.** It takes the password out of `/proc/cmdline` and puts it on the medium: whoever reads the medium reads the password, and the installation says so on the console. No published ISO carries an answers file; write yours on the medium you use and keep that medium the way you would keep the password. The file is not copied to the installed box.

:::

# See also

* [Appliance installation](/s/wiki/doc/appliance-installation-gliHrNahhB) — the page that brings this subject together
