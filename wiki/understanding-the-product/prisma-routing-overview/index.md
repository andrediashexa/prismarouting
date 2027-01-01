# Prisma Routing — overview

Prisma Routing is a software router with built-in CGNAT. This page says what the product is, what it is made of and what it deliberately does not do. It is for whoever is evaluating it or needs to explain the box to someone.


:::info
**In short:** a Debian appliance, installed from an ISO, that forwards packets with **VPP/DPDK**, routes with **FRR** and does CGNAT by giving each subscriber a **block of ports**. The log drops to one record per block (BPA) or to zero (deterministic).

:::

# What it is made of

* **VPP/DPDK** is the **dataplane**: the part that forwards and translates each packet, at high speed.
* **FRR** is the **control plane**: the part that speaks the routing protocols (BGP, OSPF, IS-IS) and decides the routes.
* Everything is delivered as a **Debian appliance**, installable from an ISO.

The differentiator is **port-block CGNAT**. Instead of logging every NAT flow, the box gives each subscriber a **contiguous block of ports**. That reduces the log from terabytes to:

* one record per block with **BPA** (*Bulk Port Allocation*, blocks allocated on demand);
* **zero** with **deterministic** (block calculated by formula).

# Why port blocks

The Marco Civil (Brazil's Law 12.965/2014) requires one year of retention of connection records. Per-flow logging in CGNAT generates an impractical volume.

This box **exports** the records and keeps none. The one that keeps them for the year is the **collector** (the external server that receives and archives the records). You choose the form per pool:

| Mode | How the block is assigned | What is exported |
|------|---------------------------|------------------|
| **Deterministic** (`mode deterministic`) | The public address and the block are *calculated* from the pool definition | Nothing: there is no allocation event. Exception: the blocks of a `reserve`, which the formula does not produce, are exported one by one |
| **BPA** (`mode bpa`) | Allocated dynamically, on demand and in steps | One IPFIX record per allocation and per release (RFC 8158), not per flow |

In deterministic mode, the evidence handed to an authority is *"the algorithm, plus the configuration in effect at that instant"*. That is why the box keeps a dated configuration trail.

BPA is only the dynamic mode: deterministic is not a kind of BPA. The two together are *port-block CGNAT*.

# Beyond IPv4 CGNAT

* [**NAT64**](/s/wiki-en/doc/nat64-ipv6-only-subscribers-in-the-same-public-space-ryyEIrqWdV): IPv6-only subscribers leaving through the same public space, in the same port blocks.
* **PPPoE termination**: the box terminates PPPoE subscribers, authenticated by RADIUS and translated by the CGNAT.
* **Monitoring** over SNMP.
* A [gRPC management API](/s/wiki-en/doc/management-api-grpc-for-integrators-I09RqhUqBn), off by default, that lets an external system configure and read the box by the same rules as the VTY.

# Sizing in one line

* 200 thousand subscribers in deterministic mode with 512-port blocks require a public IPv4 `/21`. BPA with oversubscription needs much less.
* The minimum is **6 GB of RAM** (8 recommended) and a CPU with **SSE4.2**. Below 6 GB the box comes up and forwards nothing.
* The memory the CGNAT gets for sessions is a number you define.

# Pages in this part

| Page | Answers |
|------|---------|
| [Architecture: what runs in each container](/s/wiki-en/doc/architecture-what-runs-in-each-container-JMincb1egb) | How dataplane, routing, management and base system are split on the box |
| [Status of each component and what does not exist](/s/wiki-en/doc/status-of-each-component-and-what-does-not-exist-3zf5Ss5DsF) | What has been verified, what has not been measured and the deliberate absences |

The project stays at `0.x.x` until it is declared production-ready. Incompatible changes are allowed and are announced.

# See also

* [Deterministic and BPA — concepts and mapping](/s/wiki-en/doc/deterministic-and-bpa-concepts-and-mapping-NMOHVImQiU) — the arithmetic behind it
* [High availability](/s/wiki-en/doc/high-availability-cMUVBBTFgL) — the pair, what the switchover preserves and what it drops
* [Sizing and requirements](/s/wiki-en/doc/sizing-and-requirements-IHPnUSMSom) — RAM, CPU and public addresses for your case
* [Getting started](/s/wiki-en/doc/getting-started-WksYlCtcGd) — where this becomes a machine on the air
