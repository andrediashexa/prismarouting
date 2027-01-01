# BGP: route-maps and routing's own lists

`policy-options` is the recommended way to write policy, but not the only one: routing's own route-maps and lists are still accepted. This page shows what `prismash` checks in them.


:::info
**In short:** a neighbor uses `neighbor <neighbor> route-map <name> in|out` and `neighbor <neighbor> prefix-list <name> in|out`. The lists and route-maps are typed at the top of configuration mode. What is not in the tables below also reaches routing, marked with `<- not checked`.

:::

# An annotated example

```
configure
 rpki
  rpki cache tcp 10.0.0.10 8282 preference 1
  exit
 route-map RM-TRANSITO-IN deny 5
  match rpki invalid
  exit
 route-map RM-TRANSITO-IN permit 10
  exit
 router bgp 65000
  neighbor 200.150.0.2 route-map RM-TRANSITO-IN in
  exit
 commit
```

* `route-map RM-TRANSITO-IN deny 5` is a clause: with `match rpki invalid`, it drops the invalid routes.
* `route-map RM-TRANSITO-IN permit 10`, without `match`, lets everything else through.
* `neighbor ... route-map RM-TRANSITO-IN in` applies it on the neighbor's inbound.

(More about RPKI in [BGP: origin validation (RPKI)](/s/wiki-en/doc/bgp-origin-validation-rpki-AK9NrMa5y3).)

# The lists and the route-maps

Typed at the top of configuration mode:

| Command | What it creates |
|---------|-----------------|
| `ip prefix-list <name> ...` and `ipv6 prefix-list <name> ...` | A prefix list, with `permit`/`deny` and a `ge`/`le` range. |
| `bgp as-path access-list <name> ...` | A list of AS-path expressions. |
| `bgp community-list <name> ...` and `bgp large-community-list <name> ...` | A list of communities or of large communities. |
| `route-map <name> permit\|deny <seq>` | A route-map clause. It enters it. |

# Inside a clause: `match`

| Command | Argument | What it does |
|---------|----------|--------------|
| `match ip address prefix-list` | `<list>` | IPv4 routes whose prefix is in the list. |
| `match ip next-hop prefix-list` | `<list>` | IPv4 routes whose next hop is in the list. |
| `match ipv6 address prefix-list` | `<list>` | IPv6 routes whose prefix is in the list. |
| `match rpki` | `valid`, `invalid` or `notfound` | By origin validation state. |
| `match as-path` | `<list>` | By AS-path.  |
| `match community` and `match large-community` | `<list>` | By communities. |
| `match metric` | `<0-4294967295>` | By MED.      |
| `match peer` | `<neighbor>` | By the neighbor that sent the route. |

# Inside a clause: `set` and control

| Command | Argument | What it does |
|---------|----------|--------------|
| `set local-preference` | `<0-4294967295>` | Which path this box prefers; higher wins. |
| `set metric` | `<value>`, `+`/`-` value, `rtt`, `+rtt`, `-rtt`, `igp` or `aigp` | The MED sent, replaced or adjusted. |
| `set community` and `set large-community` | `<AS:NN> [additive]` | The communities carried. `additive` keeps those already there. |
| `set next-hop` | `<A.B.C.D>` | The advertised next hop. |
| `set as-path prepend` and `set as-path exclude` | `<asn> [<asn> ...]` | Lengthens the path, or removes ASes from it. |
| `set weight` | `<0-4294967295>` | This box's local preference, never advertised. |
| `set origin` | `igp`, `egp` or `incomplete` | The origin attribute. |
| `call`  | `<route-map>` | Runs another route-map before deciding. |
| `on-match next` or `on-match goto <seq>` |          | What to do when the clause matches. |
| `description` | `<text>` | What the clause is for. |

The details (clause order, what is refused, the `ge`/`le` range, AS-path expressions) are in [Routing, SSH, users and SNMP](/s/wiki-en/doc/routing-ssh-users-and-snmp-jjxcPssV72).


:::warning
A route-map referenced on a neighbor and never defined is refused: routing would silently deny everything. See [BGP: what is refused before routing](/s/wiki-en/doc/bgp-what-is-refused-before-routing-vkdZZPTZ7f).

:::

# See also

* [BGP: routing policy, refusals and warnings](/s/wiki-en/doc/bgp-routing-policy-refusals-and-warnings-hT4cEWyj6k) — the page that brings this subject together
