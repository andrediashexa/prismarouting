# BGP: policy-options on a session

This page is the summary of `policy-options` for those who work with BGP: how a policy is organized, how to apply it on a neighbor and how to check what it does. The full reference is in [Routing policy](/s/wiki-en/doc/routing-policy-policy-options-WXZOz2enzp).


:::info
**In short:** the policy is written once, with a name, and applied on each neighbor as `import` (what comes in) or `export` (what goes out). The format is Junos's. A route no term decided is **accepted**.

:::

# An example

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

# What each level accepts

| Level | Command | What it does |
|-------|---------|--------------|
| `policy-options` | `prefix-list <name>` | Creates or edits a list of networks and enters it. Inside, one network per line (`<network>/<length>`, without host bits) and `no <network>` to remove. |
| `policy-options` | `community <name> members <asn:value>...` | A named set of communities. Typing the same name again replaces it. |
| `policy-options` | `as-path <name> <expression>` | A named AS-path regular expression. |
| `policy-options` | `policy-statement <name>` | Creates or edits a policy and enters it. |
| `policy-options` | `no <statement>` | Removes a list, a community, an as-path or a policy. |
| `policy-statement` | `term <name>` | Creates or edits a term and enters it. |
| `policy-statement` | `no term <name>` | Removes the whole term. |
| `term` | `from ...`, `set ...`, `then ...` | The three parts, in the table below. |
| `term` | `no <statement>` | Removes a `from`, a `set` or the `then`. |

A name, of a list, community, as-path or policy, has letters, numbers, `.`, `_` and `-`, up to 32 characters. A new `then` replaces the previous one in the same term: the last word said is the one that counts.

# The three parts of a term

Each `term` is evaluated in the order it was typed:

| Part | What it says |
|------|--------------|
| `from` | What the route must match: `prefix-list <name>`, `route-filter <network> exact\|orlonger\|longer\|upto /<n>`, `community <name>`, `as-path <name>`, `protocol bgp\|ospf\|isis\|static\|direct\|kernel`, `tag <n>`, `metric <n>`. Several of the same type count as "or"; of different types, as "and". Without `from`, the term matches everything. |
| `set` | What changes in the route: `local-preference <n>`, `community add\|set\|delete <name>`, `as-path-prepend <asn>...`, `metric <n>`, `tag <n>`, `next-hop <address>`. |
| `then` | How the term ends: `accept` or `reject` stop evaluation; `next term`, or no `then`, applies the `set` actions and moves on to the next term; `next policy` passes the route to the next policy in a chain. |

**A route no term decided is accepted**, on `import` and on `export`, as in Junos. To reject the rest, use `default-action reject` on the policy, or end with a term without `from` and with `then reject`.

These tables are the summary. All the conditions and actions, policy chains, `default-action` and the other places where a policy applies are in [Routing policy](/s/wiki-en/doc/routing-policy-policy-options-WXZOz2enzp).

# Applying it on the neighbor

The policy is applied inside the BGP address family, per neighbor or peer group:

```
router bgp 65000
 address-family ipv4 unicast
  neighbor 10.0.0.2 import DO-TRANSITO
  neighbor 10.0.0.2 export PARA-O-TRANSITO
 exit-address-family
```

The box translates each applied policy into what routing understands. In the running configuration, the neighbor appears with `route-map PO-DO-TRANSITO-IN in`. Names starting with `PO-` come from this translation: a `route-map` or a `prefix-list` typed by hand with this prefix is refused.

**What was measured**, in a lab with two links to the same transit and a third AS behind it:

* `import` with `then reject` removed the other AS's prefix from the link;
* `set local-preference 200` on one link made it the chosen path, and the dataplane started forwarding only through it;
* `export` with `as-path-prepend` and `community add` reached the neighbor that way;
* without the `import` and `export` lines, none of this happened.

# Checking: `show policy` and `test policy`

`show policy` lists the policies, how many terms each one has and where the running routing applies them. With the name, it shows the terms as they were typed:

```
prisma> show policy
policy-statement UP
  terms: 2
  applied: neighbor 10.0.0.2 import, ospf export
```

`test policy <policy> <prefix>` shows what the policy does with a route to that prefix, term by term, before you apply it anywhere:

```
prisma> test policy UP 198.51.100.0/23
  term 10: no match
      the prefix is in none of its lists or filters
  term 20: reject
      matches
result: reject, by term 20
```

* The test starts from the prefix alone. A condition the prefix alone cannot answer (community, as-path, protocol, tag, metric) is not guessed: the term appears as "decides, if the route has that", and the test continues as if it did not, so you see both paths.
* When no term decides, the answer gives both defaults: accepted on a BGP neighbor, not exported to OSPF or IS-IS.


:::info
In configuration mode, `show policy` looks at the **candidate**, what you are writing and have not applied yet. `test policy` exists only in operational mode and tests the running policy: to test a change, run `commit` and test right after, or read the candidate with `show policy`.

:::

The tests with a described route or with a route the box has are in [policy-options: simulating with test policy](/s/wiki-en/doc/policy-options-simulating-with-test-policy-QzaXYfFlNq).

# See also

* [BGP: routing policy, refusals and warnings](/s/wiki-en/doc/bgp-routing-policy-refusals-and-warnings-hT4cEWyj6k) — the page that brings this subject together
* [policy-options: applying in BGP](/s/wiki-en/doc/policy-options-applying-in-bgp-2LWbPfDAKN) — chains, default, network, aggregate and conditional advertisement
