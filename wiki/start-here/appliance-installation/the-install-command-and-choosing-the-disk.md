# The install command and choosing the disk

This page shows booting from the medium, the `install` command, and how the installer protects you from erasing the wrong disk.

# 1. Boot from the ISO

The console lands straight in the VTY (the box's command line), right below the product name:

```
Prisma Routing VTY <version>
'?' for help, TAB to complete, 'configure' to edit, 'exit' to leave.

This is the installation medium: nothing here survives a reboot.
Type 'install' to install Prisma Routing onto a disk.

prisma> install
```

**Serial console or monitor, either one.** The GRUB menu appears on the video output and on the serial port (ttyS0, 115200 8N1). Every entry boots with `console=tty0 console=ttyS0,115200`, the same words the installed box receives.

* The self-test report and an unattended installation go out on the serial port.
* The monitor keeps showing the kernel messages and the VTY on tty1.
* Up to 0.152.x the medium had no `console=` at all, and a machine reached only over serial stayed silent until someone edited the GRUB line by hand.


:::info
**On a virtual machine, the hypervisor's agent is already installed.** Since 0.156.0 the medium installs `qemu-guest-agent`, because most boxes run as VMs on Proxmox or another KVM host. With the agent's channel enabled on the VM (`agent: 1` on Proxmox), the hypervisor can shut the box down through it, freeze the disk for a backup and show the box's addresses. The agent only starts when that channel exists, so nothing changes on a physical server.

A box installed from an earlier medium and taken to the new version with `system upgrade` does **not** get it, because the upgrade package carries no system packages. Install it with `apt-get install qemu-guest-agent` from an administrator's shell (`start shell`).

:::

The `install` command exists in the VTY **only when the machine is running from the medium**. On an appliance that is already installed, it is not in the command tree and the installer refuses to run. A command that overwrites the disk should not be one TAB away from `interface` on a production router.

# 2. Choose the disk

The disks appear in a list with letters, **largest first**, with size and model. The default (Enter) is the largest, because that is the disk someone put in the machine to hold the system. The 32 GB USB stick used to boot is not.

```
Disks on this machine:
  a) /dev/sdb         932G  WD Black 1TB   <- default, the largest
  b) /dev/sda          32G  KINGSTON SA400

Install onto which disk (letter, or a device path) [a]:
```

Two guarantees:

* **The medium the system booted from never appears in the list.** It is exactly the disk someone in a hurry picks, and overwriting it fails halfway, leaving both systems unusable.
* **A device path is still accepted.** Scripts have paths, and people have habits.

# 3. Answer the questions

The installer asks for hostname, timezone, log volume, mirror, management network and root password. Each one is in [What the installer asks](/s/wiki-en/doc/what-the-installer-asks-stqWke6Vsi).

# 4. Confirm with `yes`

The confirmation repeats the disk with its size and model, and you answer it with the word `yes`:

```
  About to ERASE /dev/sdb  932G WD Black 1TB
  Everything on it is lost. This cannot be undone.
  Type 'yes' to install:
```


:::warning
An empty Enter is not an answer. Neither is `y`. **A disk cannot be destroyed by holding down the Enter key.**

:::

After the installer writes to the disk, reboot the machine without the medium.

# Next step

[What the installer asks](/s/wiki-en/doc/what-the-installer-asks-stqWke6Vsi)
