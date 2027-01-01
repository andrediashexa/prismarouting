# PPPoE: who had this address (session history)

This page answers the question of a court order or an abuse report: **which subscriber** used an address at an instant in the past. It is for those who handle these requests or investigate an incident.


:::info
**In short:** the CGNAT record says which inside address was behind a public IP and a port. The PPPoE session history says which subscriber had that inside address at that time. Together, the two give the answer.

:::

# Why there is a history

With PPPoE, the subscriber's inside address is handed out at dial time, first come first served. Tomorrow the same address may belong to someone else. That is why the box keeps its own session history:

* it is written by the control plane at the start and end of each session, whether or not any RADIUS server answers;
* it is in `/var/log/prisma-routing/pppoe-sessions.log`, next to the configuration trail;
* it only grows, and each line goes to disk before the session proceeds;
* each line carries a **hash chained** to the previous one: a fingerprint that depends on the line before, so editing any line breaks the chain from there on;
* on a session with IPv6, the start line carries the WAN prefix, and the delegated prefix goes on its own line at the moment it is delegated, repeated at the end of the session.

# An example

```
prisma> show pppoe history address 100.64.0.11 at 2026-10-13T02:51:00Z
maria.souza held 100.64.0.11
  from 2026-10-13T02:49:02.789Z  to still held
  session 7f3a0c1e00000005  mac 02:aa:00:00:00:05  on enp2s0.100
```

At 02:51 UTC the address `100.64.0.11` belonged to `maria.souza`, in a session that started at 02:49 and is still up, on `enp2s0.100`.

# The commands

| Command | What it shows |
|---------|---------------|
| `show pppoe history address <A.B.C.D> at <time>` | The session that had that inside address at that instant: the user, from when to when, the session id, the MAC and the access interface. |
| `show pppoe history address <IPv6 address> at <time>` | The session whose WAN prefix contains that address, or whose delegated prefix contained it at that instant. The delegated one counts from the time it was delegated, not from the start of the session. |
| `show pppoe history user <name>` | A user's sessions. |
| `show pppoe history session <id>` | One session, by its id. |
| `show pppoe history since <time>` | The sessions that were up from that time onward. |
| `show pppoe history last <n>` | Only the last `n` sessions. Also after a filter (`user`, `address`, `since`). |
| `show pppoe history verify` | Checks the hash chain and gives the first line that does not match. |
| `show cgnat translation <public> <port> at <time>` | On a deterministic pool, both steps at once: the inside address by the formula and the session that had it at that instant. |

**How to write the time.** It is the same as in `show log`: an ISO time with `Z` (the block log's, copied as is), without a time zone (the box's), or `30m`, `2d` back. The times the history shows are always UTC, like those of the block log.

# On a dynamic pool

On a **dynamic** pool, the port block belongs to whoever has it now: `show cgnat translation` answers only for now and refuses `at`. For a past instant, do it in two steps:


1. In the block log, find the `BLOCK-ALLOC` line whose range contains the port. It gives the inside address and the time.
2. Run `show pppoe history address <address> at <time>`. It gives the subscriber.

# Lines that were not written

`show pppoe summary` has the `session trail` line: how many lines were written and, in capitals, how many could **not** be (volume full, for example). Each one is a session the box cannot answer for.

# Proving the history is the original


:::warning
A chain that checks out proves the file was not edited, **not that it is the same file**. That is why the box sends the head of the chain (the `seq` number and the `sha256` of the last line) off the box. Without a syslog collector configured, that copy does not leave the box.

:::

The box records a `trail` event with the `seq` and the `sha256`:

* every hour, while the history grows;
* when the event watcher starts;
* with the last line of each month, when the file is rotated.

The event log goes to the syslog collectors configured in `system` > `logging` and to the API's `WatchEvents`.

To check:


1. Run `show pppoe history verify` and note the `head seq` and the `sha256`.
2. Compare them with the last `trail` event the collector received. `show log kind trail` shows the box's own copy.

**Retention.** The box never deletes the history. Once a month the file becomes `pppoe-sessions.log.<YYYY-MM>`, and you can archive or remove the months beyond the retention period.

# See also

* [PPPoE: sessions, history and log](/s/wiki-en/doc/pppoe-sessions-history-and-log-gfWeSrEExf) — the page that brings this subject together
* [CGNAT configuration](/s/wiki-en/doc/cgnat-configuration-MXpSfxcJsb) — the block log and the deterministic formula
