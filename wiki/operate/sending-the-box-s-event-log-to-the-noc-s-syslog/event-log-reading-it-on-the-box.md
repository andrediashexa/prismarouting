# Event log: reading it on the box

This page shows how to read the event record at the VTY, with filters, and how to follow it live. Any account can read it.

# Reading what already happened: `show log`

With no filter, the command shows the last 50 events, newest last:

```
prisma> show log
prisma> show log last 20
prisma> show log since 2h
prisma> show log severity warning
prisma> show log source routing
prisma> show log kind bgp since 1d
prisma> show log since 1d source vty | match rollback
```

| Filter | What it does |
|--------|--------------|
| `last <n>` | the last n events |
| `since` | since when. Takes `45s`, `30m`, `1h`, `2d`, `1w` or an ISO date (`2026-10-05`, `2026-10-05T14:00`) |
| `severity` | that level and the more severe ones |
| `source` | one source only (`vty`, `api`, `host`, `dataplane`, `routing`) |
| `kind` | one event kind only (`bgp`, `link`, `login`...) |

Filters combine. The time is printed in the box's time zone.

A line wider than the console folds, with the continuation indented. The first line carries the time, the severity, the source and the start of the sentence.

# Following it live: `monitor log`

Use `monitor log`, with the same filters. It keeps going until you press Ctrl-C:

```
prisma> monitor log
prisma> monitor log severity warning
prisma> monitor log kind link last 5
prisma> monitor log source routing seconds 300
```

* `severity`, `source` and `kind` pick what is followed.
* `last` and `since` pick what is shown first. With neither, it starts now.
* `seconds <n>` stops on its own after n seconds.


:::info
`**show logging**`**, without** `**log**`**, is something else:** it shows the logging configuration of each FRR daemon.

:::

# Next step

[Event log: sending it to the NOC's syslog](/s/wiki-en/doc/event-log-sending-it-to-the-nocs-syslog-boRlGpzDRs)
