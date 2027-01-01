# The other show commands: routing, PPPoE and integrations

This page lists the routing and PPPoE `show` commands, and the ones that hand out files for other systems (RADIUS, NMS, Zabbix). Use it to check sessions and routes, and to get the dictionary, the MIB or the template.


:::info
**In short:** `show route`, `show bgp summary`, `show ospf` and `show isis` answer for what **forwards**. `show ip ...` and the rest of `show bgp ...` are passed to FRR. The `show pppoe` commands show the subscribers' sessions and the trail of who held which address.

:::

# Example

```
prisma> show bfd peers
```

It shows each BFD session on two lines: where it runs, its state, for how long, its interval, its detection time, its diagnostic and how often it went down. It is the command for "did the BFD session go down?".

**BFD** is a fast link test between two routers: it brings down the routing session in fractions of a second when the path fails.

# Routes and protocols

| Command | Shows |
|---------|-------|
| `show route [verbose] [<prefix>]` | The table that forwards. See [show route](/s/wiki-en/doc/show-route-the-table-that-forwards-36y4ccKUdi) |
| `show bgp summary` | One line per BGP session, with what reached the table that forwards |
| `show bgp neighbor <neighbor>` | One session in detail; with `received-routes`, what the neighbor sent before the inbound policy |
| `show bgp ...` | The rest of BGP (passed to FRR) |
| `show ospf neighbor`, `show ospf interface` | The OSPF adjacencies and what each interface believes; `show ip ospf ...` gets to the same place |
| `show isis adjacency`, `show isis interface` | The same for IS-IS |
| `show bfd peers` | Each BFD session on two lines: where it runs, its state, for how long, its interval, its detection time, its diagnostic and how often it went down |
| `show bfd peer <address>` | The sessions with that neighbor in detail: both sides' timers, echo, packets and the up and down counts |
| `show policy [<policy> \| route <prefix> [vrf <name>]]` | The routing policies, the terms of each one and where they are applied. With the name, the whole policy and how many routes each term matched at each place it is applied. With `route`, which policy decided a route at each place it passed |
| `show ip ...` | IP information (passed to FRR) |
| `show ip interface` | The interfaces as FRR sees them |

BGP, OSPF and IS-IS are explained in [show bgp, ospf and isis](/s/wiki-en/doc/show-bgp-ospf-and-isis-the-adjacency-and-what-made-it-to-forwarding-Vxl3y3MSKR).

# NAT64

| Command | Shows |
|---------|-------|
| `show nat64 pool`, `show nat64 subscriber <IPv6-address>`, `show nat64 translation <public-address> <port>` | The `show cgnat` questions, for NAT64 only. See [show cgnat](/s/wiki-en/doc/show-cgnat-the-cgnat-questions-VXBuBjY9W5) |

# PPPoE

| Command | Shows |
|---------|-------|
| `show pppoe sessions` | One line per PPPoE session: id, user, address, rate limit, for how long |
| `show pppoe session <id>` | One whole session: MAC, traffic, limit and the policers' counters |
| `show pppoe summary` | The PPPoE control plane, the session counts, the session trail and each RADIUS server's state |
| `show pppoe history [user <name>] [address <address>] [session <id>] [at <time> \| since <time>] [last <n>]` | The session trail: who held which inside address, from when to when. `show pppoe history verify` checks its hash chain |

# Files for other systems

| Command | Shows |
|---------|-------|
| `show aaa radius dictionary` | Prisma Routing's RADIUS dictionary (vendor 67033), to install on the RADIUS server |
| `show snmp mib` | PRISMA-ROUTING-MIB, with the enterprise number this box serves, to load into the NMS |
| `show snmp zabbix-template` | The Zabbix 7.0 template for this box, with the enterprise number filled in, to import |

# Event log

| Command | Shows |
|---------|-------|
| `show log [last <n>] [since <time>] [severity <level>] [source <source>] [kind <kind>]` | **What happened on the box**, newest last: commits, rollbacks, expired `commit confirmed`, upgrade, requested reboot and restart (by whom and from where), each dataplane and routing start with its cause, and what the box sees happen: links, modules, BGP and BFD sessions, pool exhausted, log collector, logins. See [show log](/s/wiki-en/doc/show-log-what-happened-on-the-box-zpcJagMlJX) |
| `show logging` | The log configuration of each routing daemon, as FRR reports it. It is not what happened; that is `show log` |

# See also

* [The other show commands](/s/wiki-en/doc/the-other-show-commands-YB5CK9t6oP) — the guide to these pages
