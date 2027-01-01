# Understanding the product

This section explains why the product is the way it is. Read it when you need to decide on your network's architecture or assess whether port-block CGNAT fits your case.


:::info
**In short:** Prisma gives each subscriber a whole **block of ports**, instead of logging every connection. That way the CGNAT log drops from terabytes to one record per block (**BPA** mode) or to zero (**deterministic** mode).

:::

# The idea in one sentence

**CGNAT** is the translation that puts many subscribers with private addresses behind a few public addresses. Conventional CGNAT logs every flow (every connection), and that log becomes the most expensive item in the system.

Block-based CGNAT gives each subscriber a **contiguous block of ports** (an unbroken range, for example 1024 to 2047). With that, the log drops to:

* **one record per block**, in **BPA** mode (*Bulk Port Allocation*), which allocates blocks on demand;
* **zero records**, in **deterministic** mode, which **calculates** the block with a formula instead of allocating it.

BPA is only the dynamic mode. Deterministic is not a kind of BPA.

In the drawing, notice that two subscribers leave through the same public address, each in its own port range, and that the collector receives one record per block, not per connection.

```mermaid
%%{init: {"theme": "base", "themeVariables": {"fontSize": "15px", "primaryColor": "#FFFFFF", "primaryBorderColor": "#B9C8BE", "primaryTextColor": "#14211A", "lineColor": "#6F8277", "edgeLabelBackground": "#FFFFFF", "clusterBkg": "#F5F8F6", "clusterBorder": "#D5E0D8", "actorBkg": "#FFFFFF", "actorBorder": "#B9C8BE", "noteBkgColor": "#FFF6DF", "noteBorderColor": "#E5B84A", "signalColor": "#4F6157", "signalTextColor": "#14211A", "sequenceNumberColor": "#FFFFFF"}, "flowchart": {"curve": "basis", "padding": 14, "nodeSpacing": 36, "rankSpacing": 70}}}%%
flowchart LR
    subgraph rede["Your network"]
        A["Subscriber A<br/><small>100.64.0.10</small>"]
        B["Subscriber B<br/><small>100.64.0.11</small>"]
    end
    P(["<b>Prisma</b><br/><small>swaps the private address<br/>for a public one</small>"])
    subgraph inet["Internet"]
        S["Website"]
    end
    C[("Log collector")]
    A -- "private address" --> P
    B -- "private address" --> P
    P -- "203.0.113.5<br/>A: ports 1024–2047<br/>B: ports 2048–3071" --> S
    P -. "BPA: 1 record per block<br/>deterministic: none" .-> C
    classDef prisma fill:#2FB52F,stroke:#1E8F1E,color:#FFFFFF
    classDef ext fill:#FFF6DF,stroke:#E5B84A,color:#3A2A05
    class P prisma
    class C ext
```

# Pages in this section

| Page | Answers |
|------|---------|
| [Prisma Routing — overview](/s/wiki-en/doc/prisma-routing-overview-GRVBysg8Mo) | What the product is, what it is made of and what does not exist yet |
| [Deterministic and BPA — concepts and mapping](/s/wiki-en/doc/deterministic-and-bpa-concepts-and-mapping-NMOHVImQiU) | Deterministic (block by formula) and BPA (block allocated on demand): the difference, the math and what each one requires |
| [High availability](/s/wiki-en/doc/high-availability-cMUVBBTFgL) | The active/standby pair with VRRP: how to build it, what the switchover preserves and what it drops |

# See also

* [IPFIX logging and audit trail](/s/wiki-en/doc/ipfix-logging-and-audit-trail-mrQPyuvc8g) — the practical consequence of that choice
