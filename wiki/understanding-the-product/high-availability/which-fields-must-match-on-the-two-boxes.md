# Which fields must match on the two boxes

This page lists the pool fields that must match between the two boxes of a pair, and what the check does when it cannot compare.


:::info
**In short:** the fields that change the **mapping** (the math that gives address and block) must be the same. The others may differ. When the check does not know, it says it does not know, never that the boxes agree.

:::

# The fields

In deterministic mode, the subscriber's public address and port block are a function of the pool definition. What must match is exactly what changes that math. It is the same list of fields that, when changed, drops the pool's sessions.

| Must be the same on both boxes | May differ |
|--------------------------------|------------|
| `prefix-inside`, `prefix-outside`, or what `prefix-list-inside` and `prefix-list-outside` resolve to | `timeout ...` |
| `block-size`, `ports`          | `alg` for each protocol, `tcp-mss` |
| `policy`, `mode`               | `bypass source`, `bypass destination` |
| `reserve`                      | `max-sessions`, `max-session-rate` |
| `vrf`, `outside-vrf`           | `forward ...`, `block-stride`, `max-blocks`, `utilisation-alarm` |
| `subscriber-length`, `nat64-prefix` (NAT64 pool) | `initial-allocation`, `filter` |

The dataplane changes the right-hand column on a pool that is passing traffic, and none of these settings moves any subscriber. Two boxes that differ only there are correct. Warning about them would teach the operator to ignore the warning that matters.

# What the check never does

It can say "differ", "agree" or "don't know", and the third answer **never** becomes the second.

| Situation | What the box says |
|-----------|-------------------|
| There is no peer file | That there is none, and that this is not agreement |
| The file is empty, truncated or has no pool at all | The reason, never "same" |
| The file has a line this VTY cannot read | Which line, because the pool compared would not be the one the peer has |
| The dataplane does not respond | That it stopped there: without it, this box does not know what it maps itself |


:::warning
The peer's file is a **copy**, and a copy has an age. That is why the report shows the date next to the fingerprint. A fingerprint that matches a configuration the other box stopped using last week is the same false agreement the check exists to remove. **Copy it again whenever you change the peer.**

:::

# Next step

* [Running the pair day to day](/s/wiki-en/doc/running-the-pair-day-to-day-G7l1h8I6xP)
