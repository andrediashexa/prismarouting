# Pool configuration

This is the reference for the fields of a CGNAT pool: the argument, the range, the default and whether the change drops sessions. It is for anyone creating a pool or touching one that already carries subscribers.


:::info
**In short:** a pool says which subscribers go out through which public addresses, in port blocks. Before changing any field, check in the table below whether it **rebuilds the pool** (all sessions drop) or is **applied in place** (nobody drops).

:::


:::info
Looking for **how to do a task** (open a port, limit a host, expand the pool)? Start with [Day-to-day recipes](/s/wiki-en/doc/day-to-day-recipes-KCc5cOuBip). This page is the field-by-field reference.

:::

# The concepts, in plain words

* A **pool** is the translation rule: on one side the subscribers' private addresses (`prefix-inside`), on the other the public addresses they go out through (`prefix-outside`).
* A **port block** is a contiguous range of ports on a public address, handed whole to one subscriber. It is like giving each resident of a building a set of numbered mailboxes, instead of writing down each letter.
* **BPA** (*Bulk Port Allocation*) hands out blocks **on demand**: when the subscriber needs one, it gets a free block, and each handout is logged. The record is the proof of who used a port.
* **Deterministic** **calculates** the block with a formula from the pool definition. There is no allocation record: the subscriber is found from the configuration that was in effect.

The box default is `mode deterministic`; Prisma recommends **BPA**. On a BPA pool, configure the export of the record ([CGNAT configuration](/s/wiki-en/doc/cgnat-configuration-MXpSfxcJsb)). The full comparison is in [Deterministic and BPA — concepts and mapping](/s/wiki-en/doc/deterministic-and-bpa-concepts-and-mapping-NMOHVImQiU).

Notice in the drawing the path of a packet through the pool: the bypassed destination goes out untranslated; everything else goes out through the public address, inside the subscriber's block.

```mermaid
%%{init: {"theme": "base", "themeVariables": {"fontSize": "15px", "primaryColor": "#FFFFFF", "primaryBorderColor": "#B9C8BE", "primaryTextColor": "#14211A", "lineColor": "#6F8277", "edgeLabelBackground": "#FFFFFF", "clusterBkg": "#F5F8F6", "clusterBorder": "#D5E0D8", "actorBkg": "#FFFFFF", "actorBorder": "#B9C8BE", "noteBkgColor": "#FFF6DF", "noteBorderColor": "#E5B84A", "signalColor": "#4F6157", "signalTextColor": "#14211A", "sequenceNumberColor": "#FFFFFF"}, "flowchart": {"curve": "basis", "padding": 14, "nodeSpacing": 36, "rankSpacing": 70}}}%%
flowchart LR
    subgraph rede["Your network"]
        A["Subscriber<br/><small>100.64.0.10</small>"]
    end
    P(["<b>Prisma</b><br/><small>pool residencial</small>"])
    subgraph inet["Internet"]
        B["Bypassed destination<br/><small>198.51.100.0/24</small>"]
        S["Any other destination"]
    end
    C[("Log collector")]
    A -- "packet with a private address" --> P
    P -- "goes out untranslated,<br/>allocating nothing" --> B
    P -- "goes out as 203.0.113.5<br/>using block 1024–1535" --> S
    P -. "BPA: one record<br/>per block handed out" .-> C
    classDef prisma fill:#2FB52F,stroke:#1E8F1E,color:#FFFFFF
    classDef ext fill:#FFF6DF,stroke:#E5B84A,color:#3A2A05
    class P prisma
    class C ext
```

# Example: a pool as the box saves it

```
! cgnat
nat
 cgnat
  pool residencial
   prefix-inside 100.64.0.0/22
   prefix-outside 203.0.113.0/28
   block-size 512
   policy interleaved
   mode deterministic
   exit
  exit
 exit
```


1. `pool residencial` creates the pool and enters it. The name has up to 63 characters.
2. `prefix-inside` says who the subscribers are.
3. `prefix-outside` says which public addresses they go out through.
4. `block-size 512` gives each block 512 ports.
5. `policy interleaved` spreads neighbors across different public addresses.
6. `mode deterministic` calculates each subscriber's block with the formula (the default).

`commit` works from inside the pool, and after it you stay in the pool. The prompt becomes `prisma# [edit nat / cgnat / pool residencial] ` — it names the pool and the levels it sits in. `exit` goes back to `cgnat`; `top` goes straight to the top. The [CGNAT configuration](/s/wiki-en/doc/cgnat-configuration-MXpSfxcJsb) page explains the levels.

Changing a pool requires the CGNAT capability: a `cgnat-operator` or administrator account.

# The split that matters before anything else

Some fields **rebuild the pool**: every session in it dies the instant the change is applied. Others are applied **in place**, on a pool that is carrying traffic.

| Rebuild the pool — drop all sessions | Applied in place — no impact on sessions |
|--------------------------------------|------------------------------------------|
| `inside`                             | `timeout ...`                            |
| `outside`                            | `max-blocks`                             |
| `reserve`                            | `block-stride`                           |
| `block-size`                         | `bypass ...`                             |
| `ports`                              | `utilisation-alarm`                      |
| `policy`                             | `max-sessions`                           |
| `mode`                               | `max-session-rate`                       |
| `vrf`                                | `tcp-mss`                                |
| `outside-vrf`                        | `filter`                                 |
|                                      | `alg ...`                                |
|                                      | `forward ...`                            |
|                                      | `initial-allocation`                     |

(`inside` and `outside` here are the pool's prefixes, today written `prefix-inside` and `prefix-outside`.)

**The rule behind it:** the ones on the left change the **mapping** — which public address and which port block each subscriber gets. Once the mapping changes, every existing session becomes invalid. These changes require `commit remap`.

Getting this classification wrong is bad both ways. A mapping field treated as in-place never reaches the dataplane. An in-place field treated as mapping **disconnects the whole subscriber base to turn off an ALG**.


:::warning
**Careful with** `**prefix-inside**` **and** `**prefix-outside**`**.** Changing either of them rebuilds the pool and ends all of its sessions, in both modes.

In a `mode deterministic` pool the cost is higher. The mapping is **arithmetic, not a table**: a subscriber's public address and port block are *calculated* from the pool definition. So **changing the definition changes the function**. Adding a public prefix moves **every** subscriber at that instant.

Nothing is corrupted, and past answers remain resolvable from the configuration that was in effect. But all customers drop at once, and the machine reports nothing abnormal — because nothing abnormal happened. That is why `commit` **refuses** a change that remaps subscribers until it is requested by name, with `commit remap`.

:::

# Pages on this topic

| Page | What it answers |
|------|-----------------|
| [Pool: mapping fields](/s/wiki-en/doc/pool-mapping-fields-F0drUyVroi) | Prefixes, block size, port range, policy, mode, VRF and reserve |
| [Pool: timeouts and per-subscriber limits](/s/wiki-en/doc/pool-timeouts-and-per-subscriber-limits-XlbI9aVX9Q) | Pool timeouts, how many blocks and sessions each subscriber can have, utilisation alarm |
| [Pool: bypass, port forwarding, filter, MSS and ALGs](/s/wiki-en/doc/pool-bypass-port-forwarding-filter-mss-and-algs-rrR2ROxjNL) | What is not translated, how to open a port, the NAT behavior, the MSS and the ALGs |
| [NAT64 pool: IPv6-only subscribers](/s/wiki-en/doc/nat64-pool-ipv6-only-subscribers-JQgxotuV7L) | The pool with IPv6 inside, and what changes in it |
| [Pool: prefix-list, port range and reserve](/s/wiki-en/doc/pool-prefix-list-port-range-and-reserve-gg1yV8cijM) | Sides by prefix-list, a subscriber's port range, the reserve and the extra blocks |
| [Pool: removing a setting and the complete example](/s/wiki-en/doc/pool-removing-a-setting-and-the-complete-example-EhhdJGhwav) | `no` on each field, and a whole pool |

# See also

* [Day-to-day recipes](/s/wiki-en/doc/day-to-day-recipes-KCc5cOuBip) — these fields applied to real tasks
* [Deterministic and BPA — concepts and mapping](/s/wiki-en/doc/deterministic-and-bpa-concepts-and-mapping-NMOHVImQiU) — why some fields drop sessions
* [NAT64 — IPv6-only subscribers in the same public space](/s/wiki-en/doc/nat64-ipv6-only-subscribers-in-the-same-public-space-ryyEIrqWdV) — the NAT64 pool put into service: routes, PREF64, DNS64, records and the pair
