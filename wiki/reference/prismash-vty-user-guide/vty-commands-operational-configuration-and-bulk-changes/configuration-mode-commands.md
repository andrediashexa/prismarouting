# Configuration mode commands

This page lists what you can type in configuration mode (`prisma# [edit]`). Use it as a map: each line says what the command does and, when the block is large, which page covers it in detail.


:::info
**In short:** each block (`nat`, `interface`, `router ...`, `system`...) is a level you enter. The work commands (`commit`, `rollback`, `show`, `ping`, `top`, `up`, `replace`) work at any level.

:::

# Commented example

```
configure
 interface tun0
  tunnel mode wireguard
  ...
  exit
 commit
```

You enter configuration mode, open the block of a tunnel interface, type the lines, leave the block with `exit` and apply with `commit`.

# NAT, interfaces and tunnels

| Command | What it does |
|---------|--------------|
| `nat`   | enters the NAT hierarchy; inside it, `cgnat` holds the pools, logging, timeouts and CGNAT memory, and `nat64` holds the NAT64 pools |
| `interface <name>` | enters the configuration of an interface, or creates a sub-interface, a loopback or a LACP bundle |

| Block | Page |
|-------|------|
| `interface tun<n>`: GRE and IPIP tunnels: mode, ends, underlay table | [GRE and IPIP tunnels](/s/wiki-en/doc/gre-and-ipip-tunnels-HVTdzZtzsV) |
| `interface tun<n>` with `tunnel mode wireguard`: an encrypted tunnel: keys, peer, keepalive | [WireGuard tunnels](/s/wiki-en/doc/wireguard-tunnels-XwOVnIMyo2) |
| `interface tun<n>` with `tunnel mode ipsec`: an IKEv2 tunnel for other vendors: keys, certificates, proposals | [IPsec tunnels](/s/wiki-en/doc/ipsec-tunnels-ldcUgBR7wA) |

# SD-WAN

| Block | Page |
|-------|------|
| `router bgp` with `bgp listen range`: SD-WAN hub and branches, BFD, two hubs and the anti-leak policy | [SD-WAN: hub and branches with BGP](/s/wiki-en/doc/sd-wan-hub-and-branches-with-bgp-OdC7VMFFDa) |
| `quality` under `interface tun<n>`: measures loss, latency and jitter and demotes a bad path in BGP | [SD-WAN: path selection by link quality](/s/wiki-en/doc/sd-wan-path-selection-by-link-quality-qRnqztAYNo) |
| `traffic-steering`: sends the traffic of a prefix or a DSCP mark over a chosen tunnel, and falls back to the routing table when the tunnel cannot carry it | [SD-WAN: traffic steering by prefix and DSCP](/s/wiki-en/doc/sd-wan-traffic-steering-by-prefix-and-dscp-R0knLz6vxg) |

# Routing and policy

| Command | What it does |
|---------|--------------|
| `router static` | enters the static routes block |
| `router bgp <AS>` / `router ospf [vrf <name>]` / `router ospf6` / `router isis <name>` | routing protocols (FRR) |
| `rpki`  | origin validation: the caches this box queries |
| `bfd`   | sub-second failure detection: sessions and profiles; whatever uses it says `bfd` in its own statement (a BGP neighbor, a static route) |
| `fib-policy bgp\|ospf\|isis\|static <policy>` | which of a protocol's routes go into the forwarding table, through a `policy-statement` |
| `policy-options` | routing policy in Junos format: prefix lists, communities, AS-path and `policy-statement` |
| `ip prefix-list <name> ...` / `ipv6 prefix-list <name> ...` | a prefix list, in FRR syntax, to match in a route-map |
| `bgp as-path access-list` / `bgp community-list` / `bgp large-community-list` | the lists a route-map consults |

# System, subscribers and access to the box

| Command | What it does |
|---------|--------------|
| `system` | the machine: `dataplane` (the card handed to the dataplane), `cpu` (cores per role), `memory` (memory per role), `hardware` (the card drivers' settings), `logging` (where the record of events goes) and `management` (the management VRF) |
| `pppoe` | PPPoE subscribers: access interfaces, addresses, limits |
| `aaa`   | authentication and accounting: the RADIUS servers, under `radius` |
| `hostname <name>` / `no hostname` | the box's name: the Linux one, FRR's and the SNMP `sysName`, and the one the prompt shows |
| `dns server <address>` / `no dns server <address>` | the resolvers the box queries, up to three |
| `ssh ...` | SSH daemon   |
| `user <name>` | an account that can log in |
| `snmp ...` | SNMP agent, read-only by construction |
| `snmp-user <name>` | an SNMPv3 user |
| `api ...` | the management API (gRPC, mutual TLS), off by default |

# Work commands, at any level

| Command | What it does |
|---------|--------------|
| `commit ...` | applies the candidate; works at any level |
| `rollback <0-19>` | loads a committed revision into the candidate |
| `show ...` | displays information |
| `ping` / `traceroute` / `mtr <host>` | the same probes as in operational mode, at any level |
| `top` / `up [<n>]` | moves through the hierarchy without leaving configuration mode |
| `replace pattern <regex> with <replacement> [upto <n>] [\| compare]` | replaces a regular expression across the whole candidate, or only at the level you are at (see [replace pattern](/s/wiki-en/doc/replace-pattern-changing-a-text-in-many-lines-RW2I6VokKr)) |
| `rename <path> <name> to <new-name>` | renames a pool, a prefix-list, a route-map, a peer-group or an interface created by the configuration, and everything that points to it (see [rename](/s/wiki-en/doc/rename-renaming-and-following-the-references-FgoUwPJVBn)) |
| `exit`  | leaves the current level; at the top, leaves configuration mode |

# Next step

[Statements that moved](/s/wiki-en/doc/statements-that-moved-BoZydio4zO), if you are coming from an older version.
