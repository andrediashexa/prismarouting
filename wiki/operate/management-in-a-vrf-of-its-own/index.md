# Management in a VRF of its own

This page explains how to put the management card in a VRF of its own. That way the main table's default route is free for the subscribers, and the box keeps answering SSH, the API and SNMP through the management gateway. It is for whoever is putting a box into production with a management network separate from the uplink, or already has, and found the subscribers' default does not take.


:::info
**In short:** a **VRF** is a separate routing table inside the same box, like a second logical router. You move the management card and its routes into the VRF `mgmt`. The main table keeps only what is the subscribers', and the two defaults stop competing.

:::

# Why separate them

At installation the box is given a management address and a **gateway**. That gateway is its default route, and it sits in the main table. It is the same table the dataplane (the part that forwards the packets) forwards the subscribers in.

When you write the subscribers' default in the routing (`router static`, `0.0.0.0/0 next-hop` to the upstream), the two defaults compete for the same table. **The installer's wins**: it goes into Linux with a higher priority than any route from the routing. What that does depends on the management card:

| Management card | What happens to the subscribers |
|-----------------|---------------------------------|
| paired by the dataplane | the subscribers' traffic leaves through the **management** gateway |
| Linux's only    | the routing's default is set aside, and the dataplane is left with **no default at all** for the subscribers: traffic to the internet is dropped |

The way out is not to delete the installer's default: it is the path you reach the box by. The way out is to take management out of the main table. The management card and its routes go into a VRF of their own, and the main table keeps only what is the subscribers'.

In the drawing, notice that each side has its own default.

```mermaid
%%{init: {"theme": "base", "themeVariables": {"fontSize": "15px", "primaryColor": "#FFFFFF", "primaryBorderColor": "#B9C8BE", "primaryTextColor": "#14211A", "lineColor": "#6F8277", "edgeLabelBackground": "#FFFFFF", "clusterBkg": "#F5F8F6", "clusterBorder": "#D5E0D8", "actorBkg": "#FFFFFF", "actorBorder": "#B9C8BE", "noteBkgColor": "#FFF6DF", "noteBorderColor": "#E5B84A", "signalColor": "#4F6157", "signalTextColor": "#14211A", "sequenceNumberColor": "#FFFFFF"}, "flowchart": {"curve": "basis", "padding": 14, "nodeSpacing": 36, "rankSpacing": 70}}}%%
flowchart LR
    subgraph ger["Management network"]
        NOC["NOC<br/><small>198.51.100.0/24</small>"]
        GW["Management gateway<br/><small>192.0.2.1</small>"]
    end
    A["Subscribers"]
    P(["<b>Prisma</b><br/><small>management: VRF mgmt, table 100<br/>subscribers: main table</small>"])
    subgraph inet["Internet"]
        UP["Upstream<br/><small>203.0.113.254</small>"]
    end
    NOC -- "SSH, API, SNMP" --> GW
    GW -- "arrives on the<br/>management card" --> P
    A -- "subscriber<br/>traffic" --> P
    P -- "follows the main<br/>table's default" --> UP
    classDef prisma fill:#2FB52F,stroke:#1E8F1E,color:#FFFFFF
    classDef ext fill:#FFF6DF,stroke:#E5B84A,color:#3A2A05
    class P prisma
```

# Before you start: which management card you have

The configuration is the same for both kinds of card. But what the box does underneath is different, and so is what the interface block accepts:

| The management card is… | Where it shows | What its `interface` block accepts |
|-------------------------|----------------|----------------------------------|
| **paired by the dataplane**: the box took the card, and the management address lives on the Linux pair the dataplane keeps for it (a one-card box, or a card named under `system` > `dataplane`) | in `show interface`, as a dataplane port | `vrf` and the rest of the block, like any interface |
| **Linux's only**: the card reserved for Linux at installation; on a virtual machine, usually a virtio card beside the cards the dataplane takes | in `show hardware`, under `Reserved for Linux:` | `vrf` only                       |

On a card only Linux has, the address, MTU and description stay Linux's. The address stays where the installer put it, in `/etc/network/interfaces.d/prisma-routing`, and `commit check` refuses anything but `vrf` in its block.


:::info
**A card only Linux has: from 0.155.19.** Up to 0.155.18 the `commit` passed `commit check` and failed at apply (`the dataplane does not have it`). On an older box, upgrade before following this page.

:::

# Roadmap

| Page | What it answers |
|------|-----------------|
| [Management in a VRF: writing the configuration](/s/wiki-en/doc/management-in-a-vrf-writing-the-configuration-sM1VVnCcl7) | The configuration lines and what `commit check` refuses |
| [Management in a VRF: applying and checking](/s/wiki-en/doc/management-in-a-vrf-applying-and-checking-slBQXHCtnB) | `commit confirmed`, `save` and the three checks |
| [Management in a VRF: what arrives, what leaves and the boot](/s/wiki-en/doc/management-in-a-vrf-what-arrives-what-leaves-and-the-boot-JMjHX46r6T) | Which way each kind of the box's traffic leaves, the catch with IPFIX over UDP and what the boot puts back |
