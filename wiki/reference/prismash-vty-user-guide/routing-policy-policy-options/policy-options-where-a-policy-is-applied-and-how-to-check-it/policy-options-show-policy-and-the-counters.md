# policy-options: show policy and the counters

This page shows how to see the policies the box has, where each one is in effect and how many routes each term matched. Use it before `commit`, to review, and after, to confirm the policy is catching what it should.


:::info
**In short:** `show policy` lists the policies and where they are applied. `show policy <policy>` shows the terms and, in each place, the counters of how many routes each term matched. In configuration mode it reads the candidate, what you have not applied yet.

:::

# The checking commands

| Command | Mode | What it shows |
|---------|------|---------------|
| `show policy` | operational and configuration | Each policy, how many terms it has and where the running routing applies it. |
| `show policy <policy>` | operational and configuration | The same, with the terms as they were typed and, in each place where it is applied, how many routes each term matched. |
| `test policy <policy> <prefix>` | operational | What the policy does with a route to that prefix, term by term. |
| `test policy <policy> route <prefix> ... [at <use>]` | operational | The same for a route you describe (communities, AS-path, neighbor, MED and the rest), at the place where the policy is used, with the route after the `set` actions. |
| `test policy <policy> rib <prefix> ... [at <use>]` | operational | The same for the route the box has. |
| `show policy route <prefix> [vrf <name>]` | operational and configuration | Which policy decided a route the box has, at each place it went through, next to what routing did. |

In operational mode, the commands read the applied policy. In configuration mode, `show policy` reads the **candidate**: what you are writing and have not applied yet. The `test policy` commands are in [policy-options: simulating with test policy](/s/wiki-en/doc/policy-options-simulating-with-test-policy-QzaXYfFlNq) and `show policy route` is in [policy-options: which policy decided this route](/s/wiki-en/doc/policy-options-which-policy-decided-this-route-n1T3LleWFP).

# `show policy`: where each policy is

```
prisma> show policy
policy-statement SAIDA
  terms: 2
  applied: neighbor 10.0.0.2 export, ospf export
```

The `applied:` line gives each place. The other places appear the same way:

* `neighbor 10.0.0.2 default-originate`
* `network 10.40.0.0/24`
* `aggregate-address 10.30.0.0/16 policy` or `suppress-policy`
* `neighbor 10.0.0.2 advertise` and, for the condition, `neighbor 10.0.0.2 advertise non-exist`
* `table-policy`, `fib-policy static`, `ospf default-information`, `vrf-import`

Other readings:

* A policy written and not yet used anywhere says `applied: nowhere in the running routing`.
* A policy in a chain appears with the whole chain: `neighbor 10.0.0.2 import [ BOGONS CLIENTES ]`.
* `default-action`, when present, appears before the terms.

# How many routes each term matched

`show policy <policy>` ends with the counters: in each place where the policy is applied, how many routes each term matched.

They come from routing itself. The process that runs that use counts how many times each clause matched: `bgpd` in BGP, `ospfd` and `isisd` in the export to the IGP, `zebra` in `fib-policy`. The box maps each clause back to the term, and to the policy within the chain, it came from:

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

Three things to read it right:

* **It counts matches, not routes.** A route evaluated again (a soft reset, an update from the neighbor) counts again. The number rises with the routes, but it is not the size of the table.
* **Two places that apply the same policy share the counter.** Two neighbors with `import UP` are a single count; the list of places appears above it.
* `-` **and** `no counter` **are not zero.** `-` is a term that does not exist in that use (a `from protocol` for another protocol, for example). `no counter` is a process that did not answer for that policy: it is not running, or it does not have it.


:::warning
**Check with** `show policy <policy>` **and** `test policy` **before** `commit`. A policy applied on a neighbor decides what the session carries: a term that does not do what you thought drops or leaks prefixes across the whole session.

:::

# Next step

* [policy-options: simulating with test policy](/s/wiki-en/doc/policy-options-simulating-with-test-policy-QzaXYfFlNq) — see what the policy does with a route, term by term
