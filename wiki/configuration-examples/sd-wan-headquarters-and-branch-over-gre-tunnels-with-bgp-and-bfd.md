# SD-WAN: headquarters and branch over GRE tunnels with BGP and BFD

A headquarters and a branch connected by GRE tunnels with eBGP and BFD, with two hubs: losing a tunnel or a hub moves the traffic in under a second, and nothing outside the tunnels (the WAN, the provider's default route) gets into what is inside, nor the other way around.

## What you will build

```mermaid
flowchart TB
    HA["Hub A · primary<br/>AS 4200000001<br/>LAN 10.1.0.0/24"]
    HB["Hub B · backup<br/>AS 4200000002<br/>LAN 10.2.0.0/24"]
    F1["Branch 1<br/>AS 4200000011<br/>LAN 10.11.0.0/24"]
    F1 ==>|"tun0 · GRE · eBGP + BFD<br/>10.255.1.0/30"| HA
    F1 ==>|"tun1 · GRE · eBGP + BFD<br/>10.255.2.0/30"| HB
```

One private AS per site (range 4200000000 to 4294967294), eBGP on every tunnel and BFD on every session. The hub does not name any branch: it accepts every session that comes from the tunnel range, so adding a branch only touches the branch. Hub B announces with its AS prepended once, and that is why hub A is the primary.

## The complete configuration

The policy is the same on every box: what goes inside the tunnels is only the sites' LANs, and `default-action reject` makes this a guarantee, not a list of the leaks someone remembered.

### Hub A

```
interface enp1s0
 description wan
 ipv4 address 192.0.2.10/24
 no shutdown
 exit
interface enp2s0
 description lan-matriz
 ipv4 address 10.1.0.1/24
 no shutdown
 exit
interface tun0
 description filial-1
 tunnel mode gre
 tunnel source 192.0.2.10
 tunnel destination 198.51.100.2
 ipv4 address 10.255.1.1/30
 mtu 1476
 tcp-mss 1436
 exit
policy-options
 as-path LOCAL ^$
 prefix-list UNDERLAY
  0.0.0.0/0
  192.0.2.0/24
  198.51.100.0/24
  203.0.113.0/24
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
 exit
! routing
router static
 0.0.0.0/0 next-hop 192.0.2.254 description wan
 exit
router bgp 4200000001
 bgp router-id 10.1.0.1
 neighbor SPOKES peer-group
 neighbor SPOKES remote-as external
 neighbor SPOKES bfd
 neighbor SPOKES timers 3 9
 bgp listen range 10.255.1.0/24 peer-group SPOKES
 bgp listen limit 10
 address-family ipv4 unicast
  network 10.1.0.0/24
  neighbor SPOKES maximum-prefix 100
  neighbor SPOKES import OVERLAY-IN
  neighbor SPOKES export OVERLAY-OUT
  exit-address-family
 exit
```

### Branch 1

```
interface enp1s0
 description wan
 ipv4 address 198.51.100.2/30
 no shutdown
 exit
interface enp2s0
 description lan-filial-1
 ipv4 address 10.11.0.1/24
 no shutdown
 exit
interface tun0
 description hub-a
 tunnel mode gre
 tunnel source 198.51.100.2
 tunnel destination 192.0.2.10
 ipv4 address 10.255.1.2/30
 mtu 1476
 tcp-mss 1436
 exit
interface tun1
 description hub-b
 tunnel mode gre
 tunnel source 198.51.100.2
 tunnel destination 203.0.113.10
 ipv4 address 10.255.2.2/30
 mtu 1476
 tcp-mss 1436
 exit
policy-options
 as-path LOCAL ^$
 prefix-list UNDERLAY
  0.0.0.0/0
  192.0.2.0/24
  198.51.100.0/24
  203.0.113.0/24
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
   from as-path LOCAL
   then accept
   exit
  default-action reject
  exit
 exit
! routing
router static
 0.0.0.0/0 next-hop 198.51.100.1 description wan
 exit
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
```

Hub B is the same as A with its AS, its LAN, its tunnel (`10.255.2.1/30`), its range (`10.255.2.0/24`) and, in the `lans` term of `OVERLAY-OUT`, `set as-path-prepend 4200000002`: that is what makes it the backup. Each new branch is a copy of Branch 1 with its AS, its LAN and its pair of tunnel addresses.

## What to change for your case

| In the example | Change to | Careful |
|----------------|-----------|---------|
| `192.0.2.10`, `198.51.100.2`, `203.0.113.10` | the WAN addresses of hub A, the branch and hub B | they are the underlay: the tunnels need a route between them |
| `192.0.2.0/24` and neighbors in `UNDERLAY` | your WAN prefixes | everything in that list is refused from inside the tunnels |
| `10.0.0.0/8`, `10.255.0.0/16` | the space of your LANs and that of the tunnel subnets | `upto /24` accepts LANs up to /24 |
| `timers connect 5` | keep it   | only the branch opens the session, and without it a hub that comes back waits two minutes for the branches |
| `mtu 1476`, `tcp-mss 1436` | keep it on GRE over Ethernet | 1500 minus the 24 bytes of GRE |


:::warning
**A branch from another vendor may announce only its LAN.** If it announces the WAN, the tunnel subnets or a default route, the hubs' `OVERLAY-IN` drops it, and that is what you want.

:::


:::info
**Branch to branch goes through the hub.** There is no tunnel between branches: traffic goes up to the hub and down to the other one. The hub needs capacity for that.

:::

## How to apply


1. `configure` and paste each box's block on its own box; BGP and the policy go as the VTY knows them, and the definitive check is `commit check`.
2. `commit check`, then `commit`. With remote access, `commit confirmed 5`.
3. `save` on each box.

# How to check

```
prisma> show interface terse
prisma> show bgp summary
```

* `show interface terse` shows `tun0` and `tun1` `up`, with the tunnel addresses.
* Each BGP session with the hubs shows as established, and BFD is up on each one.


:::success
Bringing down hub A's tunnel moves the branch's traffic to hub B in under a second, and hub A coming back returns the traffic to it.

:::

# See also

* [SD-WAN: hub and branches with BGP](/s/wiki/doc/sd-wan-hub-and-branches-with-bgp-OdC7VMFFDa) — the design, the policy and what each failure costs
* [GRE and IPIP tunnels](/s/wiki/doc/gre-and-ipip-tunnels-HVTdzZtzsV) — the tunnel lines
* [BGP configuration](/s/wiki/doc/bgp-configuration-ykey7SaE44) — neighbors and policies
