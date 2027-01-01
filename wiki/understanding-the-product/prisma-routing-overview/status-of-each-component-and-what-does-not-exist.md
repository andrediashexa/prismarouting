# Status of each component and what does not exist

This page says what has already been verified in each part of the product, what has not been measured yet and what the product decided not to do. It is useful for whoever is evaluating the box.


:::info
**In short:** translation, routing, logging, VTY, appliance and the active/standby pair are verified. **Throughput in bits per second has not been measured.** Session synchronization and per-flow logging do not exist, by decision.

:::

# Status per component

| Component | Status |
|-----------|--------|
| Deterministic mapping core | Verified against the Python reference model, mapping by mapping, the whole pool |
| Dataplane (translation, handoff, BPA mode, fragments, ICMP errors, TCP state) | Verified with injected and real traffic |
| Routing (BGP, OSPF, IS-IS, BFD, routing policy) | Verified: routes reach the VPP FIB (the dataplane's forwarding table) |
| IPFIX logging (UDP and TCP) | Verified with a decoding collector |
| VTY (`prismash`) | Candidate, `commit`, `rollback`, roles; each line is refused where it is typed, including routing ones |
| Appliance (ISO, kernel, containers, tuning) | Every version that publishes an ISO is installed on a disk and rebooted from it before release, also on a virtual machine without 1 GB pages; the self-test reports ready |
| **High availability** | **Active/standby implemented** (details below) |
| **Throughput** | **Bits per second NOT measured** (details below) |

## High availability

The active/standby pair uses **VRRP** (the protocol that lets two boxes share the same gateway address) on the dataplane interface, over IPv4 and IPv6. A NAT64 pool fails over too.

The acceptance test passes in all three failures: uplink pulled, dataplane stopped and dataplane killed. Every subscriber keeps their public address and block. Sessions are **not** synchronized: connections in progress drop.

## Throughput

Measuring bits per second requires a card that DPDK drives natively. What is measured is the cost of each packet, in CPU cycles, in the translation nodes.


:::info
**Numbers measured on a virtual machine are not capacity.** With a virtio card, what you measure is the hypervisor, not the box. No throughput number is claimed until it is measured on a real card.

:::

# Deliberate absences

These are not gaps: they are recorded decisions.

| What does not exist | Why |
|---------------------|-----|
| **Session synchronization between the boxes of a pair** | The cost: on a 200-thousand-subscriber box, replicating every session creation and removal is a stream comparable to the log itself. Active/standby exists and preserves address and block; connections in progress drop |
| **Throughput numbers** | Nothing is claimed without measurement on hardware |
| **Per-flow logging** | Refused. It is exactly what the port block exists to avoid |
| **NPTv6 and DPI** beyond what an ALG needs to rewrite | Out of scope |
| **Graceful pool migration** | It would give a subscriber two mappings, and the reverse arithmetic could not tell them apart |

The project stays at `0.x.x` until it is declared production-ready. Incompatible changes are allowed and are announced.

# See also

* [Prisma Routing — overview](/s/wiki-en/doc/prisma-routing-overview-GRVBysg8Mo)
* [High availability](/s/wiki-en/doc/high-availability-cMUVBBTFgL) — the pair, what the switchover preserves and what it drops
