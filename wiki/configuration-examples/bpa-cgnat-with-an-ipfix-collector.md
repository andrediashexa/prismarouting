# BPA CGNAT with an IPFIX collector

An ISP with more subscribers than public addresses: the pool hands out port blocks on demand and every allocation is exported to a collector, which is the proof of who was using which port.

## What you will build

```mermaid
flowchart LR
    S["Subscribers<br/>100.64.0.0/22"] -->|"enp1s0 · inside<br/>100.64.0.1/22"| B["Prisma Routing<br/>dynamic pool<br/>203.0.113.0/29"]
    B -->|"enp2s0 · outside<br/>198.51.100.2/30"| U["Upstream<br/>198.51.100.1"]
    B -.->|"IPFIX · UDP"| C["Collector<br/>192.0.2.50"]
    U --> I["Internet"]
```

Each subscriber starts with 64 ports and gets another block only when the one it has fills up, up to 8 blocks (512 ports). Free blocks go back to the pool, and that is why 8 public addresses serve 1,022 subscribers.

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

## What to change for your case

| In the example | Change it to | Watch out |
|----------------|--------------|-----------|
| `192.0.2.50`   | the address of your IPFIX collector | it must be reachable from the box; `src` is the box address the collector sees, and it is required |
| `203.0.113.0/29` | your public prefix | `203.0.113.0/29` is a documentation address |
| `block-size 64`, `max-blocks 8` | the floor and the ceiling of ports per subscriber | the subscriber goes from 64 to 512 ports; below 256 fixed ports, applications with many connections start to run into trouble |
| `interface`, networks, AS | as in the [deterministic example](/s/wiki/doc/deterministic-cgnat-with-one-bgp-upstream-6w5FXZmvpH) | the management card never takes part in CGNAT |


:::warning
**Without a collector, a court order goes unanswered.** In `bpa` mode the box decides on the spot which block each subscriber gets, and the exported record is the only proof. `commit` does **not** warn you if the export is not configured: a `bpa` pool without it is accepted silently.

:::

Instead of UDP, the TCP transport (`logging tcp <collector-ip>`, inside `cgnat`) avoids losing records when the collector goes down.

## How to apply


1. Enter configuration mode with `configure` and paste the whole block.
2. `commit check`, then `commit`. With remote access, `commit confirmed 5`.
3. `save` writes to disk.

# How to check

```
prisma> show cgnat pool
prisma> show cgnat logging
```

* `show cgnat pool` lists the pool `dinamico` in `bpa` mode, with the port range per subscriber (from 64 to 512).
* `show cgnat logging` shows the state of the export and where it goes: `state enabled` and the collector's address. If it is not enabled, that is the first place to look.


:::success
`show cgnat logging` says `state enabled` and the collector is receiving one record per block allocated and released.

:::

# See also

* [Configure CGNAT step by step](/s/wiki/doc/configure-cgnat-step-by-step-jU9hEJYMch) — the configuration in steps, with the screen of each one and the dynamic mode
* [IPFIX logging and audit trail](/s/wiki/doc/ipfix-logging-and-audit-trail-mrQPyuvc8g) — the format of the records
* [Where the records go: collector, transport and retention](/s/wiki/doc/where-the-records-go-collector-transport-and-retention-oXaUx9z75V) — the collector, the transport and retention
