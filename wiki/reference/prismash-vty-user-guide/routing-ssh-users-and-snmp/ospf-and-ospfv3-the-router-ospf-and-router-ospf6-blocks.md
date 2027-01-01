# OSPF and OSPFv3: the router ospf and router ospf6 blocks

This page lists the commands of the `router ospf` (OSPF for IPv4) and `router ospf6` (OSPFv3, for IPv6) blocks. **OSPF** is the protocol the routers in your network use to exchange routes with each other.


:::info
**In short:** `router ospf` and `router ospf6` are **separate instances**, and they do not bring the interface in the same way. In OSPFv2 the interface joins with `network <prefix> area <area>` in the block. In OSPFv3 it joins with `ipv6 ospf6 area <area>` **in the interface block**.

:::

# Two instances, not two halves

`router ospf` carries IPv4; `router ospf6` carries IPv6. A box can run both at the same time.

# Example: OSPFv3 on an interface

```
configure
 router ospf6
  ospf6 router-id 10.0.0.1
  exit
 interface enp1s0
  ipv6 ospf6 area 0
  exit
 commit
```


1. `router ospf6` creates the OSPFv3 instance; `ospf6 router-id` gives it an identifier.
2. In the `interface enp1s0` block, `ipv6 ospf6 area 0` puts the port in area 0.
3. `commit` applies.


:::warning
If you type only `router ospf6` and expect it to find the interfaces on its own, the configuration is accepted and no adjacency comes up: the line on the interface is missing.

:::

# What the `router ospf` block offers

## Identity and interfaces

| Command | Argument | What it does |
|---------|----------|--------------|
| `ospf router-id` | `<A.B.C.D>` | this box's identifier in OSPF |
| `network` | `<A.B.C.D/M> area <area>` | runs OSPF on the interfaces this prefix covers |
| `area`  | `<area> ...` | settings for an area, in FRR syntax |
| `passive-interface` | `<interface>` | runs OSPF on the interface without sending hellos — which every subscriber-facing port should be. FRR stores this as `ip ospf passive` in the interface block |
| `neighbor` | `<A.B.C.D> [poll-interval <n>] [priority <n>]` | a neighbor on a non-broadcast network |

## What to advertise

| Command | Argument | What it does |
|---------|----------|--------------|
| `default-information originate` | `[always] [metric <n>] [metric-type 1\|2] [route-map <name>\|policy <policy>]` | advertises `0.0.0.0/0`; with `policy`, while there is a route the policy accepts ([Routing policy](/s/wiki-en/doc/routing-policy-policy-options-WXZOz2enzp)) |
| `export` | `<policy>` | exports into OSPF what a `policy-options` policy accepts; what no term accepts is **not** exported |
| `redistribute connected\|static\|bgp\|isis` | `[metric <n>] [metric-type 1\|2] [route-map <name>]` | injects routes from another source. `bgp` on an edge box is a whole table inside the IGP: give it a route-map |

## Costs and timers

| Command | Argument | What it does |
|---------|----------|--------------|
| `auto-cost reference-bandwidth` | `<1-4294967>` | in Mbit/s. Without it, every link from 100 Mbit/s up costs 1, and on a 10G box there is no path choice |
| `maximum-paths` | `<1-256>` | how many equal-cost paths to install |
| `log-adjacency-changes` | `[detail]` | logs each adjacency change |
| `timers throttle spf` | `<delay> <initial-hold> <max-hold>` | in milliseconds |
| `distance` | `<1-255>` | administrative distance |

# What the `router ospf6` block offers

| Command | Argument | What it does |
|---------|----------|--------------|
| `ospf6 router-id` | `<A.B.C.D>` | this box's identifier in OSPFv3; it has the form of an IPv4 address and is not an address |
| `area`  | `<area> ...` | settings for an area |
| `redistribute connected\|static\|bgp\|isis` | `[route-map <name>]` | injects routes from another source |
| `default-information originate` | `[always] [metric <n>] [metric-type 1\|2] [route-map <name>]` | advertises `::/0` |
| `auto-cost reference-bandwidth` | `<1-4294967>` | as in OSPF   |
| `maximum-paths` | `<1-256>` | how many equal-cost paths to install |
| `log-adjacency-changes` | `[detail]` | logs each adjacency change |
| `timers throttle spf` | `<delay> <initial-hold> <max-hold>` | in milliseconds |
| `distance` | `<1-255>` | administrative distance |

There is no `network` and no `export` in OSPFv3: the interface joins through the `ipv6 ospf6 area` line in its block.

# Exporting by policy

`export <policy>` refuses a policy that depends on what only a BGP route carries — community, AS-path, local-preference, prepend, next hop —, instead of silently ignoring it. Policies are written in `policy-options`, described in [Routing policy](/s/wiki-en/doc/routing-policy-policy-options-WXZOz2enzp). `test policy <policy> <prefix>` tells you what it does to a route before it is applied.

The OSPF statements that go **on the interface** (`ip ospf ...`, `ipv6 ospf6 ...`) are in [Interface configuration](/s/wiki-en/doc/interface-configuration-1Pq7NRieCn). A different MTU on the two sides stalls the adjacency: see [Three routing traps](/s/wiki-en/doc/three-routing-traps-hIiMKtDbRK).

# Next step

* [IS-IS and draining for maintenance](/s/wiki-en/doc/is-is-and-draining-for-maintenance-voigAeKpql)
