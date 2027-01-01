# Expanding capacity without dropping subscribers

This page shows how to add capacity to a CGNAT in production. There is a path that drops every subscriber in the pool and one that drops nobody; here you see both and when each one applies.


:::info
**In short:** on a deterministic pool, each subscriber's address and block are **computed** by a formula. Growing the pool changes the formula and drops all its sessions. To drop nobody, add the capacity as **a second pool**, with another subscriber range. Before any change, run `commit check`.

:::

# Why expanding is dangerous here

On a **deterministic** pool, the mapping is `subscriber index → (public address, port block)`, **computed** from the pool's address sets, the block size, the port range and the policy. Think of a division: subscriber number N lands on the address and block the math says.

Anything that changes the **divisor** (for example, the number of public addresses) changes the answer for almost everyone. Each subscriber changes address or block, and every session in the pool ends.

# The two paths

| Path | Who drops | When to use it |
|------|-----------|----------------|
| [Grow the pool with `commit remap`](/s/wiki-en/doc/growing-the-pool-with-an-outage-commit-remap-PilprC4iDP) | **every** session in the pool, at the instant of the commit | small pool, agreed window, or the second pool cannot be arranged |
| [Add a second pool](/s/wiki-en/doc/growing-without-an-outage-a-second-pool-Sk0Hj5sxjR) | nobody    | when you can set aside a new range of the subscriber space for the new capacity |

# What does not change, even in the worst case

* **Past answers remain resolvable.** The trail records the complete definition, dated in UTC, at every change. A request about last month is answered with last month's definition.
* **Nothing is corrupted.** Sessions end; they do not become wrong.
* **The log stays complete.** In dynamic mode, the allocation and release events are not affected, and replacing the pool closes every block it held with a release. In deterministic mode there are none to affect, except the blocks handed out from a `reserve`, which are also closed.

# What is not offered, on purpose

* **Graceful migration.** There is no mode in which old sessions keep the old mapping while new ones use the new one. That would mean two mappings for one subscriber, and the **reverse arithmetic** (the math that recovers the subscriber from the public address and port, the reason deterministic mode exists) could not tell them apart. A box that answered a court order with *"it depends on which of the two definitions was in effect for that specific session"* would have given up what it was built to offer.
* **Automatic capacity growth.** For the same reason: a mapping that changes without anyone ordering it is a mapping nobody can reconstruct.

# The pages on this topic

| Page | What it answers |
|------|-----------------|
| [What each change moves](/s/wiki-en/doc/what-each-change-moves-rV8VgH2KMu) | Which pool settings re-map subscribers and which are applied in place |
| [Measure first: commit check](/s/wiki-en/doc/measure-first-commit-check-MusirhVyhh) | How many subscribers will move, before you apply |
| [Dynamic pool: capacity is per worker](/s/wiki-en/doc/dynamic-pool-capacity-is-per-worker-e63gAyw9eX) | Why a BPA pool refuses with free blocks, and `rebalance` |
| [Growing the pool with an outage: commit remap](/s/wiki-en/doc/growing-the-pool-with-an-outage-commit-remap-PilprC4iDP) | The procedure in a maintenance window |
| [Growing without an outage: a second pool](/s/wiki-en/doc/growing-without-an-outage-a-second-pool-Sk0Hj5sxjR) | The procedure that drops nobody |

# How to know it worked

```
show cgnat pool
show cgnat subscriber <ip from each pool>
show cgnat history
```


:::success
Each pool listed with the expected definition, one subscriber from each returning the predicted block, and the trail recording the change with the operator who made it. On a dynamic pool, `show cgnat blocks` counts allocations again after the change.

:::

# See also

* [Deterministic and BPA — concepts and mapping](/s/wiki-en/doc/deterministic-and-bpa-concepts-and-mapping-NMOHVImQiU) — the arithmetic that makes this unavoidable
* [Sizing and requirements](/s/wiki-en/doc/sizing-and-requirements-IHPnUSMSom) — the public address math
* [commit, rollback and save](/s/wiki-en/doc/commit-rollback-and-save-HVsz5GElE1) — why `commit remap` exists
