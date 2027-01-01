# Event log: what goes into the record

This page explains what the box's event record keeps, how much fits in it and how to read each line.

# Who writes it and how much fits

The record is written by whoever acts (the VTY, the API, the host's scripts) and by a **watcher** on the host. The watcher reads the box's state every few seconds and records what changed since the previous reading.

* Nothing is copied from the journal or from FRR's logs. The routine that fills the journal does not show up here.
* The record lives on the box's log volume and survives reboots and upgrades.
* Its size is bounded: two files of 256 KiB, about 3000 events. When it fills up, the oldest goes.

Each event has the time, a **severity**, a **source**, a **kind** and a sentence. When it is known, it also says who did it and from where.

# Severity: how serious it is

| Severity | When |
|----------|------|
| `error`  | a module alarm, the box giving up on the dataplane |
| `warning` | something that needs attention: a link down, a BGP session leaving Established, a start nobody asked for, a login with a wrong password |
| `notice` | a normal change: a commit, a link back up, a session up, a login |
| `info`   | routine: a logout, the head of the PPPoE session trail |

# Source: who saw it

| Source (`source`) | Who saw it |
|-----------------|------------|
| `vty`           | a VTY session |
| `api`           | the management API |
| `host`          | the host: the boot, logins, the cards Linux holds, the box giving up on the dataplane, the PPPoE control plane |
| `dataplane`     | the dataplane's ports, their modules, the pools, the CGNAT log export |
| `routing`       | FRR: BGP and BFD sessions |

The **dataplane** is the part of the box that forwards the packets. **FRR** is the routing software (BGP, OSPF, BFD).

# Kind: what happened

| Kind (`kind`) | What it is |
|-------------|------------|
| `commit`, `rollback`, `confirm`, `confirm-expired` | the configuration changed, went back, was confirmed, or a `commit confirmed` expired and was undone |
| `asked`     | a restart, upgrade, reboot or shutdown asked for, and by whom |
| `start`, `boot`, `upgraded` | the dataplane, routing or the PPPoE control plane started, **with the cause**; the box came up; an upgrade finished |
| `settings`  | the SNMP, API or `system` > `logging` settings applied or refused by a commit |
| `link`      | a port's link went down or came back, administrative or not; or went down and came back between two readings, with how many times |
| `transceiver` | a module inserted, removed, swapped; RX or temperature past a warning or an alarm, and back |
| `bgp`, `bfd` | a session up, or down with FRR's reason or bfdd's diagnostic |
| `pool`      | a CGNAT pool with no free block, and with a free block again |
| `collector` | the CGNAT records export lost or reached its collector |
| `login`     | a login, a logout, a login with a wrong password |
| `gave-up`   | the box gave up on the dataplane, or a `system dataplane restart` did not finish |
| `exit`, `radius`, `trail` | with PPPoE: the control plane stopped, a RADIUS server failed or came back, the head of the session trail |

# Two rules against noise


1. **Something that keeps going down and coming back** is reported four times in 5 minutes. From then on, it gets one line per 5-minute window, with the count.
2. **What was already wrong when the watcher started** (a port enabled with no link, a module past its warning, a configured session that did not come up) is reported once per boot, in the present tense, starting with `standing at start:`.

# Next step

[Event log: reading it on the box](/s/wiki-en/doc/event-log-reading-it-on-the-box-IgSGbAQQZs)
