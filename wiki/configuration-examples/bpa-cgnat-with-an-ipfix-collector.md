# BPA CGNAT with an IPFIX collector

This example serves a provider with more subscribers than public addresses. The pool hands out port blocks on demand, and each allocation is exported to a collector, which is the evidence of who was using which port.


:::info
**In short:** a pool in `mode bpa` (blocks allocated on demand) with **IPFIX** export turned on. Each subscriber starts with 64 ports and grows up to 512; the collector receives one record per block allocated and released.

:::

# The scenario

* **BPA** (*Bulk Port Allocation*) hands out port blocks as the subscriber needs them, instead of calculating them by formula.
* **IPFIX** is the format of the records the box sends; the **collector** is the server that receives and keeps them.

Notice the dashed arrow to the collector: in BPA, it is what keeps the evidence of who was using each port.

```mermaid
%%{init: {"theme": "base", "themeVariables": {"fontSize": "15px", "primaryColor": "#FFFFFF", "primaryBorderColor": "#B9C8BE", "primaryTextColor": "#14211A", "lineColor": "#6F8277", "edgeLabelBackground": "#FFFFFF", "clusterBkg": "#F5F8F6", "clusterBorder": "#D5E0D8", "actorBkg": "#FFFFFF", "actorBorder": "#B9C8BE", "noteBkgColor": "#FFF6DF", "noteBorderColor": "#E5B84A", "signalColor": "#4F6157", "signalTextColor": "#14211A", "sequenceNumberColor": "#FFFFFF"}, "flowchart": {"curve": "basis", "padding": 14, "nodeSpacing": 36, "rankSpacing": 70}}}%%
flowchart LR
    subgraph rede["Your network"]
        S["Subscribers<br/><small>100.64.0.0/22</small>"]
    end
    P(["<b>Prisma</b><br/><small>dynamic pool<br/>203.0.113.0/29</small>"])
    C[("IPFIX collector<br/><small>192.0.2.50</small>")]
    subgraph inet["Internet"]
        U["Upstream<br/><small>198.51.100.1</small>"]
    end
    S -- "enp1s0 · inside" --> P
    P -- "enp2s0 · outside<br/>public address + port from the block" --> U
    P -. "IPFIX over UDP: 1 record<br/>per block allocated and released" .-> C
    classDef prisma fill:#2FB52F,stroke:#1E8F1E,color:#FFFFFF
    classDef ext fill:#FFF6DF,stroke:#E5B84A,color:#3A2A05
    class P prisma
    class C ext
```

Each subscriber starts with 64 ports and gets another block only when they fill the one they have, up to 8 blocks (512 ports). Free blocks go back to the pool, and that is why 8 public addresses serve 1,022 subscribers.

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
  logging udp 192.0.2.50 src 198.51.100.2
  logging enable
  pool dinamico
   prefix-inside 100.64.0.0/22
   prefix-outside 203.0.113.0/29
   block-size 64
   max-blocks 8
   ports 1024 65535
   policy interleaved
   mode bpa
   tcp-mss auto
   exit
  exit
 exit
! routing
router static
 0.0.0.0/0 next-hop 198.51.100.1 description upstream
 203.0.113.0/29 next-hop blackhole description pool dinamico
 exit
router bgp 65000
 bgp router-id 198.51.100.2
 neighbor 198.51.100.1 remote-as 64500
 neighbor 198.51.100.1 maximum-prefix 10000
 address-family ipv4 unicast
  network 203.0.113.0/29
 exit-address-family
 exit
```

# What each block does

| Block | What it does |
|-------|--------------|
| `interface enp1s0` / `enp2s0` | Subscribers (`cgnat inside`) and upstream (`cgnat outside`) |
| `logging udp 192.0.2.50 src 198.51.100.2` | Where the IPFIX records go and which source address the box sends them from |
| `logging enable` | Turns the export on |
| `pool dinamico` | `mode bpa` with steps of 64 ports (`block-size 64`) and at most 8 blocks per subscriber (`max-blocks 8`) |
| `router static` | The default via the upstream and the pool's `blackhole` route, which gives BGP something to announce |
| `router bgp 65000` | The session with the upstream, which announces the pool `203.0.113.0/29`, with `maximum-prefix 10000` as protection |

# What to change for your case

| In the example | Replace with | Watch out |
|----------------|--------------|-----------|
| `192.0.2.50`   | The address of your IPFIX collector | It must be reachable from the box; `src` is the box address the collector sees, and it is mandatory |
| `203.0.113.0/29` | Your public prefix | `203.0.113.0/29` is a documentation address |
| `block-size 64`, `max-blocks 8` | The floor and ceiling of ports per subscriber | The subscriber goes from 64 to 512 ports; below 256 fixed ports, applications with many connections start hitting the limit |
| `interface`, networks, AS | As in the [deterministic example](/s/wiki-en/doc/deterministic-cgnat-with-one-bgp-upstream-6w5FXZmvpH) | The management card never goes into the CGNAT |


:::warning
**Without a collector, a court order goes unanswered.** In `bpa` mode the box decides on the spot which block each subscriber receives, and the exported record is the only evidence. `commit` does **not** warn you if the export is not configured: a `bpa` pool without it is accepted silently.

:::


:::info
Instead of UDP, TCP transport (`logging tcp <collector-ip>`, inside `cgnat`) avoids losing records when the collector goes down.

:::

# How to apply


1. Enter configuration mode with `configure` and paste the whole block.
2. Run `commit check`, then `commit`. With remote access, use `commit confirmed 5`.
3. Run `save` to write it to disk.

# How to know it worked

```
prisma> show cgnat pool
prisma> show cgnat logging
```

* `show cgnat pool` lists the `dinamico` pool in `bpa` mode, with the port range per subscriber (from 64 to 512).
* `show cgnat logging` shows the export state and where it goes: `state enabled` and the collector address. If it is not enabled, that is the first place to look.


:::success
`show cgnat logging` says `state enabled` and the collector is receiving one record per block allocated and released.

:::

# See also

* [Configure CGNAT step by step](/s/wiki-en/doc/configure-cgnat-step-by-step-jU9hEJYMch) — the configuration in steps, with the screen for each one and the dynamic mode
* [IPFIX logging and audit trail](/s/wiki-en/doc/ipfix-logging-and-audit-trail-mrQPyuvc8g) — the format of the records
* [Where the records go: collector, transport and retention](/s/wiki-en/doc/where-the-records-go-collector-transport-and-retention-oXaUx9z75V) — the collector, the transport and the retention
