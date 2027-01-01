# Bypass and what rebuilds a pool

This page says which traffic goes out without translation and which configuration changes bring a pool down. Read it before changing a pool that already has traffic.


:::info
**In short:** `bypass` makes a prefix go out without translation and **without using a port**. Changing the **mapping** rebuilds the pool (and drops the sessions); changing the rest is applied while the pool keeps passing traffic.

:::

# Traffic that is not translated

`bypass` makes a prefix go out without translation and, what matters just as much, **without allocating anything**.

The second half is the one usually missing in other equipment. A bypass applied *after* allocation goes out untranslated, but has already consumed a port from the block of a subscriber who never needed it. Here both properties (not translating and not allocating) are verified on the packet.

Traffic from a subscriber destined **to the box itself** (the gateway, the uplink address, its SSH or DNS) also passes without translation and without a session.

# What changes without rebuilding the pool

The rule: **changes the mapping → rebuilds; does not change it → applied in place.** Rebuilding drops the pool's sessions.

| Rebuilds the pool (it is mapping) | Applied on a pool with traffic |
|-----------------------------------|--------------------------------|
| Prefix: `prefix-inside` and `prefix-outside`, or what the lists of `prefix-list-inside` and `prefix-list-outside` resolve to | Timeouts                       |
| `block-size`, `ports`             | ALGs                           |
| `policy`, `mode`                  | Limits                         |
| `vrf`, `outside-vrf`              | MSS                            |
| `reserve`                         | Bypass, port forwards          |
| In a NAT64 pool: `subscriber-length` and `nat64-prefix` | `max-blocks`, `initial-allocation` |

Changing a prefix-list a pool uses rebuilds that pool, as changing the typed prefix does.

This is not optimization, it is correctness. Dropping the whole subscriber base to turn off an ALG, limit an infected machine or give a customer an inbound port is not a change anyone would ask for.

# See also

* [Deterministic and BPA — concepts and mapping](/s/wiki-en/doc/deterministic-and-bpa-concepts-and-mapping-NMOHVImQiU) — the overview
* [Pool configuration](/s/wiki-en/doc/pool-configuration-wkJ1DcmG2Y) — where the theory becomes a configurable field
