# BGP: origin validation (RPKI) and operating the session

RPKI origin validation, and what you type when a session is wrong. This page is part of [BGP configuration](/s/wiki/doc/bgp-configuration-ykey7SaE44).

# Origin validation (RPKI)

An ISP that validates origins in the rest of its network should not have, at the edge, a box that accepts whatever it is told. This box's routing speaks RTR: it connects to a validator you already operate and starts marking each learned route as `valid`, `invalid` or `notfound`, so that your policy decides what to do with each one.

```
configure
 rpki
  rpki cache tcp 10.0.0.10 8282 preference 1
  exit
 route-map RM-TRANSITO-IN deny 5
  match rpki invalid
  exit
 route-map RM-TRANSITO-IN permit 10
  exit
 router bgp 65000
  neighbor 200.150.0.2 route-map RM-TRANSITO-IN in
  exit
 commit
```

The first clause discards what the validator rejects; the second lets everything else through. Without the second, the route-map denies everything at the end — which is a policy's normal behavior, and here would filter the whole session instead of filtering only the invalid.

## What the `rpki` block understands

| Command | Argument | What it does |
|---------|----------|--------------|
| `rpki cache tcp` | `<host> <port> [source <A.B.C.D>] preference <1-255>` | a validator, via RTR over TCP |
| `rpki cache ssh` | `<host> <port> <user> <private-key> [known-hosts] [source <A.B.C.D>] preference <1-255>` | a validator, via RTR over SSH |
| `rpki polling_period` | `<1-86400>` | seconds between updates |
| `rpki expire_interval` | `<600-172800>` | seconds until discarding what the validator sent |
| `rpki retry_interval` | `<1-7200>` | seconds until retrying a lost validator |
| `rpki reset` |          | discards what the validators sent and asks again |

## The transport word is not optional

The form is `rpki cache tcp <host> <port> [source <A.B.C.D>] preference <1-255>`, or `rpki cache ssh ...`. Omitting `tcp` is not a shortcut: it is an unknown command, and the box refuses it as it would refuse any word that does not exist.

## It is a module, and a module that is not loaded does not exist

RPKI support comes in a package separate from routing, `frr-rpki-rtrlib`. The appliance already installs it. The symptom when it is missing is misleading and worth recognizing:

```
bgpd is not running
```

Every single RPKI word answers that — because routing refuses to start when told to load a module it cannot find. The answer points to the wrong place: it looks like routing is down, it is a missing module. That is why the boot self-test checks the module **by name**, and not by the routing version, which reports RPKI support whether the module is present or not.

## The two things `commit` warns about

Writing the policy before configuring the cache is a legitimate order of work, so neither of the two is a refusal — but both change what the policy does, and silently.

```
warning: no RPKI cache is configured, so every route is notfound and this
    clause matches all of them
    match rpki notfound
```

Without a cache, everything is `notfound`, and that is what the warning is about: a clause on `notfound` matches **all** of the box's routes. The other side is warned too, with the equivalent sentence — a clause on `valid` or `invalid` matches **none**, because without a validator no route ever becomes one or the other. The same policy, with and without a cache, does opposite things.

## The failure this prevents, and the one it creates


:::warning
A validator that went down ends up marking **everything** as `notfound`. A policy that denies `invalid` keeps working in that state; a policy that treats `notfound` as suspicious starts degrading every route on the box the day the cache goes away — and a cache being down is an ordinary event, not a catastrophe.

:::

That is the reason the recommendation is to deny `invalid` and not to distrust `notfound`. The first fails closed for what the validator rejects; the second fails closed for the entire internet.

## What the box says when the cache disappears

With the cache up, the BGP summary says:

```
  RPKI: 1 of 1 cache(s) connected
```

And when it disappears:

```
  RPKI: 1 cache(s) configured, NONE connected
        validation is running on data the caches already sent, which expires;
        after that every route is notfound
```

Both halves of that second sentence matter. Validation does **not** stop right away: the prefix table the cache already sent stays valid, and only expires after routing's own `expire_interval` — 7200 seconds by default. Saying "nothing is validated" would send you looking for an incident that has not started yet; saying only "cache down" would hide that it is going to start.


:::info
In `show rpki cache-connection`, the header line `**Connected to group 1**` stays there as long as the cache is configured — measured seventy seconds after the validator was killed, it still said *Connected*. What tells the truth is each cache's `**(connected)**` marker, which disappears in under a second. Everything in this product reads the marker; when checking by hand, read the marker too.

:::

# Operating the session: what you type when something is wrong

## `show bgp summary`

```
prisma> show bgp summary
  Neighbour          AS         State          Prefixes  Up
  200.150.0.2        65001      Established    412       03:11:55
  200.150.1.2        65002      Established    398       01:02:37

  2 session(s), 2 established
  all 810 BGP prefix(es) are in the forwarding table
```

The last line is the one that exists only here. An Established session carrying 412 prefixes is a true answer to **another** question: what forwards is the dataplane's table, and a prefix that routing has and the dataplane did not receive moves no packets at all. When the two disagree:

```
  3 of 412 BGP prefix(es) are NOT in the forwarding table
    200.150.9.0/24
    ...
    'show route verbose' compares the two tables in full
```

The count is of the total, not per session. The forwarding table does not record which session the route came through, and putting a per-neighbor number there would be putting a number that does not hold up.

On a hub, the sessions accepted from a listen range come marked with `*`, and one more line counts them against the limit:

```
  *10.255.1.2        4200000011 Established    2         00:05:20
  *10.255.1.6        4200000012 Established    2         00:05:18
  ...
  * accepted from a listen range: 2 of at most 10
```

## Routes the box is not keeping

`show bgp neighbor <address> received-routes` shows what the neighbor sent **before** inbound policy — and the box only has that if told to keep it. Without `soft-reconfiguration inbound` the table comes out empty, and "I received no routes" and "I am not keeping them" are different answers to be looking at during an incident:

```
error: 200.150.0.2 does not keep what it received
    so this would print an empty table either way
    add 'neighbor 200.150.0.2 soft-reconfiguration inbound' under the address
    family; it costs memory
    'show bgp neighbor 200.150.0.2 routes' shows what survived inbound policy,
    which the box does have
```

`clear bgp <address> soft in` refuses for the same reason, and the way out it offers is the one that always works: reset the session and take the routes again.

```
error: 200.150.0.2 does not keep what it received
    so there is nothing to re-apply
    add 'neighbor 200.150.0.2 soft-reconfiguration inbound' under the address
    family, which costs memory,
    or use 'clear bgp 200.150.0.2' to reset the session and take the routes
    again
```

Both refusals come in lines within the console width. For a while the verdict and the first explanation came out glued together on a single line, which measured 92 to 106 columns on a 79-column screen.

And note that the verdict **starts with the address**, without the word `neighbour` in front. It was dropped because the address right after it already says who is being talked about, and it cost ten columns on a line the box does not wrap: with an IPv6 neighbor instead of an IPv4 one, the verdict reached 87 columns on a 79-column screen. The neighbor's address goes into every line of this refusal, so it is what governs the width of all of them — and that is why the extra word was the first to go.

## And when the one not answering is routing

There are **three** answers, not two. "The neighbor does not keep it" is a reading of the configuration in effect — and on a box whose routing is not answering there is no configuration read: there is no reading at all. Saying there that `soft-reconfiguration inbound` is missing would send you to add a line the box may already have, for a daemon that is not up to receive it, and would point to a command that asks the same silent routing.

```
error: FRR is not answering
    so whether 200.150.0.2 keeps what it received cannot be read
    an empty table here would be this box's control plane being down rather
    than the neighbour sending nothing: 'systemctl status frr' and its journal
    say why
```

`clear bgp <address> soft in` answers the same way, and adds the part that matters there: `**clear bgp**` **alone would not solve it either**, because what holds the session is precisely the routing that is silent.

```
error: FRR is not answering
    so whether 200.150.0.2 keeps what it received cannot be read
    nothing was re-applied, and 'clear bgp' would reset nothing either - both
    go to the FRR that is silent: 'systemctl status frr' and its journal say
    why
```

The verdict of these two **does not carry the neighbor's address**, and that is deliberate: the address goes on the line below. The first line is not wrapped by anyone, and with an IPv6 neighbor in the middle of it, it would reach 99 columns on a 79-column screen.

An empty table on such a box is **your** box's control plane being down, not the neighbor failing to send routes. They are different problems, and that is what this third answer exists to separate.

## `clear`

```
prisma> clear bgp 200.150.0.2
prisma> clear bgp 200.150.0.2 soft in
```

It is operational: it changes nothing on disk. It requires an administrator account, because resetting a session is a deliberate outage.

## Maintenance without dropping traffic

```
router bgp 65000
 bgp graceful-shutdown
 exit
```

RFC 8326. Before maintenance, traffic **drains** instead of dropping: announcements go out tagged with the graceful shutdown community, and the routes this box received get local preference zero — that is, it stops being the preferred path while whoever has another path takes over.

`no bgp graceful-shutdown` undoes both things. A maintenance switch that does not switch back is not a maintenance switch.


:::info
Check by the effect, not by the text: `show bgp <prefix>` on the neighbor should show the `gracefulShutdown` community, and `show bgp <prefix>` here should show local preference 0. If the configuration has the line and the neighbor does not see the community, the session has not re-announced yet.

:::

# See also

* [BGP configuration](/s/wiki/doc/bgp-configuration-ykey7SaE44) — the page that brings this subject together
