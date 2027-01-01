# policy-options: what is refused

This page explains the refusals of a routing policy: what the box does not accept, the message it shows and what to do. It is part of [Routing policy (policy-options)](/s/wiki-en/doc/routing-policy-policy-options-WXZOz2enzp).


:::info
**In short:** the box refuses at two moments. **At the prompt**, what is badly written or does not fit the place where it was applied: nothing is kept in the candidate. **At** `commit`, what can only be seen with everything together (a list that does not exist, policies that call each other in a loop): nothing is applied.

:::

# An example

A network with host bits in a list:

```
prisma# [edit policy-options / prefix-list CLIENTES] 10.0.0.1/8
```

The box answers `'10.0.0.1/8' is not a network (address/length, host bits zero)` and keeps nothing. The right form is `10.0.0.0/8`.

# Where each refusal is

| Page | What it lists |
|------|---------------|
| [policy-options: refusals when writing the policy](/s/wiki-en/doc/policy-options-refusals-when-writing-the-policy-rk90MmKImd) | Badly written names, values, conditions and actions |
| [policy-options: refusals when applying the policy](/s/wiki-en/doc/policy-options-refusals-when-applying-the-policy-VaTP837s6I) | What does not fit the place where the policy was applied, including `vrf-import` |
| [policy-options: refusals at commit](/s/wiki-en/doc/policy-options-refusals-at-commit-Av3Re5WuQl) | What only shows up with the whole configuration, and what routing refused |

# What exists only in BGP, exported into an IGP

An OSPF or IS-IS route has no community, AS-path, local preference or BGP next hop. A term about these things is refused at `export` time. The box answers `this policy cannot be exported into isis; nothing staged` (or `ospf`) and, below, one line per offending term, giving the term and what in it `is for BGP routes`.

What counts as BGP-only:

* **Conditions:** `from community`, `from as-path`, `from neighbor`, `from origin`, `from local-preference`, `from next-hop`, `from large-community`, `from extended-community`, `from validation-state`, `from source-vrf`.
* **Actions:** `set local-preference`, `set community`, `set large-community`, `set extended-community`, `set as-path-prepend`, `set as-path`, `set med`, `set weight`, `set origin` and `set next-hop`.

This also holds for the policies the exported one calls with `from policy` or that come after it in the chain.

**Why refuse, and not ignore:** silently ignoring the condition would export exactly what the term was written to hold back. If the same logic serves both, write two policies: one for the BGP neighbor, another for the IGP.


:::warning
**Check with** `show policy <policy>` **and** `test policy` **before** `commit`. A policy applied on a neighbor decides what the session carries: a term that does not do what you thought drops or leaks prefixes across the whole session.

* The term can be typed before the list it refers to, but `commit` refuses a term that refers to a list that does not exist.
* A `prefix-list` that exists and is **empty** matches no route: a term that depends only on it catches nothing.
* On a BGP neighbor, what no term decides is **accepted**. To advertise only what the lists say, end the policy with a term that rejects the rest.

:::

# See also

* [Routing policy (policy-options)](/s/wiki-en/doc/routing-policy-policy-options-WXZOz2enzp) — the page that brings this subject together
* [policy-options: show policy and the counters](/s/wiki-en/doc/policy-options-show-policy-and-the-counters-NFktGc6hDH) — check before `commit`
* [policy-options: simulating with test policy](/s/wiki-en/doc/policy-options-simulating-with-test-policy-QzaXYfFlNq) — test a route term by term
