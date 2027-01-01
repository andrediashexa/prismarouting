# Timeouts and the RFC floors

This page says how long each kind of session lives, which floors the RFCs set and what breaks below them. It is for whoever has a pool filling up and thought about shortening a timeout.


:::info
**In short:** a **timeout** is how long an idle session stays open before its port goes back into circulation. The defaults already respect the RFC floors. The box accepts values below the floor, but warns. Shortening a timeout is the last resort, not the first.

:::

# The temptation, and what it costs

Shortening a timeout is the first thing anyone thinks of when the pool fills up, and it works: ports recycle faster and more subscribers fit on a public address.

But it also cuts connections that are **idle, not finished**: an SSH session left open over lunch, a database connection pool, a sensor that talks once an hour. These come back weeks later as *"it disconnects on its own, at random"*, and nobody links it to a number changed in another month.

# The floors

| Timeout | Floor | Reference | Default | What breaks below it |
|---------|------:|-----------|--------:|----------------------|
| `udp`   | 120 s | RFC 4787 REQ-5 | 300 s   | A mapping closing while the application still believes it exists |
| `icmp`  | 60 s  | RFC 5508 REQ-2 | 60 s    | An echo reply arriving after the mapping closed; it reads as packet loss in every path test |
| `tcp-transitory` | 240 s | RFC 5382 REQ-5 | 240 s   | A half-closed connection dropped before the peer finishes closing it |
| `tcp-established` | 7440 s | RFC 5382 REQ-5 | 7440 s  | An idle but live connection, cut |

The defaults are already at or above the floor: a box nobody tuned fires no warning at all.

# The warning below the floor


:::info
These floors are RFC **SHOULD**s (recommendations, not obligations), and the box treats them as such: a value below the floor is **accepted**. You may have a reason, and a box that refuses is less useful than the one you are replacing. What it does not do is accept silently.

:::

The warning goes to **two places**: to whoever configured it and to the log. Whoever shortens a timeout when the pool fills up and whoever diagnoses the random disconnections six weeks later are not the same person. But the two do not get the same sentence:

* **In the VTY**, `commit` prints one line per value, with the timeout's name, the value now in effect and the RFC:

```
warning:  udp                 119   BELOW the floor RFC 4787 REQ-5 asks for
```

* **In the log** you also get the floor in seconds and what breaks below it. If you want all three in the same sentence, the log is what answers.

The warning fires **once per change**: never per packet, never per session. And a value exactly **at** the floor says nothing: a warning that always fires is a warning the operator learns to skip.

# Pages in this part

| Page | Answers |
|------|---------|
| [Which timeout applies to a TCP connection](/s/wiki-en/doc/which-timeout-applies-to-a-tcp-connection-QXqh1fEj0p) | How a TCP session changes timeout as it opens, closes or is reset |
| [Configuring timeouts and block retention](/s/wiki-en/doc/configuring-timeouts-and-block-retention-HePnPQ5Gmo) | The global and per-pool commands, the pool-only timeouts and BPA's `block-holddown` |


:::warning
If the pool is filling up, shortening a timeout is the last resort, not the first. Before that: [expand capacity with a second pool](/s/wiki-en/doc/expanding-capacity-without-dropping-subscribers-R1zYvsfLCT), reduce `block-size` in a window, or limit whoever is consuming too much with `max-sessions`.

:::

# See also

* [Expand capacity without dropping subscribers](/s/wiki-en/doc/expanding-capacity-without-dropping-subscribers-R1zYvsfLCT) — the alternative to tightening timeouts
* [Pool configuration](/s/wiki-en/doc/pool-configuration-wkJ1DcmG2Y) — the per-pool fields
* [NAT behaviour and compatibility](/s/wiki-en/doc/nat-behavior-and-compatibility-GcSwkjjgUa) — the other common cause of "it disconnects on its own"
