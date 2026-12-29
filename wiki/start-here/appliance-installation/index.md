# Appliance installation

The ISO is an **installation medium**, not an appliance for direct use. It boots without any credential, runs the product for inspection, and offers a command that turns it into a machine with an owner.


:::info
**Where will the box run?** Before installing, follow the guide for your case, in short steps: [Physical server or virtual machine?](/s/wiki-en/doc/physical-server-or-virtual-machine-inJZcuqrp6) · [Installing on a physical server](/s/wiki-en/doc/installing-on-a-physical-server-UbNQDIex5u) · [Installing in a Proxmox VM](/s/wiki-en/doc/installing-in-a-proxmox-vm-4eY32LD4YN)

:::

The ISO is at <https://prismarouting.com.br/releases/>, in the version's folder, with the `sha256` next to it. Not every version ships an ISO: the ones that only ship the upgrade package are fixes applied on top of an already installed box. That is why the <https://prismarouting.com.br/releases/latest/> folder offers **two** things, each with its own `sha256`: the **newest ISO** (`prisma-routing-<version>.iso`), which is the one you write for a new machine, and the **newest upgrade package** (`prisma-routing-<version>-upgrade.tar.gz`), which is what you apply afterwards. After a fix-only version the two have different numbers, and that is expected: the ISO is from the last full version and the package is from the most recent fix.

For a new machine, download the ISO from `latest/` and verify it before writing it: `sha256sum -c prisma-routing-<version>.iso.sha256` has to answer `OK`. Once installed, take the box to the newest version from the VTY itself:

```
prisma> system upgrade
prisma> system upgrade <version>
```

Without a version, it only says which version the box runs and which is the newest published. With a version, it downloads the package from the public directory, refuses the package if it does not match the `sha256`, and applies it. The rest, including the `save` before the next reboot, is in [Taking the box to a new version](/s/wiki-en/doc/taking-the-box-to-a-new-version-spJOdnrvOD).

```mermaid
flowchart TD
    A["boot from the ISO"] --> B["installation medium VTY"]
    B --> C["type <code>install</code>"]
    C --> D["choose the disk<br/><i>lettered menu, largest first<br/>the boot disk never appears</i>"]
    D --> E["hostname · timezone · log volume<br/>mirror · management network · root password"]
    E --> F{"confirm with the word<br/><code>yes</code>"}
    F -->|"Enter or y do not count"| F
    F -->|yes| G["writes to disk"]
    G --> H["reboot without the medium"]
```


:::info
Not a single byte is written before **all** answers have been collected and are valid.

:::

## Installing

Boot from the ISO. The console drops straight into the VTY, right below the product name:

```
Prisma Routing VTY <version>
'?' for help, TAB to complete, 'configure' to edit, 'exit' to leave.

This is the installation medium: nothing here survives a reboot.
Type 'install' to install Prisma Routing onto a disk.

prisma> install
```

**Serial console or monitor, either one.** The GRUB menu appears on the video output and on the serial port (ttyS0, 115200 8N1), and every entry boots with `console=tty0 console=ttyS0,115200` - the same words the installed box receives. The self-test report and an unattended installation go out on the serial port; the monitor keeps showing the kernel messages and the VTY on tty1. Up to 0.152.x the medium had no `console=` at all, and a machine reached only over serial stayed silent until someone edited the GRUB line by hand.

**On a virtual machine, the hypervisor's agent is already installed.** Since 0.156.0 the medium installs `qemu-guest-agent`, because most boxes run as VMs on Proxmox or another KVM host: with the agent's channel enabled on the VM (`agent: 1` on Proxmox), the hypervisor can shut the box down through it, freeze the disk for a backup and show the box's addresses. The agent only starts when that channel exists, so nothing changes on a physical server. A box installed from an earlier medium and taken to the new version with `system upgrade` does **not** get it, because the upgrade package carries no system packages: install it with `apt-get install qemu-guest-agent` from an administrator's shell (`start shell`).

The `install` command exists in the VTY **only when the machine is running from the medium**. On an already installed appliance it is not in the command tree and the installer refuses to run — a command that overwrites the disk should not be one TAB away from `interface` on a production router.

## Choosing the disk

The disks appear in a lettered list, **largest first**, with size and model. The default (Enter) is the largest, because it is the disk someone put in the machine to hold the system — the 32 GB USB stick used for boot is not.

```
Disks on this machine:
  a) /dev/sdb         932G  WD Black 1TB   <- default, the largest
  b) /dev/sda          32G  KINGSTON SA400

Install onto which disk (letter, or a device path) [a]:
```

Two guarantees:

* **The medium the system booted from never appears in the list.** It is precisely the disk someone in a hurry picks, and overwriting it fails halfway, leaving both systems unusable.
* **A device path is still accepted.** Scripts have paths and people have habits.

The confirmation repeats the disk with size and model, and is answered with the word `yes`:

```
  About to ERASE /dev/sdb  932G WD Black 1TB
  Everything on it is lost. This cannot be undone.
  Type 'yes' to install:
```

An empty Enter is not an answer. Neither is `y`. **A disk cannot be destroyed by holding down the Enter key.**

The network and the records of the installation have their own page:

| Page | What it covers |
|------|----------------|
| [Installation: the management network](/s/wiki/doc/installation-the-management-network-tIZsub3Og8) | the management network and the old-medium warning |
| [Installation: records, two-disk mirror and unattended install](/s/wiki/doc/installation-records-two-disk-mirror-and-unattended-install-3edhsxpFB3) | the log volume, the mirror and installing without questions |

## Everything is asked before any write

| Question | Refused when |
|----------|--------------|
| Target disk | it is not a block device, or it is the medium the system booted from |
| Hostname | it contains characters a hostname cannot have |
| Timezone | there is no such zone in `/usr/share/zoneinfo` |
| Log volume gigabytes | not an integer, less than 1 GB, or would leave the system with less than 8 GB |
| Mirror disk | it is the target disk, the boot medium, a partition, or too small for the log volume |
| Management card | this machine has no card with that name |
| Management address | not `dhcp`, not `none` and not an address with a prefix between 1 and 32 |
| Gateway  | not an address, not in the address's subnet, or came together with `dhcp` |
| Root password | it is empty, or the two entries do not match |

Not a single byte is written to disk before all answers have been collected and are valid.

# How to check

After the first boot without the medium:

* the console shows the self-test report, **without any** `**[FAIL]**` **line**;
* among them, `binary API registered, so pools can be configured` — without it the box routes and answers, and no pool can be created;
* if you answered with a management card, a `managed on <card>` line with the address below it - that is how you reach the box without going back to the console; if you answered `none`, the `[info] no management network was asked for at install time` line;
* `the dataplane runs in a container on this box` and `backplane: 128.0.0.0/8 in VRF prisma-bp, out of the main table` — the installed box runs the dataplane, routing, the management plane (where the VTY lives) and the CGNAT records exporter in containers; the management plane talks to the system over an internal network on `128.0.0.0/8` that sits in its own routing table: real addresses in `128.x` remain reachable, by the box and by subscribers;
* `show version` answers with the version of Prisma Routing, the dataplane and routing;
* you can log in with the password set during installation.

Each version's medium is installed to disk and booted without the medium before being published: booting the live image proves it boots, not that it produces an appliance that works.


:::success
Self-test **without** `**[FAIL]**` and `show version` answering: the installation is valid. "Ready" alone is not enough: it is the binary API line that says a pool can be created. The next step is [Getting started](/s/wiki-en/doc/getting-started-WksYlCtcGd).

:::

# See also

* [Access, login and roles](/s/wiki-en/doc/access-login-and-roles-uVm2WUy5xB) — where you land when you log in, and who can do what
* [Sizing and requirements](/s/wiki-en/doc/sizing-and-requirements-IHPnUSMSom) — the machine and the disk before installing
* [Taking the box to a new version](/s/wiki-en/doc/taking-the-box-to-a-new-version-spJOdnrvOD) — after it is installed
