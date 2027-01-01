# Route-maps: the policy itself

This page explains how to write a route-map and what the box checks in it. A **route-map** is the policy that decides which routes pass and what changes in them.


:::info
**In short:** a route-map is a list of numbered clauses. Each one has `match` (which routes it applies to) and `set` (what changes). The first one that matches decides. The box refuses `deny` with `set` and `set local-preference` without a number, and warns about `permit` without `match` and about clauses no route reaches.

:::

# Full example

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


1. The prefix-list `PL-MEUS-BLOCOS` names the block `200.150.8.0/22`.
2. Clause 10 matches that block and adds AS 65000 twice to the path (prepend), to make it less preferred.
3. Clause 20 has no `match`: it lets everything else through, changing nothing.
4. The neighbor `200.150.0.2` applies the route-map to what the box announces to it (`out`).

The first clause that matches decides; the ones below are not looked at. `?` and TAB inside the clause list what `match` and `set` understand, and complete names that already exist on the box: prefix-lists, AS-path lists, community lists, other route-maps and neighbors.

# What is refused and what is only reported

| Case | What the box does | Why |
|------|-------------------|-----|
| `deny` clause with `set` | refuses           | the `set` never runs — the route was denied; it is a mistake every time |
| `permit` clause without `match` | warns             | it lets everything through; it may be the intended end of the policy or a half-written policy |
| `set local-preference` with a value that is not a number | refuses           | routing would accept it and adjust nothing |
| clause no route reaches | warns             | a policy that looks right and does nothing deserves a sentence |

## `permit` without `match`

Letting everything through is a common and intended way to end a policy — and it is also exactly what a half-written policy looks like. The box cannot tell them apart, and nobody can later, so it speaks up:

```
warning: no 'match': this permits every route. If that is meant, it is the end
    of the policy; if not, the policy is unfinished
    route-map RM-TRANSITO-OUT permit 20
```

If it was intended, the warning is one line of noise. If not, it is the difference between a policy that filters and one that lets everything through.

## `set local-preference` with a value that is not a number

The routing grammar for this clause accepts **any word**. `set local-preference banana` is accepted at the prompt, passes `commit check` and ends up in BGP's running configuration — where it adjusts nothing. The clause stays there, looking like policy, doing nothing:

```
error: 'banana' is not a local-preference: expected 0-4294967295. FRR takes
    this statement with any word in it and then sets nothing
    set local-preference banana
```

The box refuses here because routing does not refuse anywhere. It is the opposite of `maximum-paths` and `set weight`, where routing is the authority and refuses at `commit`: there the box only reports the range and leaves the refusal to the one in charge.

The refusal **only applies to what this change asks for**. A `set local-preference` like this that the box already carried is not refused again on every commit. Otherwise, a box with one such line in its running configuration would have every commit refused, even ones that have nothing to do with route-maps — and refusing a change because of a state that was already there locks the operator out of their own box.

## Clause no route reaches

If clause 10 lets everything through, clause 20 is never looked at. The sequence numbers are yours and the box renumbers nothing.

What sets the order is the **sequence number**, not the order you typed the clauses in. Inserting a clause 5 after a clause 10 that lets everything through already exists puts the new one in front — that is what the numbers are for. The box reads in the same order as routing and gives no warning in this case.

`on-match next` and `continue` change this path: the clause that matches does not end the policy, reading goes on. In a route-map that has one of these, the box no longer says which clauses are reachable: where reading goes depends on whether the clause matched, and that is not in the configuration.

# What was not checked is marked

Most of a route-map still passes straight to routing. Without a mark, whoever reads the configuration cannot tell what was checked from what was only passed on — and ends up reading a guarantee in both:

```
route-map RM-CLIENTES permit 10
 match ip address prefix-list PL-CLIENTES
 set tag 100  <- not checked
```

The mark is display only: it does not go into the saved configuration, nor into a rollback revision, nor to routing. If you copy the screen to a file and load it back, it is removed on reading — the screen and the file do not diverge.

# How to know it worked

* `show running-config` shows the route-maps as the box reads them back, with what was not checked marked;
* `commit check` shows the warnings without touching the box;
* `show route` shows what **forwards** — if the policy was meant to change the path, this is where the change shows up.

# Next step

* [Prefix range (ge/le) and the pool announcement](/s/wiki-en/doc/prefix-range-gele-and-the-pool-announcement-2svrWFc4pa)
