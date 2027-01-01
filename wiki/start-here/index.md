# Start here

This page takes you from zero to a CGNAT translating traffic, in three steps. If this is your first time with the product, follow them in order. If you already know what you want, the second table takes you straight to the subject.


:::info
**In short:** size the machine, install the ISO and configure. Each step has its own page.

:::

# The three steps

| Step | Page | What it answers |
|------|------|-----------------|
| 1\. Size | [How much machine and how many IPs do I need?](/s/wiki-en/doc/how-much-machine-and-how-many-ips-do-i-need-mrhkywJ3gv) | The minimum machine, how many public addresses and how much log, on one screen |
| 2\. Install | [Appliance installation](/s/wiki-en/doc/appliance-installation-gliHrNahhB) · guides for a [physical server](/s/wiki-en/doc/installing-on-a-physical-server-UbNQDIex5u) and a [Proxmox VM](/s/wiki-en/doc/installing-in-a-proxmox-vm-4eY32LD4YN) | How the ISO installs, what it asks and how to automate it |
| 3\. Configure | [Getting started](/s/wiki-en/doc/getting-started-WksYlCtcGd), then [Configure the CGNAT step by step](/s/wiki-en/doc/configure-cgnat-step-by-step-jU9hEJYMch) | From the ISO to the prompt, and from the prompt to the first translated subscriber, with the screen the box shows at each step |

Prefer to start from a ready-made configuration? The [Configuration examples](/s/wiki-en/doc/configuration-examples-K187YQC88i) bring each scenario complete, to copy and adjust.

Will you have PPPoE subscribers on the box itself? Follow [Bring PPPoE subscribers online, step by step](/s/wiki-en/doc/bring-pppoe-subscribers-online-step-by-step-c0J39qphvJ): from the access port to the first subscriber authenticated on RADIUS (the server that checks username and password).


:::info
**Before installing, decide whether the box will be administered over the network.** A new box is configured on the console. The dataplane (the part that forwards packets) keeps every card the box has.

If you will reach the box by `ssh` after the first reboot, tell the installer which card is the management card. It is the only one the dataplane does not take for itself. On a single-card box, the dataplane keeps that card anyway, and the management address goes with it.

:::

# When you need to go deeper

| Page | What it answers |
|------|-----------------|
| [Sizing and requirements](/s/wiki-en/doc/sizing-and-requirements-IHPnUSMSom) | Cores, memory, buffers and the detail of each calculation |
| [Running Prisma Routing in a virtual machine](/s/wiki-en/doc/running-prisma-routing-in-a-virtual-machine-B5aywLiukm) | Memory, CPU, virtio cards, 1 GB pages, the QEMU agent, shutting down from the VTY and what a measurement on a VM measures |
| [The dataplane card](/s/wiki-en/doc/the-dataplane-card-which-one-the-box-claims-and-how-to-choose-83iOHg5ZqD) | Which card the box takes on its own and how to choose another |
| [Access, login and roles](/s/wiki-en/doc/access-login-and-roles-uVm2WUy5xB) | Where you land when you log in, and who can change what |

# See also

* [Everyday recipes](/s/wiki-en/doc/day-to-day-recipes-KCc5cOuBip): once it is up
* [Taking the box to a new version](/s/wiki-en/doc/taking-the-box-to-a-new-version-spJOdnrvOD): `system upgrade`, and what to do before the next reboot
* [Deterministic and BPA: concepts and mapping](/s/wiki-en/doc/deterministic-and-bpa-concepts-and-mapping-NMOHVImQiU): why the mapping is a calculation and not a table
