# Appliance installation

This page explains how the ISO installs Prisma Routing on a disk, what it asks and how to automate it. The ISO is an **installation medium**, not an appliance for direct use: it boots without any credential, runs the product for inspection, and offers a command that turns it into a machine with an owner.


:::info
**Where will the box run?** Before installing, follow the guide for your case, in short steps: [Physical server or virtual machine?](/s/wiki-en/doc/physical-server-or-virtual-machine-inJZcuqrp6) · [Installing on a physical server](/s/wiki-en/doc/installing-on-a-physical-server-UbNQDIex5u) · [Installing in a Proxmox VM](/s/wiki-en/doc/installing-in-a-proxmox-vm-4eY32LD4YN)

:::


:::info
**In short:** download the ISO from `latest/` and verify the `sha256`, boot from it, type `install`, answer the questions and confirm with the word `yes`. Not a single byte is written before **all** answers have been collected and are valid.

:::

# Roadmap

| Page | What it answers |
|------|-----------------|
| [Downloading and verifying the ISO](/s/wiki-en/doc/downloading-and-verifying-the-iso-TWeeqdM7Yo) | Where the ISO is, the difference between the ISO and the upgrade package, and how to verify it |
| [The install command and choosing the disk](/s/wiki-en/doc/the-install-command-and-choosing-the-disk-NcHddUZLmE) | Booting from the medium, the console, the disk list and the confirmation |
| [What the installer asks](/s/wiki-en/doc/what-the-installer-asks-stqWke6Vsi) | Each question, and when the answer is refused |
| [Installation: the management network](/s/wiki-en/doc/installation-the-management-network-tIZsub3Og8) | The management network and the old-medium warning |
| [Installation: records, two-disk mirror and unattended install](/s/wiki-en/doc/installation-records-two-disk-mirror-and-unattended-install-3edhsxpFB3) | The log volume, the mirror and installing without questions |
| [Checking the first boot](/s/wiki-en/doc/checking-the-first-boot-odQXVF2MKp) | The self-test lines that say the installation is valid |

# How to know it worked

After the first boot without the medium, the self-test shows no `[FAIL]` line, shows `binary API registered, so pools can be configured`, and `show version` answers. The details of each line are in [Checking the first boot](/s/wiki-en/doc/checking-the-first-boot-odQXVF2MKp).

# See also

* [Access, login and roles](/s/wiki-en/doc/access-login-and-roles-uVm2WUy5xB): where you land when you log in, and who can do what
* [Sizing and requirements](/s/wiki-en/doc/sizing-and-requirements-IHPnUSMSom): the machine and the disk before installing
* [Taking the box to a new version](/s/wiki-en/doc/taking-the-box-to-a-new-version-spJOdnrvOD): after it is installed
