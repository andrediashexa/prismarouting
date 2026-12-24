# BGP: routing policy, refusals and warnings

The routing policy applied to BGP sessions, what is refused before it reaches routing and what is only warned about. This page is part of [BGP configuration](/s/wiki/doc/bgp-configuration-ykey7SaE44).

# Routing policy: `policy-options`

The policy is written once, with a name, and applied on each neighbor as `import` (what comes in) or `export` (what goes out). The format is Junos's. Named lists and policies live in `policy-options`:

```
prisma# [edit] policy-options
prisma# [edit policy-options] prefix-list OUTRO-AS
prisma# [edit policy-options / prefix-list OUTRO-AS] 198.51.100.0/24
prisma# [edit policy-options / prefix-list OUTRO-AS] exit
prisma# [edit policy-options] community NOSSA members 65000:100
prisma# [edit policy-options] policy-statement DO-TRANSITO
prisma# [edit policy-options / policy-statement DO-TRANSITO] term sem-outro-as
prisma# [edit policy-options / policy-statement DO-TRANSITO / term sem-outro-as] from prefix-list OUTRO-AS
prisma# [edit policy-options / policy-statement DO-TRANSITO / term sem-outro-as] then reject
```

What each level of `policy-options` accepts:

| Level | Command | What it does |
|-------|---------|--------------|
| `policy-options` | `prefix-list <name>` | creates or edits a list of networks and enters it; inside, one network per line (`<network>/<length>`, no host bits) and `no <network>` to remove |
| `policy-options` | `community <name> members <asn:value>...` | a named set of communities; typing the same name again replaces it |
| `policy-options` | `as-path <name> <expression>` | a named AS-path regular expression |
| `policy-options` | `policy-statement <name>` | creates or edits a policy and enters it |
| `policy-options` | `no <statement>` | removes a list, a community, an as-path or a policy |
| `policy-statement` | `term <name>` | creates or edits a term and enters it |
| `policy-statement` | `no term <name>` | removes the whole term |
| `term` | `from ...`, `set ...`, `then ...` | the three parts, in the table below |
| `term` | `no <statement>` | removes a `from`, a `set` or the `then` |

A name — of a list, community, as-path or policy — has letters, digits, `.`, `_` and `-`, up to 32 characters. A new `then` replaces the previous one in the same term: the last word said wins.

Each `term` is evaluated in the order it was typed, and has three parts:

| Part | What it says |
|------|--------------|
| `from` | what the route must match: `prefix-list <name>`, `route-filter <network> exact\|orlonger\|longer\|upto /<n>`, `community <name>`, `as-path <name>`, `protocol bgp\|ospf\|isis\|static\|direct\|kernel`, `tag <n>`, `metric <n>`. Several of the same type act as "or"; of different types, as "and". Without `from`, the term matches everything |
| `set` | what changes in the route: `local-preference <n>`, `community add\|set\|delete <name>`, `as-path-prepend <asn>...`, `metric <n>`, `tag <n>`, `next-hop <address>` |
| `then` | how the term ends: `accept` or `reject` stop evaluation; `next term`, or no `then`, applies the `set`s and moves on to the next term; `next policy` passes the route to the next policy of a chain |

**A route that no term decided is accepted**, in `import` and in `export`, as in Junos. To reject the rest, use `default-action reject` in the policy, or finish with a term with no `from` and with `then reject`.

The tables above are the summary. Every condition and action, policy chains, `default-action` and the other places a policy applies are in [Routing policy](/s/wiki-en/doc/routing-policy-policy-options-WXZOz2enzp).

The policy is applied inside the BGP address family, per neighbor or peer group:

```
router bgp 65000
 address-family ipv4 unicast
  neighbor 10.0.0.2 import DO-TRANSITO
  neighbor 10.0.0.2 export PARA-O-TRANSITO
 exit-address-family
```

The box translates each applied policy into what routing understands. In the running configuration, the neighbor shows up with `route-map PO-DO-TRANSITO-IN in`. Names starting with `PO-` belong to that translation: a `route-map` or a `prefix-list` typed by hand with that prefix is refused.

Measured in a lab with two links to the same transit and a third AS behind it:

* the `import` with `then reject` removed the other AS's prefix from the link;
* `set local-preference 200` on one link made it the chosen path, and the dataplane started forwarding only over it;
* the `export` with `as-path-prepend` and `community add` reached the neighbor that way;
* without the `import` and `export` lines, none of this happened.

## Checking a policy: `show policy` and `test policy`

`show policy` lists the policies, how many terms each has and where the running routing applies them. With the name, it shows the terms as they were typed:

```
prisma> show policy
policy-statement UP
  terms: 2
  applied: neighbor 10.0.0.2 import, ospf export
```

`test policy <policy> <prefix>` shows what the policy does with a route for that prefix, term by term, before you apply it anywhere:

```
prisma> test policy UP 198.51.100.0/23
  term 10: no match
      the prefix is in none of its lists or filters
  term 20: reject
      matches
result: reject, by term 20
```

The test starts from the prefix alone. A condition the prefix alone cannot answer - community, as-path, protocol, tag, metric - is not guessed: the term shows up as "decides, if the route has that", and the test continues as if it did not, so you see both paths. When no term decides, the answer states both defaults: accepted on a BGP neighbor, not exported to OSPF or IS-IS.

In configuration mode, `show policy` looks at the candidate, that is, what you are writing and have not yet applied. `test policy` exists only in operational mode and tests the policy in effect: to test a change, `commit` and test right after, or read the candidate with `show policy`.

## Exporting to OSPF and IS-IS

The same policy exports routes into OSPF or IS-IS. Inside `router ospf` or `router isis`, `export <policy>` redistributes what it accepts, and only that:

```
prisma# [edit] policy-options
prisma# [edit policy-options] prefix-list LOOPBACKS
prisma# [edit policy-options / prefix-list LOOPBACKS] 10.255.0.0/16
prisma# [edit policy-options / prefix-list LOOPBACKS] exit
prisma# [edit policy-options] policy-statement PARA-O-OSPF
prisma# [edit policy-options / policy-statement PARA-O-OSPF] term estaticas
prisma# [edit policy-options / policy-statement PARA-O-OSPF / term estaticas] from protocol static
prisma# [edit policy-options / policy-statement PARA-O-OSPF / term estaticas] set metric 77
prisma# [edit policy-options / policy-statement PARA-O-OSPF / term estaticas] then accept
prisma# [edit policy-options / policy-statement PARA-O-OSPF / term estaticas] top
prisma# [edit] router ospf
prisma# [edit router ospf] export PARA-O-OSPF
```

**In an export to OSPF or IS-IS, a route that no term accepted is not exported**, as in Junos. It is the opposite of BGP, where what nobody decided passes: here, only what the policy deliberately accepted enters the protocol. `from protocol` says where the route came from - `static`, `direct` (the interface networks), `kernel`, `bgp`, or the other interior protocol; a term without `from protocol` applies to any source.

`no export <policy>` undoes it. In IS-IS the export applies to IPv4 and IPv6 and to both levels.

**What exists only in a BGP route is refused in an export to OSPF or IS-IS:** `from community`, `from as-path`, `set local-preference`, `set community`, `set as-path-prepend` and `set next-hop`. A map that silently ignored a term's condition would export exactly what that term was written to hold back.

Measured in a lab with one OSPF adjacency and two static routes: the policy that accepted only one of them, with `set metric 77`, made the neighbor receive that route with cost 77, and only that one. With `redistribute static` instead of the policy, both arrived, with the default cost.

## Route-maps and lists, routing's own form

`policy-options` is the recommended way, but not the only one: routing's route-maps and lists are still accepted, and they are what a neighbor uses in `neighbor <neighbor> route-map <name> in|out` and `neighbor <neighbor> prefix-list <name> in|out`. What `prismash` checks of them, typed at the top of configuration mode:

| Command | What it creates |
|---------|-----------------|
| `ip prefix-list <name> ...` and `ipv6 prefix-list <name> ...` | a prefix list, with `permit`/`deny` and a `ge`/`le` range |
| `bgp as-path access-list <name> ...` | a list of AS-path expressions |
| `bgp community-list <name> ...` and `bgp large-community-list <name> ...` | a list of communities or large communities |
| `route-map <name> permit\|deny <seq>` | a route-map clause; enters it |

Inside a route-map clause:

| Command | Argument | What it does |
|---------|----------|--------------|
| `match ip address prefix-list` | `<list>` | IPv4 routes whose prefix is in the list |
| `match ip next-hop prefix-list` | `<list>` | IPv4 routes whose next hop is in the list |
| `match ipv6 address prefix-list` | `<list>` | IPv6 routes whose prefix is in the list |
| `match rpki` | `valid`, `invalid` or `notfound` | by origin validation state (RPKI section, below) |
| `match as-path` | `<list>` | by AS-path   |
| `match community` and `match large-community` | `<list>` | by communities |
| `match metric` | `<0-4294967295>` | by MED       |
| `match peer` | `<neighbor>` | by the neighbor that sent the route |
| `set local-preference` | `<0-4294967295>` | which path this box prefers; higher wins |
| `set metric` | `<value>`, `+`/`-` value, `rtt`, `+rtt`, `-rtt`, `igp` or `aigp` | the MED sent, replaced or adjusted |
| `set community` and `set large-community` | `<AS:NN> [additive]` | the communities carried; `additive` keeps the ones already there |
| `set next-hop` | `<A.B.C.D>` | the announced next hop |
| `set as-path prepend` and `set as-path exclude` | `<asn> [<asn> ...]` | lengthens the path, or removes ASes from it |
| `set weight` | `<0-4294967295>` | this box's local preference, never announced |
| `set origin` | `igp`, `egp` or `incomplete` | the origin attribute |
| `call`  | `<route-map>` | runs another route-map before deciding |
| `on-match next` or `on-match goto <seq>` |          | what to do when the clause matches |
| `description` | `<text>` | what the clause is for |

What is not in these tables also reaches routing, marked `<- not checked`. The details — clause order, what is refused, the `ge`/`le` range, AS-path expressions — are in [Routing, SSH, users and SNMP](/s/wiki-en/doc/routing-ssh-users-and-snmp-jjxcPssV72).

# What is refused before reaching routing

These are refusals of **form**, not of function: whether the neighbor will answer is not in the configuration, and the box does not pretend to know.

* **neighbor without** `**remote-as**` — FRR refuses any other statement for it; on a session without an address FRR accepts it and leaves the neighbor stuck in Idle with AS 0 forever, which is worse, so the refusal applies to both forms;
* **session without an address pointed at an interface the box does not have** — FRR accepts it, the neighbor stays in Idle and nothing more is said about it;
* **peer group nobody declared** — `neighbor X peer-group IX` without the `neighbor IX peer-group` that creates the group;
* **member whose group has no AS either** — the member inherits the group's AS, so a neighbor without its own AS is correct when the group has one; what cannot happen is neither of them having one;
* `**update-source**` **pointing at an interface the box does not have** — FRR accepts it, the session is sourced from nowhere and never comes up, and the configuration still reads fine.

## A route-map referenced and never defined

```
error: no route-map called 'RM-TRANSITO-IN' is defined, and FRR denies
    everything this statement governs until one is; define it, or write
    'route-map RM-TRANSITO-IN permit 10' to let everything through
    neighbor 200.150.0.2 route-map RM-TRANSITO-IN in
```

This is the refusal that prevents the silent session. Routing **accepts** pointing a neighbor at a route-map that does not exist: the session comes up, stays Established, and carries no routes at all. Three weeks later `show bgp summary` shows a session up with zero prefixes, and the configuration still reads perfectly well — the policy is there, written, pointing at nothing.

The refusal applies to the three forms that were measured denying everything: `neighbor <address> route-map`, `redistribute ... route-map` and `network <prefix> route-map`. The message **names the missing route-map** and gives both ways out: define the policy, or write the clause that lets everything through.


:::info
`call` to a nonexistent route-map is **not** refused, and the difference was measured, not deduced: routing skips a call it cannot resolve and the clause carries on, so the prefix keeps being announced. It is a dead line, not a dangerous one:

```
warning: no route-map called 'RM-COMUNIDADES' is defined; FRR skips a call it
    cannot resolve, so this line does nothing
    call RM-COMUNIDADES
```

The opposite — a defined route-map nobody uses — is also just a warning. Dead configuration is clutter, not danger, and it is exactly what sits on the box between two commits for someone who builds the policy first.

:::


:::info
On a box that is **already** in that state, the statement comes out as a warning and the commit goes through. That is on purpose: the same check runs when the box loads the saved configuration at boot, and there it would refuse the **whole** file — a box whose stored configuration has the reference would come up with nothing. What is refused is the commit that **introduces** the reference; a box that already has it can still be worked on.

:::

# What is warned about and not refused

## An eBGP session without `maximum-prefix`

```
warning: this eBGP session has no 'maximum-prefix': a peer that leaks a full
    table fills this box and nothing here stops it. 'neighbor 200.150.0.2
    maximum-prefix 10000' tears the session down instead of the box
    neighbor 200.150.0.2 remote-as 65001
```

A neighbor that leaks the full table into a box sized for a few thousand routes takes the box down, and BGP **prevents nothing by default**: routing accepts every prefix the neighbor sends until memory runs out. `maximum-prefix` is the only statement that drops the session instead of the box, and until now nothing on this box mentioned that it was missing.

It is **a warning and never a refusal**, and that is the right decision: a route server, a customer whose table is known to be small and a lab link run without a limit on purpose. The choice belongs to the operator.


:::info
The warning **speaks once**: it comes out for the neighbors that **this change** puts in that state. A box with three transits deliberately without a limit would carry three warnings on every commit for the rest of its life, and an alarm that is always on is an alarm nobody reads.

**iBGP** sessions are left out by decision, not by oversight: on the other side is a box from the same operator, the table is the one this AS has already decided to carry, and a limit there fires when the network grows, not when someone leaks. This applies to `remote-as` equal to the stanza's own AS and to `remote-as internal`.

A `maximum-prefix` on the **peer group** covers all its members — it is where someone with six transits sets the limit just once. `maximum-prefix-out`, however, does not count: that statement limits what **this** box announces, which is another matter.

:::

# See also

* [BGP configuration](/s/wiki/doc/bgp-configuration-ykey7SaE44) — the page that brings this subject together
