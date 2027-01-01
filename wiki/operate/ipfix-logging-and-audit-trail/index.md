# IPFIX logging and audit trail

This page explains how the box lets you answer *"who was using this public IP, on this port, at this instant?"*. There are two different tools, one for each pool mode.


:::info
**In short:** on a **deterministic** pool, the formula plus the configuration in effect answer, and the **configuration trail** proves which configuration applied. On a **BPA** pool, the connection records (**IPFIX** or syslog) that the box exports to **your collector** answer. The box does not keep the year of records: the collector does.

:::

# Who answers, in each mode

| Pool mode | Who answers the question | Why |
|-----------|--------------------------|-----|
| `deterministic` | the arithmetic, plus `show cgnat history` proving which configuration was in effect | there are no per-subscriber allocation events: the formula is always the same |
| `bpa`     | the IPFIX or syslog records kept on the collector | the block is handed out when the subscriber shows up, so only the record says whose it was |

**IPFIX** is a standard format for exporting network records to a **collector**, the server that receives and keeps those records.

The diagram shows what is kept where. Notice that the year of history sits on the collector, and the box keeps only the trail and whatever it has not managed to deliver yet.

```mermaid
%%{init: {"theme": "base", "themeVariables": {"fontSize": "15px", "primaryColor": "#FFFFFF", "primaryBorderColor": "#B9C8BE", "primaryTextColor": "#14211A", "lineColor": "#6F8277", "edgeLabelBackground": "#FFFFFF", "clusterBkg": "#F5F8F6", "clusterBorder": "#D5E0D8", "actorBkg": "#FFFFFF", "actorBorder": "#B9C8BE", "noteBkgColor": "#FFF6DF", "noteBorderColor": "#E5B84A", "signalColor": "#4F6157", "signalTextColor": "#14211A", "sequenceNumberColor": "#FFFFFF"}, "flowchart": {"curve": "basis", "padding": 14, "nodeSpacing": 36, "rankSpacing": 70}}}%%
flowchart LR
    subgraph caixa["On the box (log volume)"]
        P(["<b>Prisma</b>"])
        T["Configuration trail<br/><small>which definition applied, and who changed it</small>"]
        S["Spill<br/><small>what the collector has not received yet</small>"]
    end
    C[("Your collector<br/><small>keeps the year of records</small>")]
    P -- "notes every change" --> T
    P -- "BPA pool: one record per block<br/>(IPFIX or syslog)" --> C
    P -. "collector down" .-> S
    S -. "delivers when it comes back" .-> C
    classDef prisma fill:#2FB52F,stroke:#1E8F1E,color:#FFFFFF
    classDef ext fill:#FFF6DF,stroke:#E5B84A,color:#3A2A05
    class P prisma
    class C ext
```


:::info
**The box does not keep connection records: it exports them, and whoever keeps the year of retention is your collector.** The box's log volume holds only two things: the configuration trail and the exporter **spill** (the records a collector that is down has not received yet). Each transport's spill stops at a ceiling taken from the size of that volume: on the default 30 GB, about 267 days of IPFIX over TCP at 200 thousand subscribers. When the spill is not on a volume of its own, the ceiling is 256 MB. That ceiling is what says how long the box can keep exporting to an unreachable collector, and nothing there is history.

:::

# Deterministic mode: the configuration is the log

There are no per-subscriber allocation events, so there is nothing to export. The evidence offered to an authority is:

> the algorithm, plus the configuration that was in effect at that instant

That only holds as long as it is known **which** configuration was in effect. That is what the [configuration trail](/s/wiki-en/doc/the-configuration-trail-who-changed-what-qFzhVY3T3c) exists for.


:::warning
**One exception:** `**reserve**`**.** A deterministic pool with `reserve` keeps blocks outside the formula to hand to whoever fills their own block. These are precisely the blocks the formula does **not** produce. Each one goes out as `natEvent 16` when handed out and `natEvent 17` when it comes back, just like a block of a BPA pool. Such a pool needs export turned on, like a BPA pool.

:::

# The pages on this topic

| Page | What it covers |
|------|----------------|
| [The configuration trail: who changed what](/s/wiki-en/doc/the-configuration-trail-who-changed-what-qFzhVY3T3c) | what the trail keeps, how it names the operator, and `show cgnat history` |
| [BPA mode: IPFIX per block, the subscriber's name and syslog](/s/wiki-en/doc/bpa-mode-ipfix-per-block-the-subscribers-name-and-syslog-Qe0v44PrjI) | per-block IPFIX, the subscriber in the record, and syslog |
| [The record format, failures and verifying the trail](/s/wiki-en/doc/the-record-format-failures-and-verifying-the-trail-NNPUdrWscP) | the RFC 8158 format, failures and verification |

# See also

* [show commands](/s/wiki-en/doc/show-commands-3WvebaLZkm) — how to read `show cgnat translation` and what it proves
* [Day-to-day recipes](/s/wiki-en/doc/day-to-day-recipes-KCc5cOuBip) — the runbook for answering a court order
* [Port forwarding](/s/wiki-en/doc/port-forwarding-uB5xjjtTNS) — the block pinned by a forward, and why it is an allocation
* [Taking the box to a new version](/s/wiki-en/doc/taking-the-box-to-a-new-version-spJOdnrvOD) — what the log volume keeps, and what a reinstallation wipes
* [Sending the box's event log to the NOC's syslog](/s/wiki-en/doc/sending-the-boxs-event-log-to-the-nocs-syslog-ZSBceClGhA) — the box's own event log (commits, links, logins) is a different stream
