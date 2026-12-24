# Routing policy (policy-options)

Reference for everything `policy-options` accepts in `prismash`: prefix lists, communities, large and extended communities, AS-path expressions, policies with their terms, where a policy is applied and how to check it before and after - how many routes each term matched, what it would do with a route and which policy decided a route the box has. For those who write BGP filters or decide what goes into OSPF and IS-IS.

The policy is written once, with a name, in Junos format, and applied in as many places as needed. The box translates it into what routing understands at `commit`.

# The levels and the prompts

`policy-options` is a level of configuration mode, and inside it there are two more, one inside the other:

| Level | How to enter | Prompt | What is typed there |
|-------|--------------|--------|---------------------|
| `policy-options` | `policy-options` in `[edit]` | `prisma# [edit policy-options]` | lists, communities, as-paths and policies |
| prefix list | `prefix-list <name>` | `prisma# [edit policy-options / prefix-list <name>]` | one network per line |
| policy | `policy-statement <name>` | `prisma# [edit policy-options / policy-statement <name>]` | the terms           |
| term  | `term <name>` inside the policy | `prisma# [edit ...ptions / policy-statement <name> / term <name>]` | `from`, `set` and `then` |

A prompt longer than 44 characters keeps the **end**, which is where the next line will land; that is why the term prompt starts with `...`. Entering a named level already creates what it names: a freshly created list or term exists before it has anything inside.

At any level, `exit` goes up one level and `top` goes back to `[edit]`. `?` and TAB list what the level accepts.

```
prisma# [edit] policy-options
prisma# [edit policy-options] prefix-list CLIENTES
prisma# [edit policy-options / prefix-list CLIENTES] 203.0.113.0/24
prisma# [edit policy-options / prefix-list CLIENTES] exit
prisma# [edit policy-options] community MARCA members 65000:100
prisma# [edit policy-options] policy-statement SAIDA
prisma# [edit policy-options / policy-statement SAIDA] term 10
```

The same policy, in the form the box saves it and in which you can type or paste it:

```
policy-options
 prefix-list CLIENTES
  203.0.113.0/24
  exit
 community MARCA members 65000:100
 policy-statement SAIDA
  term 10
   from prefix-list CLIENTES
   set as-path-prepend 65000 65000
   then accept
   exit
  term 20
   from community MARCA
   then reject
   exit
  exit
 exit
```

# The `policy-options` level

| Command | Argument | What it does |
|---------|----------|--------------|
| `prefix-list` | `<name>` | creates or edits a list of networks and enters it |
| `community` | `<name> members <asn:value>...` | a named set of communities. Each member is `ASN:value`, both from 0 to 65535. Typing the same name again **replaces** the set |
| `large-community` | `<name> members <asn:value:value>...` | a named set of large communities (RFC 8092). Each part goes from 0 to 4294967295. Typing the same name again replaces the set |
| `extended-community` | `<name> members rt:<asn>:<value>\|soo:<asn>:<value>...` | a named set of extended communities: route target (`rt`) and site of origin (`soo`). The first field is an ASN or an IPv4 address. With an ASN up to 65535 the value goes up to 4294967295; with a larger ASN or with an address, up to 65535 |
| `as-path` | `<name> <expression>` | a named AS-path regular expression. Surrounding quotes are removed. Typing the same name again replaces the expression |
| `policy-statement` | `<name>` | creates or edits a policy and enters it |
| `no`    | `<statement>` | removes a list, a community, a set of large or extended communities, an as-path or a policy, with everything it has inside |

A name, of a list, community, as-path, policy or term, has letters, numbers, `.`, `_` and `-`, starts with a letter or number and has up to 32 characters.

In the AS-path expression, `_` is the routing rule: any boundary (start, end, space or comma), not an underscore. An expression that does not compile is refused immediately.

## Inside `prefix-list <name>`

| Command | Argument | What it does |
|---------|----------|--------------|
| `<network>` | address/length | puts the network in the list. IPv4 and IPv6 can be in the same list. Host bits must be zero: `10.0.0.1/8` is refused |
| `no`    | `<network>` | removes the network from the list |


:::info
**A network in a list matches only itself**, with that exact length. `203.0.113.0/24` in the list does not match `203.0.113.128/25`. To also match the more specifics, use `from route-filter` in the term, just below.

:::

## Inside `policy-statement <name>`

| Command | Argument | What it does |
|---------|----------|--------------|
| `term`  | `<name>` | creates or edits a term and enters it. Terms are evaluated **in the order they were created**, not by name order |
| `default-action` | `accept` or `reject` | what the policy does with a route no term decided, instead of the default of where it is applied. Typing it again replaces it |
| `no`    | `term <name>` | removes the whole term |

# The term: `from`, `set` and `then`

A term has three parts. `from` says what the route must match, `set` says what changes in it, `then` says how evaluation ends. All are optional.

## `from`: what the route must match

| Condition | Argument | Matches when |
|-----------|----------|--------------|
| `from prefix-list` | `<name>` | the route's prefix is in the list, exactly |
| `from route-filter` | `<network> exact` | the prefix is that network, with that length |
| `from route-filter` | `<network> orlonger` | the prefix is that network or a more specific one inside it |
| `from route-filter` | `<network> longer` | the prefix is a more specific one inside it, not itself |
| `from route-filter` | `<network> upto /<n>` | the prefix is inside it, from its length up to `/n`. `n` is between the network length and 32 (or 128) |
| `from community` | `<name>` | the route carries a community from the named set |
| `from as-path` | `<name>` | the route's AS-path matches the named expression |
| `from protocol` | `bgp`, `ospf`, `isis`, `static`, `direct` or `kernel` | the route came from that protocol. `direct` are the networks of the box's own interfaces |
| `from tag` | `<0-4294967295>` | the route carries that tag |
| `from metric` | `<0-4294967295>` | the route has that metric |
| `from neighbor` | `<address>` | the route came from that BGP neighbor |
| `from family` | `inet` or `inet6` | the prefix is IPv4 (`inet`) or IPv6 (`inet6`). Without another prefix condition, it matches every prefix of the family |
| `from origin` | `igp`, `egp` or `incomplete` | the BGP origin attribute |
| `from local-preference` | `<0-4294967295>` | the route has that local preference |
| `from next-hop` | `<address>` | the BGP next hop is that one |
| `from large-community` | `<name>` | the route carries a large community from the set |
| `from extended-community` | `<name>` | the route carries an extended community from the set |
| `from validation-state` | `valid`, `invalid` or `unknown` | the result of RPKI origin validation. `unknown` is a route no ROA covers |
| `from source-vrf` | `<vrf>` or `default` | the route was imported from that VRF, or from the default table. Only in a `vrf-import` policy |
| `from policy` | `<policy>` | calls another policy as a subroutine: if it rejects, the route is rejected; if it accepts, the term continues. In a `then reject` term it is different: the term rejects exactly what the subroutine accepts, and what it rejects moves on to the next term (up to 0.148.12 this case rejected everything the term's other conditions caught). A term calls only one policy |

**Conditions of the same type count as "or"; of different types, as "and".** Two `from prefix-list` match a route that is in either of them; one `from prefix-list` and one `from community` require both. `from prefix-list` and `from route-filter` are of the same type: both are about the prefix.

`from tag` and `from metric` take a single value: a second one, in the same term, replaces the first.

`from neighbor`, `from origin`, `from local-preference`, `from next-hop`, `from validation-state` and `from source-vrf` accept several values, which count as "or". Each combination of them becomes one rule in routing, and a term can have at most 10 combinations: more than that is refused at `commit`, and the way out is to split the term in two.

`from validation-state` only makes sense with an RPKI cache configured. Without a cache, every route is `unknown`, and `commit` warns.

**A term without** `**from**` **matches any route.** That is how "everything else" is written at the end of a policy.

## `set`: what changes in the route

| Action | Argument | What it does |
|--------|----------|--------------|
| `set local-preference` | `<0-4294967295>`, `+<n>` or `-<n>` | the BGP local preference, or added to or subtracted from the one the route has |
| `set community` | `add <name>` | adds the set's communities to those the route already has |
| `set community` | `set <name>` | replaces the route's communities with the set's |
| `set community` | `delete <name>` | removes the set's communities from the route |
| `set large-community` | `add`, `set` or `delete` `<name>` | adds, replaces or removes the set's large communities |
| `set extended-community` | `add` or `set` `<name>` | adds or replaces the set's extended communities. There is no `delete`: routing does not know how to remove extended communities by list |
| `set as-path-prepend` | `<asn>...` | prepends those ASNs, in the order typed |
| `set as-path-prepend` | `last-as <1-10>` | repeats the first AS of the path (the neighbor's) that many times |
| `set as-path` | `remove-private` | removes every private AS (64512 to 65534 and 4200000000 to 4294967294) from the AS-path, wherever it is, including the neighbor's own |
| `set metric` | `<0-4294967295>` | the metric: the MED in BGP, the cost in OSPF and IS-IS |
| `set tag` | `<0-4294967295>` | the route's tag |
| `set next-hop` | `<address>` | the next hop in BGP, IPv4 or IPv6 |
| `set next-hop` | `self`   | in an `export`, advertises this box as the next hop |
| `set next-hop` | `peer-address` | in an `import`, uses the neighbor's address as the next hop |
| `set next-hop` | `discard` | discards traffic to the prefix: this is remotely triggered blackhole (RTBH). The next hop becomes 192.0.2.1 (or 100::1 in IPv6), which the box resolves to a blackhole. On a directly connected eBGP neighbor, the neighbor needs `neighbor <neighbor> disable-connected-check`: without it routing does not resolve that next hop, the route is not installed and traffic follows the less specific route. `commit` refuses and says which line is missing |
| `set med` | `<0-4294967295>`, `+<n>`, `-<n>` or `igp` | the BGP MED; `igp` uses the IGP metric to the next hop |
| `set weight` | `<0-65535>` | the weight, which only applies on this box and weighs before local preference |
| `set origin` | `igp`, `egp` or `incomplete` | the origin attribute |
| `set metric-type` | `1` or `2` | the external route type in OSPF. Only in an `export` to OSPF or in OSPF's `default-information` |
| `set src` | `<address>` | the source address the installed route carries in Linux, for what the box itself sends through it. Only in a `fib-policy`. A term with an IPv4 `set src` applies only to IPv4 routes, as if it had `from family inet` (and the same for IPv6) |

The `set` actions are only applied when the term matches.

## `then`: how the term ends

| Command | What it does |
|---------|--------------|
| `then accept` | accepts the route, with the term's `set` actions, and **stops** evaluation |
| `then reject` | rejects the route and stops evaluation |
| `then next term` | applies the `set` actions and moves on to the next term |
| `then next policy` | applies the `set` actions and passes the route to the next policy in the chain. In a policy on its own, the default of where it is applied holds |
| no `then` | the same as `then next term` |

A term has only one `then`: typing another replaces the previous one.

Changing the route is always `set`. Unlike Junos, `then` takes no action: `then local-preference 200` is refused, and the right form is `set local-preference 200` with `then accept`.

## `no` inside the term

| Command | What it does |
|---------|--------------|
| `no from <condition>` | removes that condition |
| `no set <action>` | removes that action |
| `no then <how>` | removes the `then`, and the term goes back to moving on to the next |

`no` takes the whole statement, as it was typed: `no from prefix-list CLIENTES`, not `no from`.

# The route no term decided

The default depends on where the policy is used, as in Junos:

| Where the policy is applied | Route no term accepted or rejected |
|-----------------------------|------------------------------------|
| `import` or `export` on a BGP neighbor | **accepted**                       |
| `export` to OSPF or IS-IS   | **not exported**                   |
| `network ... policy`, `aggregate-address ... policy`, `table-policy` | **accepted**: advertised, or installed |
| `fib-policy`                | **installed**                      |
| `default-originate policy`, `default-information originate ... policy` | **does not count**: without a term that accepts, the default is not originated |
| `suppress-policy`           | **not suppressed**                 |
| the two `advertise` policies | **out**: not advertised and does not count as present |
| `vrf-import ... policy`     | **not imported**: the VRF only receives what a term accepted |

To reject the rest in BGP, use `default-action reject` on the policy, or end with a term without `from` and with `then reject`. To export the rest to an IGP, `default-action accept`, or a term without `from` and with `then accept`.

In a chain, a route no term of one policy decided moves on to the next; a policy's `default-action`, when present, decides right there.

The rest of routing policy has its own page:

| Page | What it covers |
|------|----------------|
| [policy-options: what is refused](/s/wiki/doc/policy-options-what-is-refused-IWzudrUL28) | the refusals, one by one, and what to do |
| [policy-options: where a policy is applied and how to check it](/s/wiki/doc/policy-options-where-a-policy-is-applied-and-how-to-check-it-0uhXAecMzw) | the points of application, `show policy` and `test policy` |

# See also

* [BGP configuration](/s/wiki-en/doc/bgp-configuration-ykey7SaE44) — neighbors, peer groups and address families, where `import` and `export` are applied
* [Routing, SSH, users and SNMP](/s/wiki-en/doc/routing-ssh-users-and-snmp-jjxcPssV72) — OSPF and IS-IS, and route-maps and lists written in routing's own form
* [commit, rollback and save](/s/wiki-en/doc/commit-rollback-and-save-HVsz5GElE1) — how the policy goes to routing and how to undo it
* [show commands](/s/wiki-en/doc/show-commands-3WvebaLZkm) — `show policy` alongside the others
