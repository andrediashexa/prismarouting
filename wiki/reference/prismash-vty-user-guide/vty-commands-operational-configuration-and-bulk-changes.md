# VTY commands: operational, configuration and bulk changes

The operational-mode and configuration-mode commands, and how to change many lines at once. This page is part of [prismash VTY — user guide](/s/wiki/doc/prismash-vty-user-guide-9xi8OdzKV3).

## Operational mode commands

| Command | What it does |
|---------|--------------|
| `configure` | enters configuration mode |
| `show ...` | displays information (see the `show` commands page) |
| `start shell` | opens a shell as a child process; `exit` returns to the VTY. **Administrators only** — a shell on this box is all the capability at once |
| `ping <host>` | sends echo requests and shows what came back. Accepts `count <n>` and `source <address>` |
| `traceroute <host>` | the path to a host, one line per hop. Accepts `count <n>` (hop ceiling) and `source <address>` |
| `mtr <host>` | pings every hop of the path and prints a report. Accepts `count <n>` (cycles) and `source <address>` |
| `monitor interface [<name>] [interval <seconds>]` | each interface's traffic as a live chart, until `q` (see the `show` commands page) |
| `monitor log [...]` | the box's record of events as it is written, until Ctrl-C, with the filters of `show log` |
| `monitor cgnat logging [...]` | each block event the CGNAT exports, in words, as it goes out; filters by `subscriber`, `public`, `event`, `pool`, and `raw` also shows the form on the wire |
| `test policy <policy> [route\|rib] <prefix>` | passes a route for that prefix through the terms of a `policy-options` policy and says which term decides it, before the policy is applied anywhere; with `route`, a route described with its attributes; with `rib`, a route the box holds |
| `clear bgp <neighbor> [soft [in\|out]]` | restarts a BGP session; `soft` reapplies the policy without dropping the session. Administrators only |
| `clear ospf process` / `clear ospf neighbor <A.B.C.D>` | redoes the whole OSPF process (every adjacency drops with it) or one adjacency |
| `clear isis adjacency [<system-id>]` | redoes the IS-IS adjacencies, all or one |
| `clear interface counters [<interface>]` | zeroes the counters of one interface, or all, in the dataplane. Administrators only |
| `clear cgnat subscriber <A.B.C.D>` | ends all sessions of a subscriber. Their port block does not come back immediately: it is held by the hold-down and released afterwards, with the release record in the log, as on an expiry. CGNAT operators can also do it |
| `clear nat64 subscriber <IPv6-address>` | the same, for a NAT64 subscriber, by any address in its prefix |
| `clear pppoe session <id>` / `user <name>` / `address <A.B.C.D>` / `all` | ends one PPPoE session, a user's sessions, the one at an address, or all of them; the subscribers dial again |
| `clear configuration pending` | gives up what the boot left waiting for a card the box does not have, so that `save` writes again (see *Commit, rollback and save*) |
| `rollback <0-19>` | loads a committed revision into the candidate |
| `save`  | writes the running configuration to disk |
| `system upgrade [<version>]` | without a version, says which version the box runs and which is the newest published, without changing anything; with a version, downloads the package, refuses if the `sha256` does not match and runs the upgrade showing what it says. The version in use and earlier ones are refused. Only `root` or an account with `operator`, like `system reboot` |
| `system dataplane restart` | stops and starts the dataplane again: **stops forwarding and discards every subscriber's port block**. It is what brings to DPDK a card added while the box was running. Says what it costs before acting. Only `root` or an account with `operator`, like `system reboot` |
| `system reboot` | restarts the box. **Only** `**root**` **or an account with** `**operator**` (the `prisma-operator` group, since 0.149.26). Being `administrator` is not enough: whoever lacks `operator` is refused before anything happens. Before acting, it warns what it costs: every session on this box ends; the dataplane stops; **if something is in effect that the boot does not restore and was not saved, it is lost on boot** (`save` keeps it; accounts, SSH and SNMP stay on the box and do not count, so a freshly installed appliance, with nothing saved, is not warned); **if there is an unconfirmed** `**commit confirmed**`**, the box comes back reverted** (`commit` confirms). The last two are measured on the spot and only appear when they are true. Afterwards, the box comes back on its own taking its card — nothing needs to be typed on its console |
| `system shutdown` | powers the box off. **Only** `**root**` **or an account with** `**operator**`, like `system reboot`, and with the same warnings — sessions, dataplane, what was not saved, what was not confirmed. One difference: it stays off until someone powers it on again, and only then comes back taking its card on its own |
| `install` | installs Prisma Routing on a disk of this machine — **only exists when running from the ISO** |
| `exit`  | ends the session |

### Reachability: `ping`, `traceroute` and `mtr`

The first question anyone asks a router is whether it reaches something. These three answer that **from within the VTY**, and **any account can run them**, including a read-only account: they change nothing on the box, and whoever is called to say whether the box reaches a destination is not always someone who can configure it. Before this version the only path was `start shell`, which is administrator-only and hands over all the capability at once to answer a question about a packet.

```
prisma> ping 8.8.8.8
PING 8.8.8.8 (8.8.8.8) 56(84) bytes of data.
64 bytes from 8.8.8.8: icmp_seq=1 ttl=117 time=8.44 ms
...
--- 8.8.8.8 ping statistics ---
5 packets transmitted, 5 received, 0% packet loss, time 4006ms

prisma> traceroute 8.8.8.8 source 200.0.113.10
prisma> mtr 8.8.8.8 count 10
```

**Every probe ends on its own.** The default is 5 packets, the maximum `count` accepts is 100, and there is a 300-second deadline that interrupts a tool that hangs. This is deliberate: a probe that only stops when someone interrupts it, typed on the serial console of a box in the rack by someone who then left, leaves that console unusable until someone comes back. Ctrl-C also returns to the prompt, without ending the session.

`mtr` runs in **report mode**, not full screen: a curses screen on a serial console at 115200 is unreadable.

**What is refused at the prompt:**

| You typed | The box says |
|-----------|--------------|
| `ping`    | `ping: no host`, with the usage form |
| `ping 1.1.1.1 count` | `not an option of this statement` — the option came without a value |
| `ping x;rm` | `not a host` — a name is letters, digits and hyphens in labels separated by dots |
| `ping 1.1.1.1 count 0` | `count out of range` — it is an integer from 1 to 100 |
| `traceroute 1.1.1.1 source nome` | `not a source address` — the source is an address, not a name |
| `mtr ...` on a box without `mtr` | `this box has no mtr`, naming the package that provides it |

Nothing you type reaches a shell: the box builds the argument list and executes the program directly, with no shell at all in the path.

## Configuration mode commands

| Command | What it does |
|---------|--------------|
| `nat`   | enters the NAT hierarchy; inside it, `cgnat` holds the pools, logging, timeouts and CGNAT memory, and `nat64` holds the NAT64 pools |
| `interface <name>` | enters the configuration of an interface, or creates a sub-interface, a loopback or a LACP bundle |
| `interface tun<n>` — GRE and IPIP tunnels: mode, ends, underlay table | [GRE and IPIP tunnels](/s/wiki-en/doc/gre-and-ipip-tunnels-HVTdzZtzsV) |
| `interface tun<n>` with `tunnel mode wireguard` — an encrypted tunnel: keys, peer, keepalive | [WireGuard tunnels](/s/wiki-en/doc/wireguard-tunnels-XwOVnIMyo2) |
| `interface tun<n>` with `tunnel mode ipsec` — an IKEv2 tunnel for other vendors: keys, certificates, proposals | [IPsec tunnels](/s/wiki-en/doc/ipsec-tunnels-ldcUgBR7wA) |
| `router bgp` with `bgp listen range` — SD-WAN hub and branches, BFD, two hubs and the anti-leak policy | [SD-WAN: hub and branches with BGP](/s/wiki-en/doc/sd-wan-hub-and-branches-with-bgp-OdC7VMFFDa) |
| `quality` under `interface tun<n>` — measures loss, latency and jitter and demotes a bad path in BGP | [SD-WAN: path selection by link quality](/s/wiki-en/doc/sd-wan-path-selection-by-link-quality-qRnqztAYNo) |
| `traffic-steering` — sends the traffic of a prefix or a DSCP mark over a chosen tunnel, and falls back to the routing table when the tunnel cannot carry it | [SD-WAN: traffic steering by prefix and DSCP](/s/wiki-en/doc/sd-wan-traffic-steering-by-prefix-and-dscp-R0knLz6vxg) |
| `router static` | enters the static routes block |
| `router bgp <AS>` / `router ospf [vrf <name>]` / `router ospf6` / `router isis <name>` | routing protocols (FRR) |
| `rpki`  | origin validation: the caches this box queries |
| `bfd`   | sub-second failure detection: sessions and profiles; whatever uses it says `bfd` in its own statement (a BGP neighbour, a static route) |
| `fib-policy bgp\|ospf\|isis\|static <policy>` | which of a protocol's routes go into the forwarding table, through a `policy-statement` |
| `policy-options` | routing policy in Junos format: prefix lists, communities, AS-path and `policy-statement` |
| `ip prefix-list <name> ...` / `ipv6 prefix-list <name> ...` | a prefix list, in FRR syntax, to match in a route-map |
| `bgp as-path access-list` / `bgp community-list` / `bgp large-community-list` | the lists a route-map consults |
| `system` | the machine: `dataplane` (the card handed to the dataplane), `cpu` (cores per role), `memory` (memory per role), `hardware` (the card drivers' settings), `logging` (where the record of events goes) and `management` (the management VRF) |
| `pppoe` | PPPoE subscribers: access interfaces, addresses, limits |
| `aaa`   | authentication and accounting: the RADIUS servers, under `radius` |
| `hostname <name>` / `no hostname` | the box's name: the Linux one, FRR's and the SNMP `sysName` — and the one the prompt shows |
| `dns server <address>` / `no dns server <address>` | the resolvers the box queries, up to three |
| `ssh ...` | SSH daemon   |
| `user <name>` | an account that can log in |
| `snmp ...` | SNMP agent, read-only by construction |
| `snmp-user <name>` | an SNMPv3 user |
| `api ...` | the management API (gRPC, mutual TLS), off by default |
| `commit ...` | applies the candidate; works at any level |
| `rollback <0-19>` | loads a committed revision into the candidate |
| `show ...` | displays information |
| `ping` / `traceroute` / `mtr <host>` | the same probes as in operational mode, at any level |
| `top` / `up [<n>]` | moves through the hierarchy without leaving configuration mode |
| `replace pattern <regex> with <replacement> [upto <n>] [\| compare]` | replaces a regular expression across the whole candidate, or only at the level you are at; see below |
| `rename <path> <name> to <new-name>` | renames a pool, a prefix-list, a route-map, a peer-group or an interface created by the configuration, and everything that points to it |
| `exit`  | leaves the current level; at the top, leaves configuration mode |


:::info
**Some statements moved.** CGNAT became the `nat` > `cgnat` levels, which you enter (`nat`, `cgnat`, `pool residencial`); static routes became a block under `router` (`router static`, with `<prefix> next-hop <next-hop>` inside); the dataplane card went to `system` > `dataplane`; and an interface's CGNAT side is written in its block (`cgnat inside` or `cgnat outside`). That is where the operator looks for them.

The single-line CGNAT form (`nat cgnat pool ...`, `cgnat ...`) is refused, whether typed or read from a saved file: after upgrading, run `save` before restarting. `dataplane interface` at the top is refused at the prompt, saying where it went; a saved file with it is still read, and the next `save` rewrites it. `interface <name> inside` inside `cgnat` is still accepted, with a note saying it will appear in the interface block. `ip route ...` at the top still goes to routing. Inside `router static`, the only form is `<prefix> next-hop ...`: the `route ...` form inside the block was removed, and a saved file that still has it is refused in full.

A NAT64 pool is written under `nat` > `nat64`, beside `cgnat`; inside `cgnat` it is refused, typed or read from a saved file, with no automatic move. `mode dynamic` became `mode bpa`: typed, it is refused with the new word, and a saved file with the old one is read and written back with the new. `radius` inside `pppoe` moved to `aaa` > `radius`: typed, it is refused saying where it went, and a saved file in the old form is read and written back.

:::

## Changing many lines at once: `replace pattern` and `rename`

The two Junos words for the change that touches many lines — a /30 that changes, a renumbered VLAN, a pool or a list that changes name —, which otherwise means deleting and retyping every line that mentions it. Both change **only the candidate**: nothing reaches the equipment before `commit`, so `show configuration compare`, `commit check`, `commit confirmed` and `rollback` work on the result as on typed lines.

### `replace pattern`

```
replace pattern <regex> with <replacement> [upto <n>] [| compare]
```

At the top, it applies to the whole candidate; inside a level — `nat` > `cgnat`, a pool, `router bgp 65000`, an interface — it applies only to the statements **inside** it, never to the header of the level itself. `upto <n>` replaces only the first `n` occurrences, in the order `show configuration` shows them. The box says how many replacements it made.

`| compare` at the end is the dry run: it shows the difference and the verdict and **stores nothing**:

```
prisma# [edit] replace pattern "200\.150\.0\.16/30" with 200.150.0.20/30 | compare
--- candidate
+++ after replace
@@ -31,3 +31,3 @@
 ip prefix-list CGN-IN seq 10 permit 100.64.0.0/22 le 32
-ip prefix-list CGN-OUT seq 10 permit 200.150.0.16/30
+ip prefix-list CGN-OUT seq 10 permit 200.150.0.20/30
 !
1 substitution(s) in 1 statement(s)
it passes the checks; nothing staged ('| compare' is a dry run)
```

Without `| compare`, the result goes to the candidate:

```
prisma# [edit nat / cgnat / pool lab] replace pattern 4096 with 2048
1 substitution(s) in 1 statement(s)
staged in the candidate; 'show configuration compare' reviews it
```

The expression is Python's, with `\1` in the replacement. A pattern with a space, or with a `|` that is not the pipe, goes in quotes. Three decisions, taken on the conservative side:

* **A pattern never crosses a statement.** Each statement is compared on its own, without the indentation that positions it — `^` is the start of the statement. A pattern that matches the empty string (`a*`) and a replacement that breaks the statement in two are refused.
* `**!**` **does not go into the pattern:** in this VTY it starts a comment.
* **The level does not rename itself.** Inside `pool lab`, `replace` does not change the name `lab`; renaming is done by `rename`, which follows the references.

### `rename`

```
rename <path> <name> to <new-name>
```

Renames the name where it is declared **and everywhere that points to it**. The path is relative to the level you are at, as in Junos: at the top, `rename nat cgnat pool lab to lab-a`; inside `nat` > `cgnat`, `rename pool lab to lab-a`.

| At the top | What follows |
|------------|--------------|
| `rename nat cgnat pool <name> to <new>` / `rename nat nat64 pool ...` | the pool; one name shared between `cgnat` and `nat64`, as in the dataplane |
| `rename ip prefix-list <name> to <new>` / `rename ipv6 prefix-list ...` | the entries (with each one's description), a pool's `prefix-list-inside`/`-outside`, a route-map's `match ip address prefix-list`, BGP's `neighbor ... prefix-list`, OSPF's `area ... filter-list prefix` |
| `rename route-map <name> to <new>` | the entries and each `route-map <name>` that uses it: BGP, `redistribute`, `ip protocol`, `call` |
| `rename router bgp <AS> peer-group <name> to <new>` | the declaration and each `neighbor` of that instance that names it; from inside `router bgp`, `rename peer-group <name> to <new>` |
| `rename interface <name> to <new>` | a sub-interface (the parent stays the same), a loopback or a bundle: the block, the FRR stanza, the static route, the `passive-interface`, the VRRP `track` |

```
prisma# [edit] rename ip prefix-list CGN-IN to CGN-INSIDE
renamed in 4 place(s)
staged in the candidate; 'show configuration compare' reviews it
```

What is left out, for now: `policy-options` names (the compiler derives the `PO-` route-maps from them), VRFs and accounts. A physical port too — its name is the card's, not the configuration's. Renaming a pool **recreates** it in the dataplane with the new name: the mapping is the same, and the sessions in progress on it drop, as with any change that recreates a pool.

### What is refused, and how

The result goes through the same checks as a typed line: each changed statement is checked at its level by the prompt itself (FRR included, for the routing lines) and then comes `commit check`. If something is refused, **nothing** stays in the candidate, and the refusal gives the first line that fails and why:

```
error: line 34 of the result is refused; nothing staged
    route-map UPSTREAM-OUT allow 10
    not a statement FRR accepts here; nothing staged
    FRR answered: % Unknown command: route-map UPSTREAM-OUT allow 10
    '?' lists what this level takes
```

A replacement that leaves a dangling reference — a pool's list renamed by hand with `replace`, for example — is refused by `commit check`, which says what was left dangling:

```
error: the result fails the commit check; nothing staged
error: pool 'lab-a': prefix-list-outside CGN-OUT does not exist
    the pool's addresses come from an 'ip prefix-list' with at least one
    permit; write it, or name another
```

`commit check` only refuses for what **this** replacement caused: if the candidate already failed before — a stopped daemon, a half-done pool —, it is `commit` that says so.

`rename` also refuses a name that already exists, and a routing line that mentions the old name in a place the VTY cannot read — instead of renaming the rest and leaving that one pointing at nothing:

```
error: rename: that name is taken; nothing renamed
    'CGN-OUT' is already a prefix-list here, or a name it would collide with
error: rename: a reference this VTY cannot follow; nothing renamed
    distribute-list prefix CGN-INSIDE out
    change that statement by hand first, or take the reference out
```

Through the API nothing changes: `ConfigService.Edit` accepts both lines as the prompt does, and `SetConfig` already receives the whole candidate.

# See also

* [prismash VTY — user guide](/s/wiki/doc/prismash-vty-user-guide-9xi8OdzKV3) — the page that brings this subject together
