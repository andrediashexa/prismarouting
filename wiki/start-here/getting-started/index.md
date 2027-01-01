# Getting started

This page takes you from the ISO to the box's prompt, in four stages. The CGNAT configuration, with the screen of each step, is on the [next page](/s/wiki-en/doc/configure-cgnat-step-by-step-jU9hEJYMch).


:::info
**In short:** decide two things, install from the ISO with `install`, enter the VTY (the box's command line) and move on to the CGNAT configuration.

:::

# 1. Before you start, decide two things

**Whether any card has to stay with Linux.** The dataplane is the part of the box that forwards packets. On a box with several cards, it keeps all of them except the one recorded as the management network at installation.

* Do you want to keep another card (management VLAN, backup path, storage)? Use `interface <subscriber-card>` under `system` > `dataplane`. This makes the box claim that card and only that one.
* On a single-card box there is nothing to decide: the card goes to the dataplane and the address goes with it.

**Deterministic or dynamic.**

* **Do you have a public address for all subscribers at the same time?** Use `mode deterministic`: zero allocation log, the proof is the configuration.
* **You don't?** Use `mode bpa`: oversubscription is possible, with one IPFIX record (allocation log) per block.

Quick math for deterministic: `subscribers × block-size ÷ 64512` = how many public addresses you need. 200 thousand subscribers with blocks of 512 come to about 1,588 addresses, a `/21`.

# 2. Install

Boot from the ISO and type `install`. It asks for disk, hostname, time zone, log volume size, management network and root password **before** writing a single byte. The boot disk never appears in the list of targets. The details, and the unattended installation, are in [Appliance installation](/s/wiki-en/doc/appliance-installation-gliHrNahhB).

# 3. Enter the VTY

Console or SSH land directly in the VTY:

```
prisma>
```

The prompt carries the box's name. `prisma>` is the prompt of a box that kept the installation's default name, `prisma-routing`. A box installed with another hostname, or renamed with `hostname <name>`, shows `<name>>` and, in configuration mode, `<name># [edit ...]`. The screens in this wiki use `prisma>`.


:::info
**On the first boot the console stays quiet for a while, and that is on purpose.** The box only offers the login after the dataplane has come up. See why, and what applies from the first command, in [First contact with the VTY](/s/wiki-en/doc/first-contact-with-the-vty-DyXRqvPDIM).

:::

# 4. Configure the CGNAT

From here on it is [Configure the CGNAT step by step](/s/wiki-en/doc/configure-cgnat-step-by-step-jU9hEJYMch): the cards, the address of each port, the pool, the `commit` and the `save`, each with the screen the box shows and how to check before moving on.

A freshly installed box already forwards, and chooses the dataplane card on its own. If it has more than one card, or you need to keep one for Linux, first read [The dataplane card](/s/wiki-en/doc/the-dataplane-card-which-one-the-box-claims-and-how-to-choose-83iOHg5ZqD).

## What about routing?

It is configured in the same VTY, in the same session and with the same `commit`:

* static routes under `router static`;
* BGP under `router bgp`;
* routing policy under `policy-options`.

The minimum for the CGNAT to work (the default route and the pool announcement) is in [Configure the CGNAT step by step](/s/wiki-en/doc/configure-cgnat-step-by-step-jU9hEJYMch). Full BGP is in [BGP configuration](/s/wiki-en/doc/bgp-configuration-ykey7SaE44).


:::warning
**Watch the MTU** (the largest packet the interface accepts). An interface with no `mtu`, and its pair on Linux, start at 1500, the box's default since 0.152.1 (on a card that does not reach 1500, at the card's maximum). A neighbor on another MTU leaves the OSPF adjacency stuck in Exchange, with no error message. Adjust it with `mtu` inside the `interface` block. On a box installed before 0.152.1 the interfaces stay at 9000: the upgrade wrote `mtu 9000` into them.

:::

# How to know it worked

* The VTY prompt appears and the box's name is the one you installed.
* `show hardware` shows the cards the dataplane claimed, and the management card is not among them.
* You know which of the two decisions above applies to your case. The rest is on the next page.

# See also

* [Configure the CGNAT step by step](/s/wiki-en/doc/configure-cgnat-step-by-step-jU9hEJYMch): the configuration, with the screen of each step
* [How much machine and how many IPs do I need?](/s/wiki-en/doc/how-much-machine-and-how-many-ips-do-i-need-mrhkywJ3gv): the quick math
* [Day-to-day recipes](/s/wiki-en/doc/day-to-day-recipes-KCc5cOuBip): the tasks that come after the box is up
* [Pool configuration](/s/wiki-en/doc/pool-configuration-wkJ1DcmG2Y): every pool field, one by one
* [Operations and troubleshooting](/s/wiki-en/doc/operations-and-troubleshooting-kql3GmIqmX): when something does not work
