# Configuring timeouts and block retention

This page shows where to configure each timeout, globally or per pool, and the `block-holddown` of BPA pools.


:::info
**In short:** the four timeouts with a floor go under `nat` > `cgnat` (global) or inside the pool (overrides the global). Four timeouts exist only in the pool. All of them are applied in place: they do not drop sessions.

:::

# Global

At the `nat` > `cgnat` level, only the four timeouts with a floor:

```
configure
 nat
  cgnat
   timeout udp 300
   timeout icmp 60
   timeout tcp-transitory 240
   timeout tcp-established 7440
   exit
  exit
 commit
```

These globals also apply to NAT64 pools. NAT64 pools live under `nat` > `nat64`, but the timeouts, the interfaces and the log are the ones in `nat` > `cgnat`, shared by both.

# Per pool

The pool's value overrides the global; when absent, it inherits. A pool accepts the four global timeouts plus four that exist only there:

```
configure
 nat
  cgnat
   pool residencial
    timeout udp 300
    timeout tcp-syn 60
    timeout gre 3600
    timeout port-holddown 8
    timeout alg-expect 30
    exit
   exit
  exit
 commit
```

| Pool-only timeout | Default | What expires |
|-------------------|--------:|--------------|
| `tcp-syn`         | 20 s    | Half-open TCP, before the handshake completes |
| `gre`             | 1800 s  | The GRE mapping of a PPTP call, idle |
| `port-holddown`   | 4 s     | How long a released port waits before being reused |
| `alg-expect`      | 60 s    | How long a media port announced by an ALG waits for the first packet |

`port-holddown` exists so that a late segment from the connection that ended does not land on the new connection that took the same port. The subscriber would see this as a reset nobody can reproduce. The port goes back to the block of the **same** subscriber, so this does not change who answers for it.

# Block retention, in BPA

In a BPA pool (`mode bpa`), a block that went idle does not go back to the pool at once. It stays reserved for the subscriber for `block-holddown` seconds, configured globally under `nat` > `cgnat`. The default is 120 s.

```
configure
 nat
  cgnat
   block-holddown 120
   exit
  exit
 commit
```

* It is the main lever on log volume. Each release and each new allocation is an IPFIX record. With a retention that is too short, a subscriber who pauses between two packets releases and reallocates the block all the time: two extra records at the collector at every pause.
* The minimum accepted value is 1 s.
* In a deterministic pool, it applies only to the `reserve` blocks: the block the formula gives each subscriber is never released.

All these settings are **applied in place**: they do not drop sessions.

# How to know it worked

```
show this
```

* Inside `nat` > `cgnat`, or inside the pool, `show this` shows the timeouts configured at that level.
* `commit` flags **every value below the floor** at the moment the change is applied, global and per pool, with the overrides already resolved. That way the state is visible to whoever did not know they should ask.


:::success
No value flagged below the floor, and `show cgnat top` showing subscribers far from their block limit: the pool is sized without needing to tighten timeouts.

:::

# See also

* [Timeouts and the RFC floors](/s/wiki-en/doc/timeouts-and-the-rfc-floors-HmiUW10Fkh) — the overview and the floors
* [Pool configuration](/s/wiki-en/doc/pool-configuration-wkJ1DcmG2Y) — the per-pool fields
