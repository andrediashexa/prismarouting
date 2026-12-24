# NAT64: IPv6-only subscribers going out through public IPv4

Subscribers who get only IPv6 (FTTH or mobile access, with a delegated prefix) reaching the IPv4 internet through the same public space as the CGNAT, divided into port blocks.

## What you will build

```mermaid
flowchart LR
    S["IPv6-only subscriber<br/>2001:db8:1200::/48<br/>a /56 each"] -->|"enp1s0 · inside<br/>2001:db8:ffff::1/64"| B["Prisma Routing<br/>NAT64 pool<br/>203.0.113.0/29"]
    B -->|"enp2s0 · outside<br/>198.51.100.2/30"| U["Upstream<br/>198.51.100.1"]
    D["Provider's<br/>DNS64"] -.->|"AAAA synthesized<br/>in 64:ff9b:1::/48"| S
    U --> I["IPv4 internet"]
```

The subscriber asks its DNS64 resolver, which returns an address inside the NAT64 prefix; traffic to that address reaches the box, which translates it to a public IPv4 address and a port from the subscriber's block. The box is **not** the resolver: the DNS64 is yours, and it has to use the same NAT64 prefix.

## The complete configuration

```
interface enp1s0
 description assinantes-ipv6
 ipv6 address 2001:db8:ffff::1/64
 cgnat inside
 no ipv6 nd suppress-ra
 ipv6 nd nat64 64:ff9b:1::/48
 no shutdown
 exit
interface enp2s0
 description upstream
 ipv4 address 198.51.100.2/30
 cgnat outside
 no shutdown
 exit
nat
 nat64
  pool v6
   prefix-inside 2001:db8:1200::/48
   subscriber-length 56
   nat64-prefix 64:ff9b:1::/48
   prefix-outside 203.0.113.0/29
   block-size 1024
   exit
  exit
 exit
! routing
router static
 0.0.0.0/0 next-hop 198.51.100.1 description upstream
 64:ff9b:1::/48 next-hop blackhole description prefixo NAT64
 203.0.113.0/29 next-hop blackhole description pool NAT64
 2001:db8:1200::/48 next-hop 2001:db8:ffff::2 description assinantes
 exit
```

The `blackhole` route for the NAT64 prefix does not trap subscriber traffic, because translation happens before the route lookup: it only gives BGP something to announce. At a provider with BGP, announce the NAT64 prefix and the public pool as in the [deterministic example](/s/wiki/doc/deterministic-cgnat-with-one-bgp-upstream-6w5FXZmvpH).

## What to change for your case

| In the example | Change to | Careful |
|----------------|-----------|---------|
| `2001:db8:1200::/48`, `subscriber-length 56` | the subscribers' prefixes and the size of the prefix delegated to each one | no `prefix-inside` can be longer than `subscriber-length` |
| `64:ff9b:1::/48` | your NAT64 prefix (RFC 6052: 32, 40, 48, 56, 64 or 96) | without `nat64-prefix`, `64:ff9b::/96` applies; the DNS64 needs the **same** one |
| `203.0.113.0/29`, `block-size 1024` | your public space and the ports per block | 8 addresses of 1024 ports give 504 slots; the arithmetic is that of an IPv4 pool |
| `2001:db8:ffff::2` | the subscribers' IPv6 next hop (the BNG or the access router) | without the return route to the subscribers' prefixes, the reply does not arrive |


:::warning
**A NAT64 pool goes in** `**nat**` **>** `**nat64**`**, not inside** `**cgnat**`**.** The old form is refused at `commit check`. Interfaces, logging and timeouts stay in `cgnat`, shared by both kinds of pool.

:::


:::info
`**ipv6 nd nat64**` **announces the prefix to CLATs (PREF64)**, for the 464XLAT of whoever has an IPv4-only application. Without the line, the CLAT uses the well-known prefix. `commit check` refuses the line on an interface that does not advertise.

:::

## How to apply


1. `configure` and paste the whole block.
2. `commit check`, then `commit`.
3. `save` writes to disk.
4. Configure the DNS64 of your resolver with the prefix `64:ff9b:1::/48`.

# How to check

```
prisma> show nat64 pool
prisma> show nat64 subscriber 2001:db8:1200:ab00::10
```

* `show nat64 pool` lists the pool, with the `inside6` line. `no NAT64 pools configured` means the pool did not reach the dataplane: go back to `commit check`.
* `show nat64 subscriber` with any address from a subscriber's /56 returns its public address and its block.


:::success
The pool shows up in `show nat64 pool`, the subscriber has the right block, and translation answers through its prefix when it browses to an IPv4 destination.

:::

# See also

* [NAT64 — IPv6-only subscribers in the same public space](/s/wiki/doc/nat64-ipv6-only-subscribers-in-the-same-public-space-ryyEIrqWdV) — the step by step, the limits of the NAT64 pool, the active/standby pair and the records
* [Pool configuration](/s/wiki/doc/pool-configuration-wkJ1DcmG2Y) — the pool fields
