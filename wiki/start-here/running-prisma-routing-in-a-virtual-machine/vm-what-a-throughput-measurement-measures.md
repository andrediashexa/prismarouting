# VM: what a throughput measurement measures

This page explains why a throughput number measured on a VM does not tell you how much the box forwards.


:::info
**In short:** on a VM you measure the hypervisor's virtual switch, not the box. Use the VM to evaluate functionality. Measure production throughput on a physical card.

:::

# The path you are measuring

Notice that, before reaching the dataplane, every packet goes through the hypervisor's virtual switch:

```mermaid
%%{init: {"theme": "base", "themeVariables": {"fontSize": "15px", "primaryColor": "#FFFFFF", "primaryBorderColor": "#B9C8BE", "primaryTextColor": "#14211A", "lineColor": "#6F8277", "edgeLabelBackground": "#FFFFFF", "clusterBkg": "#F5F8F6", "clusterBorder": "#D5E0D8", "actorBkg": "#FFFFFF", "actorBorder": "#B9C8BE", "noteBkgColor": "#FFF6DF", "noteBorderColor": "#E5B84A", "signalColor": "#4F6157", "signalTextColor": "#14211A", "sequenceNumberColor": "#FFFFFF"}, "flowchart": {"curve": "basis", "padding": 14, "nodeSpacing": 36, "rankSpacing": 70}}}%%
flowchart LR
    G["Traffic generator"]
    subgraph host["Hypervisor"]
        S["Virtual switch<br/><small>packets per second<br/>limit</small>"]
        subgraph vm["The VM"]
            P(["<b>Prisma</b><br/><small>virtual card</small>"])
        end
    end
    G -- "packets" --> S
    S -- "delivers only what<br/>it can per second" --> P
    classDef prisma fill:#2FB52F,stroke:#1E8F1E,color:#FFFFFF
    class P prisma
```

The dataplane's cost is per packet. On a VM, what runs out first is the number of packets per second the hypervisor delivers to the virtual card.

| What is measured | What it tells you |
|------------------|-------------------|
| Packets per second | The real limit of the path: it is what runs out first |
| Bits per second with small frames | Little: the same packet limit, with few bits in each |
| Bits per second with large frames | More bits in the same number of packets. That is why a measurement with large frames looks better, without the box having changed |

The box on a VM serves to evaluate functionality, configuration and CGNAT behavior. Production throughput is measured on a physical card the dataplane accesses directly.

# See also

* [VM: virtual network cards](/s/wiki-en/doc/vm-virtual-network-cards-ha5XTzeqRR): the physical card passed through to the VM
* Go back to [Running Prisma Routing in a virtual machine](/s/wiki-en/doc/running-prisma-routing-in-a-virtual-machine-B5aywLiukm)
