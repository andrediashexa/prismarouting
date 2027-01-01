# Two BGP upstreams, a primary and a backup

This example serves a provider with two transit links. Subscriber traffic goes out through the primary and, if it goes down, moves to the backup on its own. The public pool is announced to both, with the path via the backup made longer, so that the internet prefers the primary on the way back.


:::info
**In short:** the **outbound** path is decided by **local preference** (200 on the primary, 100 on the backup). The **return** path is decided by **path length**: to the backup, the pool goes out with your AS repeated three times.

:::

# The scenario

* **Local preference** (`local-preference`) is a score your box gives to received routes: the highest wins. It decides where traffic **goes out**.
* **AS-path prepend** means repeating your AS in the announcement, to make the path look longer. The internet prefers short paths, so this decides where traffic **comes back**.

Notice that the two arrows to the upstreams carry different decisions: outbound by score, return by path.

```mermaid
%%{init: {"theme": "base", "themeVariables": {"fontSize": "15px", "primaryColor": "#FFFFFF", "primaryBorderColor": "#B9C8BE", "primaryTextColor": "#14211A", "lineColor": "#6F8277", "edgeLabelBackground": "#FFFFFF", "clusterBkg": "#F5F8F6", "clusterBorder": "#D5E0D8", "actorBkg": "#FFFFFF", "actorBorder": "#B9C8BE", "noteBkgColor": "#FFF6DF", "noteBorderColor": "#E5B84A", "signalColor": "#4F6157", "signalTextColor": "#14211A", "sequenceNumberColor": "#FFFFFF"}, "flowchart": {"curve": "basis", "padding": 14, "nodeSpacing": 36, "rankSpacing": 70}}}%%
flowchart LR
    subgraph rede["Your network"]
        S["Subscribers<br/><small>100.64.0.0/22</small>"]
    end
    P(["<b>Prisma · AS 65000</b><br/><small>pool 203.0.113.0/28</small>"])
    subgraph inet["Internet"]
        A["Upstream A · AS 64500<br/><small>primary</small>"]
        R["Upstream B · AS 64501<br/><small>backup</small>"]
    end
    S -- "enp1s0 · inside" --> P
    P == "enp2s0 · preferred exit (local-pref 200)<br/>pool announced normally" ==> A
    P -- "enp3s0 · only if A goes down (local-pref 100)<br/>pool with 65000 repeated 3 times" --> R
    classDef prisma fill:#2FB52F,stroke:#1E8F1E,color:#FFFFFF
    class P prisma
```

The internet only starts using the path via B for the return traffic if the path via A stops existing.

# The complete configuration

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

There is no static default route: it comes from both neighbors, and the one with local preference 200 wins. If your upstream does not send the default, ask for it, or add `0.0.0.0/0 next-hop <upstream address>` in `router static`.

# What each block does

| Block | What it does |
|-------|--------------|
| `interface enp1s0` / `enp2s0` / `enp3s0` | Subscribers (`cgnat inside`) and the two transit links (`cgnat outside`) |
| `nat` > `cgnat` > `pool residencial` | The subscribers' deterministic pool |
| `router static` with `blackhole` | The pool route, which gives BGP something to announce |
| `ip prefix-list POOL` | Matches only the pool prefix |
| `route-map A-ENTRADA` / `B-ENTRADA` | Give a score of 200 to what comes from A and 100 to what comes from B |
| `route-map A-SAIDA` / `B-SAIDA` | Announce only the pool; to B, with `set as-path prepend 65000 65000 65000` |
| `router bgp 65000` | The two neighbors, the pool `network`, the inbound and outbound route-maps and the limit of 10000 prefixes per neighbor (`maximum-prefix`) |

# What to change for your case

| In the example | Replace with | Watch out |
|----------------|--------------|-----------|
| `enp2s0`, `enp3s0` | The cards of the two links | Both carry `cgnat outside`; the management card never goes into the CGNAT |
| `198.51.100.0/30`, `192.0.2.0/30` | The address of each link | `.1` is the upstream and `.2` is the box |
| `65000`, `64500`, `64501` | Your AS and each upstream's |           |
| `203.0.113.0/28` | Your public prefix | A documentation address does not go out on the internet |
| `local-preference 200` / `100` | Which link is the primary | The highest wins |
| Three repetitions of the AS | How much longer the path via the backup is | Three is usually enough; more than that only risks the upstream's filter |


:::warning
**What goes out is decided by the upstream, not by your box.** The announced prefix must be yours and of a size the upstream accepts (a `/24` or larger usually passes; a `/28` almost never does, on the public internet). In production, announce the aggregate block you have registered, and not just the pool's slice.

:::

# How to apply


1. Enter `configure` and paste the whole block.
2. Run `commit check`, then `commit`. With remote access, use `commit confirmed 5`.
3. Run `save` to write it to disk.

# How to know it worked

```
prisma> show interface terse
prisma> show cgnat pool
```

* `show interface terse` shows the three cards `up`, with their addresses.
* `show cgnat pool` lists the `residencial` pool, in deterministic mode.
* The state of the two BGP sessions and the routing table are in [BGP configuration](/s/wiki-en/doc/bgp-configuration-ykey7SaE44), with the routing `show` commands.


:::success
Both BGP sessions are established, the default route in use is upstream A's, and when you bring down link A the subscriber traffic moves to B.

:::

# See also

* [Deterministic CGNAT with one BGP upstream](/s/wiki-en/doc/deterministic-cgnat-with-one-bgp-upstream-6w5FXZmvpH) — the same scenario with a single link
* [BGP configuration](/s/wiki-en/doc/bgp-configuration-ykey7SaE44) — neighbors, policies and filters
* [Pool configuration](/s/wiki-en/doc/pool-configuration-wkJ1DcmG2Y) — every field of the pool
