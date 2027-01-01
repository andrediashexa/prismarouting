# NAT64: the pool's fields

This page is the reference for the fields of a pool under `nat` > `nat64`: what each one does and which ones drop sessions when they change.

# What lives in `nat64` and what lives in `cgnat`

`nat64` holds pools and nothing else. The interfaces, the logging, the timeouts and the memory stay under `cgnat`, shared by both kinds of pool.

A pool name is one pool across both levels: there is no `v6` under `cgnat` and another `v6` under `nat64`.

# The fields

| Field | What it does for you |
|-------|----------------------|
| `prefix-inside <IPv6 prefix>` | the subscribers' prefixes; may repeat. IPv6 is what makes the pool NAT64, and an inside is of one family only |
| `subscriber-length <32-128>` | the length of one subscriber's prefix. Required on a NAT64 pool; no `prefix-inside` may be longer than it |
| `nat64-prefix <IPv6 prefix>` | where IPv4 destinations are (RFC 6052); `no nat64-prefix` goes back to `64:ff9b::/96` |
| `prefix-outside <IPv4 prefix>` | the public space, as in an IPv4 pool; never IPv6 |
| `block-size`, `ports`, `policy` | each subscriber's block, by the same formula as an IPv4 pool |
| `mode deterministic` or `mode bpa` | block by formula or on demand. Under `mode bpa`, `max-blocks`, `initial-allocation` and `block-stride` apply, as in an IPv4 pool |
| `reserve` | extra blocks for whoever fills their own, on a deterministic pool; logged by prefix |
| `forward <proto> <port> to <IPv6 host> <port>` | pins a public port of the subscriber's block to one host of their prefix. See [Port forwarding](/s/wiki-en/doc/port-forwarding-uB5xjjtTNS) |
| `tcp-mss` | MSS clamping both ways; `auto` is 20 below IPv4's, the IPv6 header's extra size |
| `vrf`, `outside-vrf` | the subscribers' IPv6 table and the IPv4 table translated traffic leaves by. Two customers may have the same inside prefix and the same NAT64 prefix in different VRFs |
| `max-sessions`, `max-session-rate`, `utilisation-alarm` | the same limits and the same alarm as an IPv4 pool |
| `alg ftp on` | FTP64 (RFC 6384): translates the IPv6 client's EPSV/EPRT into the IPv4 server's PASV/PORT. **Off unless you ask**, unlike the IPv4 ALGs |

The **MSS** is the largest amount of data TCP puts in one packet. A **VRF** is a separate routing table inside the same box.


:::warning
**Changing the mapping rebuilds the pool and drops its sessions.** This holds for prefixes, `subscriber-length`, `nat64-prefix`, `block-size`, `ports`, `policy`, `mode`, `reserve` or VRF, as in an IPv4 pool. See [Pool configuration](/s/wiki-en/doc/pool-configuration-wkJ1DcmG2Y).

:::

# See also

* [NAT64: limits](/s/wiki-en/doc/nat64-limits-YsmvhgdTS7)
* [NAT64 — IPv6-only subscribers in the same public space](/s/wiki-en/doc/nat64-ipv6-only-subscribers-in-the-same-public-space-ryyEIrqWdV)
