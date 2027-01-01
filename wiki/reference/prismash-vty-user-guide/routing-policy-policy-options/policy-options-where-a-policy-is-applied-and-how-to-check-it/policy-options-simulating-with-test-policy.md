# policy-options: simulating with test policy

This page shows how to simulate a policy before you trust it: with just a prefix, with a route you describe, or with a route the box already has. `test policy` exists in operational mode and tests the applied policy.


:::info
**In short:** `test policy <policy> <prefix>` is the quick test. `... route <prefix> <attributes> at <use>` describes the whole route and shows how it comes out after the `set` actions. `... rib <prefix>` uses the route the box has. The simulation never guesses: whatever it does not know, it says it assumed.

:::

# Testing with just the prefix

`test policy` goes through the terms in order and stops at the one that decides:

```
prisma> test policy SAIDA 203.0.113.0/24
  term 10: accept (set as-path-prepend 65000 65000)
      matches
result: accept (set as-path-prepend 65000 65000), by term 10
```

The test starts from the prefix alone:

* It answers `from family` from the prefix.
* A condition the prefix alone cannot answer (community, large or extended community, as-path, protocol, tag, metric, neighbor, origin, local preference, next hop, RPKI validation, source VRF, called policy) is not guessed. The term appears as "decides, if the route has that", and the test continues as if it did not, so you see both paths.

How the result ends:

| Situation | Last line |
|-----------|-----------|
| A term decides | `result: accept ...` or `reject`, `by term <term>` |
| A term with `then next policy` | `result: next policy, by term <term>` |
| A policy with `default-action` | `result: reject, by the policy's default-action` (or `accept`) |
| No term decides and there is no `default-action` | `result: no term decided it`, with the default of each place |

The last case:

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

# Testing with a described route: `test policy ... route`

Instead of just the prefix, describe the route and say where the policy is.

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

What you can describe: `neighbor`, `community`, `large-community`, `extended-community`, `as-path`, `origin`, `local-preference`, `med`, `tag`, `next-hop`, `validation-state`, `source-vrf` and `weight`.

* Lists are separated by commas, without spaces: `community 65001:10,65001:20`, `as-path 65001,64512`.
* A chain is tested with the policy names joined by `+`: `UP+TAIL`.

## The place of the test: `at`

`at` says in which use: `import` (the default), `export`, `default-originate`, `network`, `aggregate`, `suppress`, `advertise`, `condition`, `table`, `vrf-import`, `ospf-default`, `isis-default`, `ospf <protocol>`, `isis <protocol>` and `fib <protocol>`.

This changes the answer:

* what happens to the route no term decided;
* what a `from protocol` matches;
* which `set` actions apply there: a `set` that use ignores appears as "changes nothing here".

## How the simulation decides

* It follows routing's order and rules: the chain, `then next policy`, `default-action`, `from policy` (whose rejection rejects the route; in a `then reject` term, what it accepts is rejected and what it rejects moves on).
* A list you did not describe is empty.
* A value you did not give is **unknown**, and the term that needs it is not guessed: the answer says it assumed it did not match, and that it holds only if it does not match.


:::warning
**RPKI validation without a cache.** Without a synchronized RPKI cache, routing matches **no** validation state, not even `unknown`. The simulation says so when the route's state is not known, and a route read from the box without an RPKI state matches no `from validation-state`, as in routing.

:::

# Testing with a route the box has: `test policy ... rib`

`test policy <policy> rib <prefix> [vrf <name>] [neighbor <address>] [at <use>]` reads the route from the box instead of you describing it.

| Use | Which route is read | What `neighbor` and `vrf` mean |
|-----|---------------------|----------------------------|
| IGP export and `fib-policy` | The route of the use's protocol in the routing table | —                          |
| `import` | The path that came from the `neighbor` (or that of the best path) | Who the route came from    |
| `export` | The BGP best path   | Who the route goes to      |
| `vrf-import` | The BGP best path   | The `vrf` is the VRF the route comes **from** |

**Care with** `**import**`**.** What the box keeps of an imported route has already gone through the policy. To test `import`, the box undoes what can be undone and tells you the rest:

* what the applied policy can change is taken from the copy the neighbor sent, when it exists. It only exists with `neighbor <address> soft-reconfiguration inbound`;
* communities the policy only adds are removed;
* what cannot be known stays unknown, and the answer says which attribute;
* a route that `import` rejected can only be tested with `soft-reconfiguration inbound`, and without its communities, which that copy does not keep.

# Next step

* [policy-options: which policy decided this route](/s/wiki-en/doc/policy-options-which-policy-decided-this-route-n1T3LleWFP) — explain a real route, place by place
