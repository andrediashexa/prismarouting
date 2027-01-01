# Management in a VRF: what arrives, what leaves and the boot

This page explains which way each kind of the box's own traffic goes once management is in the VRF, and what the boot puts back. Read it before you put a collector or a RADIUS server behind the management network.


:::info
**In short:** what comes into the box is answered by the same path. What the box originates leaves through management, unless the main table has a specific route to the destination. The exception is IPFIX over UDP, which always leaves through the main table.

:::

# What arrives

sshd, the API and snmpd keep listening in the main table. With `system` > `management` > `vrf`, the box turns on the kernel settings that let a main-table service:

* answer a connection arriving on the VRF;
* listen on the management address, even though it is in the VRF;
* keep the card's IPv6 when it changes table.

The reply follows the connection. A service that was up before the `commit` answers after it, with no restart.

# What leaves

What the box itself originates goes through two rules, per family (IPv4 and IPv6): first the main table **without its default**, then management's table. In the drawing, notice that the subscribers' default is never used for the box's own traffic.

```mermaid
%%{init: {"theme": "base", "themeVariables": {"fontSize": "15px", "primaryColor": "#FFFFFF", "primaryBorderColor": "#B9C8BE", "primaryTextColor": "#14211A", "lineColor": "#6F8277", "edgeLabelBackground": "#FFFFFF", "clusterBkg": "#F5F8F6", "clusterBorder": "#D5E0D8", "actorBkg": "#FFFFFF", "actorBorder": "#B9C8BE", "noteBkgColor": "#FFF6DF", "noteBorderColor": "#E5B84A", "signalColor": "#4F6157", "signalTextColor": "#14211A", "sequenceNumberColor": "#FFFFFF"}, "flowchart": {"curve": "basis", "padding": 14, "nodeSpacing": 36, "rankSpacing": 70}}}%%
flowchart LR
    P(["<b>Prisma</b><br/><small>originates a packet</small>"])
    Q{"Does the main table<br/>have a specific route<br/>to the destination?"}
    MAIN["Leaves by the<br/>main table"]
    MG["Leaves by<br/>management's routes"]
    P -- "looks up main,<br/>ignoring the default" --> Q
    Q -- "yes" --> MAIN
    Q -- "no" --> MG
    classDef prisma fill:#2FB52F,stroke:#1E8F1E,color:#FFFFFF
    classDef ext fill:#FFF6DF,stroke:#E5B84A,color:#3A2A05
    class P prisma
```

| Traffic | Leaves by |
|---------|-----------|
| SSH, the API, prisma-web, SNMP queries (inbound, IPv4 and IPv6) | management: the reply follows the connection |
| SNMP traps | management |
| DNS, NTP, `system upgrade`'s downloads, RADIUS | management, unless the main table has a specific route to the server |
| `system logging` (the event record) | management, unless the main table has the route; a destination with `vrf mgmt` goes through the VRF regardless |
| the log container's syslog and IPFIX over TCP | management, unless the main table has a specific route to the collector; a collector on the subscribers' side is reached by its route in main |
| IPFIX over UDP sent by the dataplane | **the main table**, always |


:::warning
**IPFIX over UDP does not follow management.** The dataplane builds those packets and sends them through its own forwarding table, never through Linux's rules. A collector reachable only over the management network needs a specific route to it in the main table, or the TCP export. Without that, the translation records do not reach the collector.

:::


:::info
**Mind the tenant VRFs.** A service listening in the main table also answers on a tenant VRF whose Linux side reaches the box's address. Keep that in mind if a tenant VRF has a route to the management network.

:::

# What survives a reboot

With the configuration saved, every boot puts it all back, in this order:


1. Before the dataplane, snmpd, sshd and the API start, the box turns on the kernel settings and the rules for its own traffic. They name table 100, not the device, so they do not depend on the VRF existing yet.
2. Loading the configuration makes the VRF `mgmt` and puts the card in it.
3. Management's way back (the installer's default) goes into the VRF's table, never the main one, where it would beat the subscribers' default again.

On a card only Linux has, the boot starts with the card as the installer left it: address and default in the main table. Loading the configuration moves it into the VRF, with its addresses and its defaults. A Linux-only card with `vrf` and nothing else is not treated as a missing card: it is applied at boot.

The same rules and settings are put in again at every `commit` that changes `system` > `management`. The card's VRF is read back from Linux: `show running-config` shows the `vrf 100`, and the next `commit` leaves the card alone.

# See also

* [Management in a VRF of its own](/s/wiki-en/doc/management-in-a-vrf-of-its-own-tTlK811qdt)
* [Sending the box's event log to the NOC's syslog](/s/wiki-en/doc/sending-the-boxs-event-log-to-the-nocs-syslog-ZSBceClGhA)
* [Where the records go: collector, transport and retention](/s/wiki-en/doc/where-the-records-go-collector-transport-and-retention-oXaUx9z75V)
