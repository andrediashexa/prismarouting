# SD-WAN: headquarters and branch over GRE tunnels with BGP and BFD

This example connects a headquarters and a branch over GRE tunnels, with two hubs. Losing a tunnel or a hub moves the traffic in under a second, and nothing outside the tunnels (the WAN, the provider's default route) gets into what is inside, nor the other way around.


:::info
**In short:** each site has a private AS. The branch builds a **GRE** tunnel to each hub and speaks **eBGP** with **BFD** on each one. A policy that is the same on every box lets only the sites' LANs through the tunnels.

:::

# The scenario

* **GRE** is a tunnel: it wraps packets between two boxes on top of the internet (the **underlay**, the network underneath). What passes inside the tunnels is the **overlay**.
* **eBGP** is BGP between different autonomous systems (AS); here, each site is an AS.
* **BFD** is a fast "heartbeat" between two boxes: it detects in under a second that the other side is gone, well before the BGP timers.

Notice that the branch has two tunnels, one to each hub, and that hub B is the backup because it announces a longer path.

```mermaid
%%{init: {"theme": "base", "themeVariables": {"fontSize": "15px", "primaryColor": "#FFFFFF", "primaryBorderColor": "#B9C8BE", "primaryTextColor": "#14211A", "lineColor": "#6F8277", "edgeLabelBackground": "#FFFFFF", "clusterBkg": "#F5F8F6", "clusterBorder": "#D5E0D8", "actorBkg": "#FFFFFF", "actorBorder": "#B9C8BE", "noteBkgColor": "#FFF6DF", "noteBorderColor": "#E5B84A", "signalColor": "#4F6157", "signalTextColor": "#14211A", "sequenceNumberColor": "#FFFFFF"}, "flowchart": {"curve": "basis", "padding": 14, "nodeSpacing": 36, "rankSpacing": 70}}}%%
flowchart TB
    subgraph matriz["Headquarters"]
        HA(["<b>Hub A · primary</b><br/><small>AS 4200000001<br/>LAN 10.1.0.0/24<br/>WAN 192.0.2.10</small>"])
        HB(["<b>Hub B · backup</b><br/><small>AS 4200000002<br/>LAN 10.2.0.0/24<br/>WAN 203.0.113.10</small>"])
    end
    F1(["<b>Branch 1</b><br/><small>AS 4200000011<br/>LAN 10.11.0.0/24<br/>WAN 198.51.100.2</small>"])
    F1 == "tun0 · GRE 10.255.1.0/30<br/>eBGP + BFD: preferred path" ==> HA
    F1 == "tun1 · GRE 10.255.2.0/30<br/>eBGP + BFD: repeated AS, backup" ==> HB
    classDef prisma fill:#2FB52F,stroke:#1E8F1E,color:#FFFFFF
    class HA,HB,F1 prisma
```

Three design decisions:

* **One private AS per site**, from the range 4200000000 to 4294967294.
* **The hub does not name any branch.** It accepts every session that comes from the tunnel range, so adding a branch only touches the branch.
* **Hub B announces with its AS repeated once.** The path through it looks longer, and that is why hub A is the primary.

# The complete configuration

The policy is the same on every box: what goes inside the tunnels is only the sites' LANs. `default-action reject` makes this a guarantee, and not a list of the leaks someone remembered.

## Hub A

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

## Branch 1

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

## Hub B and the next branches

Hub B is the same as A with its own AS, its own LAN, its own tunnel (`10.255.2.1/30`), its own range (`10.255.2.0/24`) and, in the `lans` term of `OVERLAY-OUT`, `set as-path-prepend 4200000002`: that is what makes it the backup.

Each new branch is a copy of Branch 1 with its own AS, its own LAN and its own pair of tunnel addresses.

# What each block does

| Block | What it does |
|-------|--------------|
| `interface enp1s0` (wan) and `enp2s0` (lan) | The address on the internet (underlay) and the one on the site's local network |
| `interface tun0` / `tun1` | The GRE tunnel: where it leaves from (`tunnel source`), where it goes (`tunnel destination`) and the address inside the tunnel. `mtu 1476` and `tcp-mss 1436` take the GRE header into account |
| `as-path LOCAL ^$` | Matches routes with an empty AS-path, that is, the ones originated on the box itself |
| `prefix-list UNDERLAY` | The default route and the WAN prefixes: everything that is "outside" |
| `policy-statement OVERLAY-IN` | What is accepted from the tunnels: refuses the underlay, refuses the tunnel subnets, accepts LANs from `10.0.0.0/8` up to /24 and refuses the rest |
| `policy-statement OVERLAY-OUT` | What is announced into the tunnels: only LANs. On the branch, `from as-path LOCAL` limits it to the branch's own LAN, so it does not pass on to one hub what it learned from the other |
| `router static` | The default route via the WAN, outside the tunnels |
| `router bgp` on the hub | Peer-group `SPOKES` with `bgp listen range 10.255.1.0/24`: accepts a session from any branch in that range, up to `bgp listen limit 10`. BFD on, `timers 3 9`, at most 100 prefixes per neighbor |
| `router bgp` on the branch | Peer-group `HUBS` with both hubs named by address. `timers connect 5`: the branch tries to reopen the session every 5 seconds |
| `network 10.x.0.0/24` | The LAN the site announces |

# What to change for your case

| In the example | Replace with | Watch out |
|----------------|--------------|-----------|
| `192.0.2.10`, `198.51.100.2`, `203.0.113.10` | The WAN addresses of hub A, the branch and hub B | They are the underlay: the tunnels need a route between them |
| `192.0.2.0/24` and neighbors in `UNDERLAY` | Your WAN prefixes | Everything in this list is refused from inside the tunnels |
| `10.0.0.0/8`, `10.255.0.0/16` | The space of your LANs and of the tunnel subnets | `upto /24` accepts LANs up to /24 |
| `timers connect 5` | Keep it      | Only the branch opens the session, and without this a hub that comes back waits two minutes for the branches |
| `mtu 1476`, `tcp-mss 1436` | Keep them for GRE over Ethernet | 1500 minus the 24 bytes of GRE |


:::warning
**A branch from another vendor may only announce its LAN.** If it announces the WAN, the tunnel subnets or a default route, the hubs' `OVERLAY-IN` discards it, and that is what you want.

:::


:::info
**Branch to branch goes through the hub.** There is no tunnel between branches: the traffic goes up to the hub and down to the other one. The hub needs capacity for that.

:::

# How to apply


1. Enter `configure` and paste each box's block into that box. BGP and the policy go in the way the VTY knows them, and the final check is `commit check`.
2. Run `commit check`, then `commit`. With remote access, use `commit confirmed 5`.
3. Run `save` on each box.

# How to know it worked

```
prisma> show interface terse
prisma> show bgp summary
```

* `show interface terse` shows `tun0` and `tun1` `up`, with the tunnel addresses.
* Each BGP session with the hubs shows as established, and BFD is up on each one.


:::success
Bringing down the tunnel to hub A moves the branch's traffic to hub B in under a second, and hub A coming back returns the traffic to it.

:::

# See also

* [SD-WAN: hub and branches with BGP](/s/wiki-en/doc/sd-wan-hub-and-branches-with-bgp-OdC7VMFFDa) — the design, the policy and what each failure costs
* [GRE and IPIP tunnels](/s/wiki-en/doc/gre-and-ipip-tunnels-HVTdzZtzsV) — the tunnel lines
* [BGP configuration](/s/wiki-en/doc/bgp-configuration-ykey7SaE44) — neighbors and policies
