# Rules: which card the dataplane takes

This page explains which network cards the box hands to the dataplane, which one stays with Linux, and how to choose by hand. Getting this wrong is the most common way for a box to drop off the network.


:::info
**In short:** the box takes every card, except one reserved for Linux (the management card given at installation), and never the last one. To choose by hand, use `system` > `dataplane` > `interface`. The change only takes effect at the next boot or with `system dataplane restart`.

:::

# What happens to the card that is taken

**DPDK** (the library that lets the dataplane talk straight to the card) takes the card away from Linux. The card the dataplane takes stops existing for the system. Whatever reached the box through it now arrives through the **pair** the dataplane keeps on the Linux side, called `linux_cp`.

In the drawing, on a single-card box, notice how management still reaches Linux through the pair.

```mermaid
%%{init: {"theme": "base", "themeVariables": {"fontSize": "15px", "primaryColor": "#FFFFFF", "primaryBorderColor": "#B9C8BE", "primaryTextColor": "#14211A", "lineColor": "#6F8277", "edgeLabelBackground": "#FFFFFF", "clusterBkg": "#F5F8F6", "clusterBorder": "#D5E0D8", "actorBkg": "#FFFFFF", "actorBorder": "#B9C8BE", "noteBkgColor": "#FFF6DF", "noteBorderColor": "#E5B84A", "signalColor": "#4F6157", "signalTextColor": "#14211A", "sequenceNumberColor": "#FFFFFF"}, "flowchart": {"curve": "basis", "padding": 14, "nodeSpacing": 36, "rankSpacing": 70}}}%%
flowchart LR
    V["You, over SSH"]
    subgraph caixa["Single-card box"]
        D(["<b>Dataplane</b><br/><small>took card enp1s0</small>"])
        P["linux_cp pair enp1s0<br/><small>same address, MAC<br/>and gateway</small>"]
        L["The box's Linux<br/><small>SSH, API, SNMP</small>"]
    end
    V -- "arrives through the card" --> D
    D -- "passes management<br/>traffic to the pair" --> P
    P -- "delivers it to Linux,<br/>which answers" --> L
    classDef prisma fill:#2FB52F,stroke:#1E8F1E,color:#FFFFFF
    classDef ext fill:#FFF6DF,stroke:#E5B84A,color:#3A2A05
    class D prisma
```

# The automatic rule

Without anyone configuring anything:

* The box takes **all** the network cards it has, except **one reserved for Linux**: the management network card given at installation.
* Whoever answered `none` there, which is the installer default, reserved none.
* The reserve never keeps the last card. On a single-card box, that card goes to the dataplane, and the management address goes with it to the pair on the Linux side, with the same MAC and the same gateway.

The way back (address, MAC and gateway) is read **from the card itself, at the boot that takes it**, before it leaves Linux.

* A card whose way back cannot be read **is not taken**.
* If the dataplane cannot come up, the box gives the cards back to the kernel driver on its own.

`show hardware` says which cards the box took, which one carries the default route, and why.

# Choosing the card by hand

On a machine with several cards, where only one carries subscribers, say which one under `system` > `dataplane`:

```
configure
system
dataplane
interface enp2s0
commit
```

* The named card is taken **whatever route it carries**, and becomes the only one.
* There is no longer a refusal at the prompt for being the card you are connected through: a new box is configured at the console, and that is where this decision is made.
* `no interface`, in the same place, hands the choice back to the box (the automatic rule above).


:::warning
`**commit**` **stores the choice and does not restart the dataplane.** The card changes owner at the next boot, or with `system dataplane restart`. Both bring forwarding down for a few seconds and throw away every subscriber's port block. The `commit` itself says whether the chosen card is the one carrying your session. Choose the window.

:::

# How to know it worked

After the restart, `show hardware` says the dataplane has the chosen card, and the others show up with Linux.

# Next step

[Rules: recovering a box that became unreachable](/s/wiki-en/doc/rules-recovering-a-box-that-became-unreachable-gsDzwbqCDh)
