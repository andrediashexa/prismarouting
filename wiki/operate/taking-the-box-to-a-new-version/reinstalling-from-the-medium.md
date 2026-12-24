# Reinstalling from the medium

How to take the box to a new version by reinstalling from the medium. This page is part of [Taking the box to a new version](/s/wiki/doc/taking-the-box-to-a-new-version-spJOdnrvOD).

# Reinstallation from the medium


:::warning
**Reinstalling wipes the entire disk, including the log volume.**

That volume holds the configuration trail - what lets you say which pool definition was in effect at a past instant, and without it the answer to a court order about last month is no longer defensible - and the exporter spill, which are records the collector has not yet received - and, on a box that is the BNG, the PPPoE session history, which says who held each inside address. The block records themselves are not kept here: the box exports them.

They die in the reinstallation and **no command in this product brings them back**. A reinstalled box is still answerable for the year of retention that was already running.

:::

## From HexaRouting to Prisma Routing: the package refuses, and why

The product changed its name. **No box running HexaRouting accepts the Prisma Routing upgrade package** — it refuses before writing anything, saying this:

```
This box runs HexaRouting, and this artifact installs Prisma Routing.

  The product was renamed and NOTHING MIGRATES.
```

The refusal is the point. Everything an installed box carries changed its name along with the product:

| Before | Now |
|--------|-----|
| `/etc/hexarouting/hexarouting.conf` | `/etc/prisma-routing/prisma-routing.conf` |
| `/etc/hexarouting/rollback/` | `/etc/prisma-routing/rollback/` |
| `hexarouting.service` and the other units | `prisma-routing.service` and the others |
| `hexash`, the accounts' login shell | `prismash` |
| groups `hexa-admin` and `hexa-cgnat` | `prisma-admin` and `prisma-cgnat` |
| `HEXA_*` variables in `tune.env` | `PRISMA_*` |
| `hexarouting.*` command-line keys | `prisma-routing.*` |
| `/var/log/hexarouting` | `/var/log/prisma-routing` |

**None of this is migrated by any program.** If the new files were installed alongside the old ones, the box would come back from the next boot with the old configuration on disk, new units that do not see it, interfaces no one brought up and operators whose login shell no longer exists.

**The path is reinstallation from the medium**, with the steps already on this page. Two extra things, both before typing `yes`:

### The product accounts need to be created again

An account created by the old version has `/usr/bin/hexash` recorded as its shell in `/etc/passwd`, and that file does not exist on the new box. Reinstallation already wipes the accounts — what matters is the list: **note who has an account and in which role before wiping the disk**, because it cannot be recovered from anywhere afterwards.

### The records volume: how to keep the year of retention

`/var/log/hexarouting` is a separate filesystem, with the configuration trail and the exporter spill. Reinstallation **does not wipe it**, as long as its disk is left out of the installation — but the new box looks in `/var/log/prisma-routing`, and will not look in the old path.

The procedure is this, and it is the operator's: a program that renamed mount points under a retention obligation would be a data migration done by someone who is not watching.

**1. Before reinstalling, note which disk holds the records and how it is mounted:**

```
# findmnt -no SOURCE /var/log/hexarouting
/dev/sdb1
# blkid /dev/sdb1
/dev/sdb1: UUID="...." TYPE="ext4"
```

Note the **UUID**, not `/dev/sdb1`: disk names change from boot to boot, and the UUID does not.

**2. Install the new version pointing the installation only at the system disk.** The installer asks which disk to install on; the records disk is not that one. If the machine has a records mirror, both mirror disks are left out.

**3. On the new box, mount the old volume at the new path.** The new box has already created `/var/log/prisma-routing` on the system disk; mount the old volume over it:

```
prisma> start shell
# mkdir -p /var/log/prisma-routing
# mount UUID=<the noted uuid> /var/log/prisma-routing
# ls /var/log/prisma-routing
```

The `ls` must show the files from the old volume: `config-history.log`, which is the configuration trail, and, if the exporter still owed records to a collector, its spill files.

**4. Make this permanent, or the next boot comes back without the records:**

```
# echo "UUID=<the noted uuid>  /var/log/prisma-routing  ext4  defaults  0 2" >> /etc/fstab
# systemctl daemon-reload
# mount -a
```

**5. Check in the next boot's self-test.** The records line must say the volume is a separate filesystem. If it says the records are on the system disk, the `mount` did not take, and what is being written there goes away with the next reinstallation.

The record files themselves do not change format: what was written remains readable, and the year of retention that was already running keeps running.

## What does not survive

| What | Survives reinstallation? |
|------|--------------------------|
| The configuration in effect | **No.** You need to take it off the box and type it back in |
| Account passwords and SNMP communities | **No**, and you cannot copy them from the screen: the box masks them when printing the configuration |
| Rollback revisions | **No**                   |
| The configuration trail, the exporter spill and the PPPoE session history | **No**                   |
| What has already been exported to an IPFIX collector | **Yes** - it is off the box, and the reinstallation does not reach it |
| What has already been copied to a remote syslog | **Yes**, for the same reason |

The last two lines are the reason for the order of the steps below: what survives is exactly what was already off the box before anyone typed `yes`.

```mermaid
flowchart TD
    V["1 · note the current version"] --> T{"does the upgrade package<br/>accept this box?"}
    T -->|yes| U["run the package.<br/><i>the disk is not touched</i>"]
    U --> W["choose the time and<br/>restart the dataplane"]
    T -->|no| C["2 · take the configuration off the box"]
    C --> R["3 · check that the records<br/>are already off the box"]
    R --> Q{"records and trail<br/>are off the box?"}
    Q -->|no| STOP["stop.<br/>nothing here can be rebuilt afterwards"]
    Q -->|yes| I["4 · install from the new medium<br/><i>the disk is wiped</i>"]
    I --> P["5 · type the configuration back in,<br/>commit, save"]
    P --> S["6 · set passwords and<br/>SNMP communities again"]
```

## 2. Take the configuration off the box

```
prisma> show running-config
```

It is what is in effect at this instant. Copy the whole output out of the session: it is written to be typed back at the prompt, one line at a time, and it is the only export format there is.


:::warning
**Passwords and SNMP communities come out masked.** The box does not print password hashes or SNMP communities on screen, on purpose: a hash that shows up on a shared screen during an incident is a hash that has left the company.

The consequence is that the copy you took **restores no access at all**. After reinstallation, accounts and communities are set again, by hand. Decide what they will be **before** the window.

:::

## 3. Check that the records are already off the box

**BPA mode.** Allocation events go to the IPFIX collector while the box works, and what has already reached the collector is not affected. What dies is what exists only on the box's volume. If export is stopped or lagging, the gap between the collector and the box is what you will lose.

**Deterministic mode.** There is no allocation to export: the evidence is the algorithm plus the configuration that was in effect, and it is the trail that says which one it was. Check the trail and compare the summary at the top with the copy in your remote syslog:

```
show cgnat history verify
  7 entries checked, chain intact
  head  seq 7 sha256 4e98de83…81f4
```

If there is no remote copy of the trail, **stop here**. It cannot be rebuilt afterwards.

## 4. Install from the new medium

The procedure is that of [Appliance installation](/s/wiki-en/doc/appliance-installation-gliHrNahhB) and does not change. Three points that are different when the machine is not new:

* **The target disk is the same as before**, with everything on it, and confirming with the word `yes` wipes the entire disk.
* **The question about how many gigabytes go to the log volume is asked again.** Answer at least the same number as before: answering less leaves less room for the trail, for the exporter spill and, on a box that is the BNG, for the PPPoE session history, without anything warning you.
* **If the box had a records mirror on two disks**, the second disk is asked about again and wiped by the same `yes`.

## 5. Type the configuration back in

Log in with the password set during installation and type, in configuration mode, the configuration you took in step 2.

`commit` makes it take effect now; `save` makes it survive the next boot. They are different things and both are necessary: a box that received the configuration and did not save comes back empty at the first reboot.


:::warning
**Remote changes go with** `**commit confirmed**`**.** A freshly installed box is a box on which no one has yet checked which interface is which, and it is exactly where an address in the wrong place cuts off the access of whoever is typing.

:::

## 6. Set again what came out masked

The accounts and their passwords, and the SNMP communities. None of this came in the copy from step 2, and a box that routes without your NMS seeing it is a box no one will notice getting sick.

# See also

* [Taking the box to a new version](/s/wiki/doc/taking-the-box-to-a-new-version-spJOdnrvOD) — the page that brings this subject together
