# Records: when the collector disappears

This page explains what the box does with the records when the collector goes down. On the TCP transports, a collector that is down costs no records as long as there is somewhere to write.


:::info
**In short:** the box holds records in memory, then on disk, tries to reconnect every 5 s and, when the collector comes back, resends everything in order. Records are lost only when the reserved disk fills up.

:::

# The sequence

Notice the resend order: what is late goes out before what is new.

```mermaid
%%{init: {"theme": "base", "themeVariables": {"fontSize": "15px", "primaryColor": "#FFFFFF", "primaryBorderColor": "#B9C8BE", "primaryTextColor": "#14211A", "lineColor": "#6F8277", "edgeLabelBackground": "#FFFFFF", "clusterBkg": "#F5F8F6", "clusterBorder": "#D5E0D8", "actorBkg": "#FFFFFF", "actorBorder": "#B9C8BE", "noteBkgColor": "#FFF6DF", "noteBorderColor": "#E5B84A", "signalColor": "#4F6157", "signalTextColor": "#14211A", "sequenceNumberColor": "#FFFFFF"}, "flowchart": {"curve": "basis", "padding": 14, "nodeSpacing": 36, "rankSpacing": 70}}}%%
sequenceDiagram
    autonumber
    participant D as Dataplane
    participant E as TCP exporter
    participant V as Log volume
    participant C as Collector
    D->>E: Block events
    E-xC: The connection drops
    E->>E: Keeps them in memory
    E->>V: Over 1 MB pending, writes to disk
    E-->>C: Tries again every 5 s
    C->>E: The connection comes back
    E->>C: First the template, then the spill
    E->>C: Only then what came after
```

# The four stages


1. **Queue.** The dataplane puts each event in a queue per worker core, capped at 8192 events. The log container reads them from a queue of its own, capped at 65536. If the exporter falls behind beyond that, the excess is discarded and counted, never accumulated without limit.
2. **Spill.** With the collector down, what the socket did not accept stays in memory until it exceeds 1 MB. From then on it goes to a file on the log volume, one per transport:
   * `/var/log/prisma-routing/ipfix-spill.bin`
   * `/var/log/prisma-routing/syslog-spill.bin`

   A connected, slow collector does not lose its connection: what waits goes to the file when it has accepted nothing for 10 seconds, or past 8 MB. **Each file stops at a ceiling: on the log volume, its share of the volume; anywhere else, 256 MB.**
3. **Resend.** On reconnection the file goes back **before** any new record, one piece at a time, because an allocation has to reach the collector before its release. Each record keeps the timestamp of the instant the event happened, not that of delivery.
4. **Discard.** It only happens when there is nowhere to write (the file at its ceiling, the volume full, or the file impossible to open), and it is counted. When the box stops, and the counter dies with the process, the loss is written to the system log.

# The honest limit of TCP

Bytes the socket accepted count as sent. The few records written at the instant the connection drops can be lost. IPFIX over TCP has no receipt acknowledgment.

It is much better than UDP, but it is not absolute. That is why the counters are kept in view.

# Next step

[Records: sizing the log volume](/s/wiki-en/doc/records-sizing-the-log-volume-ZzWVEA3X8d)
