# Deterministic CGNAT with one BGP upstream

This example serves a small provider with subscribers in `100.64.0.0/22`, a public `/28` block and an upstream that speaks BGP. Each subscriber's block comes from a formula, so the box does not need to write any allocation record.


:::info
**In short:** two cards (subscribers and upstream), a pool in `mode deterministic`, the default route to the upstream and the pool announcement in BGP so the reply knows how to come back.

:::

# The scenario

* **Deterministic** means that each subscriber's public address and port range are calculated by formula: the same subscriber always lands in the same place.
* **BGP** is the protocol the box uses to tell the upstream "the pool `203.0.113.0/28` is here".

Notice that traffic goes out through the default route and comes back because the box announces the pool.

```mermaid
%%{init: {"theme": "base", "themeVariables": {"fontSize": "15px", "primaryColor": "#FFFFFF", "primaryBorderColor": "#B9C8BE", "primaryTextColor": "#14211A", "lineColor": "#6F8277", "edgeLabelBackground": "#FFFFFF", "clusterBkg": "#F5F8F6", "clusterBorder": "#D5E0D8", "actorBkg": "#FFFFFF", "actorBorder": "#B9C8BE", "noteBkgColor": "#FFF6DF", "noteBorderColor": "#E5B84A", "signalColor": "#4F6157", "signalTextColor": "#14211A", "sequenceNumberColor": "#FFFFFF"}, "flowchart": {"curve": "basis", "padding": 14, "nodeSpacing": 36, "rankSpacing": 70}}}%%
flowchart LR
    subgraph rede["Your network"]
        S["Subscribers<br/><small>100.64.0.0/22</small>"]
    end
    P(["<b>Prisma · AS 65000</b><br/><small>pool residencial<br/>203.0.113.0/28</small>"])
    subgraph inet["Internet"]
        U["Upstream · AS 64500<br/><small>198.51.100.1</small>"]
    end
    S -- "enp1s0 · inside<br/>gateway 100.64.0.1" --> P
    P -- "enp2s0 · outside<br/>default route" --> U
    P -. "BGP: announces 203.0.113.0/28" .-> U
    classDef prisma fill:#2FB52F,stroke:#1E8F1E,color:#FFFFFF
    class P prisma
```

# The complete configuration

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

# What each block does

| Block | What it does |
|-------|--------------|
| `interface enp1s0` | The subscribers' card, with their gateway (`100.64.0.1/22`), on the inside of the CGNAT (`cgnat inside`) |
| `interface enp2s0` | The upstream card, on the outside (`cgnat outside`) |
| `pool residencial` | Translates `100.64.0.0/22` to `203.0.113.0/28`, with 512 ports per subscriber, from ports 1024 to 65535, `policy interleaved` and `mode deterministic`. `tcp-mss auto` adjusts the size of TCP segments |
| `router static` | The default to the upstream and the pool's `blackhole` route, which only gives BGP something to announce |
| `router bgp 65000` | The session with the upstream (AS 64500), the pool announcement and the limit of 10000 prefixes (`maximum-prefix`) |
| Lines starting with `!` | Comment      |

# What to change for your case

| In the example | Replace with | Watch out |
|----------------|--------------|-----------|
| `enp1s0`, `enp2s0` | The names of your cards (`show interface terse`) | **The management card never goes into the CGNAT**, neither as `inside` nor as `outside` |
| `100.64.0.0/22`, `100.64.0.1/22` | The network your BNG or OLT hands to subscribers, and their gateway | `100.64.0.0/10` is the space reserved for this |
| `203.0.113.0/28` | Your public prefix, which must **not** be configured on any card | `203.0.113.0/28` is a documentation address: it does not go out on the internet |
| `198.51.100.0/30` | The link to your upstream | `.1` is the upstream and `.2` is the box |
| `65000`, `64500` | Your AS and the upstream's | `maximum-prefix` protects the box from a neighbor that leaks the whole table |
| `block-size 512` | Ports per subscriber, a power of two | 512 serves common residential use; the math for how many addresses you need is in [How much machine and IP do I need?](/s/wiki-en/doc/how-much-machine-and-how-many-ips-do-i-need-mrhkywJ3gv) |


:::info
If the upstream does not speak BGP and prefers a static route for the pool, remove the `router bgp` block and the `blackhole` route. Ask them for a route to `203.0.113.0/28` with next hop `198.51.100.2`.

:::

# How to apply


1. Enter configuration mode with `configure` and paste the whole block. Lines starting with `!` are comments.
2. Run `commit check`: it validates without applying and tells you what would change.
3. Run `commit` to apply. If you are working remotely, `commit confirmed 5` undoes itself in 5 minutes if you do not confirm.
4. Run `save` to write it to disk. Without it, the configuration is gone at the next boot.

# How to know it worked

```
prisma> show cgnat pool
prisma> show cgnat subscriber 100.64.0.5
prisma> show interface terse
```

* `show cgnat pool` lists the `residencial` pool, in deterministic mode.
* `show cgnat subscriber 100.64.0.5` returns that subscriber's public address and port range. If it answers `not inside any configured pool`, no `inside` covers that address.
* `show interface terse` shows `up` and `up` on both cards, with their addresses.


:::success
The test subscriber gets a public address inside `203.0.113.0/28` and a range of 512 ports, and the BGP session with the upstream is established.

:::

# See also

* [Configure CGNAT step by step](/s/wiki-en/doc/configure-cgnat-step-by-step-jU9hEJYMch) — this example, step by step, with the screen the box shows at each one
* [Pool configuration](/s/wiki-en/doc/pool-configuration-wkJ1DcmG2Y) — every field of the pool
* [BGP configuration](/s/wiki-en/doc/bgp-configuration-ykey7SaE44) — neighbors, policies and whatever else BGP accepts
