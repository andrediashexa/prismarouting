# Monitoring and SNMP

What your NMS sees of this CGNAT, and what needs to be done for the most useful half to show up. For whoever looks after Zabbix, LibreNMS or equivalent.

Every ISP already has an NMS, and that is where someone actually looks. A CGNAT whose only observability is someone logged into the box itself is a CGNAT nobody follows until the customer calls.

# Enabling the agent

```
configure
 snmp enabled yes
 snmp listen-address 10.0.0.1
 snmp port 161
 snmp enterprise-number 65535
 snmp community <read-only-community>
 snmp-user nms
  auth sha <passphrase>
  priv aes <passphrase>
  exit
 commit
 exit
save
```

| Line | What it does for you | If left out |
|------|----------------------|-------------|
| `snmp enabled yes` | turns the agent on   | the agent stays off, which is the default |
| `snmp listen-address` | the addresses the agent answers on, one or more, IPv4 and IPv6, separated by spaces | the agent listens only on `127.0.0.1`, and no outside NMS reaches it |
| `snmp port` | the UDP port         | `161`       |
| `snmp enterprise-number` | the number under which the Prisma MIB is served (see below) | the product's number applies |
| `snmp community` | an SNMPv2c community, read-only | only v3 queries |
| `snmp-user` | an SNMPv3 user, with `auth <sha\|md5>` and `priv <aes\|des>` | only v2c queries |

Any of these lines goes back to the default with `no` in front — `no snmp enterprise-number` goes back to the product's number, `no snmp listen-address` goes back to `127.0.0.1` (from version 0.143.2 on).

`commit` refuses an agent turned on with no community and no v3 user: it would be an agent nobody can query. And the agent is checked by its **effect**: the file is written, the service restarts, and if it does not come up with the new configuration the box puts back the previous one and says so at `commit`. At boot it is different: an agent that does not come up (a `listen-address` that only exists once the interfaces are up, for example) becomes a warning, the rest of the configuration is applied and SNMP is tried again with the interfaces up — a box does not fail to come up because of SNMP.

From version 0.144.1 on the box answers **only on SNMPv2c and SNMPv3**: an SNMPv1 query, even with the right community, gets no answer. v1 does not carry 64-bit counters, so the dataplane ports and the Prisma MIB counters would not even show up for it.

The SNMP configuration carries the communities, so only **root** reads it. From version 0.147.4 on, a session that cannot read it (an administrator who is not root, for example) warns below `show running-config` that the `snmp` lines are those of the last saved configuration, and not the box's. That session does not change SNMP and only writes a `save` with the SNMP from the saved configuration — never turned off. Before that, a `save` done in the VTY turned SNMP off at the next boot and erased the community.

The v3 user is created with read-only access and requires authentication **and** privacy: configure both lines, `auth` and `priv`. `commit` also works inside the `snmp-user` block, without needing to leave it.

The community and the v3 passphrases are passwords that travel over the network, and they are treated as such: `show running-config` shows `<set, not shown>` in their place.

# Read-only, twice

The agent configuration file the box generates contains only `rocommunity` and `rouser`, and **never** `rwcommunity`. On top of that, the agent itself answers every SET with `not-writable`.

Configuration belongs to the VTY, where it is validated, committed and reversible. An SNMP SET that reconfigures a CGNAT is an outage one typo away.

# No stale numbers

If the dataplane is not responding, the agent serves **nothing** instead of the values it last saw.


:::info
A monitoring system that keeps reporting yesterday's numbers during an outage **hides** the outage; one that reports a gap shows it. That is why the liveness check runs on **every** query, before the cache is consulted. The numbers themselves are cached for ten seconds: querying faster than that returns the same value.

:::

# What is served

What the agent serves is split across three pages:

| Page | What it covers |
|------|----------------|
| [The Prisma MIB: CGNAT, records and the box](/s/wiki/doc/the-prisma-mib-cgnat-records-and-the-box-LNyhuhtcwu) | the CGNAT, connection-record and box objects |
| [The standard MIBs the box serves](/s/wiki/doc/the-standard-mibs-the-box-serves-FRNUMYpLH2) | the box, ports, BGP, OSPF and IS-IS, NAT, VRRP, LACP, IP-MIB and sensors |
| [Zabbix and what the agent does not serve](/s/wiki/doc/zabbix-and-what-the-agent-does-not-serve-WXFRmKvZj6) | the Zabbix template and the list of what is not served |

# Notifications: the box tells you when something changes

From version 0.143.3 on, the box does not wait for the next query: it **notifies** the NMS when something changes, for each configured destination:

```
configure
 snmp trap-host 10.0.0.9 community <community>
 snmp trap-host 10.0.0.10 community <community> inform
 commit
 exit
```

Each destination receives a **trap**, unless it says `inform` — an inform is acknowledged by the receiver and resent until it is. The destination's community is treated as a password: `show running-config` shows `<set, not shown>`. `no snmp trap-host <address>` stops sending to it.

| When | Notification |
|------|--------------|
| a dataplane port goes down or comes back | `linkDown`, `linkUp` |
| a BGP session goes down or is established | `bgpBackwardTransition`, `bgpEstablished` |
| an OSPF neighbor changes state | `ospfNbrStateChange` |
| a VRRP router changes state | `vrrpStateChange`, with the interface, the VR ID and the state |
| a pool reaches 90% of its blocks | `poolNearlyFull`, with the pool name |
| ports are refused | `portsRefused` |
| a records transport connects or drops | `recordsTransportChange` |
| connection records are lost | `recordsLost` |
| a bundle's active members change | `bundleMembersChange` |
| an upgrade left the old dataplane running | `dataplaneNotCurrent` |
| the boot self-test failed | `selfTestFailed` |
| a `commit confirmed` nobody confirmed was reverted | `configReverted` |
| tuning is waiting for a reboot | `tuningBetweenPlans` |
| the configuration trail stopped checking out | `auditTrailDamaged` |
| a pool is left with no free block | `poolExhausted`, with the pool name (since 0.152.2) |
| a module's RX, temperature, voltage, bias or TX crosses a threshold, or comes back | `transceiverStateChange`, with the port and the level (since 0.152.2) |
| a module is inserted, removed or replaced in a cage | `entConfigChange`, the ENTITY-MIB's own notification |
| a BFD session goes down or comes back | `bfdSessDown`, `bfdSessUp` from the BFD-STD-MIB, with the session index and the diagnostic (since 0.152.3) |
| disk, memory or load cross their threshold | the standard net-snmp notifications |

A port going down and a BGP session going down were already standard notifications (`linkDown`/`linkUp` from the IF-MIB and `bgpBackwardTransition` from bgpd), and that is why they did not get a product notification of their own: they do not arrive twice. Login, commit and restart do **not** have notifications: those are in `show log`, which [goes to a syslog](/s/wiki-en/doc/sending-the-boxs-event-log-to-the-nocs-syslog-ZSBceClGhA) with `system` > `logging` and is followed live with `monitor log`.

**BFD session.** The notifications are the BFD-STD-MIB's own (RFC 7331): `bfdSessDown` (`1.3.6.1.2.1.222.0.2`) when the session goes down and `bfdSessUp` (`.0.1`) when it comes back. Each one carries `bfdSessDiag` with the session index — the same as in the `bfdSessTable` the box serves, so the NMS knows which row to query — and the diagnostic: `1` is the detection time expiring (the neighbor stopped answering), `3` is the neighbor signaling that it tore the session down. BFD still detects the failure in milliseconds and withdraws the routes immediately; it is the notification that arrives up to 10 seconds later, because it comes from the same watcher that records the failure in `show log` and that reads bfdd every 10 seconds. A session that went down and came back between two reads is not lost: both notifications arrive. Each session sends at most four notifications in five minutes; if it keeps flapping, the NMS receives the final state as soon as the window allows. `bfdNotificationsEnable` answers `true(1)` only while notifications are actually being sent — with at least one `snmp trap-host` configured — and `false(2)` with no destination.

The named notifications (`vrrpStateChange` and the rest) arrive as DISMAN-EVENT-MIB `mteTriggerFired`, with the name in the `mteHotTrigger` field, and sit under the same MIB number. The box checks each condition every 30 or 60 seconds, so the notification arrives up to a minute after the event — tuning and the trail, every five minutes.

# What is worth graphing

| Metric | Why |
|--------|-----|
| subscribers at 90% of their block (`prSubscribersNearFull`) | it is the early alarm; by the time it reaches 100% the customer has already called |
| refused port (`prPortRefusals`) | any increase is a subscriber unable to open a connection |
| pool occupancy (`prPoolUtilisation`) above 80% | the pool is running out of blocks to hand out |
| pool subscribers (`prPoolSubscribers`) close to `prPoolGuaranteed` | the pool is close to what it can guarantee |
| transport enabled and **not connected** (`prLogTransportConnected`) | connection records are going to the spill file |
| lost records (`prLogTransportDropped`, `prLogIpfixDropped`) going up | it is a hole in the retention log |
| `prSystemDataplaneCurrent` false | an upgrade waiting for a reboot |
| `prSessionsFit` close to zero | new sessions are going to be refused for lack of memory |
| the lowest `prWorkerBlocksFree` close to zero | one worker's slice is about to start refusing subscribers, with blocks free in the others |
| `prVrrpState` changing | there was a role switch in HA |
| `prBundleActiveMembers` less than `prBundleMembers` | the bundle is running on fewer legs than it has |
| `prRadiusRefused` going up | the BNG is sending accounting the box does not accept |
| packets not let through (`prPacketsDropped`) | a sudden increase is usually a configuration or route change; `prDropTable` says the reason |
| PPPoE sessions up (`prBngSessionsActive`) dropping all at once | an access link, the control plane, or RADIUS refusing the subscribers coming back |
| unanswered Access-Requests (`prBngRadiusAuthTimeouts`) going up | the RADIUS server, the path to it, or a different secret |
| `prBngRadiusState` at `failed` | the server is being skipped; with no server alive, nobody gets in |
| `prBngShaperDroppedBoxBuffers` rising | subscribers losing packets their plan had room for: the queues hold every buffer the box sets aside for them |

The same can be seen through the VTY, without an NMS:

```
show cgnat top                              who is closest to filling their block
show cgnat pool                             how many are near the end, by usage band
show cgnat drops                            what did not get through, and why
show cgnat memory                           how many sessions still fit in CGNAT memory
show interface utilization <name>           how much is going through the port, right now
```

`show interface utilization` samples the dataplane counters several times and shows the rate in bit/s of each port, receiving and transmitting, with a small bar chart of that run's samples. By default it is 5 samples every 2 seconds; `interval <seconds>` (0.1 to 60) and `count <n>` (1 to 120) change that, and the port name at the end limits it to a single one:

```
show interface utilization interval 1 count 30 enp2s0
```

Where the dataplane reports the link speed, the bars and the percentage are of that port's line rate. Where it does not — every virtual interface —, the bars are scaled by the run's highest sample, and the footer says so instead of making up a percentage. Ctrl-C ends the sampling before the end and shows what has already been measured. It is the answer to *"is the link full?"* without waiting for the NMS graph to close the interval — but it keeps no history between one run and another: history is the NMS's job.

# How to check

From the NMS itself, or from any machine that reaches the `listen-address`:

```sh
snmpget -v2c -c <community> <address> .1.3.6.1.2.1.123.1.1.1.0
snmpget -v3 -l authPriv -u nms -a SHA -A <passphrase> -x AES -X <passphrase> <address> .1.3.6.1.2.1.123.1.1.1.0
```


:::success
The agent answering the RFC 4008 timeouts confirms it is up; the Prisma MIB counters, under `.1.3.6.1.4.1.67033.1`, show CGNAT where someone is looking.

:::

If the agent answers nothing, first check whether `listen-address` is an address the NMS reaches, and then whether the dataplane is alive (`show version`): with the dataplane stopped, silence is a deliberate answer, not an SNMP failure.

# See also

* [Operations and troubleshooting](/s/wiki-en/doc/operations-and-troubleshooting-kql3GmIqmX) — the same numbers through the VTY
* [When a subscriber's block fills up](/s/wiki-en/doc/when-a-subscribers-block-fills-up-NvSSgpWda1) — what to do when `.4.0` and `.5.0` go up
* [Routing, SSH, users and SNMP](/s/wiki-en/doc/routing-ssh-users-and-snmp-jjxcPssV72) — the reference for the `snmp` commands
* [Timeouts and the RFC floors](/s/wiki-en/doc/timeouts-and-the-rfc-floors-HmiUW10Fkh) — the values RFC 4008 exposes
* [Management API (gRPC) — for integrators](/s/wiki-en/doc/management-api-grpc-for-integrators-I09RqhUqBn) — typed reads, telemetry and health check for an NMS
