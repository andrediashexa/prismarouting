# NAT64: IPv6-only subscribers going out through public IPv4

This example serves subscribers who receive only IPv6 (FTTH or mobile access, with a delegated prefix) and need to reach the IPv4 internet. They go out through the same public space as the CGNAT, split into port blocks.


:::info
**In short:** the provider's **DNS64** returns "synthesized" IPv6 addresses to the subscribers, inside the NAT64 prefix. Traffic to those addresses reaches Prisma, which translates it to a public IPv4 address and a port from the subscriber's block.

:::

# The scenario

* **NAT64** is translation from IPv6 to IPv4: the subscriber speaks IPv6, the destination only speaks IPv4.
* **DNS64** is a DNS resolver that, for an IPv4-only site, makes up an IPv6 (AAAA) answer by joining the NAT64 prefix to the site's IPv4 address.
* **CLAT/464XLAT** is the piece in the CPE or the phone that lets IPv4-only applications work on an IPv6-only network.

Notice that DNS64 is not Prisma: it is yours, and it must use the same NAT64 prefix as the box.

```mermaid
%%{init: {"theme": "base", "themeVariables": {"fontSize": "15px", "primaryColor": "#FFFFFF", "primaryBorderColor": "#B9C8BE", "primaryTextColor": "#14211A", "lineColor": "#6F8277", "edgeLabelBackground": "#FFFFFF", "clusterBkg": "#F5F8F6", "clusterBorder": "#D5E0D8", "actorBkg": "#FFFFFF", "actorBorder": "#B9C8BE", "noteBkgColor": "#FFF6DF", "noteBorderColor": "#E5B84A", "signalColor": "#4F6157", "signalTextColor": "#14211A", "sequenceNumberColor": "#FFFFFF"}, "flowchart": {"curve": "basis", "padding": 14, "nodeSpacing": 36, "rankSpacing": 70}}}%%
flowchart LR
    subgraph rede["Your network (IPv6 only)"]
        S["Subscriber<br/><small>a /56 from 2001:db8:1200::/48</small>"]
        D[("Provider's DNS64")]
    end
    P(["<b>Prisma</b><br/><small>NAT64 pool<br/>203.0.113.0/29</small>"])
    subgraph inet["IPv4 Internet"]
        U["Upstream<br/><small>198.51.100.1</small>"]
    end
    S -- "asks for the name" --> D
    D -. "answers with an AAAA<br/>in 64:ff9b:1::/48" .-> S
    S -- "IPv6 to the NAT64 prefix<br/>(enp1s0, inside)" --> P
    P -- "public IPv4 + port from the block<br/>(enp2s0, outside)" --> U
    classDef prisma fill:#2FB52F,stroke:#1E8F1E,color:#FFFFFF
    classDef ext fill:#FFF6DF,stroke:#E5B84A,color:#3A2A05
    class P prisma
    class D ext
```

# The complete configuration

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

# What each block does

| Block | What it does |
|-------|--------------|
| `interface enp1s0` | The IPv6 subscribers' side (`cgnat inside`). `no ipv6 nd suppress-ra` turns on router advertisements; `ipv6 nd nat64 64:ff9b:1::/48` includes the NAT64 prefix (PREF64) in them for the CLATs |
| `interface enp2s0` | The outside, IPv4, toward the upstream (`cgnat outside`) |
| `nat` > `nat64` > `pool v6` | The NAT64 pool: the subscribers' prefixes (`prefix-inside`), the length of each subscriber's prefix (`subscriber-length 56`), the NAT64 prefix, the public space and the ports per block |
| `router static`, `0.0.0.0/0` | The IPv4 exit via the upstream |
| `64:ff9b:1::/48` and `203.0.113.0/29` as `blackhole` | "Fake" routes that only give BGP something to announce (see below) |
| `2001:db8:1200::/48 next-hop 2001:db8:ffff::2` | The return route to the subscribers' prefixes |

The `blackhole` route for the NAT64 prefix does not trap subscriber traffic, because translation happens before the route lookup: it only gives BGP something to announce. At a provider with BGP, announce the NAT64 prefix and the public pool as in the [deterministic example](/s/wiki-en/doc/deterministic-cgnat-with-one-bgp-upstream-6w5FXZmvpH).

# What to change for your case

| In the example | Replace with | Watch out |
|----------------|--------------|-----------|
| `2001:db8:1200::/48`, `subscriber-length 56` | The subscribers' prefixes and the length of the prefix delegated to each one | No `prefix-inside` can be longer than the `subscriber-length` |
| `64:ff9b:1::/48` | Your NAT64 prefix (RFC 6052: 32, 40, 48, 56, 64 or 96) | Without `nat64-prefix`, `64:ff9b::/96` applies; the DNS64 needs the **same** one |
| `203.0.113.0/29`, `block-size 1024` | Your public space and the ports per block | 8 addresses with 1024 ports give 504 slots; the math is the same as for an IPv4 pool |
| `2001:db8:ffff::2` | The subscribers' IPv6 next hop (the BNG or the access router) | Without the return route to the subscribers' prefixes, the reply does not arrive |


:::warning
**A NAT64 pool goes under** `**nat**` **>** `**nat64**`**, not inside** `**cgnat**`**.** The old form is refused in `commit check`. Interfaces, logging and timeouts stay in `cgnat`, shared by both kinds of pool.

:::


:::info
`**ipv6 nd nat64**` **announces the prefix to the CLATs (PREF64)**, for the 464XLAT of those with IPv4-only applications. Without the line, the CLAT uses the well-known prefix. `commit check` refuses the line on an interface that does not send advertisements.

:::

# How to apply


1. Enter `configure` and paste the whole block.
2. Run `commit check`, then `commit`.
3. Run `save` to write it to disk.
4. Configure your resolver's DNS64 with the prefix `64:ff9b:1::/48`.

# How to know it worked

```
prisma> show nat64 pool
prisma> show nat64 subscriber 2001:db8:1200:ab00::10
```

* `show nat64 pool` lists the pool, with the `inside6` line. `no NAT64 pools configured` means the pool did not reach the dataplane: go back to `commit check`.
* `show nat64 subscriber` with any address from a subscriber's /56 returns their public address and block.


:::success
The pool shows up in `show nat64 pool`, the subscriber has the right block, and the translation answers for their prefix when they browse to an IPv4 destination.

:::

# See also

* [NAT64 — IPv6-only subscribers in the same public space](/s/wiki-en/doc/nat64-ipv6-only-subscribers-in-the-same-public-space-ryyEIrqWdV) — the step by step, the NAT64 pool limits, the active/standby pair and the records
* [Pool configuration](/s/wiki-en/doc/pool-configuration-wkJ1DcmG2Y) — the pool fields
