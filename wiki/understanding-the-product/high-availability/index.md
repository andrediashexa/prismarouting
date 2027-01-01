# High availability

This page explains what happens when the box goes down, how the active/standby pair works, what the switchover preserves and what it drops. It is for anyone designing redundancy.


:::info
**Active/standby is implemented.** Two boxes hold a service address between them with **VRRP** (RFC 5798) **on the dataplane interface**. VRRP is the protocol in which two boxes agree on which of them answers for a gateway address; if the active one disappears, the other takes over the address. The acceptance check (two instances, three ways of losing the active one) passes in full.

**What still does not exist is session synchronization.** Connections in progress drop on failover, as they drop in any NAT. What does not change is the subscriber's public address and port block.

:::

# The pair in one drawing

Notice that the subscribers and the transit point to **virtual** addresses, which neither box has as its own address. The active one answers for them; the other one waits.

```mermaid
%%{init: {"theme": "base", "themeVariables": {"fontSize": "15px", "primaryColor": "#FFFFFF", "primaryBorderColor": "#B9C8BE", "primaryTextColor": "#14211A", "lineColor": "#6F8277", "edgeLabelBackground": "#FFFFFF", "clusterBkg": "#F5F8F6", "clusterBorder": "#D5E0D8", "actorBkg": "#FFFFFF", "actorBorder": "#B9C8BE", "noteBkgColor": "#FFF6DF", "noteBorderColor": "#E5B84A", "signalColor": "#4F6157", "signalTextColor": "#14211A", "sequenceNumberColor": "#FFFFFF"}, "flowchart": {"curve": "basis", "padding": 14, "nodeSpacing": 36, "rankSpacing": 70}}}%%
flowchart LR
    subgraph rede["Your network"]
        SUB["Subscribers<br/><small>gateway 100.64.3.254</small>"]
    end
    subgraph par["Active/standby pair"]
        A(["<b>Prisma A</b><br/><small>active, priority 200</small>"])
        B["Prisma B<br/><small>standby, priority 100</small>"]
    end
    subgraph inet["Internet"]
        T["Transit"]
    end
    SUB -- "sends to the virtual address" --> A
    A -- "translated traffic" --> T
    T -- "returns via the public virtual address" --> A
    A -. "VRRP advertisement every second" .-> B
    B -. "if A goes down, takes over the virtual addresses<br/>with the same public address and block" .-> SUB
    classDef prisma fill:#2FB52F,stroke:#1E8F1E,color:#FFFFFF
    class A prisma
```

# What deterministic mode gives you for free

In a conventional CGNAT, the subscriber → (public IP, port) mapping is the result of dynamic allocation. It exists **only** in the table of the box that created it. A standby knows nothing, and a failover changes everyone's public address.

In deterministic mode, the mapping comes from a formula over the pool configuration. The standby box, with the same configuration, reaches the same result without exchanging any message with the active one.

| After failover | Conventional NAT | Deterministic CGNAT |
|----------------|------------------|---------------------|
| Subscriber's public IP | Changes          | **Does not change** |
| Port block     | Changes          | **Does not change** |
| Connections in progress | Drop             | Drop                |
| New connections | Need a new allocation | Work immediately    |
| State to synchronize for the above | The whole table  | **None**            |

The line that matters: connections in progress drop in both cases, but in deterministic mode they are re-established **on the same public address**. For the subscriber, "it dropped and came back" is very different from "it dropped, came back and now my IP is different". The second breaks everything that depended on the address.

This is not HA. It is the floor HA starts from, and it is already higher than usual.


:::warning
**This applies to deterministic pools.** A BPA pool (`mode bpa`) allocates blocks on demand, and the box that takes over does not know what the other allocated. There, the switchover behaves like the conventional NAT column: the subscriber comes back with another block, and possibly another public address.

:::

# What is still missing

Preserving connections in progress requires synchronizing the session table, because the return path needs the **private port**, and no formula produces that.

| Design | Cost | What it preserves |
|--------|------|-------------------|
| Active/standby without synchronization (what exists) | \~zero | Public address and block; connections drop |
| Session synchronization over multicast | High: every session creation and removal becomes a message | Connections in progress |
| Active/active with subscriber partitioning | Medium | Half the traffic unaffected by a failure |

Session synchronization is the only one that preserves connections, and the most expensive. On a box with 200 thousand subscribers with hundreds of sessions each, replicating every creation and removal is a control plane stream comparable to the log itself.

**Dynamic mode (BPA)** adds a requirement: block allocation would have to be coordinated, or the two boxes would allocate different blocks to the same subscriber. None of this exists today.


:::warning
**Identical configuration cannot be skipped.** In deterministic mode, two boxes with different configurations fail **silently**: the failover starts mapping subscribers to the wrong blocks with no visible error, and the logs of both boxes look perfectly healthy. Identical configuration is a requirement, not a convenience.

:::

# Pages in this part

| Page | Answers |
|------|---------|
| [VRRP pair: how the virtual router works](/s/wiki-en/doc/vrrp-pair-how-the-virtual-router-works-Cjt3zbhuZZ) | The pair configuration, why VRRP runs in the dataplane and the virtual MAC |
| [VRRP pair: IPv6, track, ping and changes](/s/wiki-en/doc/vrrp-pair-ipv6-track-ping-and-changes-AGrHCDyFb4) | IPv6/NAT64, `track`, why the virtual address does not answer ping, preempt and the cost of changing a router |
| [What the acceptance test measures](/s/wiki-en/doc/what-the-acceptance-test-measures-oNQi3ljD6I) | The failures tested, how long the switchover takes and what was not measured |
| [Checking that the two boxes agree](/s/wiki-en/doc/checking-that-the-two-boxes-agree-SAzHh1mxrh) | The `peer.conf`, `show cgnat ha` and the `commit diverge` refusal |
| [Which fields must match on the two boxes](/s/wiki-en/doc/which-fields-must-match-on-the-two-boxes-QM4HPBRiJs) | The mapping fields, the ones that may differ and what the check never claims |
| [Running the pair day to day](/s/wiki-en/doc/running-the-pair-day-to-day-G7l1h8I6xP) | Routine care: copying the `peer.conf`, checking, monitoring the right address |

# See also

* [Build an active/standby pair](/s/wiki-en/doc/setting-up-an-activestandby-pair-YclNlmh15V) — the steps, in order, with what to check at each one
* [Deterministic and BPA — concepts and mapping](/s/wiki-en/doc/deterministic-and-bpa-concepts-and-mapping-NMOHVImQiU) — why the formula needs no synchronization
* [Expand capacity without dropping subscribers](/s/wiki-en/doc/expanding-capacity-without-dropping-subscribers-R1zYvsfLCT) — the other place where identical configuration matters
* [Day-to-day recipes](/s/wiki-en/doc/day-to-day-recipes-KCc5cOuBip) — *Doing maintenance on a box that is part of a pair*
* [commit, rollback and save](/s/wiki-en/doc/commit-rollback-and-save-HVsz5GElE1) — the full `commit diverge` refusal
* [Prisma Routing — overview](/s/wiki-en/doc/prisma-routing-overview-GRVBysg8Mo) — the status of each component
