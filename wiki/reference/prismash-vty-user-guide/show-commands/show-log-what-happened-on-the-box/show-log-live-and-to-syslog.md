# show log: live and to syslog

This page shows how to follow the event log live and how to send it to the NOC's syslog. Use it during maintenance or to gather the events of all your boxes in one place.


:::info
**In short:** `monitor log` shows each event as it is written, until Ctrl-C, with the same filters as `show log`. `system` > `logging` sends the log to up to four syslog collectors. This is **not** the CGNAT record export.

:::

# Following live: `monitor log`

```
prisma> monitor log
prisma> monitor log severity warning
prisma> monitor log kind bgp last 5
```

* `monitor log` shows the log as it is written, one line per event, until Ctrl-C.
* `severity warning` follows only the warnings and anything more severe.
* `kind bgp last 5` shows the last 5 BGP events and keeps following the new ones.

| Option | What it does |
|--------|--------------|
| `severity`, `source`, `kind` | Choose what is followed |
| `last`, `since` | Choose what is shown first. With neither of the two, it starts now |
| `seconds <n>` | Stops by itself after that long |

An event that arrives after its own time appears when it arrives, with its own time. Examples: the dataplane start, which the host records when it sees it; a login, with the wtmp time.

# Sending to a syslog: `system` > `logging`

The log goes to up to four syslog collectors (RFC 5424, UDP or TCP), each with its own minimum level.

* The watcher itself does the sending, from `events.log`, which works as a queue.
* A TCP collector that went down receives what was waiting when it comes back, with nothing lost and nothing repeated.
* `show system logging` shows each destination and whether the watcher is managing to deliver.

The configuration is in [Routing, SSH, users and SNMP](/s/wiki-en/doc/routing-ssh-users-and-snmp-jjxcPssV72), and the step by step is in [Sending the box's event log to the NOC's syslog](/s/wiki-en/doc/sending-the-boxs-event-log-to-the-nocs-syslog-ZSBceClGhA).


:::warning
**This is not the CGNAT record export** (`nat` > `cgnat` > `logging`), which is the record of who used which public port, for court orders. They are two configurations and two separate flows, and they should go to different collectors.

:::

# `show logging` is something else

`show logging` is still FRR's: the log configuration of each routing daemon. It does not show what happened; that is `show log`.

# See also

* [show log: what happened on the box](/s/wiki-en/doc/show-log-what-happened-on-the-box-zpcJagMlJX) — the options and the event kinds
