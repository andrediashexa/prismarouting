# See the route table and the daemons

This page shows how to see what the box actually forwards, and which routing programs are running. Use it when traffic does not pass and the route "seems to be there".


:::info
**In short:** use `show route`, not `show ip route`. `show route` answers from the table that forwards packets (VPP's). `show ip route` answers from FRR's table, which can be correct while the box drops the traffic. To compare the two, `show route verbose`.

:::

# Three tables, one that forwards

Three tables hold routes on this box, and only one forwards packets. The **RIB** is the list of routes routing decided on; the **FIB** is the table used to forward.

Notice in the drawing that each command asks a different table, and that the route must cross two copies before it reaches the one that forwards.

```mermaid
%%{init: {"theme": "base", "themeVariables": {"fontSize": "15px", "primaryColor": "#FFFFFF", "primaryBorderColor": "#B9C8BE", "primaryTextColor": "#14211A", "lineColor": "#6F8277", "edgeLabelBackground": "#FFFFFF", "clusterBkg": "#F5F8F6", "clusterBorder": "#D5E0D8", "actorBkg": "#FFFFFF", "actorBorder": "#B9C8BE", "noteBkgColor": "#FFF6DF", "noteBorderColor": "#E5B84A", "signalColor": "#4F6157", "signalTextColor": "#14211A", "sequenceNumberColor": "#FFFFFF"}, "flowchart": {"curve": "basis", "padding": 14, "nodeSpacing": 36, "rankSpacing": 70}}}%%
flowchart LR
    subgraph caixa["Inside the box"]
        F["FRR RIB<br/><small>what routing decided</small>"]
        K["Kernel FIB<br/><small>what FRR installed</small>"]
        V(["<b>VPP FIB</b><br/><small>what forwards packets</small>"])
    end
    A["show ip route"]
    B["show route"]
    F -- "FRR installs it<br/>in Linux" --> K
    K -- "copied to the dataplane<br/>(netlink / linux_nl)" --> V
    A -. "asks here" .-> F
    B -. "asks here" .-> V
    classDef prisma fill:#2FB52F,stroke:#1E8F1E,color:#FFFFFF
    class V prisma
```

# Which command to use

| Command | Answers from | Use it when |
|---------|--------------|-------------|
| `show route` | **VPP FIB**  | it is the normal question: what this box forwards |
| `show route verbose` | both, compared | traffic does not pass and the route "is there" |
| `show route <prefix>` | both, for one destination | investigating a specific destination |
| `show ip route` | FRR RIB (passed on to `vtysh`) | checking what FRR decided, not what the box does |

# Example

```
prisma> show route
  Destination    Next hop    Interface Kind
  0.0.0.0/0      200.150.0.1 enp2s0    forward
  200.150.0.0/24 -           enp2s0    connected
  203.0.113.0/24 200.150.0.1 enp2s0    forward

  3 entries carrying traffic
```

The columns are as wide as what the box actually has. When a route does not fit on the console — a long IPv6 prefix, for example —, each route becomes a small block, with `via:`, `on:` and `kind:` on their own lines, instead of a table the terminal would break in the middle.


:::warning
`show ip route` answers from FRR's table. On a box that is dropping the traffic, the route shows up there **present and correct** — because what forwards is the VPP FIB, and FRR's answer says nothing about whether the route got there.

When traffic does not pass and the route looks right, use `show route verbose`: it compares the two and marks where they disagree.

:::

# How to read the comparison

The VPP column says what VPP **has** — `forward`, `connected`, `local`, `neighbour`, `drop` or `absent` — and not yes/no. A prefix VPP drops on purpose and one it has never heard of are different situations, with different causes.

Local addresses and routes through interfaces VPP does not own — the management one, for example — are **not** marked as a disagreement. They are in FRR and absent from the FIB correctly and forever.

# Which daemons run

Each protocol is a separate FRR program (daemon):

| Daemon | When it runs |
|--------|--------------|
| `zebra`, `mgmtd`, `staticd` | always start |
| `bgpd`, `ospfd`, `ospf6d`, `isisd` | enabled by the installer — the Debian package ships them off, and a box installed without this offered the protocols in the VTY without running any of them |
| `bfdd` (BFD sessions) | started by the routing container itself when it comes up; that is why it also arrives through a patch upgrade, but only from the next reboot on |

`commit check` refuses a `router <protocol>` whose daemon is not up:

```
error: router bgp 65001: bgpd is not running
    the statement would commit and reach nothing. Enable bgpd in
    /etc/frr/daemons and restart frr
```

The boot self-test reports which ones are answering.

# Next step

* [Three routing traps](/s/wiki-en/doc/three-routing-traps-hIiMKtDbRK)
