# PPPoE: sessions, history and log

Sessions, the history of who held each address, where the box accepts PPPoE, and the log. This page is part of [PPPoE configuration](/s/wiki/doc/pppoe-configuration-XpY0C0K81I).

## Sessions

| Command | What it shows or does |
|---------|-----------------------|
| `show pppoe sessions` | one line per session: the id, the user, the address, the limit (download/upload, `-` with no limit) and how long it has been up; a session still authenticating says `start` in place of the time. A session with IPv6 has below it an `ipv6` line with the WAN prefix and a `delegated` line with the delegated prefix |
| `show pppoe session <id>` | an entire session: the IPv6 prefixes, the CPE's MAC, the traffic and the limit. For each direction limited by a policer, how many packets it let through and how many it dropped. For each direction with a shaper, what is in the queue now, how many packets passed straight through and how many waited, how long they waited (average and maximum) and what was dropped: queue full, CoDel, or the box's buffers |
| `show pppoe summary` | whether the PPPoE control plane is running, how many sessions are active, starting and ending, each RADIUS server (with `failed` if the control plane marked it as down) and the configuration summary |
| `clear pppoe session <id>` | ends a session; the id is the one in the first column of `show pppoe sessions`, the same `Acct-Session-Id` RADIUS received |
| `clear pppoe session user <name>` | ends a user's sessions |
| `clear pppoe session address <A.B.C.D>` | ends the session that has that inside address, found in `show pppoe sessions` |
| `clear pppoe session all` | ends all              |

An ended session sends PADT to the CPE and Accounting-Stop to RADIUS; the CPE dials again. The interfaces the dataplane creates for the sessions never go into the configuration: they are subscribers dialing, not something someone configured.

All of this is also in the management API (gRPC), with typed fields: the sessions, a session with its policers, the summary with the history and refusal counters, the history and chain verification, and `clear` by id, user, address or all. The `pppoe` and `aaa` blocks are read and written as fields by `GetConfig` and `SetConfig`; secrets never come back on a read.

## Who had the address: the session history

With PPPoE, the subscriber's inside address is handed out at dial time, first come first served. The CGNAT record (the block log, or the formula) says which **inside address** was behind a public IP and a port; to know **which subscriber** had that address at that instant, the box keeps its own session history. It is written by the control plane at the start and end of each session, whether or not any RADIUS server answers, in `/var/log/prisma-routing/pppoe-sessions.log`, next to the configuration trail: it only grows, each line goes to disk before the session proceeds, and each one carries a hash chained to the previous one. On a session with IPv6, the start line carries the WAN prefix, and the delegated prefix goes on its own line at the moment it is delegated, repeated at the end of the session.

| Command | What it shows |
|---------|---------------|
| `show pppoe history address <A.B.C.D> at <time>` | the session that had that inside address at that instant: the user, from when to when, the session id, the MAC and the access interface |
| `show pppoe history address <IPv6 address> at <time>` | the session whose WAN prefix contains that address, or whose delegated prefix contained it at that instant: the delegated one counts from the time it was delegated, not from the start of the session |
| `show pppoe history user <name>` | a user's sessions |
| `show pppoe history session <id>` | one session, by its id |
| `show pppoe history since <time>` | the sessions that were up from that time onward |
| `show pppoe history last <n>` | only the last `n` sessions; also after a filter (`user`, `address`, `since`) |
| `show pppoe history verify` | checks the hash chain and gives the first line that does not match |
| `show cgnat translation <public> <port> at <time>` | on a deterministic pool, both steps at once: the inside address by the formula and the session that had it at that instant |

The time is the one from `show log`: an ISO time with `Z` (the block log's, copied as is), without a time zone (the box's), or `30m`, `2d` back. The times the history shows are always UTC, like those of the block log.

```
prisma> show pppoe history address 100.64.0.11 at 2026-10-13T02:51:00Z
maria.souza held 100.64.0.11
  from 2026-10-13T02:49:02.789Z  to still held
  session 7f3a0c1e00000005  mac 02:aa:00:00:00:05  on enp2s0.100
```

On a **dynamic** pool, the block belongs to whoever has it now: `show cgnat translation` answers only for now and refuses `at`. For a past instant, the `BLOCK-ALLOC` line of the block log whose range contains the port gives the inside address and the time, and `show pppoe history address <address> at <time>` gives the subscriber.

`show pppoe summary` has the `session trail` line: how many lines were written and, in capitals, how many could **not** be (volume full, for example) - each one is a session the box cannot answer for.


:::warning
A chain that checks out proves the file was not edited, not that it is the same file. That is why the box sends the head of the chain off the box: every hour while the history grows, when the event watcher starts, and the last line of each month when the file is rotated, it records a `trail` event with the `seq` and the `sha256` — and the event log goes to the syslog collectors configured in `system` > `logging` and to the API's `WatchEvents`. To check, compare the `head seq` and the `sha256` from `show pppoe history verify` with the last `trail` event the collector received (`show log kind trail` shows the box's own copy). Without a syslog collector configured, that copy does not leave the box. The box never deletes the history: once a month the file becomes `pppoe-sessions.log.<YYYY-MM>`, and the months beyond the retention period can be archived or removed by you.

:::

## Where the box accepts PPPoE

**Only on the access interfaces.** A PADI, or any PPPoE frame, that arrives on an interface that is not in the `pppoe` block — the uplink, a CGNAT `inside` port — is dropped in the dataplane and counted; no one answers. Before this, a CPE on the wrong side of the box received PADO and could open a session.

**A MAC belongs to the port where its session is.** If the same MAC appears on two access interfaces (a cloned CPE, or two OLTs with the same address), the box **keeps the session that already exists** and refuses, counting them, the discovery and control from that MAC coming from the other port while the session is alive. As soon as the subscriber disconnects there (their PADT), or 60 s after the session's last sign of life (the same time the control plane would take to declare it dead), the other port can dial. Without this, both sessions existed together and each control frame went to the port that had spoken last: one subscriber received the control of the other's session.

```
prisma> show pppoe summary
```

What was refused is in the dataplane's `show bpa pppoe-access`, in two lines — `discovery` and `session` — with how many frames passed, how many arrived on an interface that is not an access one (`not-access`) and how many carried a MAC that belongs to another port (`held`).


:::info
Two **different** subscribers with the same MAC on two ports are not served at the same time: the dataplane identifies the session by the MAC and the session number, without the port. The first one stays; the second waits.

:::

## The log: `show log`

Each start and each stop of the PPPoE control plane goes into the box's log with the reason, as does each RADIUS server the control plane marks as down, and back up:

```
prisma> show log kind start
prisma> show log kind exit
prisma> show log kind radius
```

| Event | Example |
|-------|---------|
| start requested by a commit | `the PPPoE control plane (prisma-bng) started again: PPPoE's configuration committed by ana` |
| exit due to failure, with the code or signal | `the PPPoE control plane (prisma-bng) exited with code 1: accel-pppd was killed by signal 9 (KILL)` |
| the start that came after it, with no one asking | `the PPPoE control plane (prisma-bng) started again, by its restart policy, after it exited: ...` |
| requested stop (commit, upgrade, `no pppoe`) | `the PPPoE control plane (prisma-bng) stopped: stopped (SIGTERM): ...` |
| restart in an upgrade that rewrites the files | `... started again: PPPoE's files from an older release (format 6) written again in format 7` |
| RADIUS server down, and back | `RADIUS server 192.0.2.10 failed: it did not answer, ...` / `RADIUS server 192.0.2.10 is active again: ...` |

A start at `warning` level is one nobody asked for: that is the one worth investigating.

# See also

* [PPPoE configuration](/s/wiki/doc/pppoe-configuration-XpY0C0K81I) — the page that brings this subject together
