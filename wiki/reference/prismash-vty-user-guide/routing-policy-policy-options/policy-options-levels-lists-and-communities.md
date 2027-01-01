# policy-options: levels, lists and communities

This page shows how to move around inside `policy-options` and how to create the lists the terms refer to: prefixes, communities, large and extended communities and AS-path expressions.


:::info
**In short:** `policy-options` has three levels, one inside the other: `policy-options` itself, the policy (`policy-statement`) and the term. The lists live at the first level. `exit` goes up one level, `top` goes back to `[edit]`.

:::

# An annotated example

```
prisma# [edit] policy-options
prisma# [edit policy-options] prefix-list CLIENTES
prisma# [edit policy-options / prefix-list CLIENTES] 203.0.113.0/24
prisma# [edit policy-options / prefix-list CLIENTES] exit
prisma# [edit policy-options] community MARCA members 65000:100
prisma# [edit policy-options] policy-statement SAIDA
prisma# [edit policy-options / policy-statement SAIDA] term 10
```


1. `policy-options` enters the level.
2. `prefix-list CLIENTES` creates the list and enters it; the next line adds a network; `exit` goes back.
3. `community MARCA members 65000:100` creates the community set in a single line.
4. `policy-statement SAIDA` creates the policy and enters it; `term 10` creates the term and enters it.

# The levels and the prompts

| Level | How to enter | Prompt | What is typed there |
|-------|--------------|--------|---------------------|
| `policy-options` | `policy-options` in `[edit]` | `prisma# [edit policy-options]` | Lists, communities, as-paths and policies |
| prefix list | `prefix-list <name>` | `prisma# [edit policy-options / prefix-list <name>]` | One network per line |
| policy | `policy-statement <name>` | `prisma# [edit policy-options / policy-statement <name>]` | The terms           |
| term  | `term <name>` inside the policy | `prisma# [edit ...ptions / policy-statement <name> / term <name>]` | `from`, `set` and `then` |

* A prompt longer than 44 characters keeps the **end**, which is where the next line will land. That is why the term prompt starts with `...`.
* Entering a named level already creates what it names: a freshly created list or term exists before it has anything inside.
* At any level, `exit` goes up one level and `top` goes back to `[edit]`. `?` and TAB list what the level accepts.

# The `policy-options` level

| Command | Argument | What it does |
|---------|----------|--------------|
| `prefix-list` | `<name>` | Creates or edits a list of networks and enters it. |
| `community` | `<name> members <asn:value>...` | A named set of communities. Each member is `ASN:value`, both from 0 to 65535. Typing the same name again **replaces** the set. |
| `large-community` | `<name> members <asn:value:value>...` | A named set of large communities (RFC 8092, the three-number community). Each part goes from 0 to 4294967295. Typing the same name again replaces the set. |
| `extended-community` | `<name> members rt:<asn>:<value>\|soo:<asn>:<value>...` | A named set of extended communities: route target (`rt`) and site of origin (`soo`). See the limits below. |
| `as-path` | `<name> <expression>` | A named AS-path regular expression. Surrounding quotes are removed. Typing the same name again replaces the expression. |
| `policy-statement` | `<name>` | Creates or edits a policy and enters it. |
| `no`    | `<statement>` | Removes a list, a community, a set of large or extended communities, an as-path or a policy, with everything it has inside. |

**Extended community.** The first field is an ASN or an IPv4 address. With an ASN up to 65535, the value goes up to 4294967295; with a larger ASN or with an address, up to 65535.

**Names.** A name, of a list, community, as-path, policy or term, has letters, numbers, `.`, `_` and `-`, starts with a letter or number and has up to 32 characters.

**AS-path expression.** `_` is the routing rule: any boundary (start, end, space or comma), not an underscore. An expression that does not compile is refused immediately.

# Inside `prefix-list <name>`

| Command | Argument | What it does |
|---------|----------|--------------|
| `<network>` | address/length | Puts the network in the list. IPv4 and IPv6 can be in the same list. Host bits must be zero: `10.0.0.1/8` is refused. |
| `no`    | `<network>` | Removes the network from the list. |


:::info
**A network in a list matches only itself**, with that exact length. `203.0.113.0/24` in the list does not match `203.0.113.128/25`. To also match the more specifics, use `from route-filter` in the term (see [policy-options: the from conditions](/s/wiki-en/doc/policy-options-the-from-conditions-722XncOW1i)).

:::

# Inside `policy-statement <name>`

| Command | Argument | What it does |
|---------|----------|--------------|
| `term`  | `<name>` | Creates or edits a term and enters it. Terms are evaluated **in the order they were created**, not by name order. |
| `default-action` | `accept` or `reject` | What the policy does with a route no term decided, instead of the default of where it is applied. Typing it again replaces it. |
| `no`    | `term <name>` | Removes the whole term. |

# Next step

* [policy-options: the from conditions](/s/wiki-en/doc/policy-options-the-from-conditions-722XncOW1i) — what to write inside the term
