# Prefix range (ge/le) and the pool announcement

This page covers two checks the box makes between the configuration and routing: the `ge`/`le` range of a prefix-list, and the warning when a pool's public prefix is not announced.

# Prefix range: `ge` and `le`

In a prefix-list entry, `ge` ("greater or equal") and `le` ("less or equal") say which mask lengths the entry matches.

The rule is: `mask length ≤ ge ≤ le ≤ 32` (or `≤ 128` in IPv6). When it does not hold, the line is refused at `commit` and at `commit check`, with the statement named:

```
error: prefix range refused for 10.0.0.0/8: mask length <= ge <= le <= 32 does
    not hold (length 8, ge 24, le 16)
    ip prefix-list PL-CLIENTES seq 10 permit 10.12.0.0/8 ge 24 le 16
```

* The refused statement goes on **its own line**, in full, below the reason. That way you can still search for it on the `show configuration` screen, which is where you will fix it.
* In the reason, the prefix appears normalized: `10.12.0.0/8` becomes `10.0.0.0/8`, because `/8` only looks at the first octet. The line below shows the statement as you wrote it, and that is what you search for.


:::info
This refusal happens **before** the line reaches routing. That is on purpose: refused later, it also broke the next commit, with the same message pointing at a prefix that was in no configuration — neither the running one nor the candidate. Anyone who saw it would search for the prefix in their own configuration and find nothing to fix.

:::

# A pool's public prefix must be announced

This is the only check that crosses the two halves of the box. You can configure CGNAT right and BGP right, and the service can still be dead: if nothing announces a prefix that **covers** the pool's public side, every subscriber behind it is translated to an address the internet cannot route back to. Traffic goes out and nothing comes back.

The two halves are configured in different places, by different people, on different days — and nothing linked one to the other. Now `commit` warns:

```
warning: pool 'clientes': nothing here announces 200.150.0.16/28
    subscribers behind it would be translated to an address the internet cannot route back to
    announce it from another box, or originate it here with
    '200.150.0.16/28 next-hop blackhole' under 'router static', and 'network 200.150.0.16/28' under the BGP address family
```

The last two lines are the actionable part: they give the two lines that fix it when this is the box you want to announce from.


:::info
The warning understands **coverage**, not equality: announcing `200.150.0.0/24` covers a pool in `200.150.0.16/28`.

It **does not refuse** the commit — announcing from another box is a legitimate design. And it **stays silent** when there is a `redistribute`, because then it cannot know. A warning that fires on a box that works gets ignored, and the next, real one gets ignored along with it.

:::

# See also

* [AS-path lists, community lists and route-maps](/s/wiki-en/doc/as-path-lists-community-lists-and-route-maps-MSF7NEYaqN) — the page that groups this topic
* [Pool: sides given by prefix-list](/s/wiki-en/doc/pool-sides-given-by-prefix-list-sRcriwE7zq) — how a pool reads a prefix-list as addresses
