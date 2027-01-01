# NAT64 pool: IPv6-only subscribers

This page shows the NAT64 pool: the subscriber that only has IPv6 reaches IPv4 servers through the same public space as CGNAT. It shows where it lives in the VTY and what in it is different from an IPv4 pool.


:::info
**In short:** a pool with an IPv6 `prefix-inside` is a NAT64 pool (RFC 6146). It lives under `nat` > `nat64`, not under `cgnat`. The subscriber is the **delegated prefix**, and each one gets a port block as in IPv4 CGNAT.

:::

# Why the subscriber is a prefix

The subscriber is the **delegated prefix**, not an address. A /128 inside a /64 changes with IPv6 privacy extensions. The prefix is what RADIUS assigns to a person.

# Complete example

```
nat
 nat64
  pool v6
   prefix-inside 2001:db8:1200::/40
   subscriber-length 56
   nat64-prefix 64:ff9b:1::/48
   prefix-outside 203.0.113.0/29
   block-size 2048
   exit
```

* Each /56 of `2001:db8:1200::/40` gets a block of 2048 ports, by the same formula as deterministic mode.
* The subscriber talks to `64:ff9b:1:c000:2:200::` and the server `192.0.2.2` sees the public address and a port from that subscriber's block.
* With the well-known prefix `64:ff9b::/96` (the default), non-global IPv4 addresses — private, documentation, lab — are not reachable, as RFC 6052 requires.

`subscriber-length` and `nat64-prefix` are **mapping** fields: changing either one rebuilds the pool.


:::warning
**The NAT64 pool lives under** `**nat**` **>** `**nat64**`**, not under** `**cgnat**`**.** Written inside `cgnat`, as in versions 0.150.0 to 0.150.11, it is refused at `commit check` and when the saved file is loaded, with the new form in the message. Rewrite the pool under `nat64` before upgrading the box.

:::

* Under `nat64` there are only pools. Interfaces, logging, timeouts and memory stay under `cgnat`, and apply to both kinds of pool.
* A pool name is one pool only, across both levels.

# Screens and commands for NAT64 only

| Command | What it does |
|---------|--------------|
| `show nat64 pool` | shows the NAT64 pools |
| `show nat64 subscriber <IPv6>` | shows a NAT64 subscriber |
| `show nat64 translation <public> <port>` | who was behind a public address and port |
| `clear nat64 subscriber <IPv6>` | clears a NAT64 subscriber |

`show cgnat` still shows the whole box, NAT44 and NAT64:

* `show cgnat translation 203.0.113.3 44100` answers with the subscriber's IPv6 prefix, by the formula.
* `show cgnat subscriber 2001:db8:1200:ab00::10` gives the subscriber's block.
* `show cgnat top` lists subscribers by prefix.

# What stays the same, and what changes

**Deterministic or BPA.** In `mode bpa`, with `max-blocks`, `initial-allocation` and `block-stride`, the NAT64 pool allocates blocks on demand like an IPv4 pool. Each allocation and release goes to the log naming the subscriber by the delegated prefix (see [IPFIX logging and audit trail](/s/wiki-en/doc/ipfix-logging-and-audit-trail-mrQPyuvc8g)).

**These work the same:** `reserve`, `tcp-mss`, `vrf` and `outside-vrf`, `max-sessions`, `max-session-rate`, `utilisation-alarm`, timeouts and `filter`. With two differences:

* `tcp-mss auto` is 20 bytes lower than in an IPv4 pool, because the IPv6 header on the subscriber side is 20 bytes larger.
* The `vrf` of a NAT64 pool is an IPv6 table: two customers can have the same inside prefix in different VRFs, each with its own pool.

**Port forwarding to an IPv6 host.** `forward` points to a host in the subscriber's prefix, and someone on the IPv4 internet reaches that host through the public port:

```
forward tcp 12000 to 2001:db8:1200:ab00::10 8080
```

The public port has to be in the subscriber's own block, as in an IPv4 pool. A second host of the same prefix with the same private port is refused.

**ALG:** only `ftp`, which translates the `EPSV` and `EPRT` of an IPv6 client to the `PASV` and `PORT` of an IPv4 server (RFC 6384). In a NAT64 pool it ships **off** until you write `alg ftp on` (see [Protocols and ALGs](/s/wiki-en/doc/protocols-and-algs-z0NTWXgdda)).

**Refused permanently in a NAT64 pool:**

* `bypass` — an IPv6 packet to the NAT64 prefix only reaches IPv4 translated, so there is no untranslated path;
* the `rtsp`, `sip`, `pptp` and `esp` ALGs, each by name — there is no translation of them between IPv6 and IPv4 to perform;
* prefix-lists on the pool's sides.

# IPv4 for the IPv6-only subscriber (464XLAT)

The subscriber's program that only speaks IPv4 goes through the NAT64 pool via a **CLAT** on their side (a translator in the customer's router). The CLAT learns the `nat64-prefix` from the router advertisements of the subscribers' interface: `ipv6 nd nat64 <prefix>` on that interface (see [Interface configuration](/s/wiki-en/doc/interface-configuration-1Pq7NRieCn)). `commit check` refuses to advertise a prefix that no NAT64 pool translates.

# Routes

A NAT64 pool owes routing two prefixes:

* the `prefix-outside`, like any pool;
* the `nat64-prefix`, on the IPv6 side — this is where subscribers send their traffic for IPv4.

With BGP configured, `commit check` warns when nothing announces the `nat64-prefix` in the IPv6 family. The warning carries the two lines that fix it: `<prefix> next-hop blackhole` under `router static` and `network <prefix>` in the BGP IPv6 family. A pool in a VRF gets the VRF form: `ipv6 route <prefix> blackhole` in the `vrf <name>` block, where `router static` (the main table) does not reach.

# High-availability pair

The pair's mapping comparison covers the NAT64 pool, and failover carries the IPv6 side. An IPv6 address in the `vrrp <vrid>` of the subscribers' interface (the link-local and the global, see [Interface configuration](/s/wiki-en/doc/interface-configuration-1Pq7NRieCn)) makes the IPv6 gateway follow the master.

On a lab pair, service came back in 2.8 to 4.0 seconds across the three measured failures (uplink cable, dataplane stopped, dataplane killed), on the same public address and in the same block. Connections in progress drop, as in IPv4. `commit check` only warns about the NAT64 pool when the pair has no IPv6 virtual router.

# See also

* [NAT64 — IPv6-only subscribers in the same public space](/s/wiki-en/doc/nat64-ipv6-only-subscribers-in-the-same-public-space-ryyEIrqWdV) — the NAT64 pool put into service: routes, PREF64, DNS64, records and the pair
* [Pool configuration](/s/wiki-en/doc/pool-configuration-wkJ1DcmG2Y) — the overview
