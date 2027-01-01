# BGP configuration

This page is the entry point to BGP in `prismash`: neighbors, peer groups, address families and what the box refuses before sending it to routing. It is for those bringing up a transit, a peering or advertising the CGNAT's public prefixes.


:::info
**In short:** `remote-as` creates the session; `activate`, inside the address family, makes the session carry routes; `network` advertises your prefix. The box checks the form of what you type and warns about what routing would silently accept and leave the session mute.

:::

# The terms on this page

* **BGP** is the protocol your network uses to exchange routes with other networks (transit, IX, customers). Each network is an **AS**, identified by a number.
* **Neighbor** (`neighbor`) is the router on the other side of a BGP session.
* **Address family** (`address-family`) separates what the session carries: IPv4 unicast or IPv6 unicast.
* **eBGP** is the session with another AS; **iBGP**, with a router in your own AS.

# Entering BGP

```
prisma> configure
prisma# [edit] router bgp 65000
prisma# [edit router bgp 65000]
```

`?` or TAB list what is valid in there. Inside an address family, they list another set: they are different grammars, because the same word means different things in the two places.

# A session from start to finish

```
router bgp 65000
 bgp router-id 10.0.0.1
 neighbor 200.150.0.2 remote-as 65001
 neighbor 200.150.0.2 description transito-primario
 address-family ipv4 unicast
  neighbor 200.150.0.2 activate
  network 200.150.8.0/22
 exit-address-family
 exit
```


1. `bgp router-id 10.0.0.1`: this box's identifier in BGP.
2. `neighbor 200.150.0.2 remote-as 65001`: **creates the session**. Without it, FRR (the box's routing software) refuses any other sentence for that neighbor, and the box refuses first, saying which neighbor is missing.
3. `description`: what the session is for, for whoever reads it later.
4. `address-family ipv4 unicast` + `activate`: makes the session **carry** IPv4. A session that comes up and carries nothing is an Established, mute session.
5. `network 200.150.8.0/22`: the prefix this box advertises. It is only advertised if it is in the routing table.


:::warning
An **eBGP** session without `maximum-prefix` makes `commit` warn: a neighbor that leaks the full table fills the box. See [BGP: warning for an eBGP session without maximum-prefix](/s/wiki-en/doc/bgp-warning-for-an-ebgp-session-without-maximum-prefix-eAdgM3zr7r).

:::

# The password

`neighbor <address> password <password>` is the secret itself, not a hash of it, and it opens the session **on the other router** too. That is why it is not printed back:

```
 neighbor 200.150.0.2 password <set, not shown>
```

* This holds both in `show running-config` and in `show this` inside the block.
* This is only the display: the saved configuration and the rollback revisions keep the real value, otherwise a rollback could not restore the session. That is why these files are not readable by just anyone.

# Where each subject is

| Page | What it answers |
|------|-----------------|
| [BGP: router bgp and neighbor commands](/s/wiki-en/doc/bgp-router-bgp-and-neighbor-commands-kINoEOebAL) | Everything `router bgp`, the address family and a neighbor understand |
| [BGP: session without an address on the link (unnumbered)](/s/wiki-en/doc/bgp-session-without-an-address-on-the-link-unnumbered-WLwuPeVX2l) | Bringing up the session over the interface, without a /30 |
| [BGP: peer groups and listen ranges](/s/wiki-en/doc/bgp-peer-groups-and-listen-ranges-Tqw1fxASNO) | Grouping neighbors, removing a neighbor and accepting sessions from a range |
| [BGP in a VRF](/s/wiki-en/doc/bgp-in-a-vrf-XbRNriDzPE) | A customer VRF's own BGP |
| [BGP: routing policy, refusals and warnings](/s/wiki-en/doc/bgp-routing-policy-refusals-and-warnings-hT4cEWyj6k) | `policy-options` in BGP, route-maps, what is refused and what is warned about |
| [BGP: origin validation (RPKI) and operating the session](/s/wiki-en/doc/bgp-origin-validation-rpki-and-operating-the-session-R3KYxoDOER) | RPKI and the commands to operate a session |

# How to know it worked

| Command | What it shows |
|---------|---------------|
| `show running-config` | The BGP stanza as the box reads it back, with the password omitted. |
| `show this` | Inside the block, only what is at that level. |
| `show bgp summary` | The sessions and how many prefixes each one brought. |
| `show route` | What **forwards**. A route BGP learned that is not there moves no packets. |

# See also

* [Routing, SSH, users and SNMP](/s/wiki-en/doc/routing-ssh-users-and-snmp-jjxcPssV72) — prefix-lists, policies and a pool's public prefix
* [Routing policy](/s/wiki-en/doc/routing-policy-policy-options-WXZOz2enzp) — everything `policy-options` accepts, and where a policy applies
* [commit, rollback and save](/s/wiki-en/doc/commit-rollback-and-save-HVsz5GElE1) — how a change is applied and undone
* [SD-WAN: hub and branches with BGP](/s/wiki-en/doc/sd-wan-hub-and-branches-with-bgp-OdC7VMFFDa) — a complete design with listen ranges, BFD, two hubs and the policy that separates the overlay
