# When a subscriber's block fills up

This page helps the NOC when a single subscriber stops browsing, the box is healthy and the neighbors feel nothing. It shows how to confirm that the subscriber's block filled up, what to do, and how to stop an infected host from consuming the whole pool.


:::info
**In short:** each subscriber gets a **port block** (a range of ports on a public address, for that subscriber only). If the block fills up, the subscriber is dropped and the log records `natEvent 12`. `show cgnat subscriber <ip>` tells you which of three reasons caused the refusal, and each reason calls for a different action.

:::

# The symptom

By default, a subscriber who fills the block **is dropped**, and the log records `natEvent 12`. This is correct, but it is bad for support:

* the customer is left without internet;
* the equipment reports nothing abnormal;
* the operator has nothing to point at when the customer calls.

Often the culprit is not the customer. An infected host opens thousands of sessions and exhausts its **own** block. The neighbors who share the same public address are not affected: that is why there is one block per subscriber. And that is exactly why the CGNAT gets blamed for an infection on the other side of the access network.

# Finding out whether that is it


1. Look up the subscriber by their private address:

   ```
   show cgnat subscriber 100.64.3.19
   ```
2. Find the refusals line in the response:

   ```
   sessions 4   refusals: ports 0, session cap 6, rate cap 0
   ```

   Above it come the blocks the subscriber holds: public address, port range and how many ports are in use. An extension block is marked as such. Each refusal counter that is not zero gets a line below it explaining what it means.
3. See which counter went up. There are **three separate counters, and each one leads to a different action**:

| Counter | What it means | What to do |
|---------|---------------|------------|
| `ports` | the subscriber's block is full for that protocol | sell more ports, or raise `max-blocks` (on a deterministic pool, this requires `reserve`) |
| `session cap` | the subscriber is at the configured limit | the limit is working, or it is too low for this customer |
| `rate cap` | the subscriber opens sessions faster than allowed | usually it is an infection, not the customer |


:::info
A single counter for all three would answer nothing. The split is the difference between knowing that "something was refused" and knowing whether you sell more ports, adjust a limit or call the customer to warn of an infection.

:::

## The case the counters do not show (BPA pool)

On a **BPA** pool (dynamic block allocation: the block is handed out when the subscriber shows up) there is a case none of the three counters shows. It is the subscriber who does **not hold a block yet** and is refused because their **worker**'s slice ran out. The worker is the processor core that handles that subscriber's packets. This can happen even when another worker's slice has free blocks.

For this subscriber, `show cgnat subscriber` shows their worker on the first line. Below, instead of the refusals line, it says the subscriber has no live state: no block, no sessions. `show cgnat blocks` shows how many blocks of each slice are in use. What the pool guarantees whatever the address, and what to do in this case, is in [Expanding capacity without dropping subscribers](/s/wiki-en/doc/expanding-capacity-without-dropping-subscribers-R1zYvsfLCT).

## Finding who is near the limit before anyone calls

```
show cgnat top
```

It lists the most loaded subscribers, with the ports each one has in use, for example `3/512`. The number is the one for the fullest protocol, because TCP and UDP each get all the ports of the block. The `tcp` and `udp` columns show both.

# What to do next: the pages on this topic

| Page | What it answers |
|------|-----------------|
| [How many are near the limit: the histogram and the alarm](/s/wiki-en/doc/how-many-are-near-the-limit-the-histogram-and-the-alarm-0JPK03Q0rf) | Is it an infected customer or a badly sized pool? How do you get warned before exhaustion? |
| [Extended blocks and the reserve](/s/wiki-en/doc/extended-blocks-and-the-reserve-x0x3HztwER) | How to give a second block to someone who filled theirs, and why a deterministic pool needs `reserve` |
| [Start small and grow only those who need it](/s/wiki-en/doc/start-small-and-grow-only-those-who-need-it-N3YfZ69rOe) | How to combine `block-size`, `max-blocks` and `initial-allocation` to serve different profiles |
| [Where the extra blocks land](/s/wiki-en/doc/where-the-extra-blocks-land-16egHr9HJ0) | Address pairing and `block-stride` |
| [Per-subscriber limits](/s/wiki-en/doc/per-subscriber-limits-taL61qbA17) | `max-sessions` and `max-session-rate`, and what they do not refuse |

# How to know it worked

```
show cgnat subscriber <subscriber ip>
show cgnat top
```


:::success
All three refusals at zero and the subscriber far from the block total: the problem is not here. If `rate cap` climbs on its own, you found an infection before the customer called.

:::

# See also

* [Pool configuration](/s/wiki-en/doc/pool-configuration-wkJ1DcmG2Y) - `max-blocks`, `reserve`, `initial-allocation`, `block-stride`, `max-sessions` and `max-session-rate`
* [Monitoring and SNMP](/s/wiki-en/doc/monitoring-and-snmp-GxrrkTSEJT) — the subscribers near the limit and the refusals, seen from the NMS
* [Sizing and requirements](/s/wiki-en/doc/sizing-and-requirements-IHPnUSMSom) — choosing `block-size` so this is rare
* [Expanding capacity without dropping subscribers](/s/wiki-en/doc/expanding-capacity-without-dropping-subscribers-R1zYvsfLCT) — when the whole pool, not one subscriber, is at the limit
