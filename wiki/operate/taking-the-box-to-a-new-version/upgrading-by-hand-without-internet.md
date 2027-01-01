# Upgrading by hand, without internet

This page gives the same process as `system upgrade`, done by hand, for a box that does not reach the internet or to go back a version.


:::info
**In short:** note the version, download the package and the `sha256`, check it, extract it and run `sudo sh upgrade`. If the platform does not match, nothing is written. Your configuration is not touched (with one exception for the MTU, when moving to 0.152.1).

:::

# Step by step

## 1. Note the running version

```
prisma> show version
```

Keep the whole output in the change ticket. It says where the box came from, and it is what you compare against at the end.

## 2. Download the new version's package

Each version has its own folder at <https://prismarouting.com.br/releases/>, with the package and its `sha256` side by side. On the box itself, replacing `<version>` with the number:

```
curl -fO https://prismarouting.com.br/releases/<version>/prisma-routing-<version>-upgrade.tar.gz
curl -fO https://prismarouting.com.br/releases/<version>/prisma-routing-<version>-upgrade.tar.gz.sha256
sha256sum -c prisma-routing-<version>-upgrade.tar.gz.sha256
```

Only continue if the last line ends in `OK`. Any other answer means the file that arrived is not the one that was published. Download it again and do not run the package.

About the releases folder:

* The `latest/` folder always offers the newest upgrade package and, next to it, the newest ISO, each with its `sha256`.
* The installation medium exists only for full versions. A version that changes only the third number publishes only the upgrade package, and then the ISO in `latest/` is that of the latest full version.
* That is what the numbers mean: a version that changes only the third number changes only what the package carries. The kernel, VPP (the dataplane engine), FRR (routing) and the medium itself change only in a version that changes the first or the second number.
* The folder has every version that still knows how to upgrade a box, from 0.79.0, the first with the current name. For versions 0.79.0 to 0.82.0, the `sha256` was computed when the file was copied there, because those versions were published without it.

## 3. Extract and run

```
tar xzf prisma-routing-<version>-upgrade.tar.gz
cd prisma-routing-<version>-upgrade
sudo sh upgrade
```

The package checks the box's platform, replaces the product files and says, file by file, what it wrote. If the platform does not match, it stops right there and **nothing was written**: the box remains exactly what it was before the command.

## 4. Save

Run `save` before any restart (see the warning in [Taking the box to a new version](/s/wiki-en/doc/taking-the-box-to-a-new-version-spJOdnrvOD)).

## 5. Choose when to restart the dataplane

See [Restarting the dataplane and reading show version](/s/wiki-en/doc/restarting-the-dataplane-and-reading-show-version-fPbJnV7FR8).

# What the package touches and what it does not


:::info
**The configuration is not touched.** `/etc/prisma-routing/prisma-routing.conf`, the rollback revisions and the tuning settings you edited stay where they were. The package rewrites the product's files, not yours.

:::

## The exception: the MTU, when moving to 0.152.1

The **MTU** is the largest packet size an interface accepts. Up to 0.152.1, an interface without `mtu` came up at 9000; from then on it comes up at 1500. For the box to stay as it was, the package does this once, when moving to 0.152.1 from an earlier version:

* writes `mtu 9000` on every interface in the saved configuration that had no `mtu` (and in the rollback revisions, keeping their dates);
* says which ones in the output, in the `==> interface MTUs` block;
* records in `show log` the line "interfaces with no mtu pinned at 9000, the default before 0.152.1: ..." with the list;
* leaves `/etc/prisma-routing/mtu-9000-kept`: with this file, the card keeps accepting frames of up to 9000, as before.

A `no mtu` of yours after that is respected and does not come back: the interface goes to 1500.

# Next step

[Restarting the dataplane and reading show version](/s/wiki-en/doc/restarting-the-dataplane-and-reading-show-version-fPbJnV7FR8)
