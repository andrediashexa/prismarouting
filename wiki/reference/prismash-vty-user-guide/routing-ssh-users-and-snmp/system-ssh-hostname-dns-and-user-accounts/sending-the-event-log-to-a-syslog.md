# Sending the event log to a syslog

This page shows the `system` > `logging` commands, which send the box's event log to up to four syslog collectors. The full task, including how to check, is in [Sending the box's event log to the NOC's syslog](/s/wiki-en/doc/sending-the-boxs-event-log-to-the-nocs-syslog-ZSBceClGhA).


:::info
**In short:** `host <address>` inside `system` > `logging` sends the events (commits, restarts, links, BGP, BFD, logins...) to a syslog. It takes effect at `commit`. Over TCP, nothing is lost if the collector goes down. This is **not** the CGNAT export.

:::

# Example

```
configure
 system
  logging
   host 192.0.2.10
   host 192.0.2.11 protocol tcp severity warning
   exit
  exit
 commit
```


1. `host 192.0.2.10` sends everything, over UDP, to port 514.
2. `host 192.0.2.11 protocol tcp severity warning` sends, over TCP, only events of level `warning` or more severe.

What goes out is the same as `show log` shows: commits, restarts with their cause, links, modules, BGP and BFD sessions, pools without blocks, logins.

# The `host` options

| Option | Default | What it does |
|--------|---------|--------------|
| `port <n>` | 514 on UDP, 601 on TCP | the collector port |
| `protocol udp\|tcp` | `udp`   | UDP: one datagram per event. TCP: a stream, with octet-counting framing (RFC 6587) |
| `severity error\|warning\|notice\|info` | `info` (everything) | the minimum level sent: that one and the more severe ones |
| `source-address <address>` | the route's | the source address |
| `vrf <name>` | the default table | the VRF it goes out through; it must be a `vrf <name> table <n>` in the configuration |

* `no host <address>` stops sending to it.
* A second `host` with the same address replaces the first.
* The collector is an **address**, never a name: a box whose DNS went down is precisely the one that most needs to send its events.
* It takes effect at `commit`, restarting nothing.

# The format

Each event goes out in RFC 5424, facility `daemon`, with the event type (`LINK`, `BGP`, `COMMIT`...) in the MSGID and the fields as structured data:

```
<28>1 2026-10-07T00:01:01.250Z edge-1 prisma-routing - LINK [event@67033
source="dataplane" kind="link" subject="memif1/0" reason="link"] interface
memif1/0: link down, administratively up: the wire or the far end
```

# Nothing is lost if the TCP collector goes down

The sender is the box's event watcher, working from `events.log` itself, which serves as the queue. Each destination keeps track of how far it has sent, and what waited goes out when the collector comes back — without repeats —, even after restarting the watcher or the box.


:::warning
**Do not confuse this with the CGNAT export.** `nat` > `cgnat` > `logging syslog` sends the records of who used which public port, for court orders, and stays the same. They are two configurations and two separate streams — neither carries the other's lines — and they should go to different collectors.

:::

# How to know it worked

`show system logging` shows each destination and whether it is getting through:

```
192.0.2.10:514 udp  info and above
  sending
  sent 3 event(s) since the watcher started, the last at 2026-10-07 00:01:01
192.0.2.11:601 tcp  warning and above
  not reached: connection refused; tried again every 30 s
  sent 0 event(s) since the watcher started
```

# Next step

* [Management in its own VRF](/s/wiki-en/doc/management-in-its-own-vrf-yMAhsq0wSi)
