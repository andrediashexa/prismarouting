# policy-options: refusals when writing the policy

This page lists what is refused **at the prompt** while you write lists, communities, conditions and actions. Nothing refused here is kept in the candidate.


:::info
**In short:** the message gives the right format. In most cases it lists what that word accepts: read the line and type it again.

:::

# An example

```
prisma# [edit policy-options] community C members 70000:1
```

The box answers `'70000:1' is not a community: ASN:value, each 0-65535`. Each part of a community goes up to 65535; for larger numbers, use a `large-community`.

# Names and lists

| You typed | The box says |
|-----------|--------------|
| A name with a character outside the allowed ones or longer than 32 | `prefix-list '<name>': not a name` (or whatever the type is), and below `a name is letters, digits, '.', '_' and '-', at most 32 characters`. The prompt stays at the level it was. |
| `10.0.0.1/8` in a list or in a `route-filter` | `'10.0.0.1/8' is not a network (address/length, host bits zero)` |
| `community C members 70000:1` | `'70000:1' is not a community: ASN:value, each 0-65535` |
| `large-community L members 1:2` | `'1:2' is not a large community: ASN:value:value, each 0-4294967295` |
| `extended-community E members xx:1:2` | `'xx:1:2' is not an extended community: rt:<asn>:<value> or soo:<asn>:<value>, or an address in place of the ASN` |
| An as-path expression that does not compile | `the expression does not compile`, with the reason |
| A `route-map` or list with a name starting with `PO-` | `the PO- names belong to policy-options; nothing staged` |

# `from` conditions

| You typed | The box says |
|-----------|--------------|
| `from route-filter 10.0.0.0/8 between` | `route-filter: exact, orlonger, longer or upto /<length>` |
| `from route-filter 10.0.0.0/8 upto /4` | `the length is between 8 and 32` |
| `from protocol rip` | `from protocol: bgp, ospf, isis, static, direct or kernel` |
| `from metric 99999999999` | `from metric <0-4294967295>` |
| `from family ipx`, `from origin bgp`, `from validation-state good` | The list of what the condition accepts |
| A condition that does not exist | `from:` followed by the list of conditions |
| A second `from policy` in the same term | `a term calls one policy` |

# `set` and `then` actions

| You typed | The box says |
|-----------|--------------|
| `set extended-community delete E` | `set extended-community add\|set <name>`: routing does not remove extended communities by list |
| `set next-hop abc` | `set next-hop: 'abc' is not an address` |
| An action that does not exist | `set:` followed by the list of actions |
| `then next hop` | `then: accept, reject, next term or next policy; a change to the route is 'set ...'` |

# Removing

| You typed | The box says |
|-----------|--------------|
| `no` of something that does not exist | `policy-options has no such statement; nothing removed`, with the statement |

# Next step

* [policy-options: refusals when applying the policy](/s/wiki-en/doc/policy-options-refusals-when-applying-the-policy-VaTP837s6I)
