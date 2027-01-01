# How many network cards

This page explains how many network cards the box needs and what changes between having one or two. The difference is not performance: it is where management lives.


:::info
**In short:** one card is already enough. With two, and the management network given at installation, restarting the dataplane does not drop your session.

:::

# One card or two

The **dataplane** is the part of the box that forwards packets. It claims every card except the one answered as the management network during installation, and never the last one.

* **One card** is how most people know this product: a virtual machine with one virtual card. The dataplane takes the port and the management address goes with it, to the interface the dataplane keeps paired with it on the Linux side. The box stops being reached *beside* the dataplane and starts being reached *through* it, with the same MAC. Nothing on the other end of the cable needs to relearn.
* **Two cards** is the shape of a rack appliance. With a management answer, management sits **beside** the dataplane.

See in the diagram where your management session goes in each case:

```mermaid
%%{init: {"theme": "base", "themeVariables": {"fontSize": "15px", "primaryColor": "#FFFFFF", "primaryBorderColor": "#B9C8BE", "primaryTextColor": "#14211A", "lineColor": "#6F8277", "edgeLabelBackground": "#FFFFFF", "clusterBkg": "#F5F8F6", "clusterBorder": "#D5E0D8", "actorBkg": "#FFFFFF", "actorBorder": "#B9C8BE", "noteBkgColor": "#FFF6DF", "noteBorderColor": "#E5B84A", "signalColor": "#4F6157", "signalTextColor": "#14211A", "sequenceNumberColor": "#FFFFFF"}, "flowchart": {"curve": "basis", "padding": 14, "nodeSpacing": 36, "rankSpacing": 70}}}%%
flowchart LR
    G1["Your management<br/>session"]
    G2["Your management<br/>session"]
    subgraph uma["Single-card box"]
        D1(["<b>Dataplane</b>"])
        L1["Linux<br/><small>pair interface</small>"]
    end
    subgraph duas["Two-card box"]
        D2(["<b>Dataplane</b><br/><small>subscriber card</small>"])
        L2["Linux<br/><small>management card</small>"]
    end
    G1 -- "goes through<br/>the dataplane" --> D1
    D1 --> L1
    G2 -- "arrives directly,<br/>beside the dataplane" --> L2
    classDef prisma fill:#2FB52F,stroke:#1E8F1E,color:#FFFFFF
    class D1,D2 prisma
```

With only one card, restarting the dataplane (or restarting the box) drops the session along with it. The box becomes reachable again when the dataplane comes up, without anyone typing anything on the console.

| Cards | What the box does | What you pay |
|-------|-------------------|--------------|
| 1     | Hands the card to the dataplane and takes the management address to the pair | Restarting the dataplane drops the management session until it comes back |
| 2 or more, with management answered during installation | Keeps all except the management one | Nothing      |
| 2 or more, with management `none` | Keeps all of them. The management address, if any, goes to the pair of the card that carried it | The same as the single-card box |

# Card added with the box running

A card put into the machine while the box is running (on a virtual machine, a card added by the hypervisor) forwards **right away**, without restarting anything, if the boot rule would claim it.

* It comes in with the name Linux gave it and is configured in the VTY like any other.
* `show interface` warns that it is in a provisional mode.
* `system dataplane restart`, in the window you choose, moves that card to the definitive mode.


:::warning
`system dataplane restart` costs every subscriber's sessions and a few seconds without forwarding. The screen says so before acting.

:::

# The card must be a PCI device

The dataplane takes the port by its PCI address. An interface that does **not** have a PCI address cannot be handed over: `lo`, a bridge, a bond and a veth do not have one.

In that case the box writes `no-pci` in the dataplane file, boots, routes, responds, and forwards nothing. The boot self-test says so, instead of letting you find out from the stalled counter.

# See also

* [The dataplane card](/s/wiki-en/doc/the-dataplane-card-which-one-the-box-claims-and-how-to-choose-83iOHg5ZqD): how to check and choose the card
* Back to [Sizing and requirements](/s/wiki-en/doc/sizing-and-requirements-IHPnUSMSom)
