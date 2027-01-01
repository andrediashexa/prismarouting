# Routing policy: what the VTY checks

This page explains what the VTY checks when you write prefix-lists and route-maps, and what `commit complete` means after a routing change.


:::info
**In short:** prefix-lists and route-maps are stored by routing (FRR). If its daemons are stopped, it accepts the line and stores nothing — that is why `commit` refuses. After applying, the box reads back what FRR is running; `commit complete` only appears if everything you wrote is there.

:::

# The VTY completes the names that exist

Prefix-lists and route-maps are written in routing syntax and stored by routing. The VTY completes the names the box already has:

```
prisma# [edit] ip ?
  prefix-list  a named list of prefixes, for matching in policy
prisma# [edit] ip prefix-list <TAB>
  PL-CLIENTES   ip prefix-list
```

Completion comes from the same source `show running-config` answers from, so it does not offer a name the box does not have.

# What the box adds to a prefix-list

Three things about a prefix-list are the box's, on top of the routing syntax:

| Command | What it does |
|---------|--------------|
| `... description <text>` at the end of an entry | one description per entry, kept by the box because routing has no description per entry |
| `ip prefix-list <list> insert seq <n> before\|after seq <m>` | moves an entry, Junos-style |
| `ip prefix-list <list> resequence` | renumbers the list by 10 |

The descriptions move with their entries in both cases. To rename a prefix-list, a route-map or a BGP peer group everywhere it is named, use `rename` in configuration mode.

# Policy needs the routing daemons up


:::warning
**Prefix-lists and route-maps do not belong to any protocol**, so it is not `bgpd` that stores them. With the owning daemon stopped, routing **accepts the line and stores nothing**, with no error.

:::

`commit` refuses in this case and says which daemon is missing and what to do:

```
error: 2 policy statement(s) need mgmtd, which is not running
    first one: ip prefix-list PL-CLIENTES seq 10 permit 200.150.0.0/24
    they would commit and store nothing. mgmtd is started by frr itself, not
    listed in /etc/frr/daemons - so frr did not finish starting. 'systemctl
    restart frr' and read its journal
```

The advice is **different** from the one given for `bgpd`, on purpose. `zebra`, `mgmtd` and `staticd` are not in `/etc/frr/daemons`: `frr` itself starts them. If one of them is not up, there is no line to enable — what happened is that `frr` did not finish starting, and the answer is in its journal. Static routes answer with the same sentence, with `staticd` in place of `mgmtd`.

A `router bgp` stanza that goes nowhere gets noticed: no session comes up. A prefix-list that goes nowhere is invisible until the traffic that should be filtered is not.

# Routing warnings reach you

Routing warnings reach the operator even when `commit` succeeds:

```
frr: The route-map 'RM-CLIENTES' does not exist.
commit complete
```

This line used to be discarded, and you would walk away with a policy pointing at nothing.

# What `commit complete` now means

After applying, the box **reads back the configuration FRR is running** and compares it with what you wrote. If a statement this commit introduced is not there, it refuses and says which ones.

This exists because the tool that applies the configuration can finish successfully having dropped a line. The symptom is the worst there is: you leave the maintenance window thinking you applied it, and the problem shows up days later, with nobody connecting one to the other.


:::info
**Not everything FRR accepts is stored, and that is not an error.** Three forms, all measured on this box, not guessed:

* **It omits.** `ip ospf hello-interval 10` is its default, so it accepts it and does not write it. But `ip ospf dead-interval 40` is also the default and that one it writes — in other words, **you cannot predict it from the value**, it is statement by statement.
* **It rewrites.** `passive-interface vppwan0` comes back as `ip ospf passive`, inside the interface stanza and not the router's. `continue 20` comes back as `on-match goto 20`. FRR itself warns when you type the first one.
* **It was already on.** `neighbor 10.0.0.2 activate` in an ipv4-unicast family is implicit, so it accepts it and writes nothing.

The box knows these forms and does not complain about them. You do not need to change how you write.

:::

**Route-maps and prefix-lists are treated more strictly.** If routing accepted the syntax and the daemon that applies the policy refused the line, `commit` says `FRR refused <n> line(s) of your route-maps and lists`, lists the lines and **goes back to the previous state**. A clause that lost a `set` or a `match` keeps running, doing what nobody wrote; that is why the box undoes instead of only warning.

If a read-back refusal appears, read it as: **what this box stores and what FRR is running are not the same thing.** `show configuration` shows this box's; `start shell` and then `vtysh -c "show running-config"` shows FRR's. See [Routing refusals (FRR)](/s/wiki-en/doc/routing-frr-refusals-PLszGPJUXV).

# Next step

* [Management API: how to turn it on](/s/wiki-en/doc/management-api-how-to-turn-it-on-P51JgbImWx)
