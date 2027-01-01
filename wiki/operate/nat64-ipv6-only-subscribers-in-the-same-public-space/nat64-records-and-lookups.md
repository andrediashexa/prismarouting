# NAT64: records and lookups

This page shows how a NAT64 subscriber appears in the records and which commands answer "who was behind this address and port".


:::info
**In short:** the logging is the CGNAT's. The difference is that the subscriber is **always** named by the delegated prefix. To look things up, use `show nat64`; for the whole box, `show cgnat`.

:::

# How the records look

The logging is configured under `cgnat` and follows the same rules as the CGNAT. The rest is in [IPFIX logging and audit trail](/s/wiki-en/doc/ipfix-logging-and-audit-trail-mrQPyuvc8g).

The subscriber appears **always by the delegated prefix**, never by the internal index the pool's arithmetic uses. That index, read as an IPv4 address, would point at an unrelated customer.

| Where | How a NAT64 subscriber appears |
|-------|--------------------------------|
| IPFIX | a template of its own: `sourceIPv6Address` (the prefix's network address) and `sourceIPv6PrefixLength` (the `subscriber-length`) in place of the IPv4 source address, with the public address, the block's start and end and the pool |
| Syslog | `subscriber="2001:db8:1200:ab00::/56"` |
| RADIUS | the Delegated-IPv6-Prefix is what ties the prefix to a person |
| Configuration trail (`show cgnat history`) | the pool recorded by its IPv6 inside prefix, its `subscriber-length` and its `nat64-prefix`; this lets the mapping of any instant be recomputed |

The events are the IPv4 ones: allocation, release and block exhausted. Block exhausted is recorded once per interval, however many packets are refused.


:::info
**A deterministic pool produces no block events**, as with IPv4. The mapping is the formula plus the dated configuration in the trail. To answer a court order about a deterministic pool, the proof is the trail; for a `mode bpa` pool, it is the exported record.

:::

# Looking up and clearing

The `show nat64` commands answer for NAT64 only. If you ask about an IPv4 subscriber, or about a public address of a CGNAT pool, they refuse and say which `show cgnat` answers it.

`show cgnat` still shows the whole box: NAT44 and NAT64 share the session table, the blocks and the public space.

| Command | What it answers |
|---------|-----------------|
| `show nat64 pool` | the NAT64 pools as the dataplane holds them, the ones carrying an `inside6` row. With none, the answer is `no NAT64 pools configured` |
| `show nat64 subscriber <IPv6 address>` | everything about one subscriber, by **any** address inside their prefix: the public address and the block |
| `show nat64 translation <public address> <port>` | who was behind that address and port: the subscriber's prefix, the pool and the block. On a deterministic pool, the answer holds for any instant (it is the formula). On a `mode bpa` pool, only for now; for the past, the answer is the record |
| `clear nat64 subscriber <IPv6 address>` | ends every session of one subscriber, by any address of the prefix. On a `mode bpa` pool, the block becomes free again after the hold-down |
| `show cgnat top`, `blocks`, `forward`, `alg`, `drops`, `memory` | both kinds of pool together; `top` names a NAT64 subscriber by its prefix |

# How to know it worked


1. Check that the pool reached the dataplane:

   ```
   show nat64 pool
   ```

   The pool appears with its `inside6` row.
2. Look up a subscriber by any address of their /56:

   ```
   show nat64 subscriber 2001:db8:1200:ab00::10
   ```

   The answer gives their public address and block.
3. Send traffic from that subscriber to an IPv4 destination and check the way back, with a public address and a port inside their block:

   ```
   show nat64 translation 203.0.113.3 44100
   ```

   The answer is the subscriber's prefix. `show cgnat top` shows the subscriber by prefix, with the ports in use.
4. At the collector, a `mode bpa` pool's record carries the prefix: `sourceIPv6Address` and `sourceIPv6PrefixLength` in IPFIX, `subscriber="…/56"` in syslog.


:::success
The pool listed in `show nat64 pool`, the subscriber with the right block in `show nat64 subscriber`, the translation answering with their prefix and the collector receiving the record with the prefix: your IPv6-only subscribers are leaving through the CGNAT's same public space, and every port is still answerable.

:::

# See also

* [NAT64 — IPv6-only subscribers in the same public space](/s/wiki-en/doc/nat64-ipv6-only-subscribers-in-the-same-public-space-ryyEIrqWdV)
