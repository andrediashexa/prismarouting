# GRE and IPIP: tables, MTU and MSS

This page explains the two routing tables a tunnel uses, and how to set the packet size so packets do not leave in pieces.


:::info
**In short:** the table underneath (underlay) carries the outer packets to the other box; the one on top (overlay) holds the tunnel's address and what travels inside it. On GRE over IPv4, use `mtu 1476`; on IPIP, `mtu 1480`.

:::

# The table underneath and the one on top

The drawing shows the example from the main page: the tunnel lives in the main table, and the WAN in table 10. A packet that enters the tunnel gains the GRE header and is routed in the table underneath.

```mermaid
%%{init: {"theme": "base", "themeVariables": {"fontSize": "15px", "primaryColor": "#FFFFFF", "primaryBorderColor": "#B9C8BE", "primaryTextColor": "#14211A", "lineColor": "#6F8277", "edgeLabelBackground": "#FFFFFF", "clusterBkg": "#F5F8F6", "clusterBorder": "#D5E0D8", "actorBkg": "#FFFFFF", "actorBorder": "#B9C8BE", "noteBkgColor": "#FFF6DF", "noteBorderColor": "#E5B84A", "signalColor": "#4F6157", "signalTextColor": "#14211A", "sequenceNumberColor": "#FFFFFF"}, "flowchart": {"curve": "basis", "padding": 14, "nodeSpacing": 36, "rankSpacing": 70}}}%%
flowchart LR
    subgraph caixa["This box"]
        subgraph cima["Table on top: overlay (main)"]
            T["tun0<br/><small>10.255.0.1/30<br/>routes learned inside it</small>"]
        end
        subgraph baixo["Table underneath: underlay (vrf 10)"]
            W["enp1s0, the WAN<br/><small>192.0.2.1/30</small>"]
        end
    end
    R["Other box<br/><small>192.0.2.2</small>"]
    T -- "the packet gains the GRE header<br/>and is routed in table 10" --> W
    W -- "leaves from 192.0.2.1<br/>to 192.0.2.2" --> R
    classDef prisma fill:#2FB52F,stroke:#1E8F1E,color:#FFFFFF
    classDef ext fill:#FFF6DF,stroke:#E5B84A,color:#3A2A05
    class T,W prisma
```

| Table | Where it is set | For what |
|-------|-----------------|----------|
| underneath (*underlay*) | `tunnel underlay vrf <id>` on the tunnel, and `vrf <id>` on the WAN | where the ends' addresses and the route to the other box are |
| on top (*overlay*) | `vrf <id>` on the tunnel, or nothing for the main one | where the tunnel's address and the routes learned through it are |

**Why keep them apart:** it stops a default route learned through the tunnel from becoming the route to the tunnel's own far end.

The tunnel's source has to be an address of an interface in the underlay table. When it is not, `commit check` warns:

```
warning: interface tun0: its source is not held here
    no interface in table 0 holds 192.0.2.1; the dataplane sends from it
    anyway, and what the far end answers reaches nothing
```

# MTU and MSS

**MTU** is the largest packet that passes without being split (fragmented). **MSS** is the largest amount of data TCP agrees on at the start of each connection.

Every packet entering the tunnel gains a header:

| Kind | Over IPv4 | Over IPv6 |
|------|-----------|-----------|
| GRE  | 24 bytes  | 44 bytes  |
| IPIP | 20 bytes  | 40 bytes  |

| Setting | What it does |
|---------|--------------|
| no `mtu` | the tunnel is at 1500, like any interface; on a 1500-byte WAN full-size packets then leave in fragments |
| `mtu 1476` on GRE (or `mtu 1480` on IPIP) | makes full-size packets fit |
| `tcp-mss <n>` | lowers the MSS TCP asks for in both directions; IPv6 gets 20 less. Works on any interface, not only a tunnel |

Measured in the lab: a SYN that left with MSS 1360 arrived on the other side with 1300, under `tcp-mss 1300`.

# Next step

[GRE and IPIP: routing, CGNAT, screens and refusals](/s/wiki-en/doc/gre-and-ipip-routing-cgnat-screens-and-refusals-Wy1rZY9WXx)
