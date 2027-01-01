# Interface: OSPF and IS-IS on the port

This page lists the lines that put an interface in OSPF, OSPFv3 or IS-IS, and what each one adjusts. Use it when you bring up a core or transit link with dynamic routing.


:::info
**In short:** routing protocols come onto the port through lines inside the `interface` block itself, which is where FRR (the routing program) keeps them. They go to routing word for word. The protocol block (`router ospf`, `router ospf6`, `router isis`) is on another page.

:::

# Example

```
interface enp4s0
 ip ospf area 0
 ip ospf network point-to-point
 ip ospf cost 10
 ip router isis CORE
 isis network point-to-point
 isis metric 100
 exit
```

* `ip ospf area 0` puts the port in OSPF, in area 0.
* `ip ospf network point-to-point` skips the DR election, which is what a transit link wants.
* `ip ospf cost 10` gives the port a cost of 10.
* `ip router isis CORE` puts the port in the IS-IS instance `CORE`.
* `isis network point-to-point` and `isis metric 100` do the same job on the IS-IS side.

These lines go to routing. The other interface lines (addresses, MTU, VRRP...) are applied by the box in the dataplane.

Some terms: the **DR** (in OSPF) and the **DIS** (in IS-IS) are the router elected to speak for everyone on a shared segment. A **hello** is the periodic message that keeps the neighborship up. **BFD** is a fast link test that brings down the adjacency in fractions of a second.

# OSPF (`ip ospf ...`)

| Command | Argument | What it does |
|---------|----------|--------------|
| `ip ospf area` | `<area>` | Runs OSPF on this interface, in this area |
| `ip ospf cost` | `<1-65535>` | The cost of this interface |
| `ip ospf network` | `point-to-point\|broadcast` | `point-to-point` skips the DR election, which is what a transit link wants. `broadcast` is the default on Ethernet |
| `ip ospf hello-interval` | `<1-65535>` | Seconds between hellos |
| `ip ospf dead-interval` | `<1-65535>` | Seconds until the neighbor is declared down |
| `ip ospf priority` | `<0-255>` | This box's priority in the DR election |
| `ip ospf authentication` | `message-digest\|null` | MD5, or none, overriding the area's |
| `ip ospf authentication-key` | `<key>`  | The plain-text key. Never shown back |
| `ip ospf message-digest-key` | `<1-255> md5 <key>` | An MD5 key. Never shown back |
| `ip ospf passive` |          | Runs OSPF here and sends no hello |
| `ip ospf bfd` |          | Follows the adjacency with BFD |
| `ip ospf mtu-ignore` |          | Does not compare MTU in the database exchange. It is the way out when both sides disagree and cannot be made equal |

# OSPFv3 (`ipv6 ospf6 ...`)

| Command | Argument | What it does |
|---------|----------|--------------|
| `ipv6 ospf6 area` | `<area>` | Runs OSPFv3 on this interface, in this area. It is the **only** way to put an interface in OSPFv3 |
| `ipv6 ospf6 cost` | `<1-65535>` | The cost of this interface |
| `ipv6 ospf6 network` | `point-to-point\|broadcast` | As in OSPF   |
| `ipv6 ospf6 passive` |          | Runs OSPFv3 here and sends no hello |
| `ipv6 ospf6 bfd` |          | Follows the adjacency with BFD |
| `ipv6 ospf6 mtu-ignore` |          | Does not compare MTU |

`ipv6 ospf6 hello-interval`, `dead-interval` and `priority` are also accepted, in FRR's spelling, but `?` does not offer them: typed at the default value, FRR does not keep them.

# IS-IS

| Command | Argument | What it does |
|---------|----------|--------------|
| `ip router isis` | `<instance>` | Runs IS-IS for IPv4 on this interface |
| `ipv6 router isis` | `<instance>` | Runs IS-IS for IPv6 on this interface, in whatever topology the instance has |
| `isis circuit-type` | `level-1\|level-2-only\|level-1-2` | Which levels this interface takes part in |
| `isis network point-to-point` |          | No DIS election or pseudo-node. Configured on one side only, the adjacency does not come up |
| `isis metric` | `<0-16777215> [level-1\|level-2]` | This interface's metric. Above 63, it requires `metric-style wide` on the instance |
| `isis passive` |          | Advertises the interface and sends no hello |
| `isis hello-interval` | `<1-600>` | Seconds between hellos |
| `isis hello-multiplier` | `<2-100>` | How many lost hellos until the neighbor drops |
| `isis password` | `clear\|md5 <password>` | This interface's authentication. Never shown back |
| `isis bfd` |          | Follows the adjacency with BFD |

# Keys and passwords

* Keys and passwords appear as `<set, not shown>` in `show this`, `show configuration` and `show running-config`.
* The saved configuration and the rollback revisions keep the real value. Without it, a rollback could not restore it.

# See also

* [Interface: IPv6, box pair, OSPF and IS-IS](/s/wiki-en/doc/interface-ipv6-box-pair-ospf-and-is-is-Tu532lp6ew) — the overview of these topics
* [Routing, SSH, users and SNMP](/s/wiki-en/doc/routing-ssh-users-and-snmp-jjxcPssV72) — the protocol block (`router ospf`, `router ospf6`, `router isis`)
