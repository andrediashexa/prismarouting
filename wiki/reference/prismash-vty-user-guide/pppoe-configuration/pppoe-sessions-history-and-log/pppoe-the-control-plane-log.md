# PPPoE: the control plane log

This page shows how to read, in `show log`, when the PPPoE control plane started, stopped or lost a RADIUS server. Use it when all sessions dropped at once and you want to know why.


:::info
**In short:** each start and stop goes into the log with the reason. A start at `warning` level is one nobody asked for: that is the one worth investigating.

:::

# The commands

```
prisma> show log kind start
prisma> show log kind exit
prisma> show log kind radius
```

| Command | What it shows |
|---------|---------------|
| `show log kind start` | The PPPoE control plane starts, with the reason. |
| `show log kind exit` | The exits and stops, with the code, the signal or who asked. |
| `show log kind radius` | Each RADIUS server the control plane marked as down, and its return. |

# How to read each event

| Event | Example |
|-------|---------|
| Start requested by a commit | `the PPPoE control plane (prisma-bng) started again: PPPoE's configuration committed by ana` |
| Exit due to failure, with the code or signal | `the PPPoE control plane (prisma-bng) exited with code 1: accel-pppd was killed by signal 9 (KILL)` |
| The start that came after it, with no one asking | `the PPPoE control plane (prisma-bng) started again, by its restart policy, after it exited: ...` |
| Requested stop (commit, upgrade, `no pppoe`) | `the PPPoE control plane (prisma-bng) stopped: stopped (SIGTERM): ...` |
| Restart in an upgrade that rewrites the files | `... started again: PPPoE's files from an older release (format 6) written again in format 7` |
| RADIUS server down, and back | `RADIUS server 192.0.2.10 failed: it did not answer, ...` / `RADIUS server 192.0.2.10 is active again: ...` |


:::warning
A start at `warning` level is one nobody asked for. Start your investigation there.

:::

# See also

* [PPPoE: sessions, history and log](/s/wiki-en/doc/pppoe-sessions-history-and-log-gfWeSrEExf) — the page that brings this subject together
* [PPPoE: RADIUS servers (aaa > radius)](/s/wiki-en/doc/pppoe-radius-servers-aaa-radius-ciijuQZr3S) — how a server is marked as down
