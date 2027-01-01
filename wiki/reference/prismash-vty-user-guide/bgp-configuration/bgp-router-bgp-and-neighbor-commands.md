# BGP: router bgp and neighbor commands

This page is the reference list of what `prismash` **checks** in BGP: the `router bgp` block, the address family and each neighbor. Use it to know where each sentence goes.


:::info
**In short:** some sentences go in `router bgp` (identity, neighbors, timers); others go inside `address-family` (what each session carries and advertises). What is not in these tables is also passed on to routing, but it comes out marked with `<- not checked`.

:::

# An example with both levels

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

`bgp router-id` and `remote-as` go in `router bgp`; `activate` and `network` go in the address family.

# The `router bgp` block

| Command | Argument | What it does |
|---------|----------|--------------|
| `bgp router-id` | `<A.B.C.D>` | This box's identifier in BGP. |
| `bgp log-neighbor-changes` |          | Logs every session state change. |
| `bgp graceful-shutdown` |          | Drains traffic before maintenance (RFC 8326). See [BGP: clear and maintenance without dropping traffic](/s/wiki-en/doc/bgp-clear-and-maintenance-without-dropping-traffic-bfJuifMlAa). |
| `bgp default ipv4-unicast` |          | Activates IPv4 unicast on every neighbor without needing `activate`. |
| `bgp bestpath as-path multipath-relax` |          | Treats paths of the same length coming from different ASes as equal. |
| `neighbor <neighbor> ...` |          | A session. See the neighbor table below. |
| `address-family ipv4 unicast` or `ipv6 unicast` |          | Enters the address family. You leave with `exit-address-family` or `exit`. |
| `network` | `<prefix> [policy <policy>]` | A prefix this box originates. It is only advertised if it is in the routing table. |
| `aggregate-address` | `<prefix> [summary-only] [policy <policy>] [suppress-policy <policy>]` | A route that summarizes the more specific ones it covers. |
| `table-policy` | `<policy>` | Which of BGP's best routes go into the forwarding table. |
| `redistribute` | `connected`, `static`, `ospf` or `isis` | Injects routes from another source into BGP. |

# The address family

At the `address-family` level, these are valid: `neighbor` (the per-family list, below), `network`, `aggregate-address`, `table-policy`, `vrf-import`, `redistribute` and the exits `exit-address-family` and `exit`.

The forms with a policy, and `vrf-import` between VRFs, are in [Routing policy](/s/wiki-en/doc/routing-policy-policy-options-WXZOz2enzp).

# The neighbor

| Command | Argument | What it does |
|---------|----------|--------------|
| `remote-as` | `<1-4294967295>`, `internal` or `external` | The AS on the other side; this is what creates the session. `internal` is your own AS, `external` any other. |
| `description` | `<text>` | What the session is for, for whoever reads it later. |
| `password` | `<text>` | The session's MD5 password. It is never printed back. |
| `update-source` | `<address>` or `<interface>` | Where the session goes out from. |
| `ebgp-multihop` | `<1-255>` | Hops to a neighbor that is not on a connected network. |
| `timers` | `<keepalive> <hold>` | Session timers. |
| `maximum-prefix` | `<n> [<pct>] [restart <min>]` | Drops the session above this number of prefixes. |
| `next-hop-self` |          | Advertises this box as the next hop. |
| `bfd`   | `[profile <name>]` | Follows the session with BFD, so a failure is detected in milliseconds instead of minutes. With `profile`, at that profile's timers (see [BFD](/s/wiki-en/doc/routing-ssh-users-and-snmp-jjxcPssV72), BFD section). |
| `shutdown` |          | Holds the session down, keeping the configuration. |
| `peer-group` | `<name>` | Puts the neighbor in a peer group. |
| `capability extended-nexthop` |          | IPv4 routes over an IPv6 session. This is what a session without an address on the link uses. |

## The neighbor inside the address family

Inside `address-family`, the same neighbor understands:

| Command | What it does, or where to see more |
|---------|------------------------------------|
| `activate` | Makes the session carry this family. |
| `route-map`, `prefix-list` | [BGP: route-maps and routing's own lists](/s/wiki-en/doc/bgp-route-maps-and-routings-own-lists-aOJtp6WQC4) |
| `soft-reconfiguration inbound` | Keeps what the neighbor sent before the policy. See [BGP: reading the session when something is wrong](/s/wiki-en/doc/bgp-reading-the-session-when-something-is-wrong-tb3Fqk2irD). |
| `remove-private-AS` | Removes private ASes from the advertised path. |
| `default-originate`, `advertise` | [Routing policy](/s/wiki-en/doc/routing-policy-policy-options-WXZOz2enzp). In the running configuration, `advertise` appears as `advertise-map`, the form routing keeps it in. |
| `maximum-prefix`, `next-hop-self` | They appear in both lists on purpose: they apply per family, and routing accepts both places. |

# What comes out marked `<- not checked`

These tables are what `prismash` **checks**. Routing's BGP understands much more, and what is not here is passed on without being read. That is legitimate, and that is why it comes out marked with `<- not checked` in `show this` and in `show configuration`.

Note that `soft-reconfiguration inbound` is in the address family list and not in the one above: typed directly inside `router bgp`, it comes out marked.

# See also

* [BGP configuration](/s/wiki-en/doc/bgp-configuration-ykey7SaE44) — the overview
