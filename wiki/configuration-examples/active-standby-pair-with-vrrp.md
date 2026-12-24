# Active/standby pair with VRRP

Two boxes holding the same service address: box A keeps the subscribers and the upstream, B waits. If A dies, or loses the upstream, B takes over the address in about three and a half seconds.

## What you will build

```mermaid
flowchart LR
    S["Subscribers<br/>gateway 100.64.3.254"] --> A["Box A · priority 200<br/>enp1s0 100.64.3.252<br/>enp2s0 198.51.100.2"]
    S --> B["Box B · priority 100<br/>enp1s0 100.64.3.253<br/>enp2s0 198.51.100.3"]
    A --> U["Upstream<br/>gateway 198.51.100.1"]
    B --> U
```

The addresses `100.64.3.254` (inside) and `198.51.100.1` (outside) are the service ones, and they move between the boxes; each box keeps its own address on the port. The pair preserves the **address**, not the connection: sessions in progress drop on the switch. In a deterministic pool the subscriber comes back on the same public address and the same port block.

## The complete configuration

Both boxes carry **the same pool**, field by field: two boxes that disagree on it fail silently, and the switch puts subscribers on blocks the other box never used. Only each port's own address and the priority change.

### Box A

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

### Box B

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

The routing (the default route and the pool announcement, as in the [deterministic example](/s/wiki/doc/deterministic-cgnat-with-one-bgp-upstream-6w5FXZmvpH)) goes the same on both boxes, with the next hop on the upstream's service address.

## What to change for your case

| In the example | Change to | Careful |
|----------------|-----------|---------|
| `vrrp 1`, `vrrp 2` | the virtual router number of each port | it has to be the **same** on both boxes; the pair is matched by number and address, never by card name |
| `100.64.3.254`, `198.51.100.1` | the service addresses | neither box may have them as its own address |
| `priority 200` | the priority of the box that should hold the service | B keeps the default, 100; **different priorities**, otherwise the addressing decides |
| `decrement 150` | how far the priority drops if the other port goes down | with 200 and 150, A announces 50 and loses to B's 100 |


:::warning
**Without** `**track**`**, the pair survives a dead box and not a deaf one.** A box that lost the upstream and is still alive would keep the inside address, receiving subscribers with nowhere to send them.

:::


:::info
**The virtual address does not answer ping.** Monitor each box's own address. Forwarding through it works normally.

:::

## How to apply


1. `configure` and paste each box's block on its own box.
2. `commit check`, then `commit`, on both.
3. `save` on both.
4. Copy the file that A's `save` wrote to B's `/etc/prisma-routing/peer.conf`, and B's to A. Without this, one box does not check the other.

# How to check

```
prisma> show cgnat ha
prisma> show interface enp1s0
```

* On box A, each virtual router says `master, holding the address`; on B, `backup`.
* In the peer section, `every virtual router this box carries has one on the peer with the same id, the same address and a different priority`.
* At the end, `the two boxes map every subscriber to the same public address and the same port block`.


:::success
One box in `master`, the other in `backup`, the pair matched and the pools equal. Before you need the pair, prove the switch in a maintenance window: pull the upstream cable from box A and watch B take over.

:::

# See also

* [Setting up an active/standby pair](/s/wiki/doc/) — the step by step, with the tested switch, `commit diverge` and `preempt`
* [High availability](/s/wiki/doc/high-availability-cMUVBBTFgL) — why the pair works this way
* [Pool configuration](/s/wiki/doc/pool-configuration-wkJ1DcmG2Y) — the fields both boxes have to keep equal
