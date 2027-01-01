# PPPoE 2: the RADIUS servers

Second step of the PPPoE guide: register the RADIUS servers that authenticate the subscribers and receive accounting (the record of each session's start, usage and end).

# 3. Register the RADIUS servers

RADIUS lives in a block of its own, `aaa` > `radius`, not inside `pppoe`:

```
prisma# [edit] aaa
prisma# [edit aaa] radius
prisma# [edit aaa / radius] server 192.0.2.10 secret <secret> priority 1
prisma# [edit aaa / radius] server 192.0.2.11 secret <secret> priority 2
prisma# [edit aaa / radius] mode failover
prisma# [edit aaa / radius] nas-identifier bng-centro
prisma# [edit aaa / radius] exit
prisma# [edit aaa] exit
```

* Each server authenticates and receives accounting (ports 1812 and 1813), unless you say otherwise.
* To split the roles, use `role auth` or `role acct` at the end of the server line.
* For other ports, use `auth-port` and `acct-port`.
* Up to eight servers.

# Failover or round-robin

| `mode` | What happens | When to choose it |
|------|--------------|-------------------|
| `failover` (the default) | Every request goes to the server with the lowest `priority`. If it does not answer, the request moves to the next one, and the silent one is left out for `dead-time` seconds | One main server and a backup |
| `round-robin` | Each request goes to the next live server, in turn | Equivalent servers, to share the load |

In both modes, one session's accounting is never split. Its Interim and Stop go to the server that received its Start, as long as it answers. And a session is never dropped because accounting went unanswered.

The default timers (`timeout` 3 s, `retries` 1, `dead-time` 30 s) already make a dead server cost **one** subscriber seconds and the others nothing. Change them only if you have a reason.


:::info
The secret never appears on a screen. `show running-config` and `show configuration compare` show `<set, not shown>` in its place.

:::

# Next step

[PPPoE 3: the pppoe block and IPv6](/s/wiki-en/doc/pppoe-3-the-pppoe-block-and-ipv6-0yTxbpvaEb)
