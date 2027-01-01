# Sending the box's event log to the NOC's syslog

This page is for whoever wants to see in the NOC's syslog what happens on the box, without having to log in to it: commits, restarts and their cause, links, modules, BGP and BFD sessions, pools out of blocks, logins.


:::info
**In short:** the box keeps an **event record** (about 3000 events). You read it with `show log` and send it to up to four syslog collectors with `system` > `logging`. Prefer TCP: nothing is lost while the collector is away.

:::


:::warning
**This is not the export of the CGNAT records.** Who used which public IP and port, to answer a court order, leaves through `nat` > `cgnat` > `logging` (IPFIX or syslog). That is in [IPFIX logging and audit trail](/s/wiki-en/doc/ipfix-logging-and-audit-trail-mrQPyuvc8g) and [Where the records go: collector, transport and retention](/s/wiki-en/doc/where-the-records-go-collector-transport-and-retention-oXaUx9z75V). The event log on this page carries **no** connection record: configuring only `system` > `logging` leaves the box without the retention the law requires.

:::

# Two records, two configurations

The box has two log streams that do not mix. One configuration never touches the other, and neither carries the other's lines. Send each one to a different collector: the NOC's and the legal-retention one.

In the drawing, notice that each stream has its own configuration and its own destination.

```mermaid
%%{init: {"theme": "base", "themeVariables": {"fontSize": "15px", "primaryColor": "#FFFFFF", "primaryBorderColor": "#B9C8BE", "primaryTextColor": "#14211A", "lineColor": "#6F8277", "edgeLabelBackground": "#FFFFFF", "clusterBkg": "#F5F8F6", "clusterBorder": "#D5E0D8", "actorBkg": "#FFFFFF", "actorBorder": "#B9C8BE", "noteBkgColor": "#FFF6DF", "noteBorderColor": "#E5B84A", "signalColor": "#4F6157", "signalTextColor": "#14211A", "sequenceNumberColor": "#FFFFFF"}, "flowchart": {"curve": "basis", "padding": 14, "nodeSpacing": 36, "rankSpacing": 70}}}%%
flowchart LR
    subgraph caixa["On the box"]
        R(["<b>Event record</b><br/><small>commits, restarts, links,<br/>BGP, BFD, pools, logins</small>"])
        D(["<b>Dataplane</b><br/><small>CGNAT blocks</small>"])
    end
    O["Operator at the VTY"]
    N[("NOC syslog")]
    C[("Legal-retention<br/>collector")]
    R -- "show log<br/>monitor log" --> O
    R -- "system &gt; logging" --> N
    D -- "nat &gt; cgnat &gt; logging" --> C
    classDef prisma fill:#2FB52F,stroke:#1E8F1E,color:#FFFFFF
    classDef ext fill:#FFF6DF,stroke:#E5B84A,color:#3A2A05
    class R,D prisma
    class N,C ext
```

|     | Event log (this page) | CGNAT records |
|-----|-----------------------|---------------|
| What it says | what happened to the box | who held which public IP and port |
| What it is for | operations, NOC, internal audit | answering a court order, one year of retention |
| Where it is configured | `system` > `logging`  | `nat` > `cgnat` > `logging` |
| On the box itself | `show log`, `monitor log`, `show system logging` | `show cgnat logging`, `monitor cgnat logging` |
| In syslog | APP-NAME `prisma-routing`, facility `daemon` (3) | APP-NAME `prisma-cgnat`, facility `local0` (16) unless set |

The different APP-NAME and facility let a collector that receives both separate them with one filter.

# Roadmap

| Page | What it answers |
|------|-----------------|
| [Event log: what goes into the record](/s/wiki-en/doc/event-log-what-goes-into-the-record-HcJZYbGCQI) | Who writes it, how much fits, the severities, the sources and the event kinds |
| [Event log: reading it on the box](/s/wiki-en/doc/event-log-reading-it-on-the-box-IgSGbAQQZs) | `show log` and `monitor log`, with the filters |
| [Event log: sending it to the NOC's syslog](/s/wiki-en/doc/event-log-sending-it-to-the-nocs-syslog-boRlGpzDRs) | Configuring the destinations, choosing UDP or TCP, leaving through the management VRF and checking delivery |
| [Event log: what reaches the collector](/s/wiki-en/doc/event-log-what-reaches-the-collector-aWyJuT7msv) | The message format, the fields and the other outputs (API and SNMP) |

# See also

* [Monitoring and SNMP](/s/wiki-en/doc/monitoring-and-snmp-GxrrkTSEJT)
