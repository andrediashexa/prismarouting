# show log: what happened on the box

How to read the box's event history. This page is part of [show commands](/s/wiki/doc/show-commands-3WvebaLZkm).

## What happened on the box: `show log`

A single record, for the whole box, written by whoever acts — the VTY, the API, the host — and never copied from the journal. That is why the routine lines that fill the journal (`door: uid 1000: hostname -> 0` every 2 s, the `commit confirmed` timer that has nothing to do) do not appear here. It lives in `/var/log/prisma-routing/events.log`, on the records volume: it survives reboot and upgrade, and has a limited size (two 256 KiB files, the oldest goes).

```
prisma> show log
prisma> show log last 20
prisma> show log since 2h
prisma> show log since 2026-10-05
prisma> show log severity warning
prisma> show log source dataplane
prisma> show log since 1d source vty | match rollback
prisma> show log kind bgp
prisma> show log kind link since 1h
```

Without `last` or `since`, the last 50. `since` accepts `30m`, `1h`, `2d`, `1w` or an ISO date (`2026-10-05`, `2026-10-05T14:00`; without a time zone it is the box's time zone). `severity` is `error`, `warning`, `notice` or `info` and shows that level and the more severe ones. `source` is `vty`, `api`, `host`, `dataplane` or `routing` — who saw it. `kind` is what the event is: `commit`, `rollback`, `confirm`, `confirm-expired`, `asked`, `start`, `boot`, `upgraded`, and, since 0.152.0, `link`, `transceiver`, `bgp`, `bfd`, `pool`, `collector`, `login`, `settings` and `gave-up`; with PPPoE, `exit` (the PPPoE control plane stopped, with the reason) and `radius` (a RADIUS server down, and back) and `trail` (the head of the PPPoE session trail, sent off the box). An event wider than the console wraps, with the continuation indented, like every line the VTY prints: the first line carries the time, the level, the source and the start of the sentence, and that is how `| match` finds the event. `source` and `severity` select whole events.

What it records today:

| Event | Example |
|-------|---------|
| commit, with comment and confirmation window | `configuration committed: first pool (by ana, from ssh 192.0.2.7)` |
| rollback applied | `rollback to revision 1 committed (by ana, from ssh 192.0.2.7)` |
| `commit confirmed` confirmed or expired | `a commit confirmed 1 was not confirmed in time: the configuration before it was put back (from the box)` |
| requested restart, upgrade, reboot and shutdown | `system dataplane restart asked (by ana, from ssh 192.0.2.7)` |
| upgrade completed | `upgraded from 0.151.13 to 0.151.14 (from the box)` |
| the boot | `the box booted; the reason recorded: system reboot by ana` |
| each dataplane and routing start, **with the cause** | `the dataplane started again: system dataplane restart asked by ana from ssh 192.0.2.7` |

**The cause of a restart is recorded before the restart.** Whoever asks (`system dataplane restart`, `system upgrade`, `system reboot`, via the VTY or the API) writes the request first; when the box sees the dataplane or routing up again, it looks for the most recent request before that start. With no request, and far from boot, the start comes out as `unexpected`, at `warning` level: **no one asked**, and that is what is worth investigating (`/var/log/prisma-routing/why-the-dataplane-stopped` usually says the rest). A box that has just arrived at 0.151.14 does not know the cause of the starts before it, and does not make one up.

**What the box sees happen (since 0.152.0).** A watcher on the host (`prisma-routing-events-watch.service`) reads the state of the box itself every 10 s and records what changed since the previous reading — never a log line:

| Type (`kind`) | Example |
|-------------|---------|
| `link`: a port's link, saying whether it was not administrative and how many sub-interfaces went down with it | `interface memif1/0: link down, administratively up: the wire or the far end; its 1 sub-interface(s) with it` |
| `link`: `shutdown` on a port or sub-interface | `sub-interface memif1/0.100 is administratively down: shut down by configuration` |
| `transceiver`: module inserted, removed, replaced; RX or temperature beyond a threshold, and back | `memif1/0: rx power -19.00 dBm, below its low warning (-18.01 dBm)` |
| `bgp`: session Established, or leaving it with FRR's reason | `BGP session with 10.9.0.2 (AS 65001) left Established: BGP Notification received: Cease/Administrative Shutdown ('maintenance window')` |
| `bfd`: session up or down, with bfdd's diagnostic | `BFD session with 10.9.0.2 (on veth-a) down: control detection time expired` |
| `pool`: CGNAT pool out of blocks (once, while it keeps refusing), and with free blocks again | `CGNAT pool small ran out of blocks: 1 request(s) for a block refused since the last reading, 4 of 4 blocks in use` |
| `collector`: the CGNAT log export lost or reached the collector | `the CGNAT log export (syslog) lost its collector 198.51.100.3:601: connecting` |
| `login`: login (by whom, from where, on the VTY or in a shell), logout, login with wrong password | `failed login as noc (from ssh 127.0.0.1)` |
| `settings`: SNMP and API settings applied or refused by a commit | `the SNMP settings were refused: ...` |
| `gave-up`: the dataplane abandoned, the cards given back to Linux, or a `system dataplane restart` that did not finish | `system dataplane restart did not finish: the saved configuration did not load in 180 s` |
| `start` and `exit` of the PPPoE control plane (`component` `bng`): each start with the cause, each exit with the code or signal | `the PPPoE control plane (prisma-bng) exited with code 1: accel-pppd was killed by signal 9 (KILL)` |
| `radius`: a RADIUS server the PPPoE control plane marked as down, and back | `RADIUS server 192.0.2.10 failed: it did not answer, and accel-ppp uses the others for its dead-time` |

A port that keeps going down and coming back does not fill the log: four changes in 5 minutes come out one by one; from then on they are counted, and one line comes out per 5-minute window — `interface X flapped 37 times in 5 min, not each recorded; it is now link up`. A burst of wrong passwords from the same address, likewise. In the first minute after the dataplane or FRR starts, none of this is compared: the restart is already an event, and the ports coming back are the restart. Logins come from `/var/log/wtmp` and `/var/log/btmp`, the records sshd and login(1) already write; the cards Linux holds (the management one, a spare port) are watched too - their link and their module, when there is one - and appear as `interface <card> (held by Linux)`, source `host`.

**What was already wrong when the watcher started (since 0.152.2).** The watcher records changes, so a condition that already existed when it came up was never stated — that was the case of a port with RX below the warning before the watcher ran for the first time. Now the first reading of each boot also says what **is** wrong, once, in the present tense: a port that is up with no link, a module beyond a warning or alarm, a configured BGP or BFD session that is not up, a pool with no blocks refusing, a CGNAT export collector not reached.

```
2026-10-07 00:04:12  warning  dataplane  standing at start: enp1s0: rx power
    -14.79 dBm, below its low warning (-13.00 dBm)
```

Restarting the watcher in the same boot repeats nothing (the state file keeps what has already been said); the next boot says whatever is wrong then. What is fine is not announced. A BGP session only enters after FRR has been up for 3 minutes, so as not to call a problem a session that is still coming up.

**Following live:** `**monitor log**`**.** The log as it is written, one line per event, until Ctrl-C, with the same filters as `show log`:

```
prisma> monitor log
prisma> monitor log severity warning
prisma> monitor log kind bgp last 5
```

`severity`, `source` and `kind` choose what is followed; `last` and `since` what is shown beforehand. With neither of the two, it starts now. `seconds <n>` stops by itself after that long. An event that arrives after its own time — the dataplane start, which the host records when it sees it; a login, with the wtmp time — appears when it arrives, with its time.

**Sending to a syslog:** `**system**` **>** `**logging**`**.** The log goes to up to four syslog collectors (RFC 5424, UDP or TCP), each with its minimum level; what sends is the watcher itself, from `events.log`, which serves as a queue: a TCP collector that went down receives what waited when it comes back, without losing and without repeating. See the configuration in [Routing, SSH, users and SNMP](/s/wiki-en/doc/routing-ssh-users-and-snmp-jjxcPssV72) and the step by step in [Sending the box's event log to the NOC's syslog](/s/wiki-en/doc/sending-the-boxs-event-log-to-the-nocs-syslog-ZSBceClGhA). **It is not the CGNAT record export** (`nat` > `cgnat` > `logging`), which is the record of who used which public port, for court orders: they are two configurations and two separate flows, and should go to different collectors.

`show logging` is still FRR's: the log configuration of each routing daemon.

# See also

* [show commands](/s/wiki/doc/show-commands-3WvebaLZkm) — the page that brings this subject together
