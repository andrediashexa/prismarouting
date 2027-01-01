# Deterministic and BPA — concepts and mapping

This page explains how a subscriber's port block is decided in each of the two pool modes, and what that changes in practice. Read it before choosing a pool's mode or touching any mapping field.


:::info
**In short:** both modes give each subscriber a **contiguous block of ports**. In **deterministic** mode, the block comes from a **formula** and there is no allocation log. In **BPA**, the block is **allocated on demand** and each allocation becomes an exported record.

:::

# Two forms of block-based CGNAT

Both modes replace the per-flow record with a **contiguous block of ports** per subscriber. What changes is **how** the block is assigned and, with it, what needs to be logged.

* **Deterministic** (`mode deterministic`): the block comes from a **formula** over the pool configuration. To find who was using an IP and a port, you just do the math. There is no allocation log at all.
* **BPA** (`mode bpa`, *Bulk Port Allocation*): blocks are **allocated dynamically**. The subscriber receives a first allocation and gets more blocks in steps, as they fill the ones they have. Each allocation and each release becomes a record, and those records are what answer who was using the port.

In BPA, three fields control the steps:

| Field | What it does |
|-------|--------------|
| `block-size` | The size of each step |
| `max-blocks` | The ceiling of blocks per subscriber |
| `initial-allocation` | A first allocation larger than the step, if you want one |

In the drawing, notice the essential difference: in deterministic mode the math replaces the log; in BPA the exported record is the only link between the block and the subscriber.

```mermaid
%%{init: {"theme": "base", "themeVariables": {"fontSize": "15px", "primaryColor": "#FFFFFF", "primaryBorderColor": "#B9C8BE", "primaryTextColor": "#14211A", "lineColor": "#6F8277", "edgeLabelBackground": "#FFFFFF", "clusterBkg": "#F5F8F6", "clusterBorder": "#D5E0D8", "actorBkg": "#FFFFFF", "actorBorder": "#B9C8BE", "noteBkgColor": "#FFF6DF", "noteBorderColor": "#E5B84A", "signalColor": "#4F6157", "signalTextColor": "#14211A", "sequenceNumberColor": "#FFFFFF"}, "flowchart": {"curve": "basis", "padding": 14, "nodeSpacing": 36, "rankSpacing": 70}}}%%
flowchart LR
    subgraph det["Deterministic"]
        A1["Subscriber<br/><small>100.64.0.5</small>"]
        F(["<b>Prisma</b><br/><small>calculates with the formula</small>"])
        B1["Public address<br/>+ port block"]
        A1 -- "packet arrives" --> F
        F -- "always the same result" --> B1
    end
    subgraph bpa["BPA"]
        A2["Subscriber<br/><small>100.64.0.6</small>"]
        L(["<b>Prisma</b><br/><small>takes from the free block list</small>"])
        B2["Public address<br/>+ port block"]
        C[("Collector")]
        A2 -- "packet arrives" --> L
        L -- "hands out a block" --> B2
        L -. "1 record per allocation<br/>and per release" .-> C
    end
    classDef prisma fill:#2FB52F,stroke:#1E8F1E,color:#FFFFFF
    classDef ext fill:#FFF6DF,stroke:#E5B84A,color:#3A2A05
    class F,L prisma
    class C ext
```

BPA is **only** the dynamic mode. Deterministic is not a kind of BPA: the umbrella for both is *port-block CGNAT*, and the choice is between deterministic and BPA.


:::info
The dataplane module that does both is called `bpa`, and that name appears in counters and internal identifiers **for both modes**. It stays that way so as not to break scripts and installed boxes, but it does not mean a deterministic pool is BPA. In the VTY, the commands are `show cgnat ...`, and `show nat64 ...` to look at the NAT64 pools alone.

:::

# Side-by-side comparison

|     | Deterministic (`mode deterministic`) | BPA (`mode bpa`) |
|-----|------------------------------------|----------------|
| How the block is assigned | By formula                         | On demand      |
| Allocation log | **None**, except the `reserve` blocks, logged one by one | One IPFIX record per block allocated and per block released |
| Public addresses needed | All subscribers must fit           | Oversubscription possible |
| Evidence for an authority | Algorithm + configuration in effect (trail), plus the records of the reserve blocks | The IPFIX records |
| Extra block for whoever fills theirs | Only with `reserve` configured     | Yes, up to `max-blocks` |

**Oversubscription** means having more subscribers than would fit if all of them used their block at the same time. Example: 200 thousand subscribers in deterministic mode with 512-port blocks require a public `/21`. In BPA with oversubscription, much less.


:::warning
**A BPA pool without export is a pool nobody can answer for.** In BPA, the exported record is the only evidence of who was behind a public port. `commit` neither refuses nor warns about a pool with no collector, because a pool built before the collector existed is a correct configuration. The check is yours:

* `show cgnat logging` says whether the export is on and where it goes;
* the boot self-test reports an export that the saved configuration turns on and the dataplane does not have.

The same goes for a deterministic pool with `reserve`.

:::

# Going deeper

| Page | Answers |
|------|---------|
| [Deterministic mapping: how the formula decides the block](/s/wiki-en/doc/deterministic-mapping-how-the-formula-decides-the-block-tXVIqQ43jk) | The math, the rules it imposes, `interleaved` vs `blocked`, the `reserve` and why changing the pool moves everyone |
| [Workers and handoff: why each subscriber has an owner](/s/wiki-en/doc/workers-and-handoff-why-each-subscriber-has-an-owner-60HacYOSFA) | How traffic is split among cores, and why in BPA oversubscription is measured per worker |
| [Bypass and what rebuilds a pool](/s/wiki-en/doc/bypass-and-what-rebuilds-a-pool-h7D2crEhnC) | Traffic that goes out untranslated, and which changes bring the pool down or are applied with traffic |

# See also

* [Pool configuration](/s/wiki-en/doc/pool-configuration-wkJ1DcmG2Y) — where the theory becomes a configurable field
* [IPFIX logging and audit trail](/s/wiki-en/doc/ipfix-logging-and-audit-trail-mrQPyuvc8g) — the legal consequence of the chosen mode
* [When a subscriber's block fills up](/s/wiki-en/doc/when-a-subscribers-block-fills-up-NvSSgpWda1) — `max-blocks`, `reserve` and what the operator sees
* [High availability](/s/wiki-en/doc/high-availability-cMUVBBTFgL) — why the formula needs no synchronization, and why BPA has no such guarantee
