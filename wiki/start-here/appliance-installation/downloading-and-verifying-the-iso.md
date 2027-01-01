# Downloading and verifying the ISO

This page says where to download the ISO, which file to use for a new machine and which one to use to upgrade a box that is already installed.

# ISO or upgrade package

The ISO is at <https://prismarouting.com.br/releases/>, in the version's folder, with the `sha256` next to it. Not every version ships an ISO: the ones that only ship the upgrade package are fixes you apply on top of a box that is already installed.

That is why the <https://prismarouting.com.br/releases/latest/> folder offers **two** things, each with its own `sha256`:

| File | What for |
|------|----------|
| The **newest ISO** (`prisma-routing-<version>.iso`) | The one you write for a new machine |
| The **newest upgrade package** (`prisma-routing-<version>-upgrade.tar.gz`) | The one you apply afterwards |

After a fix-only version, the two have different numbers, and that is expected. The ISO is from the last full version and the package is from the most recent fix.

# For a new machine


1. Download the ISO from `latest/`.
2. Verify it before writing it: `sha256sum -c prisma-routing-<version>.iso.sha256` has to answer `OK`.
3. Write it and install.

# Once installed

Take the box to the newest version from the VTY itself:

```
prisma> system upgrade
prisma> system upgrade <version>
```

* Without a version, it only says which version the box runs and which is the newest published.
* With a version, it downloads the package from the public directory, refuses the package if it does not match the `sha256`, and applies it.

The rest, including the `save` before the next reboot, is in [Taking the box to a new version](/s/wiki-en/doc/taking-the-box-to-a-new-version-spJOdnrvOD).

# Next step

[The install command and choosing the disk](/s/wiki-en/doc/the-install-command-and-choosing-the-disk-NcHddUZLmE)
