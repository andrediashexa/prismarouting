# SD-WAN: hub and branches with BGP

This page shows how to join a headquarters and its branches over tunnels with eBGP and BFD, with two hubs. It is for you if you design and configure the hub and the branches; the branches may be Prisma boxes or routers of another vendor.


:::info
**In short:** each site has a private AS and speaks eBGP with both hubs over tunnels. One branch reaches another through the hub. Losing a tunnel or a hub moves the traffic in under a second (thanks to BFD). A policy stops anything from crossing between the network inside the tunnels and the providers' network.

:::

This page assumes the tunnels exist. How to make a tunnel is in [GRE and IPIP tunnels](/s/wiki-en/doc/gre-and-ipip-tunnels-HVTdzZtzsV) and [WireGuard tunnels](/s/wiki-en/doc/wireguard-tunnels-XwOVnIMyo2); the BGP commands, one by one, are in [BGP configuration](/s/wiki-en/doc/bgp-configuration-ykey7SaE44).

A few terms:

* **Hub**: the central site (headquarters), where the branches' tunnels arrive.
* **eBGP**: BGP between different autonomous systems (AS).
* **BFD**: a protocol that finds out in a fraction of a second that the other side stopped answering.

# The design

Notice that each branch has one tunnel to each hub, and that only hub A talks to the provider in this example.

```mermaid
%%{init: {"theme": "base", "themeVariables": {"fontSize": "15px", "primaryColor": "#FFFFFF", "primaryBorderColor": "#B9C8BE", "primaryTextColor": "#14211A", "lineColor": "#6F8277", "edgeLabelBackground": "#FFFFFF", "clusterBkg": "#F5F8F6", "clusterBorder": "#D5E0D8", "actorBkg": "#FFFFFF", "actorBorder": "#B9C8BE", "noteBkgColor": "#FFF6DF", "noteBorderColor": "#E5B84A", "signalColor": "#4F6157", "signalTextColor": "#14211A", "sequenceNumberColor": "#FFFFFF"}, "flowchart": {"curve": "basis", "padding": 14, "nodeSpacing": 36, "rankSpacing": 70}}}%%
flowchart TB
    ISP["Provider<br/><small>192.0.2.254, AS 64500</small>"]
    subgraph hubs["Headquarters: two hubs"]
        HA(["<b>Hub A, primary</b><br/><small>AS 4200000001</small>"])
        HB(["<b>Hub B, backup</b><br/><small>AS 4200000002<br/>announces with prepend</small>"])
    end
    subgraph filiais["Branches"]
        B1(["<b>Branch 1, Prisma</b><br/><small>AS 4200000011</small>"])
        B2["Branch 2, another vendor<br/><small>AS 4200000012</small>"]
    end
    ISP -- "eBGP outside the tunnels:<br/>nothing from the overlay crosses" --- HA
    B1 == "tunnel: eBGP + BFD" ==> HA
    B2 == "tunnel: eBGP + BFD" ==> HA
    B1 -. "backup tunnel" .-> HB
    B2 -. "backup tunnel" .-> HB
    classDef prisma fill:#2FB52F,stroke:#1E8F1E,color:#FFFFFF
    classDef ext fill:#FFF6DF,stroke:#E5B84A,color:#3A2A05
    class HA,HB,B1 prisma
    class ISP ext
```

* **One private AS per site**, from the range 4200000000-4294967294 (RFC 6996), and **eBGP** on every tunnel. Every vendor speaks it, it runs over any tunnel because it is unicast, and the AS path itself stops loops through the hubs.
* **BFD on every session**, so that a dead path is found in under a second, and not at the end of the BGP hold time.
* **The hub names no branch.** It accepts every session coming from the tunnel addresses, through a *listen range*; adding a branch touches only the branch.
* **Hub A is the primary**: hub B announces with its AS repeated once (*prepend*), so both directions prefer hub A, and hub B carries traffic only when hub A cannot.

# The addresses in the example

| Site | AS  | LAN | Tunnel addresses |
|------|-----|-----|------------------|
| Hub A | 4200000001 | 10\.1.0.0/24 | 10\.255.1.0/24, a /30 per branch (the hub is `.1`, `.5`, ...) |
| Hub B | 4200000002 | 10\.2.0.0/24 | 10\.255.2.0/24, the same way |
| Branch 1 | 4200000011 | 10\.11.0.0/24 | 10\.255.1.2 to hub A, 10.255.2.2 to hub B |
| Branch 2 | 4200000012 | 10\.12.0.0/24 | 10\.255.1.6 to hub A, 10.255.2.6 to hub B |

# The steps, in order

| Page | What it answers |
|------|-----------------|
| [Hub and branches: the policy that keeps the inside and the outside apart](/s/wiki-en/doc/hub-and-branches-the-policy-that-keeps-the-inside-and-the-outside-apart-dvGbRoklcP) | The policy you type on every box, and what changes on a branch and on hub B |
| [Hub and branches: configuring the hub and the branches](/s/wiki-en/doc/hub-and-branches-configuring-the-hub-and-the-branches-tQUzkVzg1f) | The BGP of the hub and of a Prisma branch, and what to ask of a branch of another vendor |
| [Hub and branches: failures, OSPF and how to check](/s/wiki-en/doc/hub-and-branches-failures-ospf-and-how-to-check-jgl7ybf9PY) | How much traffic a failure costs, OSPF over a tunnel, and what to look at in the end |

# See also

* [BGP configuration](/s/wiki-en/doc/bgp-configuration-ykey7SaE44): listen ranges, peer groups and every neighbor statement
* [Routing policy (policy-options)](/s/wiki-en/doc/routing-policy-policy-options-WXZOz2enzp): everything a policy takes
* [GRE and IPIP tunnels](/s/wiki-en/doc/gre-and-ipip-tunnels-HVTdzZtzsV): the tunnels and the underlay VRF
* [WireGuard tunnels](/s/wiki-en/doc/wireguard-tunnels-XwOVnIMyo2): the encrypted tunnel
* [IPsec tunnels](/s/wiki-en/doc/ipsec-tunnels-ldcUgBR7wA): the tunnel for a router of another vendor
* [SD-WAN: path selection by link quality](/s/wiki-en/doc/sd-wan-path-selection-by-link-quality-qRnqztAYNo): measuring each tunnel's loss, latency and jitter, and taking the traffic off a bad path
