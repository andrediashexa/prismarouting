# Start here

From zero to a CGNAT translating traffic, in three steps. If this is your first time with the product, follow them in order; if you already know what you want, the second table takes you straight to the subject.

| Step | Page | Answers |
|------|------|---------|
| 1\. Size | [How much machine and how many IPs do I need](/s/wiki/doc/how-much-machine-and-how-many-ips-do-i-need-mrhkywJ3gv) | The minimum machine, how many public addresses and how much log, on one screen |
| 2\. Install | [Appliance installation](/s/wiki/doc/appliance-installation-gliHrNahhB) · guides for a [physical server](/s/wiki-en/doc/installing-on-a-physical-server-UbNQDIex5u) and a [Proxmox VM](/s/wiki-en/doc/installing-in-a-proxmox-vm-4eY32LD4YN) | How the ISO installs, what it asks and how to automate it |
| 3\. Configure | [Getting started](/s/wiki/doc/getting-started-WksYlCtcGd), then [Configure the CGNAT step by step](/s/wiki/doc/configure-cgnat-step-by-step-jU9hEJYMch) | From the ISO to the prompt, and from the prompt to the first translated subscriber, with the screen the box shows at each step |

Prefer to start from a ready-made configuration? The [Configuration examples](/s/wiki/doc/configuration-examples-K187YQC88i) bring each scenario complete, to copy and adjust.

With PPPoE subscribers on the box itself: [Bring PPPoE subscribers online, step by step](/s/wiki/doc/bring-pppoe-subscribers-online-step-by-step-c0J39qphvJ), from the access port to the first subscriber authenticated on RADIUS.

## When you need to go deeper

| Page | Answers |
|------|---------|
| [Sizing and requirements](/s/wiki/doc/sizing-and-requirements-IHPnUSMSom) | Cores, memory, buffers and the detail of each calculation |
| [Running Prisma Routing in a virtual machine](/s/wiki/doc/running-prisma-routing-in-a-virtual-machine-B5aywLiukm) | Memory, CPU, virtio cards, 1 GB pages, the QEMU agent, shutting down from the VTY and what a measurement on a VM measures |
| [The dataplane card](/s/wiki/doc/the-dataplane-card-which-one-the-box-claims-and-how-to-choose-83iOHg5ZqD) | Which card the box takes on its own and how to choose another |
| [Access, login and roles](/s/wiki/doc/access-login-and-roles-uVm2WUy5xB) | Where you land on login, and who can change what |


:::info
**Before installing, decide whether the box will be administered over the network.** A new box is configured on the console, and the dataplane keeps every card the box has. If it needs to be reached by `ssh` after the first reboot, answer the management card at installation: it is the only one the dataplane does not claim. A single-card box hands that card to the dataplane anyway, and the management address goes with it.

:::

# See also

* [Everyday recipes](/s/wiki/doc/day-to-day-recipes-KCc5cOuBip) — once it is up
* [Taking the box to a new version](/s/wiki/doc/taking-the-box-to-a-new-version-spJOdnrvOD) — `system upgrade`, and what to do before the next reboot
* [Deterministic and BPA — concepts and mapping](/s/wiki/doc/deterministic-and-bpa-concepts-and-mapping-NMOHVImQiU) — why the mapping is a calculation and not a table
