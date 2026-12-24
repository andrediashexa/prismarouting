# SNMP and the management API in prismash

The SNMP agent and the gRPC management API, with certificates. This page is part of [Routing, SSH, users and SNMP](/s/wiki/doc/routing-ssh-users-and-snmp-jjxcPssV72).

# SNMP

The agent is **read-only by construction** — there is no write path to disable.

```
configure
 snmp enabled yes|no
 snmp listen-address <address> [<address> ...]
 snmp port <1-65535>
 snmp enterprise-number <1-4294967295>
 snmp community <string>
 snmp trap-host <address> community <string> [inform]
 no snmp enabled|listen-address|port|enterprise-number
 no snmp community <string>
 no snmp trap-host <address>
```

| Command | What it defines | Default |
|---------|-----------------|---------|
| `snmp enabled` | runs the agent or not | `no`    |
| `snmp listen-address` | one or more listen addresses, IPv4 and IPv6 | `127.0.0.1` |
| `snmp port` | UDP port        | `161`   |
| `snmp enterprise-number` | the number under which the Prisma MIB is served; `no snmp enterprise-number` returns to the product's | `67033`, Prisma's IANA number |
| `snmp community` | an SNMPv2c community, read-only; there can be more than one | none    |
| `snmp trap-host` | where to send notifications: the address, the community and, with `inform`, an acknowledged notification instead of a trap; one per address, and typing the same address again replaces it | none    |

With the default `127.0.0.1`, the agent only answers from inside the box: for the NMS to reach it, `listen-address` must be an address it can reach.

To answer on IPv4 and IPv6 at the same time, list both addresses on the same line, separated by a space — `snmp listen-address 192.0.2.166 2001:db8:1000:6::166`. `api listen-address` accepts the list the same way. Listening on `0.0.0.0` or `::` is not the way: it would open the service on the dataplane interfaces too, including the public ones.

`no snmp <setting>` puts the setting back to the table's default.

The agent answers **SNMPv2c and SNMPv3**, never v1: a community is valid only in v2c, which is the version with the 64-bit counters the interfaces and the product's MIB use.

**Turning on the agent with no community and no v3 user is refused**: it would be an agent nobody can query. The community and the v3 users' passwords appear as `<set, not shown>` in `show configuration`.


:::info
The Prisma MIB is served under the product's IANA number, **67033**, with nothing to configure (since 0.149.13). `snmp enterprise-number <number>` serves it under your organization's number; see [Monitoring and SNMP](/s/wiki-en/doc/monitoring-and-snmp-GxrrkTSEJT).

:::

For the NMS, the box hands over its own files: `show snmp mib` prints PRISMA-ROUTING-MIB already under the box's enterprise number, to load into the NMS, and `show snmp zabbix-template` prints a Zabbix 7.0 template with the same number, to import - the items, the triggers and an item for each notification the box sends.

## SNMPv3 users

```
configure
 snmp-user <name>
  auth <sha|md5> <passphrase>
  priv <aes|des> <passphrase>
  exit
```

The agent only serves a v3 user with authentication **and** privacy: configure both, `auth` and `priv`.

## Routing policy: what the VTY checks

Prefix-lists and route-maps are written in routing syntax and stored by it. The VTY completes the names the box already has:

```
prisma# [edit] ip ?
  prefix-list  a named list of prefixes, for matching in policy
prisma# [edit] ip prefix-list <TAB>
  PL-CLIENTES   ip prefix-list
```

Completion comes from the same source `show running-config` answers from, so it does not offer a name the box does not have.

Three things about a prefix-list are the box's, on top of the routing's syntax: an entry takes `description <text>` at the end, kept by the box because the routing has no description per entry; `ip prefix-list <list> insert seq <n> before|after seq <m>` moves an entry, Junos-style; and `ip prefix-list <list> resequence` renumbers the list by 10. The descriptions move with their entries in both. To rename a prefix-list, a route-map or a BGP peer group everywhere it is named, use `rename` in configuration mode.


:::warning
**A policy needs the routing daemons up.** Prefix-lists and route-maps belong to no protocol, so it is not `bgpd` that stores them — and with the owning daemon stopped, routing **accepts the line and stores nothing**, without error.

`commit` refuses in that case and says which daemon is missing and which file to edit:

```
error: 2 policy statement(s) need mgmtd, which is not running
    first one: ip prefix-list PL-CLIENTES seq 10 permit 200.150.0.0/24
    they would commit and store nothing. mgmtd is started by frr itself, not
    listed in /etc/frr/daemons - so frr did not finish starting. 'systemctl
    restart frr' and read its journal
```

The advice is **different** from what comes out for `bgpd`, and on purpose: `zebra`, `mgmtd` and `staticd` are not in `/etc/frr/daemons`; `frr` itself brings them up. If one of them is not up, there is no line to enable - what happened is that `frr` did not finish coming up, and the answer is in its journal. Static routes answer with the same sentence, swapping `staticd` for `mgmtd`.

A `router bgp` stanza that goes nowhere gets noticed: no session comes up. A prefix-list that goes nowhere is invisible until the traffic that should have been filtered is not.

:::

Routing warnings now reach the operator even when `commit` succeeds:

```
frr: The route-map 'RM-CLIENTES' does not exist.
commit complete
```

Before, that line was discarded, and the person walked away with a policy pointing at nothing.

## What `commit complete` has come to mean

After applying, the box **reads back the configuration FRR is running** and compares it with what you wrote. If a statement this commit introduced is not there, it refuses and says which ones.

This exists because the tool that applies the configuration can finish successfully having discarded a line. The symptom is the worst there is: you leave the maintenance window thinking you applied it, and the problem shows up days later, with nobody connecting one thing to the other.


:::info
**Not everything FRR accepts does it store, and that is not an error.** Three forms, all measured on this box and not deduced:

* **It omits.** `ip ospf hello-interval 10` is its default, so it accepts and does not write it. But `ip ospf dead-interval 40` is also the default and that one it writes — that is, **you cannot predict by the value**; it is statement by statement.
* **It rewrites.** `passive-interface vppwan0` comes back as `ip ospf passive`, inside the interface stanza and not the router's. `continue 20` comes back as `on-match goto 20`. FRR itself warns when you type the first one.
* **It had already turned it on.** `neighbor 10.0.0.2 activate` in an ipv4-unicast family is implicit, so it accepts and writes nothing.

The box knows these forms and does not complain about them. You do not need to change how you write.

:::

A route-map or prefix-list line is treated more strictly. If the routing accepted the syntax and the daemon that applies the policy refused the line, `commit` says `FRR refused <n> line(s) of your route-maps and lists`, lists the lines and **goes back to the previous state**. A clause that lost a `set` or a `match` keeps running, doing what nobody wrote, so the box undoes the commit instead of only warning.

If a refusal appears here, the reading is: **what this box stores and what FRR is running are not the same thing.** `show configuration` shows this box's; `start shell` and then `vtysh -c "show running-config"` shows FRR's.

# Management API (gRPC)

From version 0.148.4 the box offers a management API over gRPC (`prisma.v1`), for the web interface and other systems that need to configure and read the box without going through the terminal. It **is not a second way to configure**: each configuration call is the VTY itself at work — `configure`, the lines you would type, `commit check`, `commit`, `commit confirmed`, `rollback` and `save` —, so a refusal through the API is the same refusal as in the VTY, with the same words, and a change made through the API appears in `show running-config`.

For whoever is writing the client — roles, services, limits, health check and the behavior during an upgrade —, see [Management API (gRPC) — for integrators](/s/wiki-en/doc/management-api-grpc-for-integrators-I09RqhUqBn).

It ships **off**. To turn it on, you need three things:


1. **The certificates.** The API only accepts mutual TLS: the box has its own certificate and only serves whoever presents a client certificate signed by the certificate authority (CA) you specify. Put the files `server.key`, `server.crt` and `clients-ca.crt` (the clients' CA) in `/etc/prisma-routing/api/`. With OpenSSL, on any machine (the CA key, `ca.key`, stays off the box):

```sh
# the CA that signs the clients
openssl req -x509 -newkey rsa:3072 -nodes -days 3650 -subj "/CN=prisma clients" -keyout ca.key -out ca.crt
# the box's certificate, with the address the client uses
openssl req -newkey rsa:3072 -nodes -subj "/CN=prisma-api" -keyout server.key -out server.csr
printf 'subjectAltName=IP:192.0.2.166\n' > server.ext
openssl x509 -req -in server.csr -CA ca.crt -CAkey ca.key -CAcreateserial -days 825 -extfile server.ext -out server.crt
# the client certificate: the CN is the box account it uses
openssl req -newkey rsa:3072 -nodes -subj "/CN=webui" -keyout webui.key -out webui.csr
printf 'extendedKeyUsage=clientAuth\n' > client.ext
openssl x509 -req -in webui.csr -CA ca.crt -CAkey ca.key -CAcreateserial -days 825 -extfile client.ext -out webui.crt
```

On the box go `server.key`, `server.crt` and `ca.crt` named `clients-ca.crt`; the client uses `ca.crt`, `webui.crt` and `webui.key`.


2. **The account.** The client certificate says, in the CN field, **which box account** it is. The call has exactly the permissions that account has in the VTY: `prisma-admin` configures everything, `prisma-cgnat` only CGNAT, and any other only reads; an account with `operator` also upgrades, reboots and shuts down the box and restarts the dataplane. Everything it changes is recorded in the history in its name. A CN that is no account on the box is refused. **Root is refused** since 0.156.4, unless `api permit-root yes` is configured: create an account for the system, with `role administrator` if it configures everything, rather than using root.
3. **The address.** The API listens **only on the management network**:

```
configure
api enabled yes
api listen-address 192.0.2.166
api port 50051
commit
```

Turning it on without giving the address is refused at commit:

```
error: api enabled yes needs 'api listen-address <management address>'
```

To turn it off, `no api enabled` and `commit`.

What the API offers, in short: open a copy of the configuration (the candidate), edit with VTY lines, compare, validate, apply (including with confirmation), confirm, roll back a revision and save; read interfaces, pools, subscribers, BGP, OSPF, IS-IS, VRRP and bundles; run any `show`; and receive live the interface counters and the CGNAT totals. If someone changes the configuration while your candidate is open, that commit is refused showing the difference, instead of overwriting it.

Since 0.149.2 it also:

* **lists the routing table** already split into fields (VRF, prefix, next hops, protocol, distance, metric, whether it was selected), in pages, with filters by VRF, family, prefix and protocol — designed for the full table: the first page arrives while the rest is still being read, and the whole list is a single snapshot, with no route repeated or missing even if the table changes midway. And it gives the count per VRF and protocol;
* gives the box's **memory** in numbers and the **load of each dataplane worker** — packets per call and the fraction of time spent on packets, because the CPU of a polling worker is always at 100%;
* gives each interface's **link speed**, to compute utilization in %;
* keeps **24 hours of history** of the counters, one sample per minute, which survives an API restart (an upgrade, for example): the web interface graph does not start over from zero;
* puts the **revision** and the **comment** in each commit notification, so the client knows which commits were its own;
* answers the standard gRPC **health check**, with the same client certificate;
* tells the caller **which account it is and its role** (administrator, CGNAT operator or read-only), without opening a candidate.

It also reads **as fields the rest of the CGNAT screens**: who was behind a public address and a port, and whether the answer holds for any instant (the deterministic pool, by the formula) or only for now (a dynamic or reserve block, which has already belonged to someone else); the subscribers closest to exhausting their blocks; the drops; the memory and how many sessions still fit; each worker's blocks; how many identities the box has (never an identity); the configuration trail verification; the ALGs enabled on each pool; the port forwards; and whether this box and the HA peer map subscribers the same way. On a NAT64 pool the subscriber comes as their IPv6 prefix. Each response also carries the VTY screen, the same as the terminal shows, because it is the same read.

And it reads as fields **the screens that were missing**: `show ospf interface` (each interface with the area, the state, the cost, the neighbors, the MTU OSPF announces next to the dataplane MTU, and whether the two stall the adjacency), `show isis interface` (the circuits, those without a neighbor and whether the dataplane is delivering IS-IS to the system), `show hardware` (the cards Linux has, which one carries the default route and what the dataplane has already taken) and `show logging` (the log configuration of each routing daemon). Since 0.151.14 it also reads `show log` — the record of what happened on the box, with the same filters — and `GetSystem` says why the dataplane and routing last started (`boot`, `operator`, `upgrade` or `unexpected`), so the web interface does not need to guess "it restarted on its own". Since 0.152.2 it follows the log live (`WatchEvents`, the API's `monitor log`), configures the syslog destinations of `system` > `logging` and reads, in `GetSystem`, whether each one is getting through. `show snmp mib` and the Zabbix template come **as a file**, already with the box's enterprise number, to import directly into the NMS.

`ping`, `traceroute` and `mtr` arrive **line by line, while they run**, each reply or hop already in fields and a summary at the end. The same VTY rules apply: the same address, the same count (up to 100), the same 300-second limit, and the box refuses with the same words. If the caller gives up midway, the box stops the test.

# See also

* [Routing, SSH, users and SNMP](/s/wiki/doc/routing-ssh-users-and-snmp-jjxcPssV72) — the page that brings this subject together
