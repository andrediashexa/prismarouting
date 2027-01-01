# Single-card box: management goes along

This page explains how management works on a box with a single card, like most virtual machines. There is no second card there. The rule solves it on its own: **the card goes to the dataplane and the management address goes with it**, without you typing anything.

# How it works

The dataplane keeps the port and holds, on the Linux side, an interface paired with it. The management address comes to live on that interface. The box stops being reached *beside* the dataplane and starts being reached *through* it.

Notice in the diagram that your management access comes in through the same card as the traffic, and only then reaches Linux:

```mermaid
%%{init: {"theme": "base", "themeVariables": {"fontSize": "15px", "primaryColor": "#FFFFFF", "primaryBorderColor": "#B9C8BE", "primaryTextColor": "#14211A", "lineColor": "#6F8277", "edgeLabelBackground": "#FFFFFF", "clusterBkg": "#F5F8F6", "clusterBorder": "#D5E0D8", "actorBkg": "#FFFFFF", "actorBorder": "#B9C8BE", "noteBkgColor": "#FFF6DF", "noteBorderColor": "#E5B84A", "signalColor": "#4F6157", "signalTextColor": "#14211A", "sequenceNumberColor": "#FFFFFF"}, "flowchart": {"curve": "basis", "padding": 14, "nodeSpacing": 36, "rankSpacing": 70}}}%%
flowchart LR
    OP["You<br/><small>management ssh</small>"]
    subgraph caixa["The box"]
        P(["<b>Dataplane</b><br/><small>keeps the only card</small>"])
        L["Linux<br/><small>paired interface<br/>192.0.2.10/24</small>"]
    end
    OP -- "arrives on the card,<br/>same MAC as before" --> P
    P -- "hands management<br/>to the paired interface" --> L
    classDef prisma fill:#2FB52F,stroke:#1E8F1E,color:#FFFFFF
    class P prisma
```

The card keeps the same MAC across the handover. Nothing on the other end of the cable needs to relearn anything.

# The way back is computed at boot

The address, MAC and gateway are read from the card at boot, in the window where it is still readable. That record does not survive the boot that computed it. That is why it is never stale: a record written in a `commit` would describe the box as of the day it was written.

The default route is restored on Linux together with the address. It is what keeps the box reachable from outside its own subnet.


:::warning
If the box comes up with the card handed over and **nothing** on the other side has taken it, it warns on the console instead of coming up silent:

```
error: the card this box is reached on was handed over and nothing took it
    Linux no longer has enp3s0 and no interface the dataplane holds has
    52:54:00:12:34:56, so there is no pair for 192.0.2.10/24 to go on
    this box has no address and cannot be reached over the network until that
    is repaired from here
    'show hardware' says what the dataplane holds; 'no interface' under
    'system' > 'dataplane' gives the card back at the next start
    the card is named in this file:
    /etc/prisma-routing/tune.env
```

In this state the box has no address and can only be fixed from the console.

:::

# How to know it worked

After the restart that hands the card to the dataplane, the box still answers on the same management address. `show hardware` says the dataplane kept the card because it is the only one.

# See also

* [Choose the dataplane card](/s/wiki-en/doc/choose-the-dataplane-card-FGf1eCXizh)
* Go back to [The dataplane card](/s/wiki-en/doc/the-dataplane-card-which-one-the-box-claims-and-how-to-choose-83iOHg5ZqD)
