# Hub and branches: the policy that keeps the inside and the outside apart

This page gives the routing policy you type on every Prisma box of the SD-WAN. It stops the network inside the tunnels and the providers' network from exchanging routes.


:::info
**In short:** four policies, two for the tunnel sessions and two for the provider's session. All of them end with `default-action reject`: whatever nobody foresaw is dropped.

:::

# Inside and outside: overlay and underlay

* The **overlay** is what goes inside the tunnels: the sites' LANs.
* The **underlay** is what is outside: the WAN addresses, the provider's default route, the internet.

Neither may reach the other. Two examples of what goes wrong:

* a route to a tunnel's own far end, learned through the tunnel, makes the tunnel route into itself;
* a default route learned from a branch pulls the hub's internet traffic into a tunnel.

# The policy

Type the same policy on every Prisma box:

```
configure
 policy-options
  as-path LOCAL ^$
  prefix-list UNDERLAY
   0.0.0.0/0
   192.0.2.0/24
   exit
  policy-statement OVERLAY-IN
   term underlay
    from prefix-list UNDERLAY
    then reject
    exit
   term tunnels
    from route-filter 10.255.0.0/16 orlonger
    then reject
    exit
   term lans
    from route-filter 10.0.0.0/8 upto /24
    then accept
    exit
   default-action reject
   exit
  policy-statement OVERLAY-OUT
   term tunnels
    from route-filter 10.255.0.0/16 orlonger
    then reject
    exit
   term lans
    from route-filter 10.0.0.0/8 upto /24
    then accept
    exit
   default-action reject
   exit
  policy-statement UNDERLAY-IN
   term overlay
    from route-filter 10.0.0.0/8 orlonger
    then reject
    exit
   default-action accept
   exit
  policy-statement UNDERLAY-OUT
   term overlay
    from route-filter 10.0.0.0/8 orlonger
    then reject
    exit
   default-action reject
   exit
  exit
 commit
```

| Policy | Applied | What it guarantees |
|--------|---------|--------------------|
| `OVERLAY-IN` | on the tunnel sessions, inbound | from a tunnel, only the sites' LANs: never a default route, a WAN prefix or a tunnel subnet |
| `OVERLAY-OUT` | on the tunnel sessions, outbound | into a tunnel, the same set and nothing else |
| `UNDERLAY-IN` | on the provider's session, inbound | nothing from the overlay's space is taken from outside |
| `UNDERLAY-OUT` | on the provider's session, outbound | no overlay prefix is announced to the provider |

`default-action reject` is what makes this a guarantee, and not a list of the leaks someone remembered: a prefix nobody foresaw is dropped.

**Adjust it to your network:**

* replace `192.0.2.0/24` with your WAN prefixes and `10.0.0.0/8` with your overlay's space;
* a hub that announces a public prefix of its own adds to `UNDERLAY-OUT` a term that accepts exactly that prefix.

# What changes by site

| Site | Term | What to add | Why |
|------|------|-------------|-----|
| branch | `lans` of `OVERLAY-OUT` | `from as-path LOCAL` | the branch announces only what it originates (`^$` is an empty AS path). Without it, a branch passes one hub's routes to the other and becomes a path between the hubs, the path a broken tunnel would send traffic down |
| hub B | `lans` of `OVERLAY-OUT` | `set as-path-prepend 4200000002` | this is what makes it the backup |


:::warning
**Write the policy on every box, either way.** Where the WAN is in a VRF of its own (`tunnel underlay vrf`), the two tables are already apart and the policy is a second guard. Where it cannot be (a WireGuard tunnel has no underlay VRF, and a hub with a BGP session to its provider in the main table), **the policy is the only guard**.

:::

# Next step

[Hub and branches: configuring the hub and the branches](/s/wiki-en/doc/hub-and-branches-configuring-the-hub-and-the-branches-tQUzkVzg1f)
