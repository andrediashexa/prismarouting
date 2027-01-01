# The record format, failures and verifying the trail

This page describes the format of each exported connection record and why the release record is mandatory. Failures (shutdown, crash) and verifying the trail are in the child pages. It is part of [IPFIX logging and audit trail](/s/wiki-en/doc/ipfix-logging-and-audit-trail-mrQPyuvc8g).


:::info
**In short:** each record follows RFC 8158 and says when, which event (16 allocated, 17 released, 12 ports exhausted), which subscriber, which public address and which port range. Without the release record, a query can point to an innocent subscriber.

:::

# The record format (RFC 8158)

Each exported record has these fields. An **IE** (*Information Element*) is the number that identifies each field in IPFIX.

| IE  | Name | Bits | Mandatory | Content |
|----:|------|-----:|-----------|---------|
| 323 | `observationTimeMilliseconds` | 64   | yes       | instant of the event, in UTC |
| 230 | `natEvent` | 8    | yes       | 16, 17 or 12 |
| 8   | `sourceIPv4Address` | 32   | yes       | subscriber address |
| 225 | `postNATSourceIPv4Address` | 32   | yes       | assigned public address |
| 361 | `portRangeStart` | 16   | yes       | start of the block |
| 362 | `portRangeEnd` | 16   | no        | end of the block |
| 283 | `natPoolId` | 32   | no        | pool index |

The three `natEvent` values used:

| Value | Event |
|------:|-------|
| **16** | block allocated (includes extension) |
| **17** | block released |
| **12** | ports exhausted (one per subscriber every 10 seconds) |

There is also a **second template**, with two fields, which carries the restart marker (explained in [When the box stops or crashes](/s/wiki-en/doc/when-the-box-stops-or-crashes-fTlPNVmk0j)):

| IE  | Name | Bits | Content |
|----:|------|-----:|---------|
| 323 | `observationTimeMilliseconds` | 64   | instant the marker was written |
| 160 | `systemInitTimeMilliseconds` | 64   | instant this incarnation of the dataplane started |


:::warning
**Records collected over TCP in versions up to 0.34.0 have the time field wrong.** They carried seconds since the dataplane boot instead of the time of day: the collector decoded an allocation as `00:00:05`. The UDP exporter, carrying the same events, decoded the right time.

Three consequences, and the third is the one that matters for legal retention:

* records from different boots **cannot be ordered**, because the clock goes back to zero at every restart and the log runs backwards;
* the two transports could not corroborate each other, which is the only reason to run both;
* **a request that names a time of day (which is every request this log exists to answer) could not be resolved.**

Fixed in **0.35.0**. A log already collected over TCP can be repaired if the box's boot time is known; **nothing recovers the ordering across restarts**. If you run BPA mode and collected over TCP on an earlier version, treat it as a retention problem, not a cosmetic one.

:::

## A NAT64 pool subscriber

A [NAT64 pool](/s/wiki-en/doc/nat64-ipv6-only-subscribers-in-the-same-public-space-ryyEIrqWdV) subscriber has its own template, because IPFIX has no field that is "an IPv4 or IPv6 address". It is the same table with the IPv6 address in place of the IPv4 one, as section 4.6.10 of RFC 8158 prescribes, plus the prefix length. The RFC does not list that field, but this box needs it: the subscriber is the delegated prefix, and the address alone would name a /128 of it.

| IE  | Name | Bits | Content |
|----:|------|-----:|---------|
| 27  | `sourceIPv6Address` | 128  | the subscriber's delegated prefix, network address |
| 29  | `sourceIPv6PrefixLength` | 8    | its length, the pool's `subscriber-length` |

* The other fields are the same and in the same order.
* In syslog, the subscriber goes out as a prefix: `subscriber="2001:db8:1200:ab00::/56"`.
* A deterministic NAT64 pool records no blocks, like IPv4. The configuration trail keeps the inside IPv6 prefix, the `subscriber-length` and the `nat64-prefix`, and with them the formula answers for any instant.

# Why the release is mandatory

This is the easiest point to miss, and it changes the legal answer. Notice in the diagram the gap between the release and the new allocation: during it, no one holds the block.

```mermaid
%%{init: {"theme": "base", "themeVariables": {"fontSize": "15px", "primaryColor": "#FFFFFF", "primaryBorderColor": "#B9C8BE", "primaryTextColor": "#14211A", "lineColor": "#6F8277", "edgeLabelBackground": "#FFFFFF", "clusterBkg": "#F5F8F6", "clusterBorder": "#D5E0D8", "actorBkg": "#FFFFFF", "actorBorder": "#B9C8BE", "noteBkgColor": "#FFF6DF", "noteBorderColor": "#E5B84A", "signalColor": "#4F6157", "signalTextColor": "#14211A", "sequenceNumberColor": "#FFFFFF"}, "flowchart": {"curve": "basis", "padding": 14, "nodeSpacing": 36, "rankSpacing": 70}}}%%
sequenceDiagram
    autonumber
    participant P as Prisma
    participant C as Collector
    P->>C: t0: block B allocated to subscriber X (natEvent 16)
    P->>C: t1: block B released on idleness (natEvent 17, mandatory)
    Note over P,C: t1.5: no one holds block B
    P->>C: t2: block B allocated to subscriber Y (natEvent 16)
```

A judge asks who held (IP, port in B) at **t1.5**. The natural query, *"the last allocation before that instant"*, answers **X**.


:::warning
That is wrong: at t1.5 no one held that block. The ISP would hand over an innocent subscriber.

At t0.5 and t2.5 the same query gets it right. The error shows up **only in the gap**, which is exactly where no one tests.

:::

That is why `natEvent 17` on release is correctness, not fussiness.

# What is refused

**Per-flow logging does not exist and will not exist.** It is precisely what the port block was made to avoid. A CGNAT logging every flow generates a volume no ISP can keep for a year in a useful way.

# The pages on this topic

| Page | What it covers |
|------|----------------|
| [When the box stops or crashes](/s/wiki-en/doc/when-the-box-stops-or-crashes-fTlPNVmk0j) | the releases at a planned shutdown, the spill, power loss and the restart marker |
| [Verifying that the trail was not tampered with](/s/wiki-en/doc/verifying-that-the-trail-was-not-tampered-with-O2ujPURWTw) | `show cgnat history verify` and how to read each result |

# See also

* [IPFIX logging and audit trail](/s/wiki-en/doc/ipfix-logging-and-audit-trail-mrQPyuvc8g) — the page that brings this subject together
