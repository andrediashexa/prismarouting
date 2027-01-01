# AS-path lists, community lists and route-maps

This page shows how to write the AS-path and community lists that a routing policy looks up, and what the box checks in them. It is part of [Routing, SSH, users and SNMP](/s/wiki-en/doc/routing-ssh-users-and-snmp-jjxcPssV72).


:::info
**In short:** the box refuses an expression that does not compile right away. An expression that compiles but matches too much cannot be refused; so the box counts how many received paths it matches. Always anchor with `^` and `$`.

:::

# The terms

* **AS-path** is the list of autonomous systems (ASNs) a BGP route passed through.
* **Community** is a tag a BGP route carries (for example `65000:666`), used to agree on handling between networks.
* **Route-map** is the policy: it looks up these lists in `match as-path`, `match community` and `match large-community`.

# Example

```
bgp as-path access-list AS-CLIENTES permit ^65001(_65001)*$
bgp community-list standard CM-NAO-EXPORTAR permit 65000:666
bgp large-community-list standard LC-REGIAO permit 65000:1:1
```


1. `AS-CLIENTES` matches paths made only of AS 65001, repeated one or more times.
2. `CM-NAO-EXPORTAR` matches routes with the community `65000:666`.
3. `LC-REGIAO` matches routes with the large community `65000:1:1`.

`?` and TAB complete the names that already exist on the box, in both places: where the list is created and where the route-map looks it up.

Both spellings of a community list count as a definition: `bgp community-list standard NOME` and `bgp community-list NOME`.

# An expression that does not compile is refused right away

FRR compiles the expression **when it applies it**, that is, in the middle of the commit. Here it is compiled as you type:

```
error: the regular expression does not compile: missing ), unterminated
    subpattern at position 6
    bgp as-path access-list AS-BAD permit ^65001(
```

# An expression that compiles and matches the wrong thing

This is the common mistake, and it **cannot** be refused — the expression is legitimate.

* `permit 65001` compiles, is valid, and also matches `165001` and `650012`. Without `^` and `$`, an exact comparison becomes a partial comparison.
* FRR's `_` is not the underscore character: it means **any boundary** — start, end or the separator between ASNs.

Reading the expression back does not show this. Counting against the paths the box **actually received** does:

```
note: AS-LOOSE '65002' matches 2 of 5 received AS path(s); e.g. '65001 65002'
```

If the number is much bigger than you expected, an anchor is missing. If it is zero, the list exists and filters nothing.


:::info
When the box has not received any path yet, the box says so instead of answering zero. "Matched 0" and "there was nothing to match against" are different answers, and only one of them tells you about your expression.

:::

# A name nobody defined gets a warning

```
warning: no AS-path list called 'AS-CLIENTES' is defined; until one is, the
    clause matches nothing
    match as-path AS-CLIENTES
```

The clause commits and matches nothing while the list does not exist. **It is not a refusal**: routing accepts the clause and starts using it on its own the moment the list appears. Writing the policy first and the lists later is a legitimate work order, and refusing the commit because of it would also throw away any other change in it.

The warning is still worth reading: if the list is not going to appear, the name has a typo and the clause matches nothing forever — and nothing else on the box tells you about it.

# How to know it worked

* `commit check` shows the counts and the refusals without touching the box;
* `show bgp ipv4 unicast` shows the received paths, which is what the count was made against;
* `show route` shows what **forwards** — if the policy was meant to remove a route, this is where it disappears.

# Pages on this topic

| Page | What it answers |
|------|-----------------|
| [Route-maps: the policy itself](/s/wiki-en/doc/route-maps-the-policy-itself-6DkacWedgY) | How a route-map is read, what the box refuses and what it only warns about |
| [Prefix range (ge/le) and the pool announcement](/s/wiki-en/doc/prefix-range-gele-and-the-pool-announcement-2svrWFc4pa) | The `ge`/`le` check in a prefix-list and the warning about a public prefix that is not announced |

# See also

* [Routing, SSH, users and SNMP](/s/wiki-en/doc/routing-ssh-users-and-snmp-jjxcPssV72) — the page that groups this topic
