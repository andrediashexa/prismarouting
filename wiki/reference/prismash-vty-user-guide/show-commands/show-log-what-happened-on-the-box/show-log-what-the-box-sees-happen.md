# show log: what the box sees happen

This page shows the events the box itself observes: links, modules, sessions, pools, collectors and logins. Use it to find out when a port went down, when a BGP session left, or when a pool ran out of blocks.


:::info
**In short:** since 0.152.0, a watcher on the host reads the box's state every 10 s and records what changed since the previous reading. Since 0.152.2, the first reading of each boot also says what **is already** wrong.

:::

# How the watcher works

A watcher on the host (`prisma-routing-events-watch.service`) reads the state of the box itself every 10 s and records what changed since the previous reading. It never copies a log line.

Example query:

```
prisma> show log kind link since 1h
```

It shows the link changes in the last hour.

# The event kinds

| Kind (`kind`) | Example |
|-------------|---------|
| `link`: a port's link, saying whether it was not administrative and how many sub-interfaces went down with it | `interface memif1/0: link down, administratively up: the wire or the far end; its 1 sub-interface(s) with it` |
| `link`: `shutdown` on a port or sub-interface | `sub-interface memif1/0.100 is administratively down: shut down by configuration` |
| `transceiver`: module inserted, removed, replaced; RX or temperature beyond a threshold, and back | `memif1/0: rx power -19.00 dBm, below its low warning (-18.01 dBm)` |
| `bgp`: session Established, or leaving it with FRR's reason | `BGP session with 10.9.0.2 (AS 65001) left Established: BGP Notification received: Cease/Administrative Shutdown ('maintenance window')` |
| `bfd`: session up or down, with bfdd's diagnostic | `BFD session with 10.9.0.2 (on veth-a) down: control detection time expired` |
| `pool`: CGNAT pool out of blocks (once, while it keeps refusing), and with free blocks again | `CGNAT pool small ran out of blocks: 1 request(s) for a block refused since the last reading, 4 of 4 blocks in use` |
| `collector`: the CGNAT log export lost or reached the collector | `the CGNAT log export (syslog) lost its collector 198.51.100.3:601: connecting` |
| `login`: login (by whom, from where, on the VTY or in a shell), logout, login with a wrong password | `failed login as noc (from ssh 127.0.0.1)` |
| `settings`: the SNMP and API settings applied or refused by a commit | `the SNMP settings were refused: ...` |
| `gave-up`: the dataplane abandoned, the cards given back to Linux, or a `system dataplane restart` that did not finish | `system dataplane restart did not finish: the saved configuration did not load in 180 s` |
| `start` and `exit` of the PPPoE control plane (`component` `bng`): each start with the cause, each exit with the code or the signal | `the PPPoE control plane (prisma-bng) exited with code 1: accel-pppd was killed by signal 9 (KILL)` |
| `radius`: a RADIUS server that the PPPoE control plane marked as down, and back | `RADIUS server 192.0.2.10 failed: it did not answer, and accel-ppp uses the others for its dead-time` |

**How to read a** `**link**` **event:** `link down, administratively up` means the configuration is up and the problem is the cable or the far end. `administratively down` means someone ran `shutdown`.

# What does not fill the record

* **A port that keeps going down and coming back:** four changes in 5 minutes come out one by one. From then on they are counted, and one line comes out per 5-minute window: `interface X flapped 37 times in 5 min, not each recorded; it is now link up`.
* **A burst of wrong passwords** from the same address: the same.
* **Right after a start:** in the first minute after the dataplane or FRR starts, none of this is compared. The restart is already an event, and the ports coming back are the restart.

# Where some events come from

* Logins come from `/var/log/wtmp` and `/var/log/btmp`, the records that sshd and login(1) already write.
* The cards that stay with Linux (the management one, a spare port) are watched too: their link and their module, when there is one. They appear as `interface <card> (held by Linux)`, source `host`.

# What was already wrong at boot

Since 0.152.2. The watcher records changes, so a condition that already existed when it came up was never stated. That was the case of a port with RX below the warning before the watcher ran for the first time.

Now the first reading of each boot also says what **is** wrong, once, in the present tense:

* a port that is up with no link;
* a module beyond a warning or alarm;
* a configured BGP or BFD session that is not up;
* a pool with no blocks, refusing;
* a CGNAT export collector not reached.

```
2026-10-07 00:04:12  warning  dataplane  standing at start: enp1s0: rx power
    -14.79 dBm, below its low warning (-13.00 dBm)
```

How to read it: `standing at start` marks a condition that already existed when the watcher started.

* Restarting the watcher in the same boot repeats nothing: the state file keeps what has already been said. The next boot says whatever is wrong then.
* What is fine is not announced.
* A BGP session only enters after FRR has been up for 3 minutes, so a session that is still coming up is not called a problem.

# Next step

* [show log: live and to syslog](/s/wiki-en/doc/show-log-live-and-to-syslog-TA3nhz9QHt) — follow the log and send it off the box
