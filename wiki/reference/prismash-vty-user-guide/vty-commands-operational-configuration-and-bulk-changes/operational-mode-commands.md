# Operational mode commands

This page lists the operational mode commands (`prisma>`), the mode the session starts in. Use them to see the state of the box, end sessions, apply old revisions, upgrade and restart.


:::info
**In short:** almost everything here only reads. The commands that change the box (ending sessions, restarting, upgrading) say who can use them. The heaviest ones warn you of the cost before acting.

:::

# Commented example

```
prisma> ping 8.8.8.8
prisma> traceroute 8.8.8.8 source 200.0.113.10
prisma> mtr 8.8.8.8 count 10
```

You test reachability (any account can do this). If you need to change something, type `configure`. When you are done, `save` writes the running configuration to disk.

# Entering configuration, viewing and monitoring

| Command | What it does |
|---------|--------------|
| `configure` | enters configuration mode |
| `show ...` | displays information (see the `show` commands page) |
| `monitor interface [<name>] [interval <seconds>]` | each interface's traffic as a live chart, until `q` (see the `show` commands page) |
| `monitor log [...]` | the box's record of events as it is written, until Ctrl-C, with the filters of `show log` |
| `monitor cgnat logging [...]` | each block event the CGNAT exports, in words, as it goes out; filters by `subscriber`, `public`, `event`, `pool`, and `raw` also shows the form on the wire |
| `test policy <policy> [route\|rib] <prefix>` | passes a route for that prefix through the terms of a `policy-options` policy and says which term decides it, before the policy is applied anywhere; with `route`, a route described with its attributes; with `rib`, a route the box holds |

# Testing reachability

| Command | What it does |
|---------|--------------|
| `ping <host>` | sends echo requests and shows what came back. Accepts `count <n>` and `source <address>` |
| `traceroute <host>` | the path to a host, one line per hop. Accepts `count <n>` (hop ceiling) and `source <address>` |
| `mtr <host>` | pings every hop of the path and prints a report. Accepts `count <n>` (cycles) and `source <address>` |

Details, limits and refusals: [Testing reachability: ping, traceroute and mtr](/s/wiki-en/doc/testing-reachability-ping-traceroute-and-mtr-ftt9IrnKto).

# Restarting sessions and zeroing counters

| Command | What it does | Who can |
|---------|--------------|---------|
| `clear bgp <neighbor> [soft [in\|out]]` | restarts a BGP session; `soft` reapplies the policy without dropping the session | administrators only |
| `clear ospf process` / `clear ospf neighbor <A.B.C.D>` | redoes the whole OSPF process (every adjacency drops with it) or one adjacency |         |
| `clear isis adjacency [<system-id>]` | redoes the IS-IS adjacencies, all or one |         |
| `clear interface counters [<interface>]` | zeroes the counters of one interface, or all, in the dataplane | administrators only |
| `clear cgnat subscriber <A.B.C.D>` | ends all sessions of a subscriber. Their port block does not come back immediately: it is held by the hold-down (a waiting time) and released afterwards, with the release record in the log, as on an expiry | CGNAT operators can also do it |
| `clear nat64 subscriber <IPv6-address>` | the same, for a NAT64 subscriber, by any address in its prefix |         |
| `clear pppoe session <id>` / `user <name>` / `address <A.B.C.D>` / `all` | ends one PPPoE session, a user's sessions, the one at an address, or all of them; the subscribers dial again |         |

# Revisions and disk

| Command | What it does |
|---------|--------------|
| `rollback <0-19>` | loads a committed revision into the candidate |
| `save`  | writes the running configuration to disk |
| `clear configuration pending` | gives up what the boot left waiting for a card the box does not have, so that `save` writes again (see *Commit, rollback and save*) |

# System

| Command | What it does |
|---------|--------------|
| `system upgrade`, `system dataplane restart`, `system reboot`, `system shutdown`, `start shell`, `install` | upgrade, restart, power off and install: see [System commands: upgrade, restart and power off](/s/wiki-en/doc/system-commands-upgrade-restart-and-power-off-WRC5HnfVpn) |
| `exit`  | ends the session |

# See also

* [VTY commands: operational, configuration and bulk changes](/s/wiki-en/doc/vty-commands-operational-configuration-and-bulk-changes-XpNOHi8Yhz): the overview
* [show commands](/s/wiki-en/doc/show-commands-3WvebaLZkm)
* [Commit, rollback and save](/s/wiki-en/doc/commit-rollback-and-save-HVsz5GElE1)
