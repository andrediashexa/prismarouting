# Growing without an outage: a second pool

This page shows how to add capacity without dropping anyone: instead of growing the existing pool, you create a second pool for a new range of subscribers.


:::info
**In short:** a pool is selected by the subscriber's **inside prefix**. A new pool, serving another inside range, has its own mapping and does not disturb the existing one. New subscribers are provisioned in the new range.

:::

# How it works

Notice in the diagram that each inside range of subscribers goes to its own pool, and the old pool keeps the same mapping.

```mermaid
%%{init: {"theme": "base", "themeVariables": {"fontSize": "15px", "primaryColor": "#FFFFFF", "primaryBorderColor": "#B9C8BE", "primaryTextColor": "#14211A", "lineColor": "#6F8277", "edgeLabelBackground": "#FFFFFF", "clusterBkg": "#F5F8F6", "clusterBorder": "#D5E0D8", "actorBkg": "#FFFFFF", "actorBorder": "#B9C8BE", "noteBkgColor": "#FFF6DF", "noteBorderColor": "#E5B84A", "signalColor": "#4F6157", "signalTextColor": "#14211A", "sequenceNumberColor": "#FFFFFF"}, "flowchart": {"curve": "basis", "padding": 14, "nodeSpacing": 36, "rankSpacing": 70}}}%%
flowchart LR
    subgraph rede["Your network"]
        A["Existing subscribers<br/><small>100.64.0.0/22</small>"]
        B["New subscribers<br/><small>100.64.4.0/22</small>"]
    end
    subgraph caixa["Prisma"]
        P1(["<b>pool residencial</b><br/><small>untouched</small>"])
        P2(["<b>pool residencial-2</b><br/><small>the new capacity</small>"])
    end
    subgraph inet["Internet"]
        O1["Current public prefix"]
        O2["New public prefix"]
    end
    A -- "selected by inside prefix" --> P1
    B -- "selected by inside prefix" --> P2
    P1 -- "same mapping as before" --> O1
    P2 -- "its own mapping" --> O2
    classDef prisma fill:#2FB52F,stroke:#1E8F1E,color:#FFFFFF
    classDef ext fill:#FFF6DF,stroke:#E5B84A,color:#3A2A05
    class P1,P2 prisma
```

The configuration looks like this:

```
nat
 cgnat
  pool residencial      ← untouched, keeps the mapping
   prefix-inside 100.64.0.0/22
   prefix-outside 200.150.0.16/28
   exit
  pool residencial-2    ← the new capacity
   prefix-inside 100.64.4.0/22
   prefix-outside 45.170.16.0/26
   exit
  exit
 exit
```

# Step by step


1. Set aside a new inside range that does not overlap the existing pool's range.
2. Create the new pool with that inside range and the new public prefix, as in the example above.
3. Provision **new** subscribers in the new pool's inside range as they arrive.

# Rules that come with it

* Existing subscribers **should not** be moved between pools while in service: moving one is the same re-mapping, one customer at a time.
* The two pools coexist indefinitely. **There is no requirement to merge them**, and merging later is exactly the outage this avoided.
* Each pool has its own audit record, so an answer about a subscriber names the pool that served them.
* On a dynamic pool the same path applies, for the same reason: the new pool has its own blocks and the existing one is not rebuilt.

The cost is slicing the address space in advance and carrying two pools instead of one. It is the price of not disconnecting everyone, and it is usually cheap.

## What about VRFs?

Multi-tenant boxes have a third option: binding pools to **VRFs** (separate routing tables inside the same box), so that the same inside range is served by two pools without overlap. That solves separation between tenants, not capacity: two pools in the same VRF still cannot claim the same range.

# How to know it worked

```
show cgnat pool
show cgnat subscriber <ip from each pool>
show cgnat history
```

Both pools show up with the expected definition, and one subscriber from each returns the predicted block. An existing subscriber keeps the same block as before.

# See also

* [Expanding capacity without dropping subscribers](/s/wiki-en/doc/expanding-capacity-without-dropping-subscribers-R1zYvsfLCT) — the overview
