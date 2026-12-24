# policy-options: where a policy is applied and how to check it

Where a policy is applied, and how to check it with `show policy` and `test policy`. This page is part of [Routing policy (policy-options)](/s/wiki/doc/routing-policy-policy-options-WXZOz2enzp).

# Where a policy is applied

## On a BGP neighbor: `import` and `export`

Inside `router bgp`, in the address family, per neighbor or per peer group:

```
router bgp 65000
 address-family ipv4 unicast
  neighbor 10.0.0.2 import DO-TRANSITO
  neighbor 10.0.0.2 export SAIDA
 exit-address-family
 exit
```

| Command | What it does |
|---------|--------------|
| `neighbor <neighbor> import <policy>` | the policy filters and alters what arrives from that neighbor |
| `neighbor <neighbor> export <policy>` | the policy filters and alters what is advertised to it |

### A policy chain

Instead of one policy, a list in brackets: `neighbor 10.0.0.2 import [ BOGONS CLIENTES ]`. The route goes through the policies in order; the first that accepts or rejects decides, and `then next policy` passes the route on with what the term changed. The same applies to `export [ ... ]` in OSPF and IS-IS. A policy cannot appear twice in the same chain.

The policy must exist: `import` or `export` of a name no `policy-statement` has is refused at the prompt. On a BGP neighbor the routes are BGP routes, so a term with `from protocol` that does not include `bgp` does not apply there.

In the running configuration the neighbor appears with the `route-map` the policy was translated into: `neighbor 10.0.0.2 route-map PO-SAIDA-OUT out`, or `PO-BOGONS+CLIENTES-IN` for a chain. Every name starting with `PO-` comes from this translation, and a `route-map` or list typed by hand with that prefix is refused.

## In an IGP: `export <policy>`

Inside `router ospf` or `router isis <name>`, `export <policy>` redistributes into the protocol what the policy accepts, and only that:

```
prisma# [edit] router ospf
prisma# [edit router ospf] export PARA-O-OSPF
```

| Command | Where | What it does |
|---------|-------|--------------|
| `export <policy>` | `router ospf` | redistributes into OSPF what the policy accepts, coming from `bgp`, `direct`, `kernel`, `static` or `isis` |
| `export <policy>` | `router isis <name>` | the same for IS-IS, coming from `bgp`, `direct`, `kernel`, `static` or `ospf`, in IPv4 and IPv6 and at both levels |
| `no export <policy>` | in both | undoes the export |

`from protocol` is what chooses where the route came from; a term without `from protocol` applies to any origin. The export covers every origin from the start, so a term added later applies without typing `export` again.

`router ospf6` has no `export`.

## In BGP, beyond the neighbor

Inside `router bgp`, in the address family:

| Command | What it does |
|---------|--------------|
| `neighbor <neighbor> default-originate policy <policy>` | advertises the default route to the neighbor as long as there is a route in the BGP table that the policy accepts. The policy's `set` actions go on the default |
| `network <prefix> policy <policy>` | originates the prefix with the policy's `set` actions; if it rejects, the prefix is not advertised |
| `aggregate-address <prefix> [summary-only] [policy <policy>] [suppress-policy <policy>]` | originates the aggregate. `policy` gives the aggregate's `set` actions; `suppress-policy` holds back the more specific routes it accepts and lets the others through. `summary-only` holds back all of them, and that is why it does not go together with `suppress-policy` |
| `neighbor <neighbor> advertise <policy> exist <condition>` | advertises what the first policy accepts only while there is a route in the table that the condition accepts |
| `neighbor <neighbor> advertise <policy> non-exist <condition>` | the opposite: advertises only while there is **not**. This is the backup advertisement |
| `table-policy <policy>` | decides which of BGP's best routes go into the routing table and into forwarding. A rejected route stays in BGP and keeps being advertised; it is just not installed. Accepts `set metric` and `set next-hop` |

BGP checks the `advertise` condition every 60 seconds. For less, `bgp conditional-advertisement timer <seconds>` in `router bgp`.

## In the routing table: `fib-policy`

In `[edit]`, one policy per protocol decides what goes into the forwarding table, after the protocol has chosen the route:

```
prisma# [edit] fib-policy ospf SO-O-QUE-SERVE
```

| Command | What it does |
|---------|--------------|
| `fib-policy bgp\|ospf\|isis\|static <policy>` | a route the policy rejects is not installed: the protocol keeps it, but traffic does not follow it. `set src <address>` gives the installed route its source address |
| `no fib-policy <protocol> <policy>` | undoes it    |

That is how you filter what OSPF and IS-IS install: routing has no inbound filter inside those protocols. It applies to IPv4 and IPv6. A `fib-policy` only accepts `set src`, and nothing that only BGP has.

## The OSPF and IS-IS default

| Command | Where | What it does |
|---------|-------|--------------|
| `default-information originate [always] [metric <n>] [metric-type 1\|2] policy <policy>` | `router ospf` | without `always`, originates the default as long as there is a route the policy accepts, among those OSPF redistributes. With `always`, always, with the policy's `set` actions |
| `default-information originate ipv4\|ipv6 level-1\|level-2 [always] [metric <n>] policy <policy>` | `router isis <name>` | the policy is applied to the default route itself: accepted, the default is originated with its `set` actions; rejected, it is not |

Here the protocol chooses the routes it looks at, and `from protocol` is refused.

## Between VRFs: `vrf-import`

Inside `router bgp <asn> vrf <vrf>` (or `router bgp <asn>`, which is the default table), in the address family, the VRF imports the BGP routes of another VRF, or of the default table, through the policy:

```
router bgp 65000 vrf red
 address-family ipv4 unicast
  vrf-import svc policy LEAK
  vrf-import default policy LEAK
 exit-address-family
 exit
```

| Command | What it does |
|---------|--------------|
| `vrf-import <vrf>\|default policy <policy>` | the VRF receives the routes the policy accepts, with its `set` actions. What no term accepted stays out |
| `vrf-import <vrf>\|default` | imports everything, without a policy, in a family that has no policy yet |
| `no vrf-import <vrf>\|default` | undoes it; the policy goes away along with the family's last import |

**One policy per address family.** Routing applies the same policy to every VRF a family imports, so a second policy in the same family is refused, and so is an import without a policy in a family that already has one. To treat each origin differently, use `from source-vrf` in the terms. It applies to IPv4 and IPv6, each family with its own.

In an import the policy accepts `set local-preference`, `set community`, `set large-community`, `set med`, `set metric`, `set origin` and `set weight`. The next hop is the source VRF's, and that is the way traffic goes: `set next-hop` is refused, and so is `set extended-community`, because route targets are what routing itself uses to import. `from neighbor` is refused: the imported route comes from a VRF, not from a neighbor, and what says which VRF is `from source-vrf`.

There is no `rd` or `route-target` to configure: routing chooses them on its own for this kind of import.

**The Linux VRF comes from** `**vrf <name> table <n>**`**.** The routing VRF needs a Linux VRF with the same name; declare it with `vrf red table 10`, in the same table as the `vrf 10` of its interfaces (see [Interface configuration](/s/wiki-en/doc/interface-configuration-1Pq7NRieCn)).

**A VRF's connected subnet also crosses over.** When the source VRF has `redistribute connected` and the other one imports it, routing installs that route in Linux pointing at the source VRF itself, with no next hop. Since 0.149.0 the box carries that route into the dataplane on its own: the importing VRF looks up the destination in the source VRF's table. There is nothing to configure; each route carried appears once in the journal, with the names of the VRFs:

```
prisma-routing-leaks: 10.10.0.0/24 in svc, through red (VPP table 30, a lookup in table 10): installed
```

It goes away on its own when the import is undone, and comes back on its own after a dataplane restart. Up to 0.148.16 the route existed in BGP and in Linux, but not in the dataplane, and a host on the connected subnet was not reached from the other VRF.

`prisma-bp`, and any VRF whose name starts with `prisma-`, belongs to the box itself: no route enters or leaves it, neither through `vrf-import` nor through routing's `import vrf` typed by hand.

A static route can carry a tag: `<prefix> next-hop <destination> tag <n>` in `router static`, and `from tag <n>` matches it. It is the way to mark a static route for an `export` or for a condition.

# Checking: `show policy` and `test policy`

| Command | Mode | What it shows |
|---------|------|---------------|
| `show policy` | operational and configuration | each policy, how many terms it has and where the running routing applies it |
| `show policy <policy>` | operational and configuration | the same thing, with the terms as they were typed and, at each place where it is applied, how many routes each term matched |
| `test policy <policy> <prefix>` | operational | what the policy does with a route to that prefix, term by term |
| `test policy <policy> route <prefix> ... [at <use>]` | operational | the same for a route you describe - communities, AS-path, neighbor, MED and the rest -, at the place where the policy is used, with the route after the `set` actions |
| `test policy <policy> rib <prefix> ... [at <use>]` | operational | the same for the route the box has |
| `show policy route <prefix> [vrf <name>]` | operational and configuration | which policy decided a route the box has, at each place it went through, beside what routing did |

In operational mode both read the applied policy. In configuration mode, `show policy` reads the candidate, what you are writing and have not yet applied.

```
prisma> show policy
policy-statement SAIDA
  terms: 2
  applied: neighbor 10.0.0.2 export, ospf export
```

The other places appear the same way: `neighbor 10.0.0.2 default-originate`, `network 10.40.0.0/24`, `aggregate-address 10.30.0.0/16 policy` or `suppress-policy`, `neighbor 10.0.0.2 advertise` and, for the condition, `neighbor 10.0.0.2 advertise non-exist`, `table-policy`, `fib-policy static`, `ospf default-information`, `vrf-import`.

A policy that was written and is not yet used anywhere says `applied: nowhere in the running routing`. A policy in a chain appears with the whole chain: `neighbor 10.0.0.2 import [ BOGONS CLIENTES ]`. The `default-action`, when present, appears before the terms.

`test policy` goes through the terms in order and stops at the one that decides:

```
prisma> test policy SAIDA 203.0.113.0/24
  term 10: accept (set as-path-prepend 65000 65000)
      matches
result: accept (set as-path-prepend 65000 65000), by term 10
```

The test starts from the prefix alone. `from family` it answers from the prefix. A condition the prefix alone does not answer (community, large or extended community, as-path, protocol, tag, metric, neighbor, origin, local preference, next hop, RPKI validation, source VRF, called policy) is not guessed: the term appears as "decides, if the route has that", and the test continues as if it did not, so you can see both paths. A term with `then next policy` ends the test with `result: next policy, by term <term>`. A policy with `default-action` ends with `result: reject, by the policy's default-action` (or `accept`). When no term decides and there is no `default-action`, the answer gives both defaults:

```
prisma> test policy SAIDA 198.51.100.0/24
  term 10: no match
      the prefix is in none of its lists or filters
  term 20: if the route's community match: reject
      the prefix alone does not say
result: no term decided it
    on a BGP neighbor that is accepted; exported into OSPF or IS-IS it is not
    as a network, aggregate-address, table or FIB policy it is accepted; as the
    routes an origination, a suppression or a conditional advertisement waits
    for, it is not
    imported into a VRF, by vrf-import, it is not
```

# See also

* [Routing policy (policy-options)](/s/wiki/doc/routing-policy-policy-options-WXZOz2enzp) — the page that brings this subject together
