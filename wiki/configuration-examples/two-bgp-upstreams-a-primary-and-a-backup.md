# Two BGP upstreams, a primary and a backup

An ISP with two transit links: subscriber traffic goes out through the primary and, if it fails, moves to the backup on its own. The public pool is announced to both, with the path through the backup made longer so that the internet prefers the primary on the way back.

## What you will build

```mermaid
flowchart LR
    S["Subscribers<br/>100.64.0.0/22"] -->|"enp1s0 · inside<br/>100.64.0.1/22"| B["Prisma Routing<br/>AS 65000<br/>pool 203.0.113.0/28"]
    B -->|"enp2s0 · outside<br/>198.51.100.2/30"| A["Upstream A · AS 64500<br/>primary"]
    B -->|"enp3s0 · outside<br/>192.0.2.2/30"| R["Upstream B · AS 64501<br/>backup"]
    A --> I["Internet"]
    R --> I
```

Outbound picks the path by local preference: what comes from upstream A enters with 200, what comes from B with 100, and the higher one wins. Inbound picks by path length: the pool is announced to upstream B with AS 65000 repeated three times, and the internet only starts using it if the path through A ceases to exist.

## The complete configuration

```
interface enp1s0
 description assinantes
 ipv4 address 100.64.0.1/22
 cgnat inside
 no shutdown
 exit
interface enp2s0
 description upstream-a
 ipv4 address 198.51.100.2/30
 cgnat outside
 no shutdown
 exit
interface enp3s0
 description upstream-b
 ipv4 address 192.0.2.2/30
 cgnat outside
 no shutdown
 exit
nat
 cgnat
  pool residencial
   prefix-inside 100.64.0.0/22
   prefix-outside 203.0.113.0/28
   block-size 512
   ports 1024 65535
   policy interleaved
   mode deterministic
   tcp-mss auto
   exit
  exit
 exit
! routing
router static
 203.0.113.0/28 next-hop blackhole description pool residencial
 exit
ip prefix-list POOL seq 10 permit 203.0.113.0/28
route-map A-ENTRADA permit 10
 set local-preference 200
 exit
route-map B-ENTRADA permit 10
 set local-preference 100
 exit
route-map A-SAIDA permit 10
 match ip address prefix-list POOL
 exit
route-map B-SAIDA permit 10
 match ip address prefix-list POOL
 set as-path prepend 65000 65000 65000
 exit
router bgp 65000
 bgp router-id 198.51.100.2
 neighbor 198.51.100.1 remote-as 64500
 neighbor 192.0.2.1 remote-as 64501
 address-family ipv4 unicast
  network 203.0.113.0/28
  neighbor 198.51.100.1 route-map A-ENTRADA in
  neighbor 198.51.100.1 route-map A-SAIDA out
  neighbor 198.51.100.1 maximum-prefix 10000
  neighbor 192.0.2.1 route-map B-ENTRADA in
  neighbor 192.0.2.1 route-map B-SAIDA out
  neighbor 192.0.2.1 maximum-prefix 10000
 exit-address-family
 exit
```

There is no static default route: it comes from both neighbors, and the one with local preference 200 wins. If your upstream does not send the default, ask for it, or add `0.0.0.0/0 next-hop <upstream address>` under `router static`.

## What to change for your case

| In the example | Change it to | Watch out |
|----------------|--------------|-----------|
| `enp2s0`, `enp3s0` | the cards of the two links | both carry `cgnat outside`; the management card never takes part in CGNAT |
| `198.51.100.0/30`, `192.0.2.0/30` | the address of each link | `.1` is the upstream and `.2` is the box |
| `65000`, `64500`, `64501` | your AS and each upstream's |           |
| `203.0.113.0/28` | your public prefix | a documentation address does not go out on the internet |
| `local-preference 200` / `100` | which link is the primary | the higher one wins |
| three repetitions of the AS | the longer the path through the backup, the less it is used | three are usually enough; more than that only risks the upstream's filter |


:::warning
**What goes out is up to the upstream, not your box.** The announced prefix must be yours and of a size the upstream accepts (a `/24` or larger usually goes through; a `/28` almost never does, on the public internet). In production, announce the aggregate block you have registered, and not just the piece of the pool.

:::

## How to apply


1. `configure` and paste the whole block.
2. `commit check`, then `commit`. With remote access, `commit confirmed 5`.
3. `save` writes to disk.

# How to check

```
prisma> show interface terse
prisma> show cgnat pool
```

* `show interface terse` shows the three cards `up`, with the addresses.
* `show cgnat pool` lists the pool `residencial`, in deterministic mode.
* The state of the two BGP sessions and the route table are in [BGP configuration](/s/wiki/doc/bgp-configuration-ykey7SaE44), with the routing `show` commands.


:::success
Both BGP sessions are established, the default route in use is upstream A's, and when you bring link A down the subscribers' traffic moves to B.

:::

# See also

* [Deterministic CGNAT with one BGP upstream](/s/wiki/doc/deterministic-cgnat-with-one-bgp-upstream-6w5FXZmvpH) — the same scenario with a single link
* [BGP configuration](/s/wiki/doc/bgp-configuration-ykey7SaE44) — neighbors, policies and filters
* [Pool configuration](/s/wiki/doc/pool-configuration-wkJ1DcmG2Y) — every pool field
