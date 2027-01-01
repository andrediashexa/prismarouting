# Architecture: what runs in each container

This page shows how the parts of the box are split. It helps you understand where each command acts and what stays up when one part fails.


:::info
**In short:** on a Debian 12 base system with its own kernel, the dataplane, routing and management each run in their own **container** (an isolated environment, with its own limits). The operator always enters through the single VTY, `prismash`.

:::

# The drawing

Notice that subscriber traffic only goes through the dataplane. Management configures the other parts, but does not sit in the packet path.

```mermaid
%%{init: {"theme": "base", "themeVariables": {"fontSize": "15px", "primaryColor": "#FFFFFF", "primaryBorderColor": "#B9C8BE", "primaryTextColor": "#14211A", "lineColor": "#6F8277", "edgeLabelBackground": "#FFFFFF", "clusterBkg": "#F5F8F6", "clusterBorder": "#D5E0D8", "actorBkg": "#FFFFFF", "actorBorder": "#B9C8BE", "noteBkgColor": "#FFF6DF", "noteBorderColor": "#E5B84A", "signalColor": "#4F6157", "signalTextColor": "#14211A", "sequenceNumberColor": "#FFFFFF"}, "flowchart": {"curve": "basis", "padding": 14, "nodeSpacing": 36, "rankSpacing": 70}}}%%
flowchart LR
    SUB["Subscribers<br/><small>100.64.0.0/10</small>"]
    OP["Operator<br/><small>console or SSH</small>"]
    subgraph BOX["Prisma Routing appliance"]
        VTY["Management<br/><small>prismash, the single VTY</small>"]
        HOST["Base system<br/><small>accounts, SSH, SNMP, reboot</small>"]
        VPP(["<b>Dataplane</b><br/><small>VPP/DPDK + CGNAT</small>"])
        FRR["Routing<br/><small>FRR: BGP, OSPF, IS-IS, BFD</small>"]
    end
    NET["Internet"]
    COL[("Collector")]
    SUB -- "traffic over the LAN" --> VPP
    VPP -- "translated traffic over the WAN" --> NET
    OP -- "logs in" --> VTY
    VTY -. "configures" .-> VPP
    VTY -. "configures" .-> FRR
    VTY -. "requests system changes" .-> HOST
    FRR -- "installs routes (linux_cp)" --> VPP
    VPP -. "IPFIX records (RFC 8158)" .-> COL
    classDef prisma fill:#2FB52F,stroke:#1E8F1E,color:#FFFFFF
    classDef ext fill:#FFF6DF,stroke:#E5B84A,color:#3A2A05
    class VPP prisma
    class COL ext
```

# The role of each part

* **The dataplane** does the forwarding and the translation. The cards it uses leave Linux and become its own.
* **Routing** is FRR. It sees each dataplane interface through a pair in Linux (`linux_cp`) and installs the routes in the dataplane's forwarding table.
* **Management** is where `prismash` runs: the single VTY, which configures CGNAT, interfaces, routing and the system through the same interface. Each login enters it with its own account and its own role.
* **The base system** keeps what the management container cannot do on its own: accounts, SSH, SNMP, resolvers, restart and shutdown. The VTY **requests** these changes from a host service, which only accepts a closed list of commands.
* `start shell`, restricted to administrators, opens a shell **on the base system**, not in the container.

## Two auxiliary containers

* **Records for the collector.** The block records that go to the collector over TCP, and usually the UDP IPFIX too, leave from a container of their own, with limited memory. That way a slow collector, or the replay of a spill file, costs the dataplane no packets. With that container down, the dataplane sends them itself again within about a second.
* **PPPoE.** When configured, it runs in a fifth container, with its own memory limits. A failure there takes neither forwarding, routing nor the VTY with it. A box without PPPoE does not start it.

# How the VTY talks to the dataplane

Every change to the dataplane goes through its **binary API**, over a connection opened at the start of each VTY session and kept while it lasts. It does not go through the dataplane's text command line, which exits with code zero even when it fails.


:::info
If the management container is not up, login falls into the base system's own VTY, as before. A box with that container stopped remains accessible.

:::

# See also

* [Prisma Routing — overview](/s/wiki-en/doc/prisma-routing-overview-GRVBysg8Mo)
* [Status of each component and what does not exist](/s/wiki-en/doc/status-of-each-component-and-what-does-not-exist-3zf5Ss5DsF)
