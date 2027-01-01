# BGP: the same policy exported to OSPF and IS-IS

The same `policy-options` language serves to choose what goes into OSPF or IS-IS. This page shows how, and the important difference from BGP.


:::info
**In short:** `export <policy>` inside `router ospf` or `router isis`. Here it is the opposite of BGP: a route no term accepted is **not** exported. And what exists only in BGP (communities, AS-path) is refused.

:::

# An annotated example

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


1. The term `estaticas` catches the static routes (`from protocol static`), gives them cost 77 and accepts them.
2. `top` goes back to `[edit]`.
3. `export PARA-O-OSPF` in `router ospf` redistributes what the policy accepts, and only that.

# The rules

* **In an export to OSPF or IS-IS, a route no term accepted is not exported**, as in Junos. This is the opposite of BGP, where what no one decided passes: here, only what the policy accepted on purpose goes into the protocol.
* `from protocol` says where the route came from: `static`, `direct` (the interfaces' networks), `kernel`, `bgp`, or the other interior protocol. A term without `from protocol` applies to any source.
* `no export <policy>` undoes it.
* In IS-IS, the export applies to IPv4 and IPv6 and to both levels.


:::warning
**What exists only in a BGP route is refused in an export to OSPF or IS-IS:** `from community`, `from as-path`, `set local-preference`, `set community`, `set as-path-prepend` and `set next-hop`. A map that silently ignored a term's condition would export exactly what that term was written to hold back. The full list is in [policy-options: what is refused](/s/wiki-en/doc/policy-options-what-is-refused-IWzudrUL28).

:::

# What was measured

In a lab with an OSPF adjacency and two static routes:

* the policy that accepted only one of them, with `set metric 77`, made the neighbor receive that route with cost 77, and only that one;
* with `redistribute static` in place of the policy, both arrived, with the default cost.

# See also

* [BGP: routing policy, refusals and warnings](/s/wiki-en/doc/bgp-routing-policy-refusals-and-warnings-hT4cEWyj6k) — the page that brings this subject together
* [policy-options: applying in OSPF, IS-IS and the FIB](/s/wiki-en/doc/policy-options-applying-in-ospf-is-is-and-the-fib-qbZPQ6JfIQ) — the full reference
