# Workers and handoff: why each subscriber has an owner

This page explains how the box splits the work among CPU cores without them competing for the same memory, and how that affects the sizing of a BPA pool.


:::info
**In short:** each subscriber has an **owner worker**, calculated from the packet itself. Their packets, in both directions, are taken to that worker before translation. In BPA, this makes oversubscription measured **per worker**: size against the floor that `show cgnat pool` shows.

:::

# The problem

A **worker** is a CPU core dedicated to processing packets. Each subscriber's session state and port map live **on a single worker, lock-free** (with no lock on shared access, which makes everything faster).

That is only safe if **both directions of a subscriber reach the same worker**. The card's **RSS** (the function that spreads packets among the cores) does not give that guarantee: outbound it hashes on the private address, inbound on the public one.

# The solution: the handoff

The box forwards the packet to the worker that owns the subscriber **before** translating. This is the **handoff** (passing the packet from one worker to another), and it is verified on real packets, not on counters.

The owner is calculated **from the packet itself, by arithmetic**. On the return path, it comes from the public address and the port. That is what eliminates a table shared between workers.

In the drawing, notice that the outbound and return packets reach different workers, but both end up at the same owner.

```mermaid
%%{init: {"theme": "base", "themeVariables": {"fontSize": "15px", "primaryColor": "#FFFFFF", "primaryBorderColor": "#B9C8BE", "primaryTextColor": "#14211A", "lineColor": "#6F8277", "edgeLabelBackground": "#FFFFFF", "clusterBkg": "#F5F8F6", "clusterBorder": "#D5E0D8", "actorBkg": "#FFFFFF", "actorBorder": "#B9C8BE", "noteBkgColor": "#FFF6DF", "noteBorderColor": "#E5B84A", "signalColor": "#4F6157", "signalTextColor": "#14211A", "sequenceNumberColor": "#FFFFFF"}, "flowchart": {"curve": "basis", "padding": 14, "nodeSpacing": 36, "rankSpacing": 70}}}%%
flowchart LR
    A["Subscriber<br/><small>100.64.0.5</small>"]
    S["Website on the Internet"]
    subgraph caixa["Prisma"]
        W1["Worker 1<br/><small>received the outbound packet</small>"]
        W2["Worker 2<br/><small>received the return packet</small>"]
        W3(["<b>Worker 3</b><br/><small>owner of the subscriber:<br/>translates</small>"])
    end
    A -- "outbound: hash on the private address" --> W1
    S -- "return: hash on the public address" --> W2
    W1 -- "handoff: owner from the private address" --> W3
    W2 -- "handoff: owner from the public address and port" --> W3
    classDef prisma fill:#2FB52F,stroke:#1E8F1E,color:#FFFFFF
    class W3 prisma
```

## Separating who receives from who translates

With `cgnat-workers <n>`, under `system` > `cpu`, only the last `n` workers own subscribers and translate. The others only receive packets from the card and hand them to the owner. Without this setting, every worker does both. The page [Sizing and requirements](/s/wiki-en/doc/sizing-and-requirements-IHPnUSMSom) says how to choose.

# In BPA, the pool is sliced per worker

Allocating blocks would be state shared between workers. To avoid that, the blocks of a dynamic pool are **divided among the workers**, and each worker only hands a subscriber blocks from its own slice.

A subscriber's worker is fixed by their address, not by a counter. So nothing balances the slices.


:::warning
**In BPA, oversubscription is measured per worker, not across the whole pool.** One slice can run out while another still has free blocks, and a subscriber can be refused with blocks to spare right next door.

:::

That is why `show cgnat pool` shows, below the capacity, the number the pool **guarantees** for any set of subscribers, when that number is lower than the capacity. **That floor is what you size a BPA pool against.**

| Situation | Loss relative to capacity |
|-----------|---------------------------|
| Inside addresses handed out in sequence from the start of the range (a DHCP pool filling from the bottom up) | Zero                      |
| Small pools with many workers | Large                     |

In deterministic mode there is no slice to lose: the block is the math, and the floor equals the capacity.

## Lending between workers (`rebalance`)

There is a mechanism that lends a free block from one worker to another. It runs in the one-second cycle in which the box already expires idle blocks. It works, but **it ships off**. `rebalance enable`, under `nat` > `cgnat`, turns it on.

* Measured with subscribers that retry on their own, it nearly removes the refusals of the slice that ran out, at the cost of a few first-attempt refusals on the workers that lend.
* Under an even load it does not help and can make things slightly worse. That is why it ships off.

Size by the floor.

# Next step

* [Bypass and what rebuilds a pool](/s/wiki-en/doc/bypass-and-what-rebuilds-a-pool-h7D2crEhnC)
