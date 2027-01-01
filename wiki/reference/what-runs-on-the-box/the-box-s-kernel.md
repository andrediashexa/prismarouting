# The box's kernel

This page says where the box's kernel comes from, what was left out of it and how it reaches an installed box.


:::info
**In short:** it is the Debian 12 kernel, rebuilt by Prisma Routing without the modules a router does not use. It only changes with a **new installation**: `system upgrade` does not bring a kernel.

:::

# What it is

The box's kernel is **Debian's, rebuilt by Prisma Routing**: the same source code, with Debian's patches and configuration. The name changes and the modules a router does not use are left out.

|     |     |
|-----|-----|
| Base | Debian 12's `linux` source package (6.1.190 in the current release) |
| How it shows up | `uname -r` ends in `-prisma` |
| What is left out | Sound, Wi-Fi, Bluetooth, NFC, video and TV capture, joysticks, graphics tablets, touchscreens, amateur radio, CAN, 802.15.4, cellular modems, FireWire, industrial sensors, dedicated AMD and NVIDIA graphics cards, and the drivers in experimental stage |
| What **always** stays | Every network card, storage, virtio, vfio, uio, InfiniBand/RDMA and hypervisor driver. The kernel is not built if any of those modules that Debian ships is missing |

# Reading the version

In a system shell:

```
uname -r
```

The answer is the kernel version followed by `-prisma`, for example `6.1.190-prisma`.

# How the kernel is updated


:::info
**A new kernel only arrives with a new installation.** The upgrade package (`system upgrade`) does not bring a kernel: the upgraded box keeps the kernel of the media it was installed from.

:::

* Security fixes for the Debian kernel arrive when a new media brings them.
* The release of a version is itself refused if its kernel has already been superseded by Debian.
* `apt` does not bring Debian's kernel back alongside this one.

# See also

* [What runs on the box](/s/wiki-en/doc/what-runs-on-the-box-8brQyqcFen) — the overview
* [Appliance installation](/s/wiki-en/doc/appliance-installation-gliHrNahhB) — the media that brings the kernel
* [Taking the box to a new version](/s/wiki-en/doc/taking-the-box-to-a-new-version-spJOdnrvOD) — what the upgrade package brings and what it does not
