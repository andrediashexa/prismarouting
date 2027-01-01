# BGP: peer groups and listen ranges

This page shows how to configure many similar neighbors at once (peer groups), how to remove a neighbor, and how a hub accepts sessions from any branch in a range without a `neighbor` for each one.


:::info
**In short:** a **peer group** is a template: you give the AS and the policy to the group and the members inherit them. A **listen range** (`bgp listen range`) makes the hub accept sessions opened from any address in a prefix, as members of a group.

:::

# Peer groups

Forty peerings are not forty stanzas. Declare the group, give it the AS, and the members inherit it:

```
router bgp 65000
 neighbor IX peer-group
 neighbor IX remote-as 65100
 neighbor 200.150.9.10 peer-group IX
 neighbor 200.150.9.11 peer-group IX
 exit
```


1. `neighbor IX peer-group`: creates the `IX` group.
2. `neighbor IX remote-as 65100`: the AS applies to all members.
3. The last two lines put two neighbors in the group.

When you complete `neighbor` with TAB, the box shows the existing neighbors with the AS of the other side next to them, and marks which names are groups: a group is not a router, and looking for it as if it were one costs time.

# Removing a neighbor

`no neighbor <neighbor>` removes the whole neighbor, in a single commit: first its sentences in each address family, last the `remote-as` and its membership in a peer group.

* A peer group that some member still refers to is refused, with the members: routing would take the members along with the group.
* A group that a listen range still refers to (below) is also refused, with the range.
* `no` applies in the block where it is typed: the same address in `router bgp 65000` and in `router bgp 65000 vrf red` are two neighbors.

# Accepting neighbors from a range

A hub with one session per branch would need one `neighbor` per branch, typed on the hub for each new branch. A **listen range** turns this around. Notice in the diagram that the branch is the one that opens the session, and the hub only accepts:

```mermaid
%%{init: {"theme": "base", "themeVariables": {"fontSize": "15px", "primaryColor": "#FFFFFF", "primaryBorderColor": "#B9C8BE", "primaryTextColor": "#14211A", "lineColor": "#6F8277", "edgeLabelBackground": "#FFFFFF", "clusterBkg": "#F5F8F6", "clusterBorder": "#D5E0D8", "actorBkg": "#FFFFFF", "actorBorder": "#B9C8BE", "noteBkgColor": "#FFF6DF", "noteBorderColor": "#E5B84A", "signalColor": "#4F6157", "signalTextColor": "#14211A", "sequenceNumberColor": "#FFFFFF"}, "flowchart": {"curve": "basis", "padding": 14, "nodeSpacing": 36, "rankSpacing": 70}}}%%
flowchart LR
    subgraph fil["Branches in 10.255.1.0/24"]
        F1["Branch 1<br/><small>10.255.1.2</small>"]
        F2["Branch 2<br/><small>10.255.1.6</small>"]
    end
    H(["<b>Prisma (hub)</b><br/><small>bgp listen range<br/>10.255.1.0/24</small>"])
    G["Peer group SPOKES<br/><small>AS, BFD, timers and policy</small>"]
    F1 -- "opens the session" --> H
    F2 -- "opens the session" --> H
    H -- "each accepted session<br/>becomes a member" --> G
    classDef prisma fill:#2FB52F,stroke:#1E8F1E,color:#FFFFFF
    classDef ext fill:#FFF6DF,stroke:#E5B84A,color:#3A2A05
    class H prisma
```

The accepted session becomes a member of the peer group: it takes the group's AS, BFD, timers and policy.

```
router bgp 4200000001
 neighbor SPOKES peer-group
 neighbor SPOKES remote-as external
 neighbor SPOKES bfd
 bgp listen range 10.255.1.0/24 peer-group SPOKES
 bgp listen limit 10
 address-family ipv4 unicast
  neighbor SPOKES import OVERLAY-IN
  neighbor SPOKES export OVERLAY-OUT
  neighbor SPOKES maximum-prefix 100
  exit-address-family
 exit
```

| Command | What it does | Default |
|---------|--------------|---------|
| `bgp listen range <prefix> peer-group <group>` | Accepts sessions from any address in the prefix, as members of the group. IPv4 or IPv6. Can be repeated. | none    |
| `bgp listen limit <1-65535>` | The maximum number of sessions all ranges together can have. The next one is refused. | 100     |

* `remote-as external` on the group accepts whatever AS the branch announces, as long as it is not this box's.
* The hub never opens these sessions: each branch configures the hub as an ordinary neighbor.
* TAB completes the group name after `peer-group`.

## What `commit check` refuses

Before touching routing:

* a range whose group was not declared, or has no `remote-as`: the sessions take their AS from it;
* a prefix with host bits, such as `10.9.9.1/24`: routing would keep `10.9.9.0/24`, and the box tells you to write it that way;
* two overlapping ranges in the same router: an address belongs to one range only.

# How to know it worked

In `show bgp summary`, a session accepted from a range is marked with `*`, and a last line counts these sessions against the limit (see [BGP: reading the session when something is wrong](/s/wiki-en/doc/bgp-reading-the-session-when-something-is-wrong-tb3Fqk2irD)).

# See also

* [BGP configuration](/s/wiki-en/doc/bgp-configuration-ykey7SaE44) — the overview
* [SD-WAN: hub and branches with BGP](/s/wiki-en/doc/sd-wan-hub-and-branches-with-bgp-OdC7VMFFDa) — a complete design with listen ranges, BFD, two hubs and the policy that separates the overlay
