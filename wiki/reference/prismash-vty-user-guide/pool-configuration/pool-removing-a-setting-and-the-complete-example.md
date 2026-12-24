# Pool: removing a setting and the complete example

How to remove a setting from a pool with `no`, and a complete example. This page is part of [Pool configuration](/s/wiki/doc/pool-configuration-wkJ1DcmG2Y).

# Removing a setting: `no`

Inside the block, `no <setting>` removes the setting. `no ?` lists what can be removed, and `?` after the word keeps offering the argument:

```
prisma# [edit nat / cgnat / pool residencial] no ?
  alg                  stop choosing for one ALG; the pool takes the device default again
  block-stride         let the pool place a subscriber's extra blocks wherever it has one free
  bypass               stop excluding a prefix from translation
  filter               go back to endpoint-independent filtering
  forward              remove one inbound port forward
  initial-allocation   a new subscriber starts with one block again
  max-blocks           go back to one block per subscriber
  max-session-rate     no per-subscriber session rate cap
  max-sessions         no per-subscriber session cap
  nat64-prefix         go back to the well-known 64:ff9b::/96
  outside-vrf          leave translated traffic where it was
  ports                go back to the device's own port range
  prefix-inside        remove one subscriber prefix
  prefix-list-inside   stop taking the subscribers from a prefix-list
  prefix-list-outside  stop taking the public addresses from a prefix-list
  prefix-outside       remove one public prefix
  reserve              give the reserved blocks back to the formula; this too re-maps subscribers
  subscriber-length    no subscriber length; an IPv6 inside needs one
  tcp-mss              stop clamping the MSS
  timeout              stop overriding one timeout; the pool inherits the global again
  utilisation-alarm    stop alarming on block utilisation
  vrf                  serve every VRF again
```

Removing a timeout, an ALG or a limit **is not the same as setting it to the default value**: the pool goes back to **inheriting** the global one, and the line disappears from the configuration instead of appearing in it with a number. A global `timeout udp 300` changed later applies to the pool again.

## NAT64 pool: IPv6-only subscribers leaving through public IPv4

A pool with an IPv6 `prefix-inside` is a NAT64 pool (RFC 6146): the subscriber that only has IPv6 reaches IPv4 servers through the same public pool, split into port blocks as in IPv4 CGNAT. The subscriber is the **delegated prefix**, not an address: a /128 inside a /64 changes with privacy extensions, and the prefix is what RADIUS assigns to a person.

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

Each /56 of `2001:db8:1200::/40` gets a 2048-port block by the same formula as deterministic mode. The subscriber talks to `64:ff9b:1:c000:2:200::` and the server `192.0.2.2` sees the public address and a port from that subscriber's block. With the well-known prefix `64:ff9b::/96` (the default), non-global IPv4 addresses — private, documentation, lab — are not reachable, as RFC 6052 requires.

`subscriber-length` and `nat64-prefix` are **mapping** fields: changing either one rebuilds the pool.

**Attention:** the NAT64 pool lives under `nat` > `nat64`, not under `cgnat`. Written inside `cgnat`, as in versions 0.150.0 to 0.150.11, it is refused at `commit check` and when loading the saved file, with the new form in the message — rewrite the pool under `nat64` before upgrading the box. Under `nat64` there are only pools; interfaces, logging, timeouts and memory remain under `cgnat`, applying to both kinds of pool. A pool name is a single pool, across both levels. To see only NAT64 there are `show nat64 pool`, `show nat64 subscriber <IPv6>`, `show nat64 translation <public> <port>` and `clear nat64 subscriber <IPv6>`; `show cgnat` still shows the whole box, NAT44 and NAT64.

**Deterministic or BPA.** In `mode bpa`, with `max-blocks`, `initial-allocation` and `block-stride`, the NAT64 pool allocates blocks on demand like an IPv4 pool, and each allocation and release goes to the log naming the subscriber by the delegated prefix (see [IPFIX logging and audit trail](/s/wiki-en/doc/ipfix-logging-and-audit-trail-mrQPyuvc8g)). The other pool settings apply in a NAT64 pool as in an IPv4 pool — `reserve`, `tcp-mss`, `vrf` and `outside-vrf`, `max-sessions`, `max-session-rate`, `utilisation-alarm`, timeouts and `filter` —, with two differences. `tcp-mss auto` is 20 bytes lower than in an IPv4 pool, because the IPv6 header on the subscriber side is 20 bytes larger. And the `vrf` of a NAT64 pool is an IPv6 table: two customers can have the same inside prefix in different VRFs, each with its own pool.

**Port forward to an IPv6 host.** In a NAT64 pool `forward` points to a host in the subscriber's prefix, and whoever is on the IPv4 internet reaches that host through the public port:

```
forward tcp 12000 to 2001:db8:1200:ab00::10 8080
```

The public port must be in the subscriber's own block, as in an IPv4 pool. A second host of the same prefix with the same private port is refused.

**ALG in a NAT64 pool:** only `ftp`, which translates an IPv6 client's `EPSV` and `EPRT` into an IPv4 server's `PASV` and `PORT` (RFC 6384), and which in a NAT64 pool comes **off** until you write `alg ftp on` (see [Protocols and ALGs](/s/wiki-en/doc/protocols-and-algs-z0NTWXgdda)).

**Refused in a NAT64 pool:** `bypass`, permanently — an IPv6 packet to the NAT64 prefix only reaches IPv4 translated, so there is no untranslated path —, and the `rtsp`, `sip`, `pptp` and `esp` ALGs, also permanently, each by name: there is no translation of them between IPv6 and IPv4 to perform.

**IPv4 for the IPv6-only subscriber (464XLAT).** The subscriber's program that only speaks IPv4 goes through the NAT64 pool via a CLAT on its side, and the CLAT learns the `nat64-prefix` from the router advertisements on the subscriber interface: `ipv6 nd nat64 <prefix>` on that interface (see [Interface configuration](/s/wiki-en/doc/interface-configuration-1Pq7NRieCn)). `commit check` refuses to advertise a prefix that no NAT64 pool translates.

**Routes.** A NAT64 pool owes routing two prefixes: `prefix-outside`, like any pool, and `nat64-prefix`, on the IPv6 side — that is where subscribers send their traffic bound for IPv4. With BGP configured, `commit check` warns when nothing advertises the `nat64-prefix` in the IPv6 family, and the warning carries the two lines that fix it: `<prefix> next-hop blackhole` under `router static` and `network <prefix>` under the BGP IPv6 family. A pool in a VRF gets the VRF's form instead: `ipv6 route <prefix> blackhole` in the `vrf <name>` block, where `router static` (the main table) does not reach.

**High-availability pair.** The pair's mapping comparison covers the NAT64 pool, and failover carries the IPv6 side: an IPv6 address in the `vrrp <vrid>` of the subscriber interface (the link-local and the global, see [Interface configuration](/s/wiki-en/doc/interface-configuration-1Pq7NRieCn)) makes the IPv6 gateway follow the master. In a lab pair, service came back within 2.8 to 4.0 seconds in the three failures measured (uplink cable, dataplane stopped, dataplane killed), on the same public address and the same block; connections in progress drop, as with IPv4. `commit check` only warns about the NAT64 pool when the pair has no IPv6 virtual router.

Who was behind a public port: `show cgnat translation 203.0.113.3 44100` answers with the subscriber's IPv6 prefix, by the formula. The reverse: `show cgnat subscriber 2001:db8:1200:ab00::10` gives the subscriber's block, and `show cgnat top` lists subscribers by prefix.

## Three settings cannot be removed, and the box says so

`block-size`, `policy` and `mode` **always have a value**. There is no pool without a block size, without a policy and without a mode - so `no block-size 512` would have nothing to mean: removing the line would not remove the setting, it would only make the configuration stop saying what the pool is doing, while the pool keeps doing it. The box refuses and says what to type instead:

Typing `no block-size 512` inside the pool is refused, and the refusal says what to do instead:

```
error: block-size cannot be removed
    every pool has one, so there is no state without it
    set the value you want instead: block-size <64-32768>
```

`policy` and `mode` answer the same way, swapping the field name and what to type instead: `policy interleaved|blocked` and `mode deterministic|bpa`.

To change any of the three, type the value you want. They are mapping fields: the change rebuilds the pool and requires `commit remap`.

## `ports`, `vrf` and `outside-vrf` have an "unstated" state

These three accept `no`, and the state they return to is not a value - it is its **absence**, which means something else:

| Command | What it returns to |
|---------|--------------------|
| `no ports` | the box's own port range |
| `no vrf` | serves **all** VRFs, which is not the same answer as `vrf 0` |
| `no outside-vrf` | leaves translated traffic where it already was |

All three are also mapping fields: removing them rebuilds the pool.

## Removing something that is not there is refused

`no prefix-inside 10.0.0.0/8` on a pool that does not have that prefix is refused, with the prefix written back. The pool keeps the prefix you wanted, and almost always what happened was a typo:

```
error: the pool has no prefix-inside 10.0.0.0/8
```

On the other hand, `no timeout udp` on a pool that does not override the UDP timeout is accepted silently: the resulting state is exactly the requested state - this pool overrides nothing.

# Complete example

```
configure
 nat
  cgnat
   pool residencial
    prefix-inside 100.64.0.0/10
    prefix-outside 203.0.113.0/24
    block-size 512
    ports 1024 65535
    policy interleaved
    mode deterministic
    timeout udp 300
    timeout tcp-established 7440
    max-sessions 2000
    max-session-rate 200
    utilisation-alarm 85
    tcp-mss auto
    alg ftp on
    alg pptp on
    bypass destination 198.51.100.0/24
    exit
   exit
  exit
 interface enp1s0
  cgnat inside
  exit
 interface enp2s0
  cgnat outside
  exit
 show configuration compare
 commit check
 commit comment "pool residencial inicial"
 exit
save
```

The fields inside the pool are the same as always. What changed is the path to it: the single-line form (`nat cgnat pool residencial`, or the older `cgnat pool residencial`) **is no longer accepted**, neither typed nor in a saved file. After upgrading a box, run `save` before restarting: it rewrites the file already in the `nat` > `cgnat` block, and the next boot reads the whole file.

# See also

* [Pool configuration](/s/wiki/doc/pool-configuration-wkJ1DcmG2Y) — the page that brings this subject together
