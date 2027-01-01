# Where the records go: collector, transport and retention

This page is for those who run CGNAT and need to answer a court order. It explains where the records of who was using each public IP and port live, how they leave the box and what happens when the collector goes down. The commands in detail are in [IPFIX logging and audit trail](/s/wiki-en/doc/ipfix-logging-and-audit-trail-mrQPyuvc8g); here is the why behind each choice.


:::info
**In short:** the box **does not keep** connection records: it exports them, and your **collector** (the server that receives and archives the records) keeps the year the law asks for. For legal retention, use a TCP transport (IPFIX or syslog). If the collector goes down, the box holds the records on disk for a while and resends them in order.

:::

# The problem

The Marco Civil da Internet (Brazil's Law 12.965/2014; retention requirements differ by country) requires the ISP to keep connection records for one year. With CGNAT, identifying a subscriber from *(public IP, port, instant)* requires the mapping that was in effect at that instant.

* **Deterministic mode:** the mapping is a formula. The configuration in effect answers, and what needs to be kept is the configuration trail.
* **BPA mode** (blocks handed out on demand), and the blocks a deterministic pool hands out from the `reserve`: the block is chosen at the moment the subscriber asks. **The exported record is the only evidence** of who held a public port.

That record needs to exist somewhere for a year, survive a collector outage and be readable without help from whoever wrote it.

# The idea: the box exports, the collector keeps

The box's log volume holds only the configuration trail and the exporter **spill**: the records that a collector that is down has not yet received.

In the drawing, look at the normal path (solid line) and the detour to disk when the collector disappears (dashed line).

```mermaid
%%{init: {"theme": "base", "themeVariables": {"fontSize": "15px", "primaryColor": "#FFFFFF", "primaryBorderColor": "#B9C8BE", "primaryTextColor": "#14211A", "lineColor": "#6F8277", "edgeLabelBackground": "#FFFFFF", "clusterBkg": "#F5F8F6", "clusterBorder": "#D5E0D8", "actorBkg": "#FFFFFF", "actorBorder": "#B9C8BE", "noteBkgColor": "#FFF6DF", "noteBorderColor": "#E5B84A", "signalColor": "#4F6157", "signalTextColor": "#14211A", "sequenceNumberColor": "#FFFFFF"}, "flowchart": {"curve": "basis", "padding": 14, "nodeSpacing": 36, "rankSpacing": 70}}}%%
flowchart LR
    subgraph caixa["On the box"]
        DP(["<b>Dataplane</b><br/><small>allocates and releases blocks</small>"])
        EX(["<b>Log container</b><br/><small>on the box's Linux</small>"])
        SP[("Spill to disk<br/><small>log volume</small>")]
    end
    C[("Collector<br/><small>keeps one year</small>")]
    DP -- "block events" --> EX
    EX -- "IPFIX over UDP or TCP,<br/>syslog over TCP" --> C
    DP -. "without the container,<br/>the dataplane sends" .-> C
    EX -. "collector down" .-> SP
    SP -. "goes first<br/>on reconnection" .-> EX
    classDef prisma fill:#2FB52F,stroke:#1E8F1E,color:#FFFFFF
    classDef ext fill:#FFF6DF,stroke:#E5B84A,color:#3A2A05
    class DP,EX prisma
    class C ext
```

The record is per port **block**, not per flow (RFC 8158): one on allocation, one on release, one when the ports run out.

|     | Volume per day (200 thousand subscribers, BPA mode) |
|-----|-----------------------------------------------------|
| Record per block (this box) | about 80 MB                                         |
| A NAT that logged every flow | about 1.6 GB                                        |

A year of retention is in the tens of gigabytes, and it is **on the collector's disk**, not the box's.

# Roadmap

| Page | What it answers |
|------|-----------------|
| [Records: which transport to choose](/s/wiki-en/doc/records-which-transport-to-choose-R7vFCgnuWP) | IPFIX over UDP, IPFIX over TCP or syslog, and what each one requires |
| [Records: what the collector needs to keep](/s/wiki-en/doc/records-what-the-collector-needs-to-keep-sArmUQ6nzn) | Beyond the lines: template, restart marker, enterprise number, identity |
| [Records: when the collector disappears](/s/wiki-en/doc/records-when-the-collector-disappears-dNMPmK0TRO) | Queue, spill to disk, in-order resend and when records are discarded |
| [Records: sizing the log volume](/s/wiki-en/doc/records-sizing-the-log-volume-ZzWVEA3X8d) | How long the box can hold out with the collector down |
| [Records: checking the export](/s/wiki-en/doc/records-checking-the-export-Toy7hNCk2a) | How to read `show cgnat logging` and the test that proves retention |

# See also

* [IPFIX logging and audit trail](/s/wiki-en/doc/ipfix-logging-and-audit-trail-mrQPyuvc8g): the commands, the record format, the subscriber identity and the configuration trail
* [Deterministic and BPA — concepts and mapping](/s/wiki-en/doc/deterministic-and-bpa-concepts-and-mapping-NMOHVImQiU): why one mode needs export and the other almost does not
* [Appliance installation](/s/wiki-en/doc/appliance-installation-gliHrNahhB): the log volume size and the two-disk mirror
* [Sizing and requirements](/s/wiki-en/doc/sizing-and-requirements-IHPnUSMSom): the box's disk and the log volume
* [Monitoring and SNMP](/s/wiki-en/doc/monitoring-and-snmp-GxrrkTSEJT): following the box from the NMS
* [Sending the box's event log to the NOC's syslog](/s/wiki-en/doc/sending-the-boxs-event-log-to-the-nocs-syslog-ZSBceClGhA): the box's own event log (commits, links, logins) is a different stream
