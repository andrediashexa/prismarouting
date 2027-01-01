# Active/standby pair with VRRP

This example builds two boxes holding the same service address. Box A keeps the subscribers and the upstream; B waits. If A dies, or loses the upstream, B takes over the address in about three and a half seconds.


:::info
**In short:** the two boxes have **the same pool**, field by field, and a **VRRP** virtual router on each port. Only each port's own address and the priority change. The pair preserves the **address**, not the connection.

:::

# The scenario

**VRRP** is the protocol in which two boxes agree on which of them answers for a gateway address. That "service" (or virtual) address moves from one box to the other; each box also keeps its own address on the port.

Notice that subscribers and upstream only know the service addresses (`100.64.3.254` inside, `198.51.100.1` outside). These move between the boxes.

```mermaid
%%{init: {"theme": "base", "themeVariables": {"fontSize": "15px", "primaryColor": "#FFFFFF", "primaryBorderColor": "#B9C8BE", "primaryTextColor": "#14211A", "lineColor": "#6F8277", "edgeLabelBackground": "#FFFFFF", "clusterBkg": "#F5F8F6", "clusterBorder": "#D5E0D8", "actorBkg": "#FFFFFF", "actorBorder": "#B9C8BE", "noteBkgColor": "#FFF6DF", "noteBorderColor": "#E5B84A", "signalColor": "#4F6157", "signalTextColor": "#14211A", "sequenceNumberColor": "#FFFFFF"}, "flowchart": {"curve": "basis", "padding": 14, "nodeSpacing": 36, "rankSpacing": 70}}}%%
flowchart LR
    subgraph rede["Your network"]
        S["Subscribers<br/><small>gateway 100.64.3.254</small>"]
    end
    subgraph par["Active/standby pair"]
        A(["<b>Box A · priority 200</b><br/><small>enp1s0 100.64.3.252<br/>enp2s0 198.51.100.2</small>"])
        B["Box B · priority 100<br/><small>enp1s0 100.64.3.253<br/>enp2s0 198.51.100.3</small>"]
    end
    subgraph inet["Internet"]
        U["Upstream<br/><small>sends the pool to 198.51.100.1</small>"]
    end
    S -- "uses the service gateway" --> A
    A -- "translated traffic" --> U
    S -. "if A goes down, B takes over<br/>the same gateway" .-> B
    B -. "and the outside<br/>service address" .-> U
    classDef prisma fill:#2FB52F,stroke:#1E8F1E,color:#FFFFFF
    class A prisma
```

The pair preserves the **address**, not the connection: sessions in progress drop on the switchover. In a deterministic pool, the subscriber comes back on the same public address and the same port block.

# The complete configuration

Both boxes carry **the same pool**, field by field. Two boxes that disagree on it fail silently, and the switchover puts subscribers in blocks the other box never used. Only each port's own address and the priority change.

## Box A

```
interface enp1s0
 description assinantes
 ipv4 address 100.64.3.252/22
 cgnat inside
 vrrp 1 address 100.64.3.254
 vrrp 1 priority 200
 vrrp 1 track enp2s0 decrement 150
 no shutdown
 exit
interface enp2s0
 description upstream
 ipv4 address 198.51.100.2/29
 cgnat outside
 vrrp 2 address 198.51.100.1
 vrrp 2 priority 200
 vrrp 2 track enp1s0 decrement 150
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
```

## Box B

```
interface enp1s0
 description assinantes
 ipv4 address 100.64.3.253/22
 cgnat inside
 vrrp 1 address 100.64.3.254
 vrrp 1 track enp2s0 decrement 150
 no shutdown
 exit
interface enp2s0
 description upstream
 ipv4 address 198.51.100.3/29
 cgnat outside
 vrrp 2 address 198.51.100.1
 vrrp 2 track enp1s0 decrement 150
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
```

Routing (the default route and the pool announcement, as in the [deterministic example](/s/wiki-en/doc/deterministic-cgnat-with-one-bgp-upstream-6w5FXZmvpH)) goes the same on both boxes, with the next hop on the upstream's service address.

# What each block does

| Block | What it does |
|-------|--------------|
| `interface enp1s0` | Subscribers' side (`cgnat inside`). `vrrp 1 address 100.64.3.254` is the service gateway. `vrrp 1 track enp2s0 decrement 150` lowers the priority if the upstream goes down |
| `interface enp2s0` | Upstream side (`cgnat outside`). `vrrp 2 address 198.51.100.1` is the outside service address. `track enp1s0` takes care of the inside |
| `vrrp ... priority 200` | Only on box A: it is the one that should keep the service. B keeps the default priority, 100 |
| `nat` > `cgnat` > `pool residencial` | The deterministic pool, **identical** on both boxes: it is what makes B give each subscriber the same address and block |

# What to change for your case

| In the example | Replace with | Watch out |
|----------------|--------------|-----------|
| `vrrp 1`, `vrrp 2` | The virtual router number for each port | It must be the **same** on both boxes; the pair is matched by number and address, never by card name |
| `100.64.3.254`, `198.51.100.1` | The service addresses | Neither box may have them as its own address |
| `priority 200` | The priority of the box that should keep the service | B keeps the default, 100; **different priorities**, otherwise the addressing decides |
| `decrement 150` | How much the priority drops if the other port goes down | With 200 and 150, A advertises 50 and loses to B's 100 |


:::warning
**Without** `**track**`**, the pair survives a dead box and not a deaf one.** A box that lost the upstream and is still alive would keep the inside address, receiving subscribers with nowhere to send them.

:::


:::info
**The virtual address does not answer ping.** Monitor each box's own address. Forwarding through it works normally.

:::

# How to apply


1. Enter `configure` and paste each box's block into that box.
2. Run `commit check`, then `commit`, on both.
3. Run `save` on both.
4. Copy the file that A's `save` wrote to `/etc/prisma-routing/peer.conf` on B, and B's to A. Without this, one box does not check the other.

# How to know it worked

```
prisma> show cgnat ha
prisma> show interface enp1s0
```

* On box A, each virtual router says `master, holding the address`; on B, `backup`.
* In the pair section, `every virtual router this box carries has one on the peer with the same id, the same address and a different priority`.
* At the end, `the two boxes map every subscriber to the same public address and the same port block`.


:::success
One box in `master`, the other in `backup`, the pair matched and the pools the same. Before you need the pair, prove the switchover in a window: pull the upstream cable from box A and watch B take over.

:::

# See also

* [Build an active/standby pair](/s/wiki-en/doc/setting-up-an-activestandby-pair-YclNlmh15V) — the step by step, with the switchover tested, `commit diverge` and `preempt`
* [High availability](/s/wiki-en/doc/high-availability-cMUVBBTFgL) — why the pair is the way it is
* [Pool configuration](/s/wiki-en/doc/pool-configuration-wkJ1DcmG2Y) — the fields both boxes must have the same
