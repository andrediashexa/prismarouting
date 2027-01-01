# Pool: timeouts and per-subscriber limits

This page gathers the settings that control how long a session lasts and how much of the pool each subscriber can use. They are all applied **in place**: changing them drops nobody.


:::info
**In short:** the pool's timeouts override the global ones; the limits (`max-sessions`, `max-session-rate`) protect the pool from an infected machine; `utilisation-alarm` warns before a subscriber's block runs out.

:::

# Example

```
prisma# [edit nat / cgnat / pool residencial] timeout udp 300
prisma# [edit nat / cgnat / pool residencial] max-sessions 2000
prisma# [edit nat / cgnat / pool residencial] max-session-rate 200
prisma# [edit nat / cgnat / pool residencial] utilisation-alarm 85
```


1. `timeout udp 300`: a UDP session idle for 300 seconds leaves the table, in this pool.
2. `max-sessions 2000`: each subscriber can have up to 2000 sessions at the same time.
3. `max-session-rate 200`: each subscriber can open up to 200 new sessions per second.
4. `utilisation-alarm 85`: the box logs once when a subscriber's block reaches 85% use.

# Pool timeouts

`timeout <type> <seconds>`, from `1` to `4294967295`. When absent, the pool inherits the global one (under `nat` > `cgnat`).

Zero is not a timeout: it is the value the box reads as "do not touch this one". That is why it is refused the moment you type it, and not silently ignored.

| Type | What expires |
|------|--------------|
| `udp` | UDP sessions |
| `icmp` | ICMP sessions |
| `tcp-syn` | half-open TCP |
| `tcp-transitory` | transitory TCP |
| `tcp-established` | established TCP |
| `gre` | the GRE mapping of a PPTP call |
| `port-holddown` | how long a released port waits before being reused |
| `alg-expect` | how long an announced media port waits |

`port-holddown` is not a detail: reusing a port immediately makes the record of who was using it overlap with the next owner.

# Per-subscriber limits

| Command | Argument | What it limits |
|---------|----------|----------------|
| `max-blocks <n>` | `<1-255>` | how many blocks a subscriber can hold |
| `initial-allocation <ports>` | a whole number of blocks | how many ports a new subscriber of a dynamic pool gets at once |
| `block-stride <n>` | `<0-65535>` | distance between the blocks of the same subscriber; `0` lets the pool choose |
| `max-sessions <n>` | `<0-4294967295>` | maximum simultaneous sessions per subscriber; `0` = unlimited |
| `max-session-rate <n>` | `<0-4294967295>` | maximum new sessions per second, per subscriber; `0` = unlimited |
| `utilisation-alarm <pct>` | `<1-100>` | logs once when a subscriber's block reaches that percentage |

* `max-sessions` and `max-session-rate` are the defense against an infected machine consuming the entire pool.
* `utilisation-alarm` warns **before** exhaustion, not after.
* `max-blocks`, `initial-allocation` and `block-stride` are explained with examples in [Pool: prefix-list, port range and reserve](/s/wiki-en/doc/pool-prefix-list-port-range-and-reserve-gg1yV8cijM).

# See also

* [Pool configuration](/s/wiki-en/doc/pool-configuration-wkJ1DcmG2Y) — the overview
* [Pool: bypass, port forwarding, filter, MSS and ALGs](/s/wiki-en/doc/pool-bypass-port-forwarding-filter-mss-and-algs-rrR2ROxjNL) — the next page
