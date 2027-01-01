# Forwarding on a dynamic pool: the pinned block

This page explains what happens when you configure a forward on a dynamic pool: the subscriber's block gets pinned to it, and that has its own cost and its own record.


:::info
**In short:** on a dynamic pool, the forward **pins the subscriber's block**: it is neither returned on idleness nor handed to anyone else while the forward exists. The command is the same as on the other pools. `show cgnat blocks` shows how many blocks are pinned.

:::

# Why the block gets pinned

On a dynamic pool, the block is handed out on the first flow and returned after the subscriber goes idle. A port pinned inside it would follow the block to the next subscriber. The forward would keep working and would start reaching **another customer**, which is worse than not working, because nothing looks broken.

That is why what gets pinned is not the port, it is the **block**. Configuring a forward on a dynamic pool pins that subscriber's block. A pinned block **is neither returned on idleness nor handed to anyone else** while the forward exists. You still give only the public port.


:::info
Pinning is permanent by definition, and that is the cost: that block leaves the pool's rotation. `show cgnat blocks` counts pinned blocks separately from blocks in use, so you know how much of the pool no idleness will return.

:::

# Three refusals you will run into

| Refusal | What to do |
|---------|------------|
| the block is **with another subscriber right now** (the refusal names who) | wait for that customer to go idle, or serve this one through another port or pool. Taking the block would end their live sessions |
| the subscriber is **beyond the pool's block count** | a dynamic pool is oversold on purpose; for that subscriber there is no block. Expand the public set or serve them through a pool that reaches them |
| the port is **outside the block** of that subscriber | the same rule as deterministic pools: look up the block before choosing the port |

The refusal for an occupied block already appears at `commit check`, before any change on the box.

# After a restart

The block comes back pinned, without you doing anything. Which block is pinned is not state kept separately: it is deduced from the forward itself in the configuration. The configuration coming back is enough, and there is no second place to fall out of date.

# In the log

Pinning a block is recorded as an **allocation** and unpinning it as a **release**, exactly like any other block (RFC 8158). The event belongs to the block, not to the forward:

* a second forward inside an already pinned block does not generate another record;
* the release only goes out when the block's last forward is removed **and** the block actually returns to the pool;
* if the subscriber still has sessions on it, the block becomes an ordinary dynamic block and goes out later, on idleness, with its release.

In dynamic mode, the log is the only record of who held a block. A block held for a year without a record is a mapping nobody can attribute to a subscriber afterwards, and here that is a legal obligation.

There is no separate record for the "pin": the configuration trail already notes every `forward` added or removed, with the operator who did it, and the pinned block is deduced from it.

A configuration is applied with the pools first and the export afterwards, which is the order of every boot. That is why, when export is turned on, the box **re-announces as an allocation** every block pinned at that instant. Without that, the freshly restarted box would hold each of them with no record at all.

# How to know it worked

```
show cgnat blocks                    how many blocks are pinned
show cgnat subscriber 100.64.0.5     says the block is pinned by a forward
```

# See also

* [Port forwarding](/s/wiki-en/doc/port-forwarding-uB5xjjtTNS) — the overview
* [IPFIX logging and audit trail](/s/wiki-en/doc/ipfix-logging-and-audit-trail-mrQPyuvc8g) — the allocation and release record
