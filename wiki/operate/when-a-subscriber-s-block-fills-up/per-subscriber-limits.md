# Per-subscriber limits

This page shows how to limit how many sessions a subscriber holds and how many they open per second, so that an infected host does not exhaust its own block or the pool.


:::info
**In short:** `max-sessions` limits concurrent sessions and `max-session-rate` limits new sessions per second. **Zero means unlimited.** Both are applied without dropping anyone and never close sessions that already exist.

:::

# Setting the limits

Both limits are per pool. Zero means unlimited, so that a configuration written before these limits existed does not start refusing, on a new version, anything that worked yesterday.

```
configure
 nat
  cgnat
   pool residencial
    max-sessions 512
    max-session-rate 50
    exit
   exit
  exit
 commit
```

| Limit | What it counts | What it prevents |
|-------|----------------|------------------|
| `max-sessions` | a subscriber's concurrent sessions | a subscriber holding more mappings than were sold to them |
| `max-session-rate` | new sessions per second | a scan, which stays below any concurrent-session ceiling while consuming the block at the speed the timers release it |

* Both are applied **in place**, dropping no one.
* `no max-sessions` or `no max-session-rate` goes back to unlimited.
* The check happens **before** a port is taken from the block: a packet refused by a limit consumes no port at all.

## The rate is a token bucket

The rate is a **token bucket**, not a one-second window. Picture a bucket that receives tokens at the configured pace and holds at most one second's worth: each new session spends one token.

A one-second window would let a scanner spend two windows' budget right at the rollover, which is exactly the burst the limit exists to prevent. With the bucket, the allowed burst is a number you chose, not a side effect of when the clock rolled over.

# What the limits do not refuse

* **Mappings opened by an ALG.** An **ALG** is the part of the box that understands protocols that announce ports inside their data (FTP data, an announced media port, a PPTP call). A mapping opened by an ALG on behalf of a control connection is never refused by either limit: an announced port that does not work is precisely the failure the ALG exists to avoid. These mappings still **count** toward the concurrent total, because they take up a port like any other.
* **Sessions that already exist.** A limit never closes an open session. It limits what can be created; dropping earlier mappings would make configuring a limit an outage of its own.

To end a subscriber's sessions without touching the configuration:

```
clear cgnat subscriber <ip>
```

# How to know it worked

```
show cgnat subscriber <subscriber ip>
```

The `session cap` and `rate cap` counters on the refusals line show when each limit acted. `rate cap` climbing on its own is usually an infection.

# See also

* [When a subscriber's block fills up](/s/wiki-en/doc/when-a-subscribers-block-fills-up-NvSSgpWda1) — the overview and the table of counters
* [Protocols and ALGs](/s/wiki-en/doc/protocols-and-algs-z0NTWXgdda)
