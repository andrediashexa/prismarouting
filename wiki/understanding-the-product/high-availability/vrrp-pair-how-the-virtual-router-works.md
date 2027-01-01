# VRRP pair: how the virtual router works

This page shows the configuration of an active/standby pair and explains each decision in it. It is for whoever is going to build or review a pair.


:::info
**In short:** each box has a **VRRP virtual router** on each side (inside and public), with the same `vrid` and different priorities. The box with the higher priority holds the virtual address and MAC. `track` brings the priority down when the other side loses its cable.

:::

# The configuration

Active/standby with VRRP on both sides, public and inside, **without** session synchronization. It is honest about what it delivers: it does not preserve connections, it preserves addresses.

On each box, one virtual router per side. The `**vrid**` (the number that identifies the virtual router) is the same on both boxes; the priority is different:

```
interface enp1s0
 ipv4 address 100.64.3.252/22
 cgnat inside
 vrrp 1 address 100.64.3.254
 vrrp 1 priority 200
 vrrp 1 track enp2s0 decrement 150
 exit
interface enp2s0
 ipv4 address 200.150.0.11/24
 cgnat outside
 vrrp 2 address 200.150.0.254
 vrrp 2 priority 200
 vrrp 2 track enp1s0 decrement 150
 exit
```

| Line | What it does |
|------|--------------|
| `ipv4 address ...` | This box's **own** address on that port |
| `vrrp 1 address 100.64.3.254` | The virtual address the subscribers use as their gateway |
| `vrrp 1 priority 200` | This box's priority; the higher one stays active |
| `vrrp 1 track enp2s0 decrement 150` | If `enp2s0` goes down, the priority drops by 150 |
| `vrrp 2 ...` on `enp2s0` | The same on the public side: the address the transit sends the pool to |

On the other box, its own addresses and a lower priority (100, for example). The subscribers point to `100.64.3.254` and the transit sends the pool to `200.150.0.254`. These are addresses that **neither of the two** has as its own address.

# Why VRRP runs in the dataplane

This is the whole decision. FRR ships VRRP, and `keepalived` was the other alternative. Both run in Linux, which on this box is the `linux_cp` pair. But the packets do not go through that pair: they go through the dataplane interface.

A pair built in Linux would move the address and leave the forwarding table and the CGNAT on the box that died. That is why the box uses VPP's own VRRP plugin, loaded on every box.

# The virtual MAC: the CPE does not need to know anything

Whoever takes over the address also takes over the MAC `00:00:5e:00:01:<vrid>` and sends a **gratuitous ARP** (a notice on the local network: "this address is here now"). The CPE keeps sending to the same MAC, and the frame starts arriving at the other box.

In the conversation below, notice a switchover caused by a pulled uplink: `track` lowers the active box's priority, and the peer takes over without the CPE changing anything.

```mermaid
%%{init: {"theme": "base", "themeVariables": {"fontSize": "15px", "primaryColor": "#FFFFFF", "primaryBorderColor": "#B9C8BE", "primaryTextColor": "#14211A", "lineColor": "#6F8277", "edgeLabelBackground": "#FFFFFF", "clusterBkg": "#F5F8F6", "clusterBorder": "#D5E0D8", "actorBkg": "#FFFFFF", "actorBorder": "#B9C8BE", "noteBkgColor": "#FFF6DF", "noteBorderColor": "#E5B84A", "signalColor": "#4F6157", "signalTextColor": "#14211A", "sequenceNumberColor": "#FFFFFF"}, "flowchart": {"curve": "basis", "padding": 14, "nodeSpacing": 36, "rankSpacing": 70}}}%%
sequenceDiagram
    autonumber
    participant C as Subscriber CPE
    participant A as Prisma A (priority 200)
    participant B as Prisma B (priority 100)
    A->>B: VRRP advertisement: I am active, priority 200
    Note over A: The uplink goes down. track lowers the priority to 50
    A->>B: VRRP advertisement: priority 50
    Note over B: 100 is higher than 50: B takes over
    B->>C: Gratuitous ARP: 100.64.3.254 is here now
    C->>B: Keeps sending to the same virtual MAC
```

# Next step

* [VRRP pair: IPv6, track, ping and changes](/s/wiki-en/doc/vrrp-pair-ipv6-track-ping-and-changes-AGrHCDyFb4)
