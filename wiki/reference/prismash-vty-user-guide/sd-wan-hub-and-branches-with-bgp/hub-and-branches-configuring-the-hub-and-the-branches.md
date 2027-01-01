# Hub and branches: configuring the hub and the branches

This page gives the BGP of the hub, the BGP of a Prisma branch, and what a branch of another vendor needs to have. Use it after you type the policy on every box.


:::info
**In short:** the hub accepts its branches through a listen range, without naming any of them. Each branch names both hubs. One AS per site makes the hub pass one branch's routes on to the other with nothing extra.

:::

# The hub

```
configure
 router bgp 4200000001
  bgp router-id 10.1.0.1
  neighbor SPOKES peer-group
  neighbor SPOKES remote-as external
  neighbor SPOKES bfd
  neighbor SPOKES timers 3 9
  bgp listen range 10.255.1.0/24 peer-group SPOKES
  bgp listen limit 10
  neighbor 192.0.2.254 remote-as 64500
  address-family ipv4 unicast
   network 10.1.0.0/24
   neighbor SPOKES maximum-prefix 100
   neighbor SPOKES import OVERLAY-IN
   neighbor SPOKES export OVERLAY-OUT
   neighbor 192.0.2.254 maximum-prefix 1000
   neighbor 192.0.2.254 import UNDERLAY-IN
   neighbor 192.0.2.254 export UNDERLAY-OUT
   exit-address-family
  exit
 commit
```

| Line | What it does |
|------|--------------|
| `bgp listen range` | accepts a session from any address of the tunnels' prefix, as a member of `SPOKES` |
| `remote-as external` | accepts whatever AS the branch announces |
| `bgp listen limit` | the most branches the hub holds at once (100 when unset); the next one is refused |
| `192.0.2.254` | is the provider; leave these lines out on a hub that has none |

Hub B is the same, with its own AS, LAN, range and policy.

# A Prisma branch

```
configure
 router bgp 4200000011
  bgp router-id 10.11.0.1
  neighbor HUBS peer-group
  neighbor HUBS remote-as external
  neighbor HUBS bfd
  neighbor HUBS timers 3 9
  neighbor HUBS timers connect 5
  neighbor 10.255.1.1 peer-group HUBS
  neighbor 10.255.2.1 peer-group HUBS
  address-family ipv4 unicast
   network 10.11.0.0/24
   neighbor HUBS maximum-prefix 100
   neighbor HUBS import OVERLAY-IN
   neighbor HUBS export OVERLAY-OUT
   exit-address-family
  exit
 commit
```

`timers connect 5` matters here: only the branch opens the session, and without it a hub that comes back waits two minutes for its branches.

# A branch of another vendor

It needs the same as a Prisma branch, in its own words:

* eBGP to each hub's tunnel address, with its own private AS;
* BFD on each session;
* a short connect retry (5 seconds);
* announcing **only its LAN**.

If it announces more (its WAN, its tunnel subnets, a default route), the hubs' `OVERLAY-IN` drops it. This was measured: a branch announced all its connected networks and a default route to both hubs, and neither hub nor any other branch took any of it.

# Why branch to branch goes through the hub

A branch's LAN reaches the other branches because the hub passes it on. The hub learned it over eBGP and hands it to every other branch with **itself as the next hop**: every tunnel is a subnet of its own, so that is what eBGP does without being asked. `next-hop-self` is not needed with one AS per site.


:::info
If the branches share **one AS**, each one drops the others' routes as a loop. Then the hub needs `neighbor SPOKES as-override` in the address family, or each branch needs `allowas-in 1`. One AS per site avoids both.

:::

# Next step

[Hub and branches: failures, OSPF and how to check](/s/wiki-en/doc/hub-and-branches-failures-ospf-and-how-to-check-jgl7ybf9PY)
