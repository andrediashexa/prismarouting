# BGP configuration

How to configure BGP sessions from `prismash`: neighbors, peer groups, address families and what the box refuses before handing it to routing. For anyone bringing up a transit, a peering or announcing the CGNAT's public prefixes.

You enter BGP from configuration mode:

```
prisma> configure
prisma# [edit] router bgp 65000
prisma# [edit router bgp 65000]
```

`?` or TAB list what is valid in there. Inside an address family they list a different set — they are different grammars, because the same word means different things in the two places.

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

`remote-as` is what creates the session: without it FRR refuses any other statement for that neighbor, and the box refuses it first, saying which neighbor is missing it.

`activate` is what makes the session **carry** that family. A session that comes up and carries nothing is an Established, silent session.

# What the `router bgp` block understands

| Command | Argument | What it does |
|---------|----------|--------------|
| `bgp router-id` | `<A.B.C.D>` | this box's identifier in BGP |
| `bgp log-neighbor-changes` |          | logs every session state change |
| `bgp graceful-shutdown` |          | drains traffic before maintenance (RFC 8326; its own section below) |
| `bgp default ipv4-unicast` |          | enables IPv4 unicast on every neighbor without needing `activate` |
| `bgp bestpath as-path multipath-relax` |          | treats paths of the same length coming from different ASes as equal |
| `neighbor <neighbor> ...` |          | a session; the next table |
| `address-family ipv4 unicast` or `ipv6 unicast` |          | enters the address family; you leave with `exit-address-family` or `exit` |
| `network` | `<prefix> [policy <policy>]` | a prefix this box originates; it is only announced if it is in the routing table |
| `aggregate-address` | `<prefix> [summary-only] [policy <policy>] [suppress-policy <policy>]` | one route that sums up the more specific ones it covers |
| `table-policy` | `<policy>` | which of BGP's best routes go to the forwarding table |
| `redistribute` | `connected`, `static`, `ospf` or `isis` | injects routes from another source into BGP |

At the `address-family` level, `neighbor` (the per-family list, below), `network`, `aggregate-address`, `table-policy`, `vrf-import`, `redistribute` and the exits `exit-address-family` and `exit` are valid. The forms with a policy, and `vrf-import` between VRFs, are in [Routing policy](/s/wiki-en/doc/routing-policy-policy-options-WXZOz2enzp).

# What a neighbor understands

| Command | Argument | What it does |
|---------|----------|--------------|
| `remote-as` | `<1-4294967295>`, `internal` or `external` | the AS on the other side; this is what creates the session. `internal` is your own AS, `external` any other |
| `description` | `<text>` | what the session is for, for whoever reads it later |
| `password` | `<text>` | the session's MD5 password; never printed back |
| `update-source` | `<address>` or `<interface>` | where the session is sourced from |
| `ebgp-multihop` | `<1-255>` | hops to a neighbor that is not on a connected network |
| `timers` | `<keepalive> <hold>` | session timers |
| `maximum-prefix` | `<n> [<pct>] [restart <min>]` | drops the session above that number of prefixes |
| `next-hop-self` |          | announces this box as the next hop |
| `bfd`   | `[profile <name>]` | tracks the session via BFD, so failure takes milliseconds rather than minutes; with `profile`, using that profile's timers (see [BFD](/s/wiki-en/doc/routing-ssh-users-and-snmp-jjxcPssV72), BFD section) |
| `shutdown` |          | holds the session down, keeping the configuration |
| `peer-group` | `<name>` | puts the neighbor in a peer group |
| `capability extended-nexthop` |          | IPv4 routes over an IPv6 session; it is what a session without an address on the link uses |

Inside `address-family`, the same neighbor understands `activate`, `route-map`, `prefix-list`, `soft-reconfiguration inbound`, `remove-private-AS`, `default-originate`, `advertise`, `maximum-prefix` and `next-hop-self`. The last two appear in both lists on purpose: they apply per family, and routing accepts both places. `default-originate policy <policy>` and `advertise` are covered in [Routing policy](/s/wiki-en/doc/routing-policy-policy-options-WXZOz2enzp); in the running configuration `advertise` shows up as `advertise-map`, the form in which routing stores it.

That table is what `prismash` **checks**. Routing's BGP understands much more than that, and whatever is not here is passed through unread - which is legitimate, and is why it comes out marked `<- not checked` in `show this` and in `show configuration`. Note that `soft-reconfiguration inbound` is in the address-family list and not in the list above: typed directly inside `router bgp`, it comes out marked.

# Session without an address on the link (BGP unnumbered)

A transit or a peering with a directly connected neighbor does not need a /30 on the link. The session comes up over the link-local address both sides already have, and the neighbor is the **interface**:

```
router bgp 65000
 neighbor vppwan0 interface remote-as external
 address-family ipv4 unicast
  neighbor vppwan0 activate
 exit-address-family
 exit
```

`remote-as` goes on the same line, and accepts `external`, `internal` or the AS number. `external` is the common case: any AS other than yours will do, which is exactly what you want on a point-to-point link where the other side is the one that says who it is.

The peer group form is the same:

```
 neighbor UPLINKS peer-group
 neighbor UPLINKS remote-as external
 neighbor vppwan0 interface peer-group UPLINKS
```

The name there is the name by which **routing** knows the interface — the same one used in `passive-interface` and in the OSPF and IS-IS stanzas. A `linux_cp` interface answers to more than one name, and whoever writes the dataplane name gets a warning saying what the other one is:

```
warning: FRR knows this interface as vppwan0, not host-veth-vpp: written this
    way the session has nothing to run over
    neighbor host-veth-vpp interface remote-as external
```

Note the order: **the reason comes first and the refused statement comes last, on a line of its own**. It is not style. The statement is what you will search for in `show configuration` and type again, so it has to come out whole and in one piece; the reason is for reading, so it is wrapped to the console width. With both on the same line, a long route-map name or an IPv6 neighbor put the line between 104 and 264 columns, and what was lost in the wrap was half of each.


:::warning
The link must carry the neighbor's router advertisements for routing to discover the link-local address on the other side. That is how a session without an address finds whom to talk to; without it the session stays in Idle with AS 0, even with the whole configuration right. Check with `show bgp summary`.

There is nothing to enable on this side: what arrives on the interface is delivered to routing. If the session stays in Idle with AS 0, what is missing is on the other side or along the way - a neighbor that does not advertise, or a link that does not deliver link-local multicast. `show bgp neighbors <interface>` shows the learned address once it arrives, and `(unspec)` until it has.

:::

# Peer groups

Forty peerings are not forty stanzas. You declare the group, give it the AS, and the members inherit:

```
router bgp 65000
 neighbor IX peer-group
 neighbor IX remote-as 65100
 neighbor 200.150.9.10 peer-group IX
 neighbor 200.150.9.11 peer-group IX
 exit
```

When completing `neighbor` with TAB, the box shows the existing neighbors with the remote AS next to them, and marks which names are groups — a group is not a router, and looking for it as if it were costs time.

## Removing a neighbor

`no neighbor <neighbor>` removes the whole neighbor: its statements in each address family first, and `remote-as` and its peer-group membership last, in one commit. A peer group a member still names is refused, with the members: the routing would take the members with the group. So is a group a listen range still names (below), with the range. The `no` applies in the block it is typed in - the same address in `router bgp 65000` and in `router bgp 65000 vrf red` is two neighbors.

## Accepting neighbors from a range

A hub with one session per branch would need one `neighbor` per branch, typed on the hub every time a branch is added. A **listen range** turns it around: the hub accepts a session opened **from** any address in a prefix, and that session becomes a member of a peer group - it takes the group's AS, BFD, timers and policy.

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
| `bgp listen range <prefix> peer-group <group>` | accepts sessions from any address in the prefix, as members of the group; IPv4 or IPv6; may repeat | none    |
| `bgp listen limit <1-65535>` | the most sessions all the ranges together may hold; one more is refused | 100     |

`remote-as external` on the group accepts whatever AS the branch announces, as long as it is not this box's own. The hub never opens these sessions: each branch configures the hub as an ordinary neighbor. TAB completes the group's name after `peer-group`.

`commit check` refuses, before routing is touched:

* a range whose group was not declared, or has no `remote-as` - the sessions take their AS from it;
* a prefix with host bits, such as `10.9.9.1/24` - routing would keep `10.9.9.0/24`, and the box says to write that;
* two ranges of the same router that overlap - an address belongs to one range only.

In `show bgp summary` a session accepted from a range is marked with `*`, and a last line counts them against the limit (see *Operating the session*).

# BGP in a VRF

A customer VRF has its own BGP, in `router bgp <AS> vrf <name>`, with the same neighbors, families and policies as the main block. The VRF must exist in Linux: `vrf <name> table <n>` creates its device on the same table as the `vrf <n>` of the interfaces in it ([Interface configuration](/s/wiki-en/doc/interface-configuration-1Pq7NRieCn)):

```
configure
 vrf red table 10
 interface enp2s0
  vrf 10
  exit
 router bgp 65000 vrf red
  neighbor 10.10.0.2 remote-as 65010
  address-family ipv4 unicast
   neighbor 10.10.0.2 activate
  exit-address-family
  exit
 commit
```

The local AS is the block's: the same neighbor AS can be eBGP in one block and iBGP in another, and the `maximum-prefix` warning (below) follows that. Routes pass from one VRF to another with `vrf-import`, through a policy; see [Routing policy](/s/wiki-en/doc/routing-policy-policy-options-WXZOz2enzp). Names that begin with `prisma-` belong to the box's own VRFs: `vrf <name> table` refuses them, and no route goes into or out of them by `vrf-import`.

Policy and session operation have their own pages:

| Page | What it covers |
|------|----------------|
| [BGP: routing policy, refusals and warnings](/s/wiki/doc/bgp-routing-policy-refusals-and-warnings-hT4cEWyj6k) | `policy-options` on BGP, the refusals and the warnings |
| [BGP: origin validation (RPKI) and operating the session](/s/wiki/doc/bgp-origin-validation-rpki-and-operating-the-session-R3KYxoDOER) | RPKI and the commands to operate a session |

# The password

`neighbor <address> password <password>` is the secret itself, not a hash of it, and it opens the session **on the other router** too. That is why it is not printed back:

```
 neighbor 200.150.0.2 password <set, not shown>
```

This applies both to `show running-config` and to `show this` inside the block. It is display only: the saved configuration and the rollback revisions keep the real value, otherwise a rollback could not restore the session — and that is why those files are not readable by just anyone.

# How to check

* `show running-config` shows the BGP stanza as the box reads it back, with the password omitted;
* `show this` inside the block shows only what is at that level;
* `show bgp summary` shows the sessions and how many prefixes each one brought;
* `show route` shows what **forwards** — a route BGP learned that is not there moves no packets at all.

# See also

* [Routing, SSH, users and SNMP](/s/wiki-en/doc/routing-ssh-users-and-snmp-jjxcPssV72) — prefix-lists, policies and a pool's public prefix
* [Routing policy](/s/wiki-en/doc/routing-policy-policy-options-WXZOz2enzp) — everything `policy-options` takes, and where a policy applies
* [commit, rollback and save](/s/wiki-en/doc/commit-rollback-and-save-HVsz5GElE1) — how a change is applied and undone
* [SD-WAN: hub and branches with BGP](/s/wiki-en/doc/sd-wan-hub-and-branches-with-bgp-OdC7VMFFDa) — a worked design with listen ranges, BFD, two hubs and the policy that keeps the overlay apart
