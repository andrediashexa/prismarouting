# Getting started

From the ISO to the first translated subscriber, in four stages. This page takes you to the box's prompt; the CGNAT configuration, with the screen of each step, is the [next page](/s/wiki/doc/configure-cgnat-step-by-step-jU9hEJYMch).

```mermaid
flowchart LR
    A["1. Decide<br/>deterministic or dynamic"] --> B["2. Install from the ISO"]
    B --> C["3. Enter the VTY"]
    C --> D["4. Configure the CGNAT<br/>step by step"]
```

## 1. Before you start, decide two things

**1. Whether any card has to stay with Linux.** On a box with several cards, the dataplane keeps all of them except the one recorded as the management network at installation. If you want to keep another — management VLAN, backup path, storage —, it is `interface <subscriber-card>` under `system` > `dataplane`, which makes the box claim that one and only that one. On a single-card box there is nothing to decide: it goes to the dataplane and the address goes with it.

**2. Deterministic or dynamic.**

```mermaid
flowchart TD
    Q{"Do you have a public address for<br/>ALL subscribers at the same time?"}
    Q -->|Yes| DET["mode deterministic<br/>zero allocation log<br/>the proof is the configuration"]
    Q -->|No| DIN["mode bpa<br/>oversubscription possible<br/>one IPFIX record per block"]
```

Quick math for deterministic: `subscribers × block-size ÷ 64512` = how many public addresses you need. 200 thousand subscribers with blocks of 512 come to about 1,588 addresses — a `/21`.

## 2. Install

Boot from the ISO and type `install`. It asks for disk, hostname, time zone, log volume size, management network and root password **before** writing a single byte, and the boot disk never appears in the list of targets. The details, and the unattended installation, are in [Appliance installation](/s/wiki/doc/appliance-installation-gliHrNahhB).

## 3. Log in

Console or SSH land directly in the VTY:

```
prisma>
```

The prompt carries the box's name: `prisma>` is that of a box that kept the installation's default name, `prisma-routing`. A box installed with another hostname, or renamed with `hostname <name>`, shows `<name>>` and, in configuration mode, `<name># [edit ...]`. The screens in this wiki use `prisma>`.

Three things that matter from the first command:

| What | How it works |
|------|--------------|
| Long output | every `show` larger than the screen stops at `--More--`: space shows the next screen, Enter the next line, `q` or Ctrl-C stop the output and not the session. `\| no-more` at the end of the command shows everything at once |
| Ctrl-C | erases the line being typed, or interrupts the running command, and returns to the prompt. It does not end the session. During `commit`, `rollback` and loading a configuration it is ignored |
| Shell | `start shell` opens a shell on the system, and `exit` returns to the VTY. Only for `root` and `prisma-admin` accounts — see [Access, login and roles](/s/wiki/doc/access-login-and-roles-uVm2WUy5xB) |

The VTY runs in a container of its own, the management plane, with your account and your role. This changes nothing about what you type; it is explained on the access page.


:::info
**On the first boot the console stays quiet for a while, and that is on purpose.** The box only offers the login prompt after the dataplane has come up. If VPP is slow, the prompt is slow with it — the box has not hung, it is waiting.

The reason is practical: a VTY opened before the dataplane answers cannot read the box's configuration, and a `configure` typed there would build an incomplete candidate. Meanwhile, the self-test writes the boot report on the same console; the prompt appears after it, whole.

If you still get in at a moment when the dataplane has not yet answered, `configure` refuses and says so, instead of letting you work on top of an empty reading.

:::

## 4. Configure the CGNAT

From here on it is [Configure the CGNAT step by step](/s/wiki/doc/configure-cgnat-step-by-step-jU9hEJYMch): the cards, the address of each port, the pool, the `commit` and the `save`, each with the screen the box shows and how to check before moving on.

A freshly installed box already forwards, and chooses the dataplane card on its own. If it has more than one card, or you need to keep one for Linux, first read [The dataplane card](/s/wiki/doc/the-dataplane-card-which-one-the-box-claims-and-how-to-choose-83iOHg5ZqD).

## What about routing?

It is configured in the same VTY, in the same session and with the same `commit`: static routes under `router static`, BGP under `router bgp`, and routing policy under `policy-options`. The minimum for the CGNAT to work — the default route and the pool announcement — is in [Configure the CGNAT step by step](/s/wiki/doc/configure-cgnat-step-by-step-jU9hEJYMch); full BGP is in [BGP configuration](/s/wiki/doc/bgp-configuration-ykey7SaE44).


:::warning
**Watch the MTU.** An interface with no `mtu`, and its pair on Linux, start at 1500, the box's default since 0.152.1 (on a card that does not reach 1500, at the card's maximum). A neighbor on another MTU leaves the OSPF adjacency stuck in Exchange, with no error message. Adjust with `mtu` inside the `interface` block. On a box installed before 0.152.1 the interfaces stay at 9000: the upgrade wrote `mtu 9000` into them.

:::

# How to check

* The VTY prompt appears and the box's name is the one you installed.
* `show hardware` shows the cards the dataplane claimed, and the management one is not among them.
* You know which of the two decisions above applies to your case: the rest is the next page.

# See also

* [Configure the CGNAT step by step](/s/wiki/doc/configure-cgnat-step-by-step-jU9hEJYMch) — the configuration, with the screen of each step
* [How much machine and how many IPs do I need](/s/wiki/doc/how-much-machine-and-how-many-ips-do-i-need-mrhkywJ3gv) — the quick math
* [Everyday recipes](/s/wiki/doc/day-to-day-recipes-KCc5cOuBip) — the tasks that come after it is up
* [Pool configuration](/s/wiki/doc/pool-configuration-wkJ1DcmG2Y) — every pool field, field by field
* [Operation and diagnostics](/s/wiki/doc/operations-and-troubleshooting-kql3GmIqmX) — when something does not work
