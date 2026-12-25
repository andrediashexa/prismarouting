# The other show commands

The `show` commands that have no page of their own, grouped by subject. This page is part of [show commands](/s/wiki/doc/show-commands-3WvebaLZkm).

## `show` — the rest

| Command | Shows |
|---------|-------|
| `show configuration` | the candidate configuration; in operational mode, where there is no candidate, the one in effect |
| `show configuration compare` | differences between the candidate and the configuration in effect, or `no differences` |
| `show configuration pending` | what the saved file holds for a card the box did not have at boot, left waiting for it (see *Commit, rollback and save*) |
| `show running-config` (or `show run`) | the configuration in effect, CGNAT and routing |
| `show this` | the configuration of the level you are at (above) |
| `show rollback` | available committed revisions, with date and comment |
| `show interface [<name>]` (or `show interfaces`) | the dataplane interfaces; with the name, one interface in detail, with the counters |
| `show interface terse`, `description`, `utilization` | the three interface readings described above |
| `show interface transceiver`, `show interface <name> transceiver` | each port's module: identity, temperature, voltage, bias, TX and RX power and the module's thresholds (above) |
| `show hardware` | the box's physical network cards, with PCI address, driver, link and **which of them carries the default route** |
| `show lacp` | the LACP bundles: each member and whether it is in the bundle |
| `show tunnel [<tunnel>]` | the tunnels: kind, ends, tables, MTU, MSS, and whether they encrypt - GRE and IPIP show as `NOT ENCRYPTED` |
| `show system cpu` | which cores do what: the configured and what is in effect |
| `show system cpu cores` | each logical CPU, one per line: socket, core, NUMA node, HT siblings, the plane it serves at this boot (control plane, main thread, worker N or none) and how busy it is, with steal separately, measured over one second. A CPU where a VPP thread polls is marked `polling` — it appears close to 100% busy no matter what it forwards — and, on a worker, VPP's own busy alongside, which is the real load |
| `show system memory` | RAM per role: the configured and what is in effect |
| `show system hardware` | the cards' settings: the SFP+ modules `ixgbe` does not list and the receive and transmit ring, with what the installed card takes; the configured, which applies from the next boot, and what this boot has |
| `show system management` | which VRF the box's management is in: the configured and what the host has in effect — the rules, the services that answer in that VRF and the interfaces in it; the step by step is in [Management in a VRF of its own](/s/wiki-en/doc/management-in-a-vrf-of-its-own-tTlK811qdt) |
| `show traffic by-set` | traffic counted by the sets of prefixes the API client defined (for example, one content): each set's download and upload bytes and its share of the total, and what is in no set (`other`), so the shares add up to 100%. The longest prefix wins. It counts on the interfaces the CGNAT runs on, before it rewrites an address |
| `show system tuning advice [seconds <1-60>] [host-topology]` | this box's tuning judged from what it has and measures over a window of a few seconds (5 by default): each finding with the measurement, the threshold and why, and what to change, on the box and — on a virtual machine — on the host. Changes nothing |
| `show system logging` | where the box's event log goes: each syslog destination configured in `system` > `logging` and whether the watcher is managing to deliver (`sending`, `not reached: <reason>`), with how many events it has sent |
| `show system uptime` | since when the box, the dataplane (VPP) and routing (FRR) have been up, the reason for the last boot when it was recorded (`system reboot by <account>`; otherwise `not recorded`) and when the version was installed. A dataplane newer than the box appears as `restarted after the boot`, and since 0.151.14 the `started by:` line says **why**, as the box recorded it: the boot, a `system dataplane restart`, an upgrade, or `nothing recorded: unexpected` when nothing on the box asked for it |
| `show version` | versions of Prisma Routing, VPP and FRR, **which build the loaded dataplane is**, **which routing daemons are running** and an `uptime` line with the box's and the dataplane's time |
| `show route [verbose] [<prefix>]` | the table that forwards (above) |
| `show bgp summary` | one line per BGP session, with what reached the table that forwards |
| `show bgp neighbor <neighbor>` | one session in detail; with `received-routes`, what the neighbor sent before the inbound policy |
| `show bgp ...` | the rest of BGP (passed to FRR) |
| `show ospf neighbor`, `show ospf interface` | the OSPF adjacencies and what each interface believes (above); `show ip ospf ...` gets to the same place |
| `show isis adjacency`, `show isis interface` | the same for IS-IS |
| `show bfd peers` | each BFD session on two lines: where it runs, its state, for how long, its interval, its detection time, its diagnostic and how often it went down |
| `show bfd peer <address>` | the sessions with that neighbour in detail: both sides' timers, echo, packets and the up and down counts |
| `show policy [<policy> \| route <prefix> [vrf <name>]]` | the routing policies, the terms of each one and where they are applied; with the name, the whole policy and how many routes each term matched at each place it is applied; with `route`, which policy decided a route at each place it passed |
| `show nat64 pool`, `show nat64 subscriber <IPv6-address>`, `show nat64 translation <public-address> <port>` | the `show cgnat` questions, for NAT64 only (above) |
| `show pppoe sessions` | one line per PPPoE session: id, user, address, rate limit, for how long |
| `show pppoe session <id>` | one whole session: MAC, traffic, limit and the policers' counters |
| `show pppoe summary` | the PPPoE control plane, the session counts, the session trail and each RADIUS server's state |
| `show pppoe history [user <name>] [address <address>] [session <id>] [at <time> \| since <time>] [last <n>]` | the session trail: who held which inside address, from when to when; `show pppoe history verify` checks its hash chain |
| `show aaa radius dictionary` | Prisma Routing's RADIUS dictionary (vendor 67033), to install on the RADIUS server |
| `show snmp mib` | PRISMA-ROUTING-MIB, with the enterprise number this box serves, to load into the NMS |
| `show snmp zabbix-template` | the Zabbix 7.0 template for this box, with the enterprise number filled in, to import |
| `show ip ...` | IP information (passed to FRR) |
| `show ip interface` | interfaces as FRR sees them |
| `show log [last <n>] [since <time>] [severity <level>] [source <source>] [kind <kind>]` | **what happened on the box**, newest last: commits, rollbacks, expired `commit confirmed`, upgrade, requested reboot and restart (by whom and from where), each dataplane and routing start with the cause, and what the box sees happen — links, modules, BGP and BFD sessions, pool exhausted, log collector, logins. See below |
| `show logging` | the log configuration of each routing daemon, as FRR reports it — not what happened; that is `show log` |

What is not answered by the box itself is passed to FRR's `vtysh`, so the full FRR syntax applies after the first word.

### `show traffic by-set`

Shows **how much of the traffic each content is**. The API client defines the sets (`SetPrefixSets`): each has a name and its IPv4 and IPv6 prefixes, and for every packet that crosses the interfaces the CGNAT runs on the box counts which set the address **at the other end** is in - the source for what arrives (download), the destination for what leaves (upload) - and adds the bytes. Where two sets overlap the longest prefix wins; traffic in no set shows as `other`, so the shares add up to 100%. The box **keeps the last push it accepted** and loads it again by itself after a dataplane restart or a reboot, with an event (`prefix sets restored ...`); an empty `SetPrefixSets` turns counting off and deletes what was kept.

```
prisma> show traffic by-set
traffic by set (CGNAT interfaces, counted before translation)
  set                      prefixes        down   share          up   share
  YouTube                      3200      3.0 TB   71.4%      1.0 GB    8.7%
  Netflix                      2100      1.0 TB   23.8%    500.0 MB    4.3%
  other                                200.0 GB    4.8%     10.0 GB   87.0%
  down = the packet's source is in the set, up = its destination is;
  bytes from the IP header on, since the sets were loaded
```

The counters only grow from the moment the sets were loaded; the rates and the windows (1 h, 24 h, 7 days) are the reader's. What the box does **not** keep: nothing per subscriber, no flow record. The sets live in the dataplane's memory: a dataplane restart loses them and whoever sent them must send them again. With no set loaded the box says `no prefix sets loaded` and no packet goes through this work.

### `capture`

Captures **one subscriber's packets** for seconds to minutes, to see what a customer's traffic really does (for example, whether a game's port is one the CGNAT can keep). `capture <A.B.C.D> [packets <n>] [seconds <n>] [port <n>] [proto udp|tcp|icmp] [snaplen <n>] [file <path>]`: the address is the subscriber's **inside** address, a host and never a network. It is also in the API (`StartCapture`, `GetCapture`, `StreamCapture`, `AnalyzeCapture`) for prisma-web.

```
prisma> capture 100.64.0.5 seconds 30
capture 1: running
  subscriber  100.64.0.5
  packets     0 kept of at most 20000, 0 dropped by a full ring
  keeps       the first 96 bytes of each packet, no more
  asked by    ana
  capturing; Ctrl-C ends it early
capture 1: ended (its bounds were reached)
  subscriber  100.64.0.5
  packets     9 kept of at most 20000, 0 dropped by a full ring
  keeps       the first 96 bytes of each packet, no more
  asked by    ana

  port         out     in  remotes  remote ports     reading
  udp/3074       6      3        1  30000            both-ways

  both-ways: it sends from the port and receives on it; inbound-first:
  the remote reached it before it sent; receive-only / send-only: one way.
```

Each packet is kept on **both** sides of the CGNAT: the upload before it rewrites the address, the download after, so what you read is what the customer's own machine sees. It ends at the number of packets (200,000 at most), at the seconds (120 at most) or with Ctrl-C, and prints one row per port: packets out and in, how many remotes, their ports, and a **reading** - `both-ways`, `inbound-first` (the remote reached the port before the customer sent from it), `receive-only` or `send-only`. With `file <path>` it writes the pcap (`tcpdump -r`, Wireshark; mode 600).

What it does **not** do, deliberately: it keeps **headers and the first 96 bytes** of each packet (up to 256 with `snaplen`), never the rest of the content; it is for **administrators** only and every start, stop and delete is in the box's log with who asked; **one capture at a time**; it is refused, or stopped, if the busiest worker is above 70% busy; and the dataplane ends it at its deadline even if the control plane has died. It captures IPv4 only (IPv6 is forwarded, not translated), and asking by public address and port or by customer name is not in it.

# See also

* [show commands](/s/wiki/doc/show-commands-3WvebaLZkm) — the page that brings this subject together
