# Records: checking the export

This page shows how to tell, on the box, whether the records are reaching the collector, and the test that proves retention survives an outage.

# The command

```
show cgnat logging
```

The screen has one part for UDP and one for each TCP transport.

| Line | What it answers |
|------|-----------------|
| `state` | whether UDP export is on |
| `exporter` | where UDP goes. `none: nothing is sent over UDP` means nothing goes out over UDP, **even with** `**state enabled**` |
| `sender` | who sends UDP: the log container, or the dataplane and why |
| `exhaustion` | how many port-exhaustion repeats did not become a record: one goes per subscriber every 10 seconds |
| `queue`, `export` | events discarded with a queue full, a dataplane core's or the log container's |
| `boot marker` | the marker template, how many were sent and the start instant of this incarnation of the dataplane |
| `TCP streams carried by` | who carries the two TCP transports: `the log container` or `the dataplane` |
| `TCP transport` and `syslog transport` | each with the collector and the connection state: `connected`, `connecting` or `disconnected`; a transport that is off shows as `disabled` |
| `enterprise` | in syslog: the enterprise number, the facility and the severity in use |
| `spill` | per transport: bytes that went to disk, how many have already gone back to the collector and how many were discarded, since the start |
| `file` | per transport: the bytes in the spill file now, its ceiling and how much the ceiling has already refused |
| `ceiling` | per transport: where the ceiling came from (the log volume, what is kept back and how many transports share it, or the fixed 256 MB when the spill is not on a volume of its own) and, on the line under it, how many days of collector outage it holds at 200 thousand subscribers |

# What to look for

| What you see | What it means | What to do |
|--------------|---------------|------------|
| `disconnected` for more than a few seconds | the collector is down or unreachable via the Linux routes. The bytes on disk in the `spill` line rise for as long as that lasts | bring the collector back or fix the route to it |
| discarded in the `spill` line above zero | records were lost | check the log volume space and the collector |
| the `file` line nearing its ceiling | the collector has been down too long, and what comes after the ceiling will be lost | bring the collector back before the ceiling |
| bytes on disk and resent equal, with the connection `connected` | the collector came back and received everything that was left behind | nothing    |

# Other warnings

* **UDP:** the boot self-test compares what the configuration asks for with what the dataplane has, and fails when the two do not match.
* **Pool with no export:** `commit check` warns, naming the pool, when a BPA pool (or a deterministic one with `reserve`) sits on a box where nothing exports.
* **Collector that goes away and comes back:** the box itself records it, in `show log kind collector`. That record goes to the syslog collectors of `system` > `logging`. Over SNMP, the `recordsTransportChange` and `recordsLost` notifications tell the NMS the same.

# How to know it worked

Before you consider retention set up, run the test that matters:


1. With subscriber traffic passing, take the collector down for a few minutes.
2. Bring the collector back.
3. Check on the **collector** that the allocations and releases from the interval arrived.


:::success
The allocations and releases from the interval are on the collector, and `show cgnat logging` shows the connection `connected`, with bytes on disk and resent equal: retention survives a collector outage.

:::

# See also

* [Where the records go: collector, transport and retention](/s/wiki-en/doc/where-the-records-go-collector-transport-and-retention-oXaUx9z75V)
* [IPFIX logging and audit trail](/s/wiki-en/doc/ipfix-logging-and-audit-trail-mrQPyuvc8g)
