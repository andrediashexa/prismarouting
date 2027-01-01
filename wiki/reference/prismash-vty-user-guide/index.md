# prismash VTY — user guide

`prismash` is the command line (VTY) of Prisma Routing. This page shows how it is organized and takes you to the page for each group of commands.


:::info
**In short:** the same VTY configures CGNAT **and** routing. You edit a working copy (the **candidate**), review it, and only then apply it with `commit`. To make the configuration survive a reboot, write it with `save`.

:::

# How the VTY is organized

It uses the candidate configuration model, Juniper style. The **candidate** is a draft: everything you type in configuration mode goes to it, not to the equipment.

The diagram shows the two modes and the main blocks. Note that each block is a level inside configuration mode: you enter it by typing its name and go back up with `exit`.

```mermaid
%%{init: {"theme": "base", "themeVariables": {"fontSize": "15px", "primaryColor": "#FFFFFF", "primaryBorderColor": "#B9C8BE", "primaryTextColor": "#14211A", "lineColor": "#6F8277", "edgeLabelBackground": "#FFFFFF", "clusterBkg": "#F5F8F6", "clusterBorder": "#D5E0D8", "actorBkg": "#FFFFFF", "actorBorder": "#B9C8BE", "noteBkgColor": "#FFF6DF", "noteBorderColor": "#E5B84A", "signalColor": "#4F6157", "signalTextColor": "#14211A", "sequenceNumberColor": "#FFFFFF"}, "flowchart": {"curve": "basis", "padding": 14, "nodeSpacing": 36, "rankSpacing": 70}}}%%
flowchart LR
    O(["<b>Operational mode</b><br/><small>prisma&gt;</small>"])
    G(["<b>Configuration mode</b><br/><small>[edit]</small>"])
    subgraph blocos["Blocks (exit goes up)"]
        N["NAT<br/><small>nat, then cgnat or nat64,<br/>then pool NAME</small>"]
        I["Interface<br/><small>interface NAME</small>"]
        R["Routing<br/><small>router static, router bgp, ospf...</small>"]
        S["System<br/><small>system, then dataplane,<br/>cpu, memory, hardware...</small>"]
        X["Other blocks<br/><small>policy-options, user, snmp-user,<br/>pppoe, aaa</small>"]
    end
    O -- "configure enters;<br/>exit at the top returns" --> G
    G -- "nat" --> N
    G -- "interface" --> I
    G -- "router" --> R
    G -- "system" --> S
    G -- "and others" --> X
    classDef prisma fill:#2FB52F,stroke:#1E8F1E,color:#FFFFFF
    classDef ext fill:#FFF6DF,stroke:#E5B84A,color:#3A2A05
    class O,G prisma
```

The full table of modes and prompts, and how to move between them, is in [VTY modes and prompts](/s/wiki-en/doc/vty-modes-and-prompts-hycq8xtIVt).

# The work cycle

Every change follows this path:

```
configure                    enters configuration
  ... edits ...              change the candidate, not the machine
show configuration compare   what would change
commit check                 validates without applying
commit                       applies
exit                         returns to operational
save                         writes to disk to survive the boot
```

**Nothing you edit reaches the equipment before** `**commit**`**.** Editing is safe; applying is the deliberate step.


:::warning
`**commit**` **does not write to disk:** `**save**` **does.** A configuration applied with `commit` and not saved disappears on the next boot. They are two steps because they are two decisions: "take effect now" and "keep taking effect after a restart".

:::

# Pages in this guide

| Page | What it answers |
|------|-----------------|
| [VTY modes and prompts](/s/wiki-en/doc/vty-modes-and-prompts-hycq8xtIVt) | Which mode you are in and what the prompt says |
| [Moving around the VTY: show this, top, up and Ctrl-C](/s/wiki-en/doc/moving-around-the-vty-show-this-top-up-and-ctrl-c-RANiPKvWA6) | Seeing the current level, moving up and down the hierarchy, `commit` at any level, and Ctrl-C |
| [Discovering commands in the VTY: the ?, abbreviations and refusals](/s/wiki-en/doc/discovering-commands-in-the-vty-the-abbreviations-and-refusals-uWV7Bdn4Q3) | How `?` and TAB help, which abbreviations work, and what the box refuses on the spot |
| [VTY commands: operational, configuration and bulk changes](/s/wiki-en/doc/vty-commands-operational-configuration-and-bulk-changes-XpNOHi8Yhz) | The commands of each mode, `replace pattern` and `rename` |
| [SD-WAN: hub and branches with BGP](/s/wiki-en/doc/sd-wan-hub-and-branches-with-bgp-OdC7VMFFDa) | Connecting headquarters and branches through tunnels with eBGP and BFD |
| [SD-WAN: path selection by link quality](/s/wiki-en/doc/sd-wan-path-selection-by-link-quality-qRnqztAYNo) | Measuring loss, latency and jitter, and moving traffic off a bad path |
| [SD-WAN: traffic steering by prefix and DSCP](/s/wiki-en/doc/sd-wan-traffic-steering-by-prefix-and-dscp-R0knLz6vxg) | Sending chosen traffic through a chosen tunnel |
| [GRE and IPIP tunnels](/s/wiki-en/doc/gre-and-ipip-tunnels-HVTdzZtzsV) | The tunnel interface, the tables, MTU and MSS |
| [WireGuard tunnels](/s/wiki-en/doc/wireguard-tunnels-XwOVnIMyo2) | The encrypted tunnel with WireGuard keys |
| [IPsec tunnels](/s/wiki-en/doc/ipsec-tunnels-ldcUgBR7wA) | The IKEv2 tunnel to other vendors |

# Blocks with their own page

The blocks with many statements are documented separately, each with the complete table of what it accepts:

| Block | Page |
|-------|------|
| `interface <name>`: addresses, VLAN, VRF, MTU, MAC, CGNAT side, VRRP, OSPF and IS-IS on the interface, loopbacks, bundles | [Interface configuration](/s/wiki-en/doc/interface-configuration-1Pq7NRieCn) |
| `pool <name>`, inside `nat` > `cgnat` | [Pool configuration](/s/wiki-en/doc/pool-configuration-wkJ1DcmG2Y) |
| the `cgnat` level: logging, global timeouts, memory | [CGNAT configuration](/s/wiki-en/doc/cgnat-configuration-MXpSfxcJsb) |
| `router bgp`, `rpki` | [BGP configuration](/s/wiki-en/doc/bgp-configuration-ykey7SaE44) |
| `policy-options`: lists, `policy-statement` and terms, applied in BGP, in OSPF and IS-IS, and in what goes to the forwarding table | [Routing policy (policy-options)](/s/wiki-en/doc/routing-policy-policy-options-WXZOz2enzp) |
| `router static`, OSPF, IS-IS, route-maps, `ssh`, `user`, `snmp`, `dns` | [Routing, SSH, users and SNMP](/s/wiki-en/doc/routing-ssh-users-and-snmp-jjxcPssV72) |
| `pppoe`: access interfaces, addresses, limits, sessions | [PPPoE configuration](/s/wiki-en/doc/pppoe-configuration-XpY0C0K81I) |
| `aaa` > `radius`: RADIUS servers, failover, Disconnect and CoA | [PPPoE configuration](/s/wiki-en/doc/pppoe-configuration-XpY0C0K81I) |

# See also

* [Getting started](/s/wiki-en/doc/getting-started-WksYlCtcGd): the VTY applied from start to finish
* [Interface configuration](/s/wiki-en/doc/interface-configuration-1Pq7NRieCn): addresses, VLAN, VRF and the rest of the interface block
* [Pool configuration](/s/wiki-en/doc/pool-configuration-wkJ1DcmG2Y): field by field, and which ones drop sessions
* [BGP configuration](/s/wiki-en/doc/bgp-configuration-ykey7SaE44): neighbors, peer groups, address families, policy and RPKI
* [Routing, SSH, users and SNMP](/s/wiki-en/doc/routing-ssh-users-and-snmp-jjxcPssV72): static routes, IGPs, accounts and the SNMP agent
* [commit, rollback and save](/s/wiki-en/doc/commit-rollback-and-save-HVsz5GElE1): apply, undo and write
* [show commands](/s/wiki-en/doc/show-commands-3WvebaLZkm): everything the box shows
* [Day-to-day recipes](/s/wiki-en/doc/day-to-day-recipes-KCc5cOuBip): ready-made tasks, without building from scratch
