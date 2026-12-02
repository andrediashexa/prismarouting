# SD-WAN: hub and branches with BGP

How to join a headquarters and its branches over tunnels with eBGP and BFD, with two hubs, so that one branch reaches another through the hub, a lost tunnel or a lost hub moves the traffic in under a second, and nothing crosses between the network inside the tunnels and the providers' network outside them. For whoever designs and configures the hub and the branches; the branches may be Prisma boxes or routers of another vendor.


:::info
This page assumes the tunnels exist. How a tunnel is made is on the *GRE and IPIP tunnels* and *WireGuard tunnels* pages; the BGP commands, one by one, are on *BGP configuration*.

:::

## The design

```mermaid
flowchart TB
    ISP["Provider"] --- HA
    HA["Hub A - primary<br/>AS 4200000001"]
    HB["Hub B - backup<br/>AS 4200000002"]
    B1["Branch 1<br/>AS 4200000011"]
    B2["Branch 2, another vendor<br/>AS 4200000012"]
    B1 ==>|"tunnel, eBGP + BFD"| HA
    B1 ==> HB
    B2 ==>|"tunnel, eBGP + BFD"| HA
    B2 ==> HB
```

* **One private AS per site**, from the range 4200000000-4294967294 (RFC 6996), and **eBGP** on every tunnel. Every vendor speaks it, it runs over any tunnel because it is unicast, and the AS path itself stops loops through the hubs.
* **BFD on every session**, so that a dead path is found in under a second instead of at the end of the BGP hold time.
* **The hub names no branch.** It accepts every session coming from the tunnel addresses, through a *listen range*; adding a branch touches only the branch.
* **Hub A is the primary**: hub B announces with its AS repeated once (*prepend*), so both directions prefer hub A and hub B carries traffic only when hub A cannot.

The example below uses these addresses:

| Site | AS  | LAN | Tunnel addresses |
|------|-----|-----|------------------|
| Hub A | 4200000001 | 10\.1.0.0/24 | 10\.255.1.0/24, a /30 per branch (the hub is `.1`, `.5`, ...) |
| Hub B | 4200000002 | 10\.2.0.0/24 | 10\.255.2.0/24, the same way |
| Branch 1 | 4200000011 | 10\.11.0.0/24 | 10\.255.1.2 to hub A, 10.255.2.2 to hub B |
| Branch 2 | 4200000012 | 10\.12.0.0/24 | 10\.255.1.6 to hub A, 10.255.2.6 to hub B |

## 1. The policy that keeps the inside and the outside apart

The **overlay** is what goes inside the tunnels: the sites' LANs. The **underlay** is what is outside: the WAN addresses, the provider's default route, the internet. Neither may reach the other. A route to a tunnel's own far end learned through the tunnel makes the tunnel route into itself; a default route learned from a branch pulls the hub's internet traffic into a tunnel.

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

`default-action reject` is what makes it a guarantee rather than a list of the leaks someone thought of: a prefix nobody foresaw is dropped. Replace `192.0.2.0/24` with your WAN prefixes and `10.0.0.0/8` with your overlay's space; a hub that announces a public prefix of its own adds a term accepting exactly it to `UNDERLAY-OUT`.

Two terms differ by site:

* **On a branch**, the `lans` term of `OVERLAY-OUT` also has `from as-path LOCAL`: a branch announces only what it originates (`^$` is an empty AS path). Without it, a branch passes one hub's routes to the other and becomes a path between the hubs - the path a broken tunnel would then send traffic down.
* **On hub B**, the `lans` term of `OVERLAY-OUT` also has `set as-path-prepend 4200000002`: that is what makes it the backup.


:::info
Where the WAN is in a VRF of its own (`tunnel underlay vrf`), the two tables are already apart and the policy is a second guard. Where it cannot be - a WireGuard tunnel has no underlay VRF, and a hub with a BGP session to its provider in the main table - **the policy is the only guard**. Write it on every box either way.

:::

## 2. The hub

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

* `bgp listen range` accepts a session from any address of the tunnels' prefix, as a member of `SPOKES`; `remote-as external` takes whatever AS the branch announces.
* `bgp listen limit` is the most branches the hub holds at once (100 when unset); one more is refused.
* `192.0.2.254` is the provider; leave its lines out on a hub without one.

Hub B is the same with its own AS, LAN, range and policy.

## 3. A Prisma branch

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

## 4. A branch of another vendor

What it needs is the same as a Prisma branch's, in its own words:

* eBGP to each hub's tunnel address, with its own private AS;
* BFD on each session;
* a short connect retry (5 seconds);
* announcing **only its LAN**.

If it announces more - its WAN, its tunnel subnets, a default route - the hubs' `OVERLAY-IN` drops it. That was measured: a branch announcing all its connected networks and a default route to both hubs, and neither hub nor any other branch took any of it.

## Why branch to branch goes through the hub, and what that needs

A branch's LAN reaches the other branches because the hub announces it on: the hub learned it over eBGP and passes it to every other branch, with **itself as the next hop** - every tunnel is a subnet of its own, so that is what eBGP does without being asked. `next-hop-self` is not needed with one AS per site.

If the branches share **one AS**, each drops the others' routes as a loop. Then the hub needs `neighbor SPOKES as-override` in the address family, or every branch `allowas-in 1`. One AS per site avoids both.

## What a failure costs

Measured in a lab with the configuration above, BFD at its defaults (300 ms, three missed: 900 ms) and a ping every 10 ms between the two branches' LANs:

| Failure | What happens | Traffic lost |
|---------|--------------|--------------|
| One tunnel, branch 1 to hub A, cut | BFD drops the session at both ends; branch 1 moves to hub B, and hub A withdraws branch 1's LAN from branch 2, which moves to hub B too | 0\.8 to 1 s  |
| Hub A dead | BFD drops both branches' sessions to it; both move to hub B | 0\.9 to 1 s  |

Without BFD the same failure lasts until the BGP hold time, 9 seconds with `timers 3 9` and 3 minutes by default. When hub A comes back, the branches return to it on their own.

## OSPF over a tunnel

Supported over GRE, IPIP and IPsec tunnels, point-to-point. **Over WireGuard it is not supported** as an ordinary network: a WireGuard tunnel does not carry OSPF's multicast hellos, and the adjacency only forms with `point-to-multipoint non-broadcast` and a configured `neighbor`. Use eBGP, as above.

# How to check

* `show bgp summary` on a hub: each branch with `*` (accepted from the range), Established, and the last line `* accepted from a listen range: <n> of at most <limit>`;
* `show bfd peers` on every box: each session `up`;
* `show route` on a branch: the other branches' LANs via the tunnel to hub A, and **no** default route and no WAN prefix through a tunnel;
* `show policy OVERLAY-IN` on a hub: the `underlay` and `tunnels` terms counting what they dropped from a branch that announces too much;
* `ping` from one branch's LAN to another's.

# See also

* [BGP configuration](/s/wiki-en/doc/bgp-configuration-ykey7SaE44) — listen ranges, peer groups and every neighbor statement
* [Routing policy (policy-options)](/s/wiki-en/doc/routing-policy-policy-options-WXZOz2enzp) — everything a policy takes
* [GRE and IPIP tunnels](/s/wiki-en/doc/gre-and-ipip-tunnels-HVTdzZtzsV) — the tunnels and the underlay VRF
* [WireGuard tunnels](/s/wiki-en/doc/wireguard-tunnels-XwOVnIMyo2) — the encrypted tunnel
* [IPsec tunnels](/s/wiki-en/doc/ipsec-tunnels-ldcUgBR7wA) — the tunnel for a router of another vendor
* [SD-WAN: path selection by link quality](/s/wiki-en/doc/sd-wan-path-selection-by-link-quality-qRnqztAYNo) — measuring each tunnel's loss, latency and jitter, and taking the traffic off a bad path
