# policy-options: set, then and no

This page lists what a term changes in the route (`set`), how it ends evaluation (`then`) and how to undo each part (`no`).


:::info
**In short:** changing the route is always `set`, and the `set` actions only apply when the term matches. `then` only says how it ends: `accept`, `reject`, `next term` or `next policy`. Unlike Junos, `then local-preference 200` is refused.

:::

# An annotated example

```
policy-options
 policy-statement DO-TRANSITO
  term preferido
   from prefix-list CLIENTES
   set local-preference 200
   set community add MARCA
   then accept
   exit
  term resto
   then next policy
   exit
  exit
 exit
```


1. `term preferido`: a route from the list gets local preference 200 and the `MARCA` community, is accepted, and no later term is read.
2. `term resto`: without `from`, it matches everything else; `then next policy` passes the route to the next policy in the chain (or, on its own, to the default of the place).

# `set`: BGP attributes

| Action | Argument | What it does |
|--------|----------|--------------|
| `set local-preference` | `<0-4294967295>`, `+<n>` or `-<n>` | The BGP local preference, or added to or subtracted from the one the route has. |
| `set med` | `<0-4294967295>`, `+<n>`, `-<n>` or `igp` | The BGP MED. `igp` uses the IGP metric to the next hop. |
| `set weight` | `<0-65535>` | The weight, which only applies on this box and weighs before local preference. |
| `set origin` | `igp`, `egp` or `incomplete` | The origin attribute. |

# `set`: communities and AS-path

| Action | Argument | What it does |
|--------|----------|--------------|
| `set community` | `add <name>` | Adds the set's communities to those the route already has. |
| `set community` | `set <name>` | Replaces the route's communities with the set's. |
| `set community` | `delete <name>` | Removes the set's communities from the route. |
| `set large-community` | `add`, `set` or `delete` `<name>` | Adds, replaces or removes the set's large communities. |
| `set extended-community` | `add` or `set` `<name>` | Adds or replaces the set's extended communities. There is no `delete`: routing does not know how to remove extended communities by list. |
| `set as-path-prepend` | `<asn>...` | Prepends those ASNs, in the order typed. |
| `set as-path-prepend` | `last-as <1-10>` | Repeats the first AS of the path (the neighbor's) that many times. |
| `set as-path` | `remove-private` | Removes every private AS (64512 to 65534 and 4200000000 to 4294967294) from the AS-path, wherever it is, including the neighbor's own. |

# `set`: metric, tag and next hop

| Action | Argument | What it does |
|--------|----------|--------------|
| `set metric` | `<0-4294967295>` | The metric: the MED in BGP, the cost in OSPF and IS-IS. |
| `set metric-type` | `1` or `2` | The external route type in OSPF. Only in an `export` to OSPF or in OSPF's `default-information`. |
| `set tag` | `<0-4294967295>` | The route's tag. |
| `set next-hop` | `<address>` | The next hop in BGP, IPv4 or IPv6. |
| `set next-hop` | `self`   | In an `export`, advertises this box as the next hop. |
| `set next-hop` | `peer-address` | In an `import`, uses the neighbor's address as the next hop. |
| `set next-hop` | `discard` | Discards traffic to the prefix. See below. |
| `set src` | `<address>` | The source address the installed route carries in Linux, for what the box itself sends through it. Only in a `fib-policy`. A term with an IPv4 `set src` applies only to IPv4 routes, as if it had `from family inet` (and the same for IPv6). |

`**set next-hop discard**` **(RTBH).** This is remotely triggered blackhole: a neighbor marks a prefix and the traffic to it is thrown away. The next hop becomes 192.0.2.1 (or 100::1 in IPv6), which the box resolves to a blackhole.


:::warning
On a directly connected eBGP neighbor, `set next-hop discard` needs `neighbor <neighbor> disable-connected-check`. Without it, routing does not resolve that next hop, the route is not installed and traffic follows the less specific route. `commit` refuses and says which line is missing.

:::

The `set` actions are only applied when the term matches.

# `then`: how the term ends

| Command | What it does |
|---------|--------------|
| `then accept` | Accepts the route, with the term's `set` actions, and **stops** evaluation. |
| `then reject` | Rejects the route and stops evaluation. |
| `then next term` | Applies the `set` actions and moves on to the next term. |
| `then next policy` | Applies the `set` actions and passes the route to the next policy in the chain. In a policy on its own, the default of where it is applied holds. |
| no `then` | The same as `then next term`. |

* A term has only one `then`: typing another replaces the previous one.
* Changing the route is always `set`. Unlike Junos, `then` takes no action: `then local-preference 200` is refused, and the right form is `set local-preference 200` with `then accept`.

# `no` inside the term

| Command | What it does |
|---------|--------------|
| `no from <condition>` | Removes that condition. |
| `no set <action>` | Removes that action. |
| `no then <how>` | Removes the `then`, and the term goes back to moving on to the next. |

`no` takes the whole statement, as it was typed: `no from prefix-list CLIENTES`, not `no from`.

# Next step

* [policy-options: where a policy is applied and how to check it](/s/wiki-en/doc/policy-options-where-a-policy-is-applied-and-how-to-check-it-0uhXAecMzw) — putting the policy to work
