# Pool: mapping fields

This page lists the fields that define a pool's **mapping**: who the subscribers are, which public addresses they go out through and in which port blocks. Changing any of them rebuilds the pool.


:::warning
**Every field on this page drops the pool's sessions when it changes**, and the change requires `commit remap`. See the split in [Pool configuration](/s/wiki-en/doc/pool-configuration-wkJ1DcmG2Y).

:::

# Example

```
prisma# [edit nat / cgnat / pool residencial] prefix-inside 100.64.0.0/22
prisma# [edit nat / cgnat / pool residencial] prefix-outside 203.0.113.0/28
prisma# [edit nat / cgnat / pool residencial] block-size 512
prisma# [edit nat / cgnat / pool residencial] policy interleaved
prisma# [edit nat / cgnat / pool residencial] mode deterministic
```

Subscribers in `100.64.0.0/22` go out through the addresses of `203.0.113.0/28`, in blocks of 512 ports, with neighbors spread across different public addresses, and each one's block calculated by the formula.

# Prefixes: who comes in and where they go out

| Command | Argument | What it defines |
|---------|----------|-----------------|
| `prefix-inside <prefix>` | `<A.B.C.D/M\|X:X::X:X/M>` | inside prefix (the subscribers); can repeat. IPv6 makes the pool a NAT64 pool ([NAT64 pool](/s/wiki-en/doc/nat64-pool-ipv6-only-subscribers-JQgxotuV7L)) |
| `prefix-outside <prefix>` | `<A.B.C.D/M>` | public prefix; can repeat |
| `subscriber-length <n>` | `<32-128>` | NAT64 only: the length of **one** subscriber's IPv6 prefix — the delegated prefix, for example `56` |
| `nat64-prefix <prefix>` | `<X:X::X:X/M>` | NAT64 only: where the IPv4 destinations live (RFC 6052); when absent, `64:ff9b::/96` applies |

* Both sides are mandatory. `commit` refuses a pool without `prefix-inside` or without `prefix-outside` (or without the `prefix-list-inside`/`prefix-list-outside` for that side, in [Pool: prefix-list, port range and reserve](/s/wiki-en/doc/pool-prefix-list-port-range-and-reserve-gg1yV8cijM)).
* `prefix-outside` and `bypass` are IPv4. `prefix-inside` is IPv4 or, in a NAT64 pool, IPv6 — never both in the same pool.
* A prefix with host bits (`100.64.0.1/10`) is refused, stating which network it names (`100.64.0.0/10`).
* A `/0` is refused: every address is neither a pool nor a bypass.

Up to 0.148.2, `prefix-inside` and `prefix-outside` were called `inside` and `outside`. The old names are still read — from a saved configuration, from a rollback revision or typed —, but the box only writes the new ones, and `?` only offers the new ones. The role of an interface in CGNAT (`interface <name> inside|outside`) has not changed.

# Blocks and ports

| Command | Argument | What it defines |
|---------|----------|-----------------|
| `block-size <n>` | `<64-32768>` | ports per block, a power of two; default `512`. A number that is not a power of two is refused with the two nearest powers |
| `ports <min> <max>` | `<1-65535> <1-65535>` | usable port range; when absent, the device's own range applies |
| `reserve <n>` | `<0-65535>` | blocks of **each** public address kept out of the formula, to give to whoever fills up theirs; `0` = none. Only in `mode deterministic` |

The `ports` checks and the reserve are explained in [Pool: prefix-list, port range and reserve](/s/wiki-en/doc/pool-prefix-list-port-range-and-reserve-gg1yV8cijM).

# Policy: neighbors together or spread out

| Command | What it defines |
|---------|-----------------|
| `policy interleaved` | neighbors on distinct public addresses; this is the default |
| `policy blocked` | neighbors on the same public address |

`interleaved` spreads neighbors across distinct public addresses. This dilutes the impact of a reputation block on one IP: if a site blocks an address, fewer neighbors go down together.

# Mode: deterministic or BPA

| Command | What it defines |
|---------|-----------------|
| `mode deterministic` | by formula, with no allocation log: the subscriber is found from the configuration in effect. This is the default. Only the block handed out from the reserve is logged |
| `mode bpa` | BPA: blocks allocated on demand, each allocation logged. This is the mode Prisma recommends |


:::warning
**In BPA, the record is the only proof of who used a port.** Configure the export (`logging` under `cgnat`, see [CGNAT configuration](/s/wiki-en/doc/cgnat-configuration-MXpSfxcJsb)). `commit` does not warn you when it is missing; what says whether the box exports is `show cgnat logging`.

:::

# VRF

A **VRF** is a separate routing table inside the same box, as if they were different routers.

| Command | Argument | What it defines |
|---------|----------|-----------------|
| `vrf <n>` | `<0-4294967295>` | the VRF whose subscribers this pool serves; absent = all |
| `outside-vrf <n>` | `<0-4294967295>` | the VRF the translated traffic leaves through; absent = leaves it where it was |

# See also

* [Pool configuration](/s/wiki-en/doc/pool-configuration-wkJ1DcmG2Y) — the overview
* [Pool: timeouts and per-subscriber limits](/s/wiki-en/doc/pool-timeouts-and-per-subscriber-limits-XlbI9aVX9Q) — the next page
