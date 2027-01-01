# policy-options: which policy decided this route

This page shows `show policy route`: for a route the box has, it says, at each place the route went through, which term decided it and what routing actually did. Use it when a route did not get where it should and you want to know at which point it stopped.


:::info
**In short:** routing does not keep which term decided each route, only how many routes each term matched. That is why the answer is **simulated**, as in `test policy ... rib`, and shown next to what routing did. If the two disagree, routing wins.

:::

# An example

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

Read it top to bottom, like the route's path: it came in through the `import` from `10.0.0.2`, went through `table-policy` and `fib-policy`, was exported into OSPF and advertised to `10.2.0.2`. At each point:

* `simulated:` is the term the simulation says decided;
* `FRR:` is what routing did: the path in the BGP table, the advertisement to the neighbor, the route in the routing table and in forwarding, the OSPF external LSA.

# The command

| Command | Mode | What it shows |
|---------|------|---------------|
| `show policy route <prefix> [vrf <name>]` | operational and configuration | Which policy decided the route at each place it went through, next to what routing did. |

# How to read the special cases

* **Simulation and routing disagree:** the line says so.
* **The simulation had to assume something it did not know:** it also says that routing's answer is the one that holds.
* **A route with the box's own AS in the path:** BGP discards it before any policy, and it appears as such, not as a policy rejection.
* **Default origination, conditional advertisement and aggregate suppression:** they are not about one route, and do not appear here. The `show policy <policy>` counters say what they matched (see [policy-options: show policy and the counters](/s/wiki-en/doc/policy-options-show-policy-and-the-counters-NFktGc6hDH)).

# See also

* [policy-options: where a policy is applied and how to check it](/s/wiki-en/doc/policy-options-where-a-policy-is-applied-and-how-to-check-it-0uhXAecMzw) — the page that brings this subject together
