# Multi-tenant with VRF

This page shows how to serve two customers who use the **same private address range** on the same box. It is for whoever does wholesale, resale or runs CGNAT for more than one customer.


:::info
**In short:** each customer arrives through an interface of its own, in a **VRF** of its own (a separate routing table, like a router inside the router). Each pool names the VRF it serves. Inside addresses may repeat between VRFs; public addresses, never.

:::

# The problem

A provider does not choose which private addresses its customers' CPEs hand out. Two customers on the same box will use `100.64.0.0/22`.

Before a pool could name a VRF, nothing said which of the two a packet belonged to. The lookup returned the **first** pool that claimed the address: one customer was translated by the other's pool, and the second pool translated nothing.

# How it works with VRF

Notice that the two customers have the same inside address, but arrive through different interfaces and VRFs, and go out through different public addresses.

```mermaid
%%{init: {"theme": "base", "themeVariables": {"fontSize": "15px", "primaryColor": "#FFFFFF", "primaryBorderColor": "#B9C8BE", "primaryTextColor": "#14211A", "lineColor": "#6F8277", "edgeLabelBackground": "#FFFFFF", "clusterBkg": "#F5F8F6", "clusterBorder": "#D5E0D8", "actorBkg": "#FFFFFF", "actorBorder": "#B9C8BE", "noteBkgColor": "#FFF6DF", "noteBorderColor": "#E5B84A", "signalColor": "#4F6157", "signalTextColor": "#14211A", "sequenceNumberColor": "#FFFFFF"}, "flowchart": {"curve": "basis", "padding": 14, "nodeSpacing": 36, "rankSpacing": 70}}}%%
flowchart LR
    subgraph ca["Customer A · VRF 1"]
        A["Subscriber<br/><small>100.64.0.5</small>"]
    end
    subgraph cb["Customer B · VRF 2"]
        B["Subscriber<br/><small>100.64.0.5</small>"]
    end
    P(["<b>Prisma</b><br/><small>pool cliente-a: vrf 1<br/>pool cliente-b: vrf 2</small>"])
    I["Internet"]
    A -- "arrives on enp5s0" --> P
    B -- "arrives on enp6s0" --> P
    P -- "customer A goes out via 200.150.0.16/30<br/>customer B goes out via 200.150.0.32/30" --> I
    classDef prisma fill:#2FB52F,stroke:#1E8F1E,color:#FFFFFF
    class P prisma
```

# How to configure


1. Put each customer's interface in its VRF and on the inside of the CGNAT, in a `commit` of its own:

```
configure
 interface enp5s0
  vrf 1
  cgnat inside
  exit
 interface enp6s0
  vrf 2
  cgnat inside
  exit
 commit
```


2. Create one pool per customer, each naming the VRF it serves:

```
configure
 nat
  cgnat
   pool cliente-a
    prefix-inside 100.64.0.0/22
    prefix-outside 200.150.0.16/30
    vrf 1
    exit
   pool cliente-b
    prefix-inside 100.64.0.0/22
    prefix-outside 200.150.0.32/30
    vrf 2
    exit
   exit
  exit
 commit
```

| Field | What it defines |
|-------|-----------------|
| `vrf <n>` | The VRF whose subscribers this pool serves |
| `outside-vrf <n>` | The VRF the translated traffic goes out through, when it differs from the subscriber's |


:::info
**The VRF must exist before the pool that names it.** The dataplane refuses a pool with `vrf` or `outside-vrf` for a table it does not have yet. A VRF comes into existence when an interface is placed in it. That is why the interface comes first, in a `commit` of its own.

:::


:::warning
`vrf` is a **mapping** field: changing it rebuilds the pool and drops all of its sessions. Set it at creation, not later.

:::


:::info
**When absent, the pool serves all VRFs.** That is what every configuration written before the field existed means, and it is a different answer from `vrf 0`.

:::

# Where the reply comes back

The session carries the VRF in which the subscriber's traffic arrived, and the reply is forwarded in it.

Without this, the reply would be looked up in the **FIB** (the forwarding table) of the interface it arrived on, the outside one. On a box where inside and outside are different VRFs, it would be dropped for lack of a route. The symptom reads as "the CGNAT did not translate", when in fact it was a lookup in the wrong table.

The `outside-vrf` is kept **in the session**, not read from the pool at each packet: the reply cannot change during a session's life.

# Overlap is refused, not resolved

Two pools claiming the same inside address is not something the data path can resolve. So it is **refused at pool creation**, naming the pool it collides with.

| The new pool... | Result | Why |
|-----------------|--------|-----|
| Collides with no pool | Accepted | —   |
| Collides on the inside, with distinct VRFs | Accepted | The VRF makes the overlap legitimate |
| Collides on the inside, in the same VRF | **Refused** | Both could answer for the same packet |
| Collides on the inside, and one of the two serves all VRFs | **Refused** | Same as above |
| Collides on the outside (public address) | **Refused, regardless of VRF** | The return path finds the pool by the public address and has no VRF to separate two replies |

# How to know it worked

```
show cgnat pool
```

Each pool shows up with the `vrf` line that separates it from the other. Then, with traffic from both customers, take a public address and a port from each pool and ask who was behind it:

```
show cgnat translation 200.150.0.16 1024
show cgnat translation 200.150.0.32 1024
```

Since public addresses are never shared between pools, each answer comes from the right pool.


:::info
`show cgnat subscriber <address>` takes only the inside address, with no VRF. With the same address in two VRFs, it answers for **one** of the pools, not both. Do not use this screen to check the separation.

:::


:::success
Two pools listed, each with its own VRF, and the lookups by each pool's public address reaching the right customer's subscriber: the customers are truly separated.

:::

# See also

* [Pool configuration](/s/wiki-en/doc/pool-configuration-wkJ1DcmG2Y) — `vrf` and `outside-vrf` among the mapping fields
* [Expand capacity without dropping subscribers](/s/wiki-en/doc/expanding-capacity-without-dropping-subscribers-R1zYvsfLCT) — VRF solves tenancy, not capacity
* [Deterministic and BPA — concepts and mapping](/s/wiki-en/doc/deterministic-and-bpa-concepts-and-mapping-NMOHVImQiU) — why the subscriber index is per pool
