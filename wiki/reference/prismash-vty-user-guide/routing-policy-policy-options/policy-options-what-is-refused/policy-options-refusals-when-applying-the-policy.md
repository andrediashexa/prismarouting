# policy-options: refusals when applying the policy

This page lists what is refused **at the prompt** when a policy, well written, does not fit the place where you applied it: a `set` that place does not use, a combination that makes no sense, a wrong `vrf-import`. Nothing is kept in the candidate.


:::info
**In short:** each place accepts only some `set` actions. The message gives the place (`import`, `export`, `network`...) and, below, one line per offending term or what that place accepts.

:::

# An example

A policy with `set next-hop self` applied as `import`:

```
router bgp 65000
 address-family ipv4 unicast
  neighbor 10.0.0.2 import DO-TRANSITO
 exit-address-family
 exit
```

If `DO-TRANSITO` has a term with `set next-hop self`, the box answers `this policy cannot be applied as import; nothing staged`, with one line per offending term. `set next-hop self` is for `export`; in an `import`, use `set next-hop peer-address`.

# BGP neighbor and the place of each `set`

| You typed | The box says |
|-----------|--------------|
| `neighbor ... import [ A A ]` or two names without brackets | `usage: neighbor <peer> import\|export <policy> \| [ <policy>... ]` |
| `neighbor ... import` or `export` of a policy that does not exist, or `export` in an IGP | `no policy-statement named <name>` |
| `set next-hop self` in a policy applied as `import`, `set next-hop peer-address` as `export`, `set metric-type` outside an `export` to OSPF | `this policy cannot be applied as import; nothing staged` (or `export`), with one line per offending term |
| `set src` in a policy applied outside a `fib-policy` | `cannot be applied on network; nothing staged` (or wherever it is), and below `set src is for a fib-policy` |
| In a `fib-policy`, a `set` that is not `src`; in a `table-policy`, one that is neither `metric` nor `next-hop`; in a `suppress-policy` or an `advertise`, any `set` | `set <action> does nothing on <where>`, with what that place accepts |
| `aggregate-address ... summary-only suppress-policy ...` | `summary-only suppresses every more specific route, and suppress-policy the ones it accepts: one or the other` |
| `fib-policy connected ...`, or one of the new commands typed halfway | `not how this statement is typed; nothing staged`, and below the right form |
| `from protocol` in a `default-information` policy | `from protocol has nothing to match on ospf default-information` (or `isis`) |

A term with something that exists only in BGP, exported into OSPF or IS-IS, is also refused: see [policy-options: what is refused](/s/wiki-en/doc/policy-options-what-is-refused-IWzudrUL28).

# Between VRFs: `vrf-import`

| You typed | The box says |
|-----------|--------------|
| `vrf-import prisma-bp ...`, or a `vrf-import` inside `router bgp <asn> vrf prisma-bp` | `prisma-bp is a VRF of the box's own: no route leaks out of it` (or `into it`) |
| `vrf-import red` inside `router bgp <asn> vrf red` | `a VRF does not import from itself (red)` |
| `vrf-import` outside `address-family ipv4 unicast` or `ipv6 unicast` | `a VRF imports per address family` |
| `vrf-import <vrf> policy B` in a family that already imports through policy A, or `vrf-import <vrf>` without a policy | `this address family imports through policy A`, and below the right form |
| `set next-hop` or `set extended-community` in a `vrf-import` policy; `from neighbor` in it | `set next-hop does nothing on vrf-import` (or whatever the action is), with what it accepts; `from neighbor matches nothing on vrf-import` |
| `no vrf-import <vrf>` of an import the family does not have | `nothing removed`, and below `this address family does not import <vrf>` |
| `from source-vrf` in a policy applied outside a `vrf-import` | `from source-vrf is for a vrf-import, where a route is leaked` |

# Next step

* [policy-options: refusals at commit](/s/wiki-en/doc/policy-options-refusals-at-commit-Av3Re5WuQl)
