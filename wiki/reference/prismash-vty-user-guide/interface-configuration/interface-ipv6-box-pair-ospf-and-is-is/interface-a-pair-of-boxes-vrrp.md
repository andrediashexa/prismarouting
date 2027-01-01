# Interface: a pair of boxes (VRRP)

This page shows how two boxes share the same gateway address, so the subscriber does not notice when one of them goes down. Use it when you build an active/standby pair.


:::info
**In short:** both boxes have the same `vrrp <vrid> address`. The one with the higher `priority` keeps the address. `track` makes the priority drop when the uplink goes down, so the other box takes over. Configure a virtual router on each side (subscribers and uplink).

:::

# How it works

**VRRP** (RFC 5798) is an election between two boxes for a service address. The subscriber points at that address, and not at either of the two boxes. Here it runs **on the dataplane interface**, which is where packets arrive.

In the diagram, notice that the subscriber's CPE always sends to the same virtual MAC: what changes is the box that answers for it.

```mermaid
%%{init: {"theme": "base", "themeVariables": {"fontSize": "15px", "primaryColor": "#FFFFFF", "primaryBorderColor": "#B9C8BE", "primaryTextColor": "#14211A", "lineColor": "#6F8277", "edgeLabelBackground": "#FFFFFF", "clusterBkg": "#F5F8F6", "clusterBorder": "#D5E0D8", "actorBkg": "#FFFFFF", "actorBorder": "#B9C8BE", "noteBkgColor": "#FFF6DF", "noteBorderColor": "#E5B84A", "signalColor": "#4F6157", "signalTextColor": "#14211A", "sequenceNumberColor": "#FFFFFF"}, "flowchart": {"curve": "basis", "padding": 14, "nodeSpacing": 36, "rankSpacing": 70}}}%%
flowchart LR
    subgraph ass["Subscribers"]
        C["CPE<br/><small>gateway 100.64.3.254</small>"]
    end
    subgraph par["Pair of boxes"]
        A(["<b>Prisma A</b><br/><small>priority 200<br/>master</small>"])
        B(["<b>Prisma B</b><br/><small>priority 100<br/>backup</small>"])
    end
    U["Uplink"]
    C -- "sends to the virtual MAC<br/>00:00:5e:00:01:01" --> A
    A -- "advertises: I hold the address" --> B
    C -. "A went down or lost its uplink:<br/>B takes the MAC and sends gratuitous ARP" .-> B
    A -- "track enp4s0" --> U
    B --> U
    classDef prisma fill:#2FB52F,stroke:#1E8F1E,color:#FFFFFF
    classDef ext fill:#FFF6DF,stroke:#E5B84A,color:#3A2A05
    class A,B prisma
```

# Example: the two boxes

On box A, the preferred one:

```
interface enp3s0
 ipv4 address 100.64.3.252/22
 vrrp 1 address 100.64.3.254
 vrrp 1 priority 200
 vrrp 1 track enp4s0 decrement 150
 exit
```

On the other box, the same, with its own address and a lower priority:

```
interface enp3s0
 ipv4 address 100.64.3.251/22
 vrrp 1 address 100.64.3.254
 vrrp 1 priority 100
 vrrp 1 track enp4s0 decrement 150
 exit
```

# What each part does

| Part | What it does and why |
|------|----------------------|
| `vrid` (the number after `vrrp`) | **It must be the same on both boxes**, and different from that of any other pair in the same broadcast domain. It tells which election each advertisement is about, and the virtual MAC comes from it (`00:00:5e:00:01:<vrid>`) |
| Virtual MAC | **It is what keeps the subscriber from needing to know anything.** Whoever takes over the address also takes over that MAC and sends a gratuitous ARP. The CPE that had that address in its ARP table keeps sending to the same MAC, and the frame starts arriving at the other box, without anyone clearing a cache anywhere |
| `priority` | **It is your statement of who should keep the service.** Higher wins, and a box that comes back from maintenance **takes back** the address, because that is what the configuration says. 255 is refused: the RFC reserves that value for the address owner, and a box that shares the address with another is not the owner |
| `track` | **It is the failure nothing else covers.** A box with its uplink pulled stays alive and keeps advertising: it holds the gateway address and reaches nothing. With `track`, its priority drops by the decrement and the peer takes over |

**Choose the decrement** so that the drop takes the priority **below** the other's: 200 with a decrement of 150 becomes 50, against the peer's 100.

**Each side wants its own.** An address that moves on the subscriber side and nothing on the uplink side is a failover the return traffic does not follow. Configure a virtual router on each side, with a different `vrid`.

# IPv6 on the same `vrid`

**The same** `vrid` **serves IPv6** (from version 0.153.1 on). An IPv6 address in the same `vrrp <vrid>` creates the IPv6 virtual router (VRRPv3, RFC 5798) alongside the IPv4 one, with the same priority, the same `track` and the same preempt. This way the subscribers' IPv6 gateway changes boxes together with the IPv4 side:

```
interface enp3s0
 ipv6 address 2001:db8:1200:ab00::2/56
 ipv4 address 100.64.3.252/22
 vrrp 1 address 100.64.3.254
 vrrp 1 address fe80::1
 vrrp 1 address 2001:db8:1200:ab00::1
 vrrp 1 priority 200
 vrrp 1 track enp4s0 decrement 150
 exit
```

* The IPv6 router needs **one** link-local address (`fe80::...`). It is the first one it advertises and the gateway the subscribers point to (RFC 5798, section 5.2.9).
* `commit check` refuses an IPv6 router without a link-local, and a second link-local is refused on the spot.
* The IPv6 virtual MAC is `00:00:5e:00:02:<vrid>`, and whoever takes over sends an unsolicited Neighbor Advertisement.
* `show cgnat ha` shows both routers of the same `vrid`, the IPv6 one marked `ipv6`.

**The** `track` **applies to the router's family.** The dataplane only considers a tracked interface "up" if it has an address of the router's family.

* The box enables IPv6 (link-local only, without router advertisement) on the interface an IPv6 router tracks.
* For the IPv4 router, the tracked interface needs an IPv4 address, and `commit check` warns when it has none. An IPv6-only subscriber side, tracked by the uplink's IPv4 router, would never be seen as up.

# What is refused as you type

* An address with a mask (`100.64.3.254/22`): the virtual address is one of the addresses of the interface's subnet, not a subnet.
* Priority 255.
* An interface tracking itself: a port that went down has already stopped advertising, and what is worth tracking is the **other** side.

# What the virtual address does not do

**It does not answer ping.** Whoever is not the address owner does not answer ICMP for it. That is the default behavior of RFC 5798 (section 6.4.3), and it is what this box does.

* Monitoring should ping each box's **own** address: that is what says whether that box is alive.
* The virtual address only says which of the two holds it.
* Forwarding **through** it works normally, and that is what it exists for.

**It does not synchronize any session.** Ongoing connections drop on failover, as they do with any NAT. What does not change is the subscriber's public address, because in deterministic mode the mapping is a function of the configuration. The [High availability](/s/wiki-en/doc/high-availability-cMUVBBTFgL) page explains what this preserves and what it does not.

# How to know it worked

`show cgnat ha` shows each box's role:

```
prisma> show cgnat ha
  this box
    mapping fingerprint  e3b0c44298fc1c14
    pools                residencial

  role
    enp3s0 vrrp 1   master, holding the address
      address(es)        100.64.3.254
      virtual mac        00:00:5e:00:01:01
      priority           200
```

| Line | What it means |
|------|---------------|
| `mapping fingerprint` | The fingerprint of this box's CGNAT mapping |
| `pools` | This box's pools |
| `enp3s0 vrrp 1` | The port's role in this virtual router. `master, holding the address` means this box holds the address |
| `address(es)` | The virtual addresses |
| `virtual mac` | The virtual MAC |
| `priority` | The advertised priority |

**When some tracked port is down**, the priority line says both things: what is being advertised and what was configured. A box advertising less than what was configured is a box with a cable out, and not a VRRP problem.

`show interface <name>` shows the same role for a single port, on the `vrrp` line.

# See also

* [Interface: IPv6, box pair, OSPF and IS-IS](/s/wiki-en/doc/interface-ipv6-box-pair-ospf-and-is-is-Tu532lp6ew) — the overview of these topics
* [High availability](/s/wiki-en/doc/high-availability-cMUVBBTFgL) — the pair of boxes and what VRRP preserves
