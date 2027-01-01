# SD-WAN: traffic steering by prefix and DSCP

This page shows how to send a LAN's traffic over a tunnel you choose, when it goes to a prefix, carries a DSCP mark, or both: voice over one link, a site over another. The rest goes where the routing table sends it. It is for you if you already have tunnels between your sites.


:::info
**In short:** the `traffic-steering` block overrides the routing table only for the traffic a rule takes. When the rule's tunnel cannot carry it (it went down, it was demoted by its measured quality, or its BFD session went down), the traffic goes back to where the routing table sends it, by itself.

:::

**DSCP** is a mark in the IP header that says what kind of traffic a packet is; voice usually comes marked as `ef`. **BFD** is a protocol that finds out in a fraction of a second that the other side stopped answering.

# How it works

The diagram shows the branch from the example below: traffic arriving from the LAN goes through the rules, and each rule picks a tunnel. What no rule takes follows the routing table.

```mermaid
%%{init: {"theme": "base", "themeVariables": {"fontSize": "15px", "primaryColor": "#FFFFFF", "primaryBorderColor": "#B9C8BE", "primaryTextColor": "#14211A", "lineColor": "#6F8277", "edgeLabelBackground": "#FFFFFF", "clusterBkg": "#F5F8F6", "clusterBorder": "#D5E0D8", "actorBkg": "#FFFFFF", "actorBorder": "#B9C8BE", "noteBkgColor": "#FFF6DF", "noteBorderColor": "#E5B84A", "signalColor": "#4F6157", "signalTextColor": "#14211A", "sequenceNumberColor": "#FFFFFF"}, "flowchart": {"curve": "basis", "padding": 14, "nodeSpacing": 36, "rankSpacing": 70}}}%%
flowchart LR
    subgraph lan["LAN (interface ens20)"]
        U["Branch users"]
    end
    P(["<b>Prisma</b><br/><small>traffic-steering<br/>checks each rule</small>"])
    subgraph saidas["Where the packet leaves"]
        T0["tun0<br/><small>tunnel to headquarters</small>"]
        T1["tun1<br/><small>tunnel to branch B</small>"]
        RT["Routing table<br/><small>the normal path</small>"]
    end
    U -- "packets arrive" --> P
    P -- "voice (EF) to 198.51.100.128/25<br/>rule VOZ-MATRIZ" --> T0
    P -- "voice (EF) to another destination: VOZ<br/>203.0.113.0/24: FILIAL-B" --> T1
    P -- "the rest, or when<br/>the tunnel cannot carry it" --> RT
    classDef prisma fill:#2FB52F,stroke:#1E8F1E,color:#FFFFFF
    classDef ext fill:#FFF6DF,stroke:#E5B84A,color:#3A2A05
    class P prisma
```

# Example, explained

```
configure
 traffic-steering
  interface ens20
  rule FILIAL-B
   match destination 203.0.113.0/24
   via tun1
   exit
  rule VOZ
   match dscp ef
   via tun1
   exit
  rule VOZ-MATRIZ
   match destination 198.51.100.128/25
   match dscp ef
   via tun0
   exit
  exit
 commit
```

* `interface ens20`: the rules apply to the traffic arriving on the LAN `ens20`.
* `FILIAL-B`: everything to 203.0.113.0/24, with any DSCP, leaves by `tun1`.
* `VOZ`: every EF packet leaves by `tun1`.
* `VOZ-MATRIZ`: an EF packet to 198.51.100.128/25 leaves by `tun0`.

# The statements

| Statement | Where | What it does |
|-----------|-------|--------------|
| `traffic-steering` | configuration mode | the level; `no traffic-steering` takes the whole block out |
| `interface <interface>` | inside it | a LAN the rules apply to, for the traffic arriving on it; repeatable |
| `rule <name>` | inside it | a rule, made by entering it: 1 to 32 letters, digits, `.`, `_` or `-` |
| `match destination <prefix>` | inside the rule | the destination prefix it takes, IPv4 or IPv6; without it, any destination |
| `match dscp <value>` | inside the rule | the DSCP mark it takes: 0 to 63, `ef`, `af11` to `af43`, `cs0` to `cs7` or `default`; the two ECN bits are not read; without it, any DSCP |
| `via tun<n>` | inside the rule | the tunnel its traffic leaves by |

Each statement is taken out with `no` in front: `no interface <interface>`, `no rule <name>`, and inside the rule `no match destination`, `no match dscp`, `no via`.

# How the box decides

* **The most specific prefix decides between rules**, as on any router. In the example, an EF packet to 198.51.100.200 leaves by tun0 (the /25 of VOZ-MATRIZ), any other EF packet by tun1 (VOZ), and anything to 203.0.113.0/24 by tun1, whatever its DSCP (FILIAL-B).
* **The box's own traffic stays where it is.** A packet to one of the box's addresses, or to a subnet it is connected to, is never steered, even with a rule for any destination.
* **IPv4 and IPv6.** A rule with a destination steers the destination's family; a rule with only a DSCP steers each family its tunnel has an address of.

# What `commit check` refuses

Before it touches the dataplane, `commit check` refuses:

* a rule that takes nothing (no destination and no DSCP), or that has no tunnel;
* a tunnel the configuration does not have, or with no address of the rule's family;
* two rules with the same match (`dscp ef` and `dscp 46` are the same);
* a rule for a destination inside a subnet the box is connected to;
* an interface that is a tunnel, a loopback or a VLAN sub-interface, or that has CGNAT;
* interfaces in different VRFs, or a rule's tunnel in a VRF other than theirs;
* a VRF numbered 2147483000 to 2147483646: these are the tables steering uses.

# Next step

[Traffic steering: when the tunnel fails and how to follow it](/s/wiki-en/doc/traffic-steering-when-the-tunnel-fails-and-how-to-follow-it-edooEJPjke)

# See also

* [SD-WAN: path selection by link quality](/s/wiki-en/doc/sd-wan-path-selection-by-link-quality-qRnqztAYNo): the demotion that takes a rule off its tunnel
* [SD-WAN: hub and branches with BGP](/s/wiki-en/doc/sd-wan-hub-and-branches-with-bgp-OdC7VMFFDa): the tunnels between the sites
* [GRE and IPIP tunnels](/s/wiki-en/doc/gre-and-ipip-tunnels-HVTdzZtzsV): the tunnels
