# Coming from HexaRouting: accounts and the records volume

This page is for anyone with a box running **HexaRouting**, the product's previous name. It explains why the Prisma Routing package refuses that box and what extra to do during the reinstallation so you lose neither accounts nor the year of record retention.


:::info
**In short:** nothing migrates on its own. The path is [reinstallation from the medium](/s/wiki-en/doc/reinstalling-from-the-medium-CryhmX3lKx). Before the `yes`: note the accounts and roles, and note the UUID of the records disk, so you can mount it on the new path afterwards.

:::

# The package refuses, and why

The product changed its name. **No box running HexaRouting accepts the Prisma Routing upgrade package**. It refuses before writing anything, saying this:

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

**The path is reinstallation from the medium**, with the steps in [Reinstalling from the medium](/s/wiki-en/doc/reinstalling-from-the-medium-CryhmX3lKx). There are two extra things, and both come before typing `yes`.

# 1. Note the product accounts

An account created by the old version has `/usr/bin/hexash` recorded as its shell in `/etc/passwd`, and that file does not exist on the new box. Reinstallation already wipes the accounts; what matters is the list.

**Note who has an account and in which role before wiping the disk**, because that list cannot be recovered from anywhere afterwards.

# 2. Keep the records volume

`/var/log/hexarouting` is a separate filesystem, with the configuration trail and the exporter spill. Reinstallation **does not wipe it**, as long as its disk is left out of the installation. But the new box looks in `/var/log/prisma-routing`, and will not look in the old path.

The procedure is the operator's: a program that renamed mount points under a retention obligation would be a data migration done by someone who is not watching.


1. **Before reinstalling, note which disk holds the records and how it is mounted:**

   ```
   # findmnt -no SOURCE /var/log/hexarouting
   /dev/sdb1
   # blkid /dev/sdb1
   /dev/sdb1: UUID="...." TYPE="ext4"
   ```

   Note the **UUID**, not `/dev/sdb1`: disk names change from boot to boot, and the UUID does not.
2. **Install the new version pointing the installation only at the system disk.** The installer asks which disk to install on; the records disk is not that one. If the machine has a records mirror, both mirror disks are left out.
3. **On the new box, mount the old volume at the new path.** The new box has already created `/var/log/prisma-routing` on the system disk; mount the old volume over it:

   ```
   prisma> start shell
   # mkdir -p /var/log/prisma-routing
   # mount UUID=<the noted uuid> /var/log/prisma-routing
   # ls /var/log/prisma-routing
   ```

   The `ls` must show the files from the old volume: `config-history.log`, which is the configuration trail, and, if the exporter still owed records to a collector, its spill files.
4. **Make this permanent, or the next boot comes back without the records:**

   ```
   # echo "UUID=<the noted uuid>  /var/log/prisma-routing  ext4  defaults  0 2" >> /etc/fstab
   # systemctl daemon-reload
   # mount -a
   ```
5. **Check in the next boot's self-test** (see below).

The record files themselves do not change format: what was written remains readable, and the year of retention that was already running keeps running.

# How to know it worked

In the next boot's self-test, the records line must say the volume is a **separate filesystem**.


:::warning
If it says the records are on the system disk, the `mount` did not take, and what is being written there goes away with the next reinstallation.

:::

# See also

* [Reinstalling from the medium](/s/wiki-en/doc/reinstalling-from-the-medium-CryhmX3lKx) — the reinstallation steps
* [Access, login and roles](/s/wiki-en/doc/access-login-and-roles-uVm2WUy5xB) — recreating the accounts
