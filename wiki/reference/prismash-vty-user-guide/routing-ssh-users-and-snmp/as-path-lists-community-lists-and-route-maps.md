# AS-path lists, community lists and route-maps

The routing lists and route-maps. This page is part of [Routing, SSH, users and SNMP](/s/wiki/doc/routing-ssh-users-and-snmp-jjxcPssV72).

# AS-path and community lists

These are what a route-map consults in `match as-path`, `match community` and `match large-community`.

```
bgp as-path access-list AS-CLIENTES permit ^65001(_65001)*$
bgp community-list standard CM-NAO-EXPORTAR permit 65000:666
bgp large-community-list standard LC-REGIAO permit 65000:1:1
```

`?` and TAB complete the names that already exist on the box, in both places: where the list is created and where the route-map consults it.

## An expression that does not compile is refused immediately

FRR compiles the expression **at apply time**, that is, in the middle of the commit. Here it is compiled when you type it:

```
error: the regular expression does not compile: missing ), unterminated
    subpattern at position 6
    bgp as-path access-list AS-BAD permit ^65001(
```

## An expression that compiles and matches the wrong thing

This is the common mistake, and it **cannot** be refused — the expression is legitimate. `permit 65001` compiles, is valid, and also matches `165001` and `650012`: without `^` and `$`, an exact comparison becomes a substring comparison.

And FRR's `_` is not the underscore character: it means **any boundary** — start, end or separator between ASNs.

Reading the expression back does not show this. Counting against the paths the box **actually received** does:

```
note: AS-LOOSE '65002' matches 2 of 5 received AS path(s); e.g. '65001 65002'
```

If the number comes out much larger than you expected, an anchor is missing. If it comes out zero, the list exists and filters nothing.


:::info
When the box has not yet received any path, the equipment says so instead of answering zero. "Matched 0" and "there was nothing to match against" are different answers, and only one of them speaks about your expression.

:::

## A name nobody defined gets a warning

```
warning: no AS-path list called 'AS-CLIENTES' is defined; until one is, the
    clause matches nothing
    match as-path AS-CLIENTES
```

The clause commits and matches nothing while the list does not exist. **It is not a refusal**: routing accepts the clause and starts using it on its own the moment the list appears, so writing the policy first and the lists afterwards is a legitimate work order — and refusing the commit because of that would also take down any other change that was in it.

The warning is still worth reading: if the list is not going to appear, the name has a typo and the clause matches nothing forever — and nothing else on the box says anything about it.

Both spellings of a community list count as a definition: `bgp community-list standard NAME` and `bgp community-list NAME`.

## How to verify

* `commit check` shows the counts and the refusals without touching the box;
* `show bgp ipv4 unicast` shows the received paths, which is what the count was made against;
* `show route` shows what **forwards** — if the policy was meant to remove a route, that is where it disappears.

# Route-maps: the policy itself

A route-map is a list of numbered clauses. Each clause says **which routes it applies to** (`match`) and **what changes in them** (`set`). The first clause that matches decides; the ones below are not consulted.

```
ip prefix-list PL-MEUS-BLOCOS seq 10 permit 200.150.8.0/22

route-map RM-TRANSITO-OUT permit 10
 match ip address prefix-list PL-MEUS-BLOCOS
 set as-path prepend 65000 65000
exit
route-map RM-TRANSITO-OUT permit 20
exit

router bgp 65000
 address-family ipv4 unicast
  neighbor 200.150.0.2 route-map RM-TRANSITO-OUT out
 exit-address-family
 exit
```

`?` and TAB inside the clause list what `match` and `set` understand, and complete names that already exist on the box: prefix-lists, AS-path lists, community lists, other route-maps and neighbors.

## What is refused and what is only stated

**A** `**deny**` **clause with** `**set**` **is refused.** The `set` never runs — the route was denied. It is a mistake every time.

**A** `**permit**` **clause without** `**match**` **gets a warning, not a refusal.** It lets everything through. This is a common and intentional way to end a policy — and it is also exactly what a half-finished policy looks like. The equipment cannot tell them apart, and nobody can afterwards, so it speaks up:

```
warning: no 'match': this permits every route. If that is meant, it is the end
    of the policy; if not, the policy is unfinished
    route-map RM-TRANSITO-OUT permit 20
```

If it was intended, the warning is one line of noise. If it was not, it is the difference between a policy that filters and one that lets everything through.

`**set local-preference**` **with a value that is not a number is refused.** Routing's grammar for this clause accepts **any word**: `set local-preference banana` is accepted at the prompt, passes `commit check` and ends up in BGP's running configuration — where it adjusts nothing. The clause sits there, looking like policy, doing nothing:

```
error: 'banana' is not a local-preference: expected 0-4294967295. FRR takes
    this statement with any word in it and then sets nothing
    set local-preference banana
```

The equipment refuses here because routing refuses nowhere. It is the opposite of `maximum-paths` and `set weight`, where routing is the authority and refuses at `commit`: there the equipment only states the range and leaves the refusal to whoever is in charge.

The refusal **only comes out for what this change is asking for**. One of these `set local-preference` lines the box was already carrying is not refused again on every commit: a box with such a line in the running configuration would have every commit refused, including those that have nothing to do with route-maps, and refusing a change because of a state that was already there locks the operator out of their own equipment.

**A clause no route reaches gets a warning.** If clause 10 lets everything through, 20 is never consulted. The sequence numbers are yours and the equipment renumbers nothing — but a policy that looks right and does nothing deserves a sentence.

What governs the order is the **sequence number**, not the order in which the clauses were typed. Inserting a clause 5 after there is already a 10 that lets everything through puts the new one in front, and that is what the numbers are for: the equipment reads in the same order as routing and warns about nothing.

`on-match next` and `continue` change that path — the clause that matches does not end the policy, the reading continues. In a route-map that has one of these, the equipment no longer says which clauses are reachable: where the reading goes depends on whether the clause matched or not, and that is not in the configuration.

## What was not checked appears marked

Most of a route-map still passes straight through to routing. Without a mark, whoever reads the configuration cannot tell what was checked from what was only passed along — and ends up reading a guarantee into both:

```
route-map RM-CLIENTES permit 10
 match ip address prefix-list PL-CLIENTES
 set tag 100  <- not checked
```

The mark is display only: it does not go into the saved configuration, nor into a rollback revision, nor to routing. And if you copy the screen to a file and load it back, it is stripped on reading — the screen and the file do not diverge.

## How to verify

* `show running-config` shows the route-maps as the equipment reads them back, with what was not checked marked;
* `commit check` shows the warnings without touching the box;
* `show route` shows what **forwards** — if the policy was meant to change the path, this is where the change appears.

### Prefix range: `ge` and `le`

In a prefix-list entry with `ge` and `le`, `mask length ≤ ge ≤ le ≤ 32` (or `≤ 128`, in IPv6) must hold. When it does not, the line is refused at `commit` and at `commit check`, with the statement named:

```
error: prefix range refused for 10.0.0.0/8: mask length <= ge <= le <= 32 does
    not hold (length 8, ge 24, le 16)
    ip prefix-list PL-CLIENTES seq 10 permit 10.12.0.0/8 ge 24 le 16
```

The refused statement goes on a **line of its own**, in full, below the reason - that is how it stays searchable on the `show configuration` screen, which is where you will fix it.

Note that in the reason the prefix appears normalized - `10.12.0.0/8` becomes `10.0.0.0/8`, because `/8` only looks at the first octet. The line below carries the statement as you wrote it, and that is what you search for.


:::info
This refusal happens **before** the line reaches routing. It is on purpose: refused further along, it also brought down the next commit, with the same message pointing at a prefix that was in no configuration at all — neither the running one nor the candidate. Whoever saw that would look for the prefix in their own configuration and find nothing to fix.

:::

## A pool's public prefix must be announced

```
warning: pool 'clientes': nothing here announces 200.150.0.16/28
    subscribers behind it would be translated to an address the internet cannot route back to
    announce it from another box, or originate it here with
    '200.150.0.16/28 next-hop blackhole' under 'router static', and 'network 200.150.0.16/28' under the BGP address family
```

The last two lines are the actionable part: the warning not only says an announcement is missing, it gives the two lines that fix it when this is where you want to announce.

This is the only check that crosses the two halves of the equipment. Configure CGNAT right, configure BGP right, and the service can be dead anyway: if nothing announces a prefix that **covers** the pool's public side, every subscriber behind it is translated to an address the internet does not know how to route back to. Traffic goes out and nothing comes back.

The two halves are configured in different places, by different people, on different days — and nothing tied one to the other.


:::info
The warning understands **coverage**, not equality: announcing `200.150.0.0/24` covers a pool on `200.150.0.16/28`.

It **does not refuse** the commit — announcing from another box is a legitimate design. And it **stays silent** when there is `redistribute`, because then it cannot know. A warning that fires on a box that works gets ignored, and the next, true one gets ignored along with it.

:::

# See also

* [Routing, SSH, users and SNMP](/s/wiki/doc/routing-ssh-users-and-snmp-jjxcPssV72) — the page that brings this subject together
