# PPPoE 6: who had the address

Last step of the PPPoE guide: find out which subscriber was using an address (and a port) at a given moment.

# 10. Query the session history

With PPPoE, the inside address is handed out at dial-in, in order of arrival. The answer comes in two steps:


1. The CGNAT says which inside address was behind a public IP and a port.
2. The box's **session history** says who held that inside address at that moment. It is written at the start and end of every session, whether or not RADIUS answers.

```
prisma> show pppoe history address 100.64.0.10 at 2026-10-13T02:51:00Z
prisma> show pppoe history user <name>
prisma> show pppoe history verify
```

`verify` checks the history's hash chain (each record carries the hash of the previous one, so a change in the middle shows up). When it holds, it says `chain intact` and gives the head of the chain.

On a deterministic pool, the two steps come out at once:

```
prisma> show cgnat translation 203.0.113.5 1029 at 2026-10-13T02:51:00Z
```


:::warning
**Without a syslog collector, the proof of the history stays inside the box.** The box sends the head of the chain out as a `trail` event, but it only leaves the box if a collector is configured under `system` > `logging`. Configure it before putting real subscribers on, together with the IPFIX collector if the pool is dynamic. See [IPFIX logging and audit trail](/s/wiki-en/doc/ipfix-logging-and-audit-trail-mrQPyuvc8g).

:::

# How to know it worked

`show pppoe history verify` says `chain intact`. Then check the full list in [Bring PPPoE subscribers online, step by step](/s/wiki-en/doc/bring-pppoe-subscribers-online-step-by-step-c0J39qphvJ).
