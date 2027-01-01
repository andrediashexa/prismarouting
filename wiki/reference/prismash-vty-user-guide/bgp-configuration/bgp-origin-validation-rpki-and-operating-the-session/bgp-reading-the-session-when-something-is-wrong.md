# BGP: reading the session when something is wrong

This page shows what to type when a BGP session is not doing what it should, and how to read each answer. It is for the NOC during an incident.


:::info
**In short:** `show bgp summary` gives the sessions **and** whether the prefixes reached forwarding. `received-routes` only works with `soft-reconfiguration inbound`. If the answer is `FRR is not answering`, the problem is the control plane of **your** box, not the neighbor.

:::

# `show bgp summary`

```
prisma> show bgp summary
  Neighbour          AS         State          Prefixes  Up
  200.150.0.2        65001      Established    412       03:11:55
  200.150.1.2        65002      Established    398       01:02:37

  2 session(s), 2 established
  all 810 BGP prefix(es) are in the forwarding table
```

**The last line is the one that exists only here.** An Established session carrying 412 prefixes answers **another** question. What forwards is the dataplane's table, and a prefix that routing has and the dataplane did not receive moves no packets. When the two disagree:

```
  3 of 412 BGP prefix(es) are NOT in the forwarding table
    200.150.9.0/24
    ...
    'show route verbose' compares the two tables in full
```

The count is of the total, not per session. The forwarding table does not keep which session the route arrived from, and a per-neighbor number there would not hold up.

On a hub, the sessions accepted from a listen range are marked with `*`, and one more line counts them against the limit:

```
  *10.255.1.2        4200000011 Established    2         00:05:20
  *10.255.1.6        4200000012 Established    2         00:05:18
  ...
  * accepted from a listen range: 2 of at most 10
```

# What the neighbor sent: `received-routes`

| Command | What it shows |
|---------|---------------|
| `show bgp neighbor <address> received-routes` | What the neighbor sent **before** the inbound policy. It only exists with `soft-reconfiguration inbound`. |
| `show bgp neighbor <address> routes` | What survived the inbound policy, which the box always has. |

Without `soft-reconfiguration inbound`, the `received-routes` table would come out empty either way. "I received no route" and "I am not keeping it" are different answers during an incident, so the box refuses and explains:

```
error: 200.150.0.2 does not keep what it received
    so this would print an empty table either way
    add 'neighbor 200.150.0.2 soft-reconfiguration inbound' under the address
    family; it costs memory
    'show bgp neighbor 200.150.0.2 routes' shows what survived inbound policy,
    which the box does have
```

`clear bgp <address> soft in` refuses for the same reason, and offers the way out that always works: reset the session and take the routes again.

```
error: 200.150.0.2 does not keep what it received
    so there is nothing to re-apply
    add 'neighbor 200.150.0.2 soft-reconfiguration inbound' under the address
    family, which costs memory,
    or use 'clear bgp 200.150.0.2' to reset the session and take the routes
    again
```

Both refusals fit the console width (79 columns), also with an IPv6 neighbor: the verdict **starts with the address**, without the word `neighbour` in front, so it does not run off the screen.

# When the one not answering is routing

There are **three** answers, not two. "The neighbor does not keep it" is a reading of the running configuration; on a box whose routing is not answering, there is no reading at all. Saying there that `soft-reconfiguration inbound` is missing would send you to add a line the box may already have, for a daemon that is not up.

```
error: FRR is not answering
    so whether 200.150.0.2 keeps what it received cannot be read
    an empty table here would be this box's control plane being down rather
    than the neighbour sending nothing: 'systemctl status frr' and its journal
    say why
```

`clear bgp <address> soft in` answers the same way, and adds: `**clear bgp**` **alone would not fix it either**, because what holds the session is precisely the routing that is silent.

```
error: FRR is not answering
    so whether 200.150.0.2 keeps what it received cannot be read
    nothing was re-applied, and 'clear bgp' would reset nothing either - both
    go to the FRR that is silent: 'systemctl status frr' and its journal say
    why
```

The verdict of these two does not carry the neighbor's address, which goes on the line below, so the first line fits the screen with IPv6 too.


:::warning
An empty table on such a box is the control plane of **your** box being down, not the neighbor failing to send routes. Start with `systemctl status frr` and its journal.

:::

# Next step

* [BGP: clear and maintenance without dropping traffic](/s/wiki-en/doc/bgp-clear-and-maintenance-without-dropping-traffic-bfJuifMlAa)
