# CGNAT 4: announce the pool and save

Fourth step of the CGNAT guide: let the internet know that the pool's public prefix is reached through this box, and write the configuration to disk.

# 7. Let the internet know how to get back to the pool

Traffic leaves with source `203.0.113.x`. For the reply to come back, the internet needs to know that `203.0.113.0/28` is reached through this box. See the return path in the diagram:

```mermaid
%%{init: {"theme": "base", "themeVariables": {"fontSize": "15px", "primaryColor": "#FFFFFF", "primaryBorderColor": "#B9C8BE", "primaryTextColor": "#14211A", "lineColor": "#6F8277", "edgeLabelBackground": "#FFFFFF", "clusterBkg": "#F5F8F6", "clusterBorder": "#D5E0D8", "actorBkg": "#FFFFFF", "actorBorder": "#B9C8BE", "noteBkgColor": "#FFF6DF", "noteBorderColor": "#E5B84A", "signalColor": "#4F6157", "signalTextColor": "#14211A", "sequenceNumberColor": "#FFFFFF"}, "flowchart": {"curve": "basis", "padding": 14, "nodeSpacing": 36, "rankSpacing": 70}}}%%
flowchart RL
    subgraph inet["Internet"]
        X["Website"]
        U["Upstream<br/><small>AS 64500</small>"]
    end
    P(["<b>Prisma</b><br/><small>AS 65000</small>"])
    S["Subscriber<br/><small>100.64.0.5</small>"]
    P -. "announces 203.0.113.0/28<br/>in BGP" .-> U
    X -- "reply to 203.0.113.5" --> U
    U -- "knows the /28<br/>is behind Prisma" --> P
    P -- "translates back to<br/>100.64.0.5" --> S
    classDef prisma fill:#2FB52F,stroke:#1E8F1E,color:#FFFFFF
    class P prisma
```

There are two ways:

| Way | When to use |
|-----|-------------|
| The upstream points a static route to the pool, with next hop `198.51.100.2` | A link to a single provider that agrees to configure the route |
| The box itself announces the prefix in BGP | The normal way in an ISP with its own AS |

## Announcing the pool in BGP

To announce from here, the prefix needs to exist in the routing table (the `blackhole` route does that) and be declared in BGP:

```
configure
 router static
  203.0.113.0/28 next-hop blackhole description pool residencial
  exit
 router bgp 65000
  bgp router-id 198.51.100.2
  neighbor 198.51.100.1 remote-as 64500
  neighbor 198.51.100.1 maximum-prefix 10000
  address-family ipv4 unicast
   network 203.0.113.0/28
  exit-address-family
  exit
 commit
```

From `router bgp` inward the syntax is the routing one (FRR), and the VTY hands these lines to it as they were typed.


:::info
The `blackhole` route (a route that discards) does not trap any subscriber traffic: CGNAT handles the packet before the route lookup. It only gives BGP something to announce.

:::

## The `commit` warnings

**If you forget the announcement** and the box has BGP, `commit check` warns you. The warning already carries the two lines that fix it:

```
warning: pool 'dinamico': nothing here announces 203.0.113.16/28
    subscribers behind it would be translated to an address the internet cannot route back to
    announce it from another box, or originate it here with
    '203.0.113.16/28 next-hop blackhole' under 'router static', and 'network 203.0.113.16/28' under the BGP address family
```

The route the warning suggests is a `router static` route like the one above, and you type it there as it is printed. This warning does not refuse the commit, because announcing the pool from another device is a valid design.

**Without** `**maximum-prefix**`, `commit` also warns, and rightly so: a neighbor that leaks the full table fills the box's memory.

```
warning: this eBGP session has no 'maximum-prefix': a peer that leaks a full
    table fills this box and nothing here stops it. 'neighbor 198.51.100.1
    maximum-prefix 10000' tears the session down instead of the box
    neighbor 198.51.100.1 remote-as 64500
```

# 8. Save

```
prisma# [edit] exit
prisma> save
```

```
configuration saved to /etc/prisma-routing/prisma-routing.conf
```


:::warning
`commit` makes it take effect now. `save` writes it to disk. Without `save`, everything in this guide is gone at the next boot.

:::

# Next step

* Dynamic mode (`bpa`): [CGNAT 5: the IPFIX collector](/s/wiki-en/doc/cgnat-5-the-ipfix-collector-QMOjPnjxEK)
* Deterministic mode: [CGNAT 6: check with a subscriber](/s/wiki-en/doc/cgnat-6-check-with-a-subscriber-UdIRPRFtlo)
