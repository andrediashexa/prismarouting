# What each change moves

This page lists, setting by setting, what happens to a pool's subscribers when you change its configuration. Check it before any change in production.


:::info
**In short:** prefixes, `block-size`, `ports`, `policy`, `mode`, prefix lists, `reserve`, `vrf` and `outside-vrf` **rebuild the pool** and end its sessions. Timeouts, ALGs, `filter`, limits, forwards and the like are applied in place, without dropping anyone.

:::

# Changes that re-map or rebuild the pool

| Change | What moves |
|--------|------------|
| adding or removing a public prefix | the divisor changes: **every** subscriber |
| changing `block-size` | blocks per address change: almost everyone. Only those whose block starts on the same port stay put |
| changing `ports` | same as block size |
| changing `policy` | `interleaved` and `blocked` divide the index in different ways: **everyone** |
| changing `mode` | `deterministic` and `bpa` are not the same mapping (see the note below) |
| adding or removing an **inside** prefix | changes the index of every address after it |
| changing the pool's `prefix-list-inside` or `prefix-list-outside`, or an entry of the list it uses | the same as typing the prefixes (see below) |
| changing `reserve` | the capacity the formula can use changes (see below) |
| changing `vrf` or `outside-vrf` | **no subscriber moves**, and even so every session in the pool ends |

Details that matter:

* `**mode**` is the only mapping change that `commit` does **not** refuse. The count is only made when the pool in effect and the new one are both deterministic, so changing the mode is applied without the `commit remap` warning.
* **Prefix lists:** what counts is the set of addresses the list resolves to. If it changes, the pool is rebuilt, and on a deterministic pool `commit` makes the count and asks for `commit remap`. `show configuration compare` shows the new sets under each pool affected.
* `**reserve**`**:** with `interleaved`, **nobody moves**: only subscribers above the new capacity lose their block. With `blocked`, the divisor is the block count, and almost everyone moves. In both cases it is a capacity change and calls for `commit remap`.
* `**vrf**` **and** `**outside-vrf**`**:** the arithmetic does not change, so `commit` does not ask for `commit remap`, but the pool is rebuilt.

# Changes applied in place

Timeouts, ALGs, `filter`, `max-blocks`, `initial-allocation`, `block-stride`, `tcp-mss`, per-subscriber limits, `utilisation-alarm`, forwards and bypass: **nothing** moves. These are settings applied in place, on a pool carrying traffic.

# On a dynamic pool there is no refusal


:::warning
**On a dynamic pool (**`**mode bpa**`**),** `**commit**` **does not warn you.** Counting who moves only makes sense where the block is a formula. On a `mode bpa` pool, changing prefix, block size, port range, policy, VRF or mode rebuilds the pool all the same: every session in it ends at the instant of the `commit`. But `commit` goes through without asking for `commit remap` and without printing any count.

:::

The blocks the pool held are released with one `natEvent 17` each, stamped at the instant of the change, so the log stays closed. Treat the change as the outage it is:


1. schedule a window and give notice;
2. apply;
3. run `show cgnat blocks` to see blocks being allocated again.

# Next step

[Measure first: commit check](/s/wiki-en/doc/measure-first-commit-check-MusirhVyhh)
