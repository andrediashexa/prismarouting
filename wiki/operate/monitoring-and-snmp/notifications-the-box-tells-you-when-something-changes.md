# Notifications: the box tells you when something changes

This page shows how to make the box notify the NMS when something changes, without waiting for the next query, and lists the notifications it sends.


:::info
**In short:** configure one `snmp trap-host` per destination. The box sends **traps** (unacknowledged) or **informs** (acknowledged and resent). Named notifications arrive up to a minute after the event; login, commit and restart go to the log, not to notifications.

:::

# Configuring the destinations

From version 0.143.3 on, the box **notifies** the NMS when something changes, for each configured destination.


1. Add one destination per line:

   ```
   configure
    snmp trap-host 10.0.0.9 community <community>
    snmp trap-host 10.0.0.10 community <community> inform
    commit
    exit
   ```
2. Choose the type. Each destination receives a **trap**, unless it says `inform`. An inform is acknowledged by the receiver and resent until it is.

* The destination's community is treated as a password: `show running-config` shows `<set, not shown>`.
* `no snmp trap-host <address>` stops sending to it.

# The notifications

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

## What has no notification of its own

* **A port going down and a BGP session going down** were already standard notifications (`linkDown`/`linkUp` from the IF-MIB and `bgpBackwardTransition` from bgpd). That is why they did not get a product notification of their own: they do not arrive twice.
* **Login, commit and restart** have no notification. They are in `show log`, which [goes to a syslog](/s/wiki-en/doc/sending-the-boxs-event-log-to-the-nocs-syslog-ZSBceClGhA) with `system` > `logging` and is followed live with `monitor log`.

## How long a notification takes

The named notifications (`vrrpStateChange` and the rest) arrive as DISMAN-EVENT-MIB `mteTriggerFired`, with the name in the `mteHotTrigger` field, and sit under the same MIB number. The box checks each condition every 30 or 60 seconds, so the notification arrives **up to a minute** after the event. Tuning and the trail are checked every five minutes.

# BFD session

**BFD** is a protocol that detects within milliseconds whether a neighbor stopped answering. The notifications are the BFD-STD-MIB's own (RFC 7331):

* `bfdSessDown` (`1.3.6.1.2.1.222.0.2`) when the session goes down;
* `bfdSessUp` (`.0.1`) when it comes back.

Each one carries `bfdSessDiag` with the session index (the same as in the `bfdSessTable` the box serves, so the NMS knows which row to query) and the diagnostic:

| Diagnostic | Meaning |
|------------|---------|
| `1`        | the detection time expired: the neighbor stopped answering |
| `3`        | the neighbor signaled that it tore the session down |

Behavior you should know:

* BFD still detects the failure in milliseconds and withdraws the routes immediately. It is the **notification** that arrives up to 10 seconds later, because it comes from the same watcher that records the failure in `show log` and that reads bfdd every 10 seconds.
* A session that went down and came back between two reads is not lost: both notifications arrive.
* Each session sends at most four notifications in five minutes. If it keeps flapping, the NMS receives the final state as soon as the window allows.
* `bfdNotificationsEnable` answers `true(1)` only while notifications are actually being sent (with at least one `snmp trap-host` configured), and `false(2)` with no destination.

# How to know it worked

Bring a test dataplane port down and back up: the NMS trap receiver should get `linkDown` and then `linkUp`.

# Next step

[What is worth graphing](/s/wiki-en/doc/what-is-worth-graphing-P1qV2asunR)
