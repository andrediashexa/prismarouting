# Deterministic CGNAT with one BGP upstream

A small ISP with subscribers in `100.64.0.0/22`, one public `/28` block and an upstream that speaks BGP. Each subscriber's block comes from a formula, so the box does not need to write any allocation record.

## What you will build

```mermaid
flowchart LR
    S["Subscribers<br/>100.64.0.0/22"] -->|"enp1s0 · inside<br/>100.64.0.1/22"| B["Prisma Routing<br/>pool residencial<br/>203.0.113.0/28"]
    B -->|"enp2s0 · outside<br/>198.51.100.2/30"| U["Upstream · AS 64500<br/>198.51.100.1"]
    U --> I["Internet"]
```

The box has two cards: one facing the subscribers and the other facing the upstream. The default route points to the upstream, and the box itself announces the pool `203.0.113.0/28` in BGP, so the reply knows how to come back.

## The complete configuration

```
interface enp1s0
 description assinantes
 ipv4 address 100.64.0.1/22
 cgnat inside
 no shutdown
 exit
interface enp2s0
 description upstream
 ipv4 address 198.51.100.2/30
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
 0.0.0.0/0 next-hop 198.51.100.1 description upstream
 203.0.113.0/28 next-hop blackhole description pool residencial
 exit
router bgp 65000
 bgp router-id 198.51.100.2
 neighbor 198.51.100.1 remote-as 64500
 neighbor 198.51.100.1 maximum-prefix 10000
 address-family ipv4 unicast
  network 203.0.113.0/28
 exit-address-family
 exit
```

## What to change for your case

| In the example | Change it to | Watch out |
|----------------|--------------|-----------|
| `enp1s0`, `enp2s0` | the names of your cards (`show interface terse`) | **the management card never takes part in CGNAT**, neither as `inside` nor as `outside` |
| `100.64.0.0/22`, `100.64.0.1/22` | the network your BNG or OLT delivers to the subscribers, and their gateway | `100.64.0.0/10` is the space reserved for this |
| `203.0.113.0/28` | your public prefix, which must **not** be configured on any card | `203.0.113.0/28` is a documentation address: it does not go out on the internet |
| `198.51.100.0/30` | the link to your upstream | `.1` is the upstream and `.2` is the box |
| `65000`, `64500` | your AS and the upstream's | the `maximum-prefix` protects the box from a neighbor that leaks the whole table |
| `block-size 512` | ports per subscriber, a power of two | 512 covers ordinary residential use; the math for how many addresses you need is in [How much machine and how many IPs do I need?](/s/wiki/doc/how-much-machine-and-how-many-ips-do-i-need-mrhkywJ3gv) |

If the upstream does not speak BGP and prefers a static route to the pool, remove the `router bgp` block and the `blackhole` route: ask it for a route to `203.0.113.0/28` with next hop `198.51.100.2`.

## How to apply


1. Enter configuration mode with `configure` and paste the whole block. Lines that start with `!` are comments.
2. `commit check` validates without applying and says what would change.
3. `commit` applies. If you are working remotely, `commit confirmed 5` undoes itself in 5 minutes if you do not confirm.
4. `save` writes to disk. Without it, the configuration is gone on the next boot.

# How to check

```
prisma> show cgnat pool
prisma> show cgnat subscriber 100.64.0.5
prisma> show interface terse
```

* `show cgnat pool` lists the pool `residencial`, in deterministic mode.
* `show cgnat subscriber 100.64.0.5` returns that subscriber's public address and port range. If it answers `not inside any configured pool`, no `inside` covers that address.
* `show interface terse` shows `up` and `up` on both cards, with the addresses.


:::success
The test subscriber gets a public address inside `203.0.113.0/28` and a range of 512 ports, and the BGP session with the upstream is established.

:::

# See also

* [Configure CGNAT step by step](/s/wiki/doc/configure-cgnat-step-by-step-jU9hEJYMch) — this example, step by step, with the screen the box shows at each one
* [Pool configuration](/s/wiki/doc/pool-configuration-wkJ1DcmG2Y) — every pool field
* [BGP configuration](/s/wiki/doc/bgp-configuration-ykey7SaE44) — neighbors, policies and whatever else BGP accepts
