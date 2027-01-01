# show log: what happened on the box

This page shows how to read the box's event history with `show log`. Use it when you want to know who changed what, why something restarted, or when a port or session went down. It is part of [show commands](/s/wiki-en/doc/show-commands-3WvebaLZkm).


:::info
**In short:** `show log` is a single record for the whole box, written by whoever acts (the VTY, the API, the host). With no options, it shows the last 50 events, newest last. You can filter by time (`since`, `last`), severity (`severity`), source (`source`) and kind (`kind`).

:::

# What the record is

* It is written by whoever acts (the VTY, the API, the host), and never copied from the system journal.
* That is why the routine lines that fill the journal (`door: uid 1000: hostname -> 0` every 2 s, the `commit confirmed` timer that has nothing to do) do not appear here.
* It lives in `/var/log/prisma-routing/events.log`, on the records volume. It survives reboot and upgrade.
* Its size is limited: two 256 KiB files, and the oldest one goes.

# Examples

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

* `show log` brings the last 50.
* `last 20` brings the last 20; `since 2h` brings everything from the last two hours.
* `severity warning` shows the warnings and anything more severe.
* `source dataplane` shows only what the dataplane saw.
* `since 1d source vty | match rollback` finds the rollbacks made through the VTY in the last day.
* `kind bgp` and `kind link` show only that kind of event.

# The options

| Option | Values | What it does |
|--------|--------|--------------|
| `last <n>` | a number | The last n events. Without `last` or `since`, the last 50 |
| `since <time>` | `30m`, `1h`, `2d`, `1w` or an ISO date (`2026-10-05`, `2026-10-05T14:00`) | The events since then. A date without a time zone uses the box's time zone |
| `severity <level>` | `error`, `warning`, `notice` or `info` | That level and the more severe ones |
| `source <source>` | `vty`, `api`, `host`, `dataplane` or `routing` | Who saw the event |
| `kind <kind>` | see the table below | What the event is |

`source` and `severity` select whole events.

## The kinds (`kind`)

| Group | Kinds |
|-------|-------|
| Configuration and system | `commit`, `rollback`, `confirm`, `confirm-expired`, `asked`, `start`, `boot`, `upgraded` |
| What the box sees happen (since 0.152.0) | `link`, `transceiver`, `bgp`, `bfd`, `pool`, `collector`, `login`, `settings`, `gave-up` |
| With PPPoE | `exit` (the PPPoE control plane stopped, with the reason), `radius` (a RADIUS server down, and back), `trail` (the head of the PPPoE session trail, sent off the box) |

Other pages also mention `show log kind dhcp`, `show log kind pppoe-client` and `show log kind flowspec`.

## Long events

An event wider than the console wraps, with the continuation indented, like every line the VTY prints. The first line carries the time, the level, the source and the start of the sentence, and that is the line `| match` uses to find the event.

# Map of the pages

| Page | What it answers |
|------|-----------------|
| [show log: actions and restarts](/s/wiki-en/doc/show-log-actions-and-restarts-Eh5ykkN5DA) | Commits, rollbacks, upgrades and restarts, and how the box records the cause of each start |
| [show log: what the box sees happen](/s/wiki-en/doc/show-log-what-the-box-sees-happen-cPxeFsUGeT) | Links, modules, BGP and BFD sessions, pools, collectors, logins and what was already wrong at boot |
| [show log: live and to syslog](/s/wiki-en/doc/show-log-live-and-to-syslog-TA3nhz9QHt) | How to follow the log with `monitor log` and send it to a syslog |

# See also

* [show commands](/s/wiki-en/doc/show-commands-3WvebaLZkm) — the page that brings this subject together
