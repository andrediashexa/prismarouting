# policy-options: the from conditions

This page lists everything a term can require of a route with `from`, and how several conditions combine.


:::info
**In short:** conditions of the **same type** count as "or"; of **different types**, as "and". A term without `from` matches any route: that is how you write "everything else".

:::

# How a term is organized

A term has three parts, all optional:

* `from` says what the route must match;
* `set` says what changes in it;
* `then` says how evaluation ends.

An example of combined `from` conditions:

```
policy-options
 policy-statement ENTRADA
  term clientes-marcados
   from prefix-list CLIENTES
   from route-filter 198.51.100.0/24 orlonger
   from community MARCA
   then accept
   exit
  exit
 exit
```

* `from prefix-list` and `from route-filter` are of the same type (both are about the prefix): it is enough for one of them to match.
* `from community` is of another type: the route must **also** carry the `MARCA` community.
* Result: it accepts the route that is in `CLIENTES` or inside `198.51.100.0/24`, **and** that has the community.

# Prefix conditions

| Condition | Argument | Matches when |
|-----------|----------|--------------|
| `from prefix-list` | `<name>` | The route's prefix is in the list, exactly. |
| `from route-filter` | `<network> exact` | The prefix is that network, with that length. |
| `from route-filter` | `<network> orlonger` | The prefix is that network or a more specific one inside it. |
| `from route-filter` | `<network> longer` | The prefix is a more specific one inside it, not itself. |
| `from route-filter` | `<network> upto /<n>` | The prefix is inside it, from its length up to `/n`. `n` is between the network length and 32 (or 128). |
| `from family` | `inet` or `inet6` | The prefix is IPv4 (`inet`) or IPv6 (`inet6`). Without another prefix condition, it matches every prefix of the family. |

# Origin and attribute conditions

| Condition | Argument | Matches when |
|-----------|----------|--------------|
| `from protocol` | `bgp`, `ospf`, `isis`, `static`, `direct` or `kernel` | The route came from that protocol. `direct` are the networks of the box's own interfaces. |
| `from tag` | `<0-4294967295>` | The route carries that tag. |
| `from metric` | `<0-4294967295>` | The route has that metric. |
| `from neighbor` | `<address>` | The route came from that BGP neighbor. |
| `from origin` | `igp`, `egp` or `incomplete` | The BGP origin attribute. |
| `from local-preference` | `<0-4294967295>` | The route has that local preference. |
| `from next-hop` | `<address>` | The BGP next hop is that one. |

# Community and AS-path conditions

| Condition | Argument | Matches when |
|-----------|----------|--------------|
| `from community` | `<name>` | The route carries a community from the named set. |
| `from large-community` | `<name>` | The route carries a large community from the set. |
| `from extended-community` | `<name>` | The route carries an extended community from the set. |
| `from as-path` | `<name>` | The route's AS-path matches the named expression. |

# Special conditions

| Condition | Argument | Matches when |
|-----------|----------|--------------|
| `from validation-state` | `valid`, `invalid` or `unknown` | The result of RPKI origin validation (the check that the AS may advertise that prefix). `unknown` is a route no ROA covers. |
| `from source-vrf` | `<vrf>` or `default` | The route was imported from that VRF, or from the default table. Only in a `vrf-import` policy. |
| `from policy` | `<policy>` | Calls another policy as a subroutine. See below. |

**How** `**from policy**` **works.**

* If the called policy rejects, the route is rejected; if it accepts, the term continues.
* In a `then reject` term it is different: the term rejects exactly what the subroutine accepts, and what it rejects moves on to the next term. Up to 0.148.12, this case rejected everything the term's other conditions caught.
* A term calls only one policy.

`from validation-state` only makes sense with an RPKI cache configured. Without a cache, every route is `unknown`, and `commit` warns.

# How the conditions combine

* **Same type is "or"; different types is "and".** Two `from prefix-list` match a route that is in either of them; one `from prefix-list` and one `from community` require both.
* `from prefix-list` and `from route-filter` are of the same type: both are about the prefix.
* `from tag` and `from metric` take a single value: a second one, in the same term, replaces the first.
* `from neighbor`, `from origin`, `from local-preference`, `from next-hop`, `from validation-state` and `from source-vrf` accept several values, which count as "or".
* **A term without** `from` **matches any route.**


:::warning
Each combination of values of `from neighbor`, `from origin`, `from local-preference`, `from next-hop`, `from validation-state` and `from source-vrf` becomes one rule in routing. A term can have at most **10 combinations**: more than that is refused at `commit`, and the way out is to split the term in two.

:::

# Next step

* [policy-options: set, then and no](/s/wiki-en/doc/policy-options-set-then-and-no-CRxXOjmEHq) — what the term does with the route that matched
