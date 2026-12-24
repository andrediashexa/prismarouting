# policy-options: what is refused

Everything `commit` refuses in a routing policy, with the message for each refusal. This page is part of [Routing policy (policy-options)](/s/wiki/doc/routing-policy-policy-options-WXZOz2enzp).

# What is refused

Everything below is refused **at the prompt**, and nothing is stored in the candidate.

| You typed | The box says |
|-----------|--------------|
| a name with a character outside what is allowed or longer than 32 | `prefix-list '<name>': not a name` (or whatever the type is), and below it `a name is letters, digits, '.', '_' and '-', at most 32 characters`; the prompt stays at the level it was at |
| `10.0.0.1/8` in a list or in a `route-filter` | `'10.0.0.1/8' is not a network (address/length, host bits zero)` |
| `community C members 70000:1` | `'70000:1' is not a community: ASN:value, each 0-65535` |
| an as-path expression that does not compile | `the expression does not compile`, with the reason |
| `from route-filter 10.0.0.0/8 between` | `route-filter: exact, orlonger, longer or upto /<length>` |
| `from route-filter 10.0.0.0/8 upto /4` | `the length is between 8 and 32` |
| `from protocol rip` | `from protocol: bgp, ospf, isis, static, direct or kernel` |
| `from metric 99999999999` | `from metric <0-4294967295>` |
| a condition that does not exist | `from:` followed by the list of conditions |
| `large-community L members 1:2` | `'1:2' is not a large community: ASN:value:value, each 0-4294967295` |
| `extended-community E members xx:1:2` | `'xx:1:2' is not an extended community: rt:<asn>:<value> or soo:<asn>:<value>, or an address in place of the ASN` |
| `from family ipx`, `from origin bgp`, `from validation-state good` | the list of what the condition accepts |
| `set extended-community delete E` | `set extended-community add\|set <name>`: routing does not remove extended communities by list |
| `then next hop` | `then: accept, reject, next term or next policy; a change to the route is 'set ...'` |
| a second `from policy` in the same term | `a term calls one policy` |
| `neighbor ... import [ A A ]` or two names without brackets | `usage: neighbor <peer> import\|export <policy> \| [ <policy>... ]` |
| `set next-hop self` in a policy applied as `import`, `set next-hop peer-address` as `export`, `set metric-type` outside an `export` to OSPF | `this policy cannot be applied as import; nothing staged` (or `export`), with one line per offending term |
| an action that does not exist | `set:` followed by the list of actions |
| `set src` in a policy applied outside a `fib-policy` | `cannot be applied on network; nothing staged` (or wherever it is), and below it `set src is for a fib-policy` |
| in a `fib-policy`, a `set` that is not `src`; in a `table-policy`, one that is neither `metric` nor `next-hop`; in a `suppress-policy` or in an `advertise`, any `set` | `set <action> does nothing on <where>`, with what that place accepts |
| `aggregate-address ... summary-only suppress-policy ...` | `summary-only suppresses every more specific route, and suppress-policy the ones it accepts: one or the other` |
| `fib-policy connected ...`, or one of the new commands typed halfway | `not how this statement is typed; nothing staged`, and below it the right form |
| `from protocol` in a `default-information` policy | `from protocol has nothing to match on ospf default-information` (or `isis`) |
| `set next-hop abc` | `set next-hop: 'abc' is not an address` |
| `no` of something that does not exist | `policy-options has no such statement; nothing removed`, with the statement |
| `neighbor ... import` or `export` of a policy that does not exist, or `export` in an IGP | `no policy-statement named <name>` |
| a `route-map` or list with a name starting with `PO-` | `the PO- names belong to policy-options; nothing staged` |
| at `commit`, a term that cites a `prefix-list`, `community`, `large-community`, `extended-community`, `as-path` or policy that does not exist | `policy-statement <policy> term <term>: no prefix-list <list>` (or whatever the type is); nothing is applied |
| at `commit`, `set next-hop discard` in the `import` of a directly connected eBGP neighbor without `disable-connected-check` | `set next-hop discard is not resolved on a single-hop eBGP neighbor: add 'neighbor <neighbor> disable-connected-check', or the route is never installed and its traffic is forwarded` |
| at `commit`, policies that call each other in a loop with `from policy` | `policy-statement <policy>: from policy reaches itself again` |
| at `commit`, a `then reject` term with `from policy X`, when X has a term with `from policy` that is not `then accept` | `policy-statement <policy> term <term>: then reject with from policy X, and ...` |
| at `commit`, two things the compiler would name the same in FRR: a policy called `X-SUB` or `X-NOT` beside the map that `from policy X` calls, a term `1-Ta` of policy `X` beside term `a` of policy `X-T1`, a deleted community with the same name as a term's list | `policy-statement <policy>: <one> and <other> compile to the same FRR route-map <name>; FRR keeps one object per name, so rename one of them` (or whichever list it is) |
| `vrf-import prisma-bp ...`, or a `vrf-import` inside `router bgp <asn> vrf prisma-bp` | `prisma-bp is a VRF of the box's own: no route leaks out of it` (or `into it`) |
| `vrf-import red` inside `router bgp <asn> vrf red` | `a VRF does not import from itself (red)` |
| `vrf-import` outside `address-family ipv4 unicast` or `ipv6 unicast` | `a VRF imports per address family` |
| `vrf-import <vrf> policy B` in a family that already imports through policy A, or `vrf-import <vrf>` without a policy | `this address family imports through policy A`, and below it the right form |
| `set next-hop` or `set extended-community` in a `vrf-import` policy; `from neighbor` in it | `set next-hop does nothing on vrf-import` (or whichever action it is), with what it accepts; `from neighbor matches nothing on vrf-import` |
| `no vrf-import <vrf>` of an import the family does not have | `nothing removed`, and below it `this address family does not import <vrf>` |
| `from source-vrf` in a policy applied outside a `vrf-import` | `from source-vrf is for a vrf-import, where a route is leaked` |
| at `commit`, a term with more than 10 combinations | `more than 10 combinations of neighbor, origin, local-preference, next-hop, validation-state and source-vrf; split it into terms` |
| at `commit`, a line a policy was translated into that the daemon applying it refused, although the syntax passed | `FRR refused <n> line(s) the routing policy compiled to`, with the policy, the term and the line; the commit is undone and the box goes back to the previous state |

## What exists only in BGP, exported into an IGP

An OSPF or IS-IS route has no community, AS-path, local preference or BGP next hop. A term that talks about those things is refused at the time of the `export`: the box answers `this policy cannot be exported into isis; nothing staged` (or `ospf`) and, below it, one line per offending term, giving the term and what in it `is for BGP routes`.

What counts as BGP-only: `from community`, `from as-path`, `from neighbor`, `from origin`, `from local-preference`, `from next-hop`, `from large-community`, `from extended-community`, `from validation-state`, `from source-vrf`, `set local-preference`, `set community`, `set large-community`, `set extended-community`, `set as-path-prepend`, `set as-path`, `set med`, `set weight`, `set origin` and `set next-hop`. It also applies to the policies the exported one calls with `from policy` or that come after it in the chain. The refusal exists because silently ignoring the condition would export exactly what the term was written to hold back. If the same logic serves both, write two policies: one for the BGP neighbor, another for the IGP.


:::warning
**Check with** `**show policy <policy>**` **and** `**test policy**` **before** `**commit**`**.** A policy applied on a neighbor decides what the session carries: a term that does not do what you thought drops or leaks prefixes on the whole session. A term can be typed before the list it cites, but `commit` refuses a term that cites a list that does not exist. A `prefix-list` that exists and is **empty** matches no route: a term that depends only on it catches nothing. And remember that, on a BGP neighbor, what no term decides is **accepted**; to advertise only what the lists say, end the policy with a term that rejects the rest.

:::

## How many routes each term matched

`show policy <policy>` ends with the counters: at each place where the policy is applied, how many routes each term matched. They come from routing itself - the process that runs that use (`bgpd` in BGP, `ospfd` and `isisd` in the export to the IGP, `zebra` in the `fib-policy`) counts how many times each clause matched - and the box maps each clause back to the term, and to the policy within the chain, it came from:

```
prisma> show policy UP
policy-statement UP
  terms: 3
  ...
  applied: neighbor 10.0.0.2 import [ UP TAIL ]
  hits, the routes each term matched, by FRR's counters:
    neighbor 10.0.0.2 import
      bgpd, route-map PO-UP+TAIL-IN
              1  UP term cust
              1  UP term black
              1  UP term bogon
              1  TAIL term t
              1  no term decided: the use's default, accept
  a hit is a clause that matched a route, each time the daemon ran the map: a
  route evaluated again - a soft reset, a change - counts again. One route-map
  serves every place it is applied, and they share its counts.
```

Three things to read correctly:

* **It counts matches, not routes.** A route evaluated again - a soft reset, an update from the neighbor - counts again. The number rises with the routes, but it is not the table size.
* **Two places that apply the same policy share the counter.** Two neighbors with `import UP` are a single count; the list of places appears above it.
* `**-**` **and** `**no counter**` **are not zero.** `-` is a term that does not exist in that use (a `from protocol` of another protocol, for example). `no counter` is a process that did not answer for that policy - it is not running, or does not have it.

## Testing with a described route: `test policy ... route`

Instead of just the prefix, describe the route and say where the policy is: `neighbor`, `community`, `large-community`, `extended-community`, `as-path`, `origin`, `local-preference`, `med`, `tag`, `next-hop`, `validation-state`, `source-vrf` and `weight`. Lists are separated by commas, with no space: `community 65001:10,65001:20`, `as-path 65001,64512`. A chain is tested with the policy names joined by `+`: `UP+TAIL`.

```
prisma> test policy UP+TAIL route 203.0.113.0/24 neighbor 10.0.0.2 community 65001:10 as-path 65001
at import: UP+TAIL
  bgpd, route-map PO-UP+TAIL-IN
  the route: as described: a list not given is none, a value not given is not
  known
    prefix 203.0.113.0/24
    neighbor 10.0.0.2
    community 65001:10
    large-community (none)
    extended-community (none)
    as-path 65001
  UP term cust: match
      then accept
result: accept, by UP term cust
  the route after the sets:
    prefix 203.0.113.0/24
    neighbor 10.0.0.2
    community 65001:10 65000:538
    large-community (none)
    extended-community (none)
    as-path 65001
    local-preference 200
```

`at` says in which use: `import` (the default), `export`, `default-originate`, `network`, `aggregate`, `suppress`, `advertise`, `condition`, `table`, `vrf-import`, `ospf-default`, `isis-default`, `ospf <protocol>`, `isis <protocol>` and `fib <protocol>`. That changes the answer: what happens to a route no term decided, what a `from protocol` matches, and which `set` actions apply there - a `set` that use ignores appears as "changes nothing here".

The simulation follows routing's order and rules: the chain, `then next policy`, `default-action`, `from policy` (whose rejection rejects the route; in a `then reject` term, what it accepts is rejected and what it rejects moves on). A list you did not describe is empty; a value you did not give is **unknown**, and the term that needs it is not guessed: the answer says it assumed it did not match, and that it holds only if it does not match.

**RPKI validation without a cache.** Without a synchronized RPKI cache, routing matches **no** validation state - not even `unknown`. The simulation says so when the route's state is not known, and a route read from the box without an RPKI state matches no `from validation-state`, as in routing.

## Testing with a route the box has: `test policy ... rib`

`test policy <policy> rib <prefix> [vrf <name>] [neighbor <address>] [at <use>]` reads the route from the box instead of you describing it: the route of the use's protocol in the routing table for an export to an IGP and a `fib-policy`, and BGP's best path for the rest. In `import`, it is the path that came from the `neighbor` (or the best path's); in `export`, the `neighbor` is who the route goes to; in `vrf-import`, the `vrf` is the VRF the route comes **from**.

What the box stores of an imported route has already gone through the policy. To test the `import`, the box undoes what can be undone and states the rest:

* what the applied policy can change is taken from the copy the neighbor sent, when it exists - and it only exists with `neighbor <address> soft-reconfiguration inbound`;
* communities the policy only adds are removed;
* what cannot be known stays unknown, and the answer says which attribute;
* a route the `import` rejected can only be tested with `soft-reconfiguration inbound`, and without its communities, which that copy does not keep.

## Which policy decided this route: `show policy route`

Routing does not store which term decided each route - only how many routes each term matched. `show policy route <prefix>` answers with what can be known: at each place the route went through, the term that decided, **simulated** as in `test policy ... rib`, and beside it what routing actually did - the path in the BGP table, the advertisement to the neighbor, the route in the routing table and in forwarding, OSPF's external LSA:

```
prisma> show policy route 203.0.113.0/24
route 203.0.113.0/24
  neighbor 10.0.0.2 import: UP+TAIL
    simulated: accept, by UP term cust
    FRR: the path from 10.0.0.2 is in the BGP table: accepted
  table-policy: TBL
    simulated: accept, by no term: the default of the use
    FRR: zebra holds it from BGP
  fib-policy bgp: FIB
    simulated: accept, by term c
    FRR: zebra installed it
  ospf export, from bgp: OEXP
    simulated: accept, by term c
    FRR: ospfd originates it, as external
  neighbor 10.2.0.2 export: DN
    simulated: accept, by term mine
    FRR: advertised to 10.2.0.2
```

If the simulation and routing disagree, the line says so; if the simulation had to assume something it did not know, it also says that routing's answer is the one that holds. A route the neighbor sent with the box's own AS in the path is discarded by BGP before any policy, and appears that way, not as a policy rejection. The origination of the default, conditional advertisement and the suppression of an aggregate are not about a route; the counters of `show policy <policy>` say what they matched.

# See also

* [Routing policy (policy-options)](/s/wiki/doc/routing-policy-policy-options-WXZOz2enzp) — the page that brings this subject together
