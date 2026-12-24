# Pool configuration

Every field a CGNAT pool accepts, with its argument, range, default, and whether changing it drops sessions. For anyone creating a pool or touching one that carries subscribers.

You enter `nat`, then `cgnat`, and there `pool <name>` — the name is up to 63 characters. The prompt becomes `prisma# [edit nat / cgnat / pool residencial] ` — it names the pool and the levels it sits in. `exit` goes back to `cgnat`; `top` goes straight to the top. The [CGNAT configuration](/s/wiki-en/doc/cgnat-configuration-MXpSfxcJsb) page explains the levels. `commit` works from inside the pool, and after it you remain in the pool.

Changing a pool requires the CGNAT capability: a `cgnat-operator` or administrator account.


:::info
Looking for **how to do a task** (open a port, limit a host, enlarge the pool)? Start with the **Everyday recipes**. This page is the field-by-field reference.

:::

# The split that matters before anything else

Some fields **rebuild the pool**, and every session in it dies the instant the change is applied. Others are **applied in place**, on a pool that is carrying traffic.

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

```mermaid
flowchart TD
    C{"Which field are you going to change?"}
    C -->|"inside · outside · block-size<br/>ports · policy · mode<br/>vrf · outside-vrf · reserve"| R["Changes the MAPPING<br/>→ pool rebuilt<br/>→ ALL sessions drop<br/>→ requires commit remap"]
    C -->|"timeouts · max-* · bypass · alg<br/>forward · tcp-mss · filter<br/>block-stride · initial-allocation<br/>utilisation-alarm"| I["Applied IN PLACE<br/>→ pool keeps carrying traffic<br/>→ nobody drops"]
```

The rule behind it: the ones on the left change the **mapping** — which public address and which port block each subscriber gets. Once the mapping changes, every existing session is invalid.

Getting this classification wrong hurts both ways: a mapping field treated as in-place never reaches the dataplane; an in-place field treated as mapping **disconnects the entire subscriber base to turn off an ALG**.


:::warning
**Careful with** `**inside**` **and** `**outside**`**.** Changing either of them rebuilds the pool and ends all of its sessions, in both modes. In a `mode deterministic` pool the cost is higher: the mapping is **arithmetic, not a table** — a subscriber's public address and port block are *calculated* from the pool definition —, so **changing the definition changes the function**. Adding a public prefix moves **every** subscriber at that instant. Nothing is corrupted, past answers remain resolvable from the configuration that was in effect, but all customers drop at once and the machine reports nothing abnormal — because nothing abnormal happened. That is why `commit` **refuses** a change that remaps subscribers until it is requested by name, with `commit remap`.

:::

# Mapping fields

| Command | Argument | What it defines |
|---------|----------|-----------------|
| `prefix-inside <prefix>` | `<A.B.C.D/M\|X:X::X:X/M>` | inside prefix (the subscribers); may repeat. Mandatory: `commit` refuses a pool without `prefix-inside` or without `prefix-outside` (or that side's `prefix-list-inside`/`prefix-list-outside`, below). IPv6 makes the pool a NAT64 pool (see below) |
| `prefix-outside <prefix>` | `<A.B.C.D/M>` | public prefix; may repeat |
| `subscriber-length <n>` | `<32-128>` | NAT64 only: the size of the IPv6 prefix of **one** subscriber — the delegated prefix, for example `56` |
| `nat64-prefix <prefix>` | `<X:X::X:X/M>` | NAT64 only: where the IPv4 destinations live (RFC 6052); if absent, `64:ff9b::/96` applies |
| `block-size <n>` | `<64-32768>` | ports per block, a power of two; default `512`. A number that is not a power of two is refused with the two nearest powers |
| `ports <min> <max>` | `<1-65535> <1-65535>` | usable port range; if absent, the box's own range applies |
| `policy interleaved` |          | neighbors on distinct public addresses; this is the default |
| `policy blocked` |          | neighbors on the same public address |
| `mode deterministic` |          | by formula, with no allocation log: the subscriber is found from the configuration in effect. This is the default. Only the block handed out from the reserve is logged |
| `mode bpa` |          | BPA: blocks allocated on demand, each allocation logged. In this mode the record is the only proof of who used a port: configure the export (`logging` under `cgnat`). `commit` does not warn when it is missing; `show cgnat logging` is what says whether the box exports |
| `vrf <n>` | `<0-4294967295>` | the VRF whose subscribers this pool serves; absent = all |
| `outside-vrf <n>` | `<0-4294967295>` | the VRF through which translated traffic leaves; absent = leaves it where it was |
| `reserve <n>` | `<0-65535>` | blocks of **each** public address kept out of the formula, to give to whoever fills up theirs; `0` = none |

Up to 0.148.2 these two statements were called `inside` and `outside`. The old names are still read - from a saved configuration, from a rollback revision or typed -, but the box only writes the new ones, and `?` only offers the new ones. The role of an interface in CGNAT (`interface <name> inside|outside`) did not change.

**The prefixes.** `prefix-outside` and `bypass` are IPv4; `prefix-inside` is IPv4 or, in a NAT64 pool, IPv6 — never both in the same pool. A prefix with host bits (`100.64.0.1/10`) is refused, stating which network it names (`100.64.0.0/10`), and a `/0` is refused: every address is neither a pool nor a bypass.

`**policy interleaved**` **vs** `**blocked**` — `interleaved` spreads neighbors across distinct public addresses, which dilutes the impact of a reputation block on one IP. `blocked` keeps neighbors on the same public address.

The rest of pool configuration has its own page:

| Page | What it covers |
|------|----------------|
| [Pool: prefix-list, port range and reserve](/s/wiki/doc/pool-prefix-list-port-range-and-reserve-gg1yV8cijM) | prefix-list, port range, reserve and extra blocks |
| [Pool: removing a setting and the complete example](/s/wiki/doc/pool-removing-a-setting-and-the-complete-example-EhhdJGhwav) | `no` on each field and a whole pool |

# Pool timeouts

`timeout <type> <seconds>`, from `1` to `4294967295`. If absent, it inherits the global one. Zero is not a timeout: it is the value the box reads as "don't touch this one", and so it is refused the moment you type it, rather than silently ignored.

| Type | What expires |
|------|--------------|
| `udp` | UDP sessions |
| `icmp` | ICMP sessions |
| `tcp-syn` | half-open TCP |
| `tcp-transitory` | TCP in transition |
| `tcp-established` | established TCP |
| `gre` | the GRE mapping of a PPTP call |
| `port-holddown` | how long a released port waits before being reused |
| `alg-expect` | how long an announced media port waits |

`port-holddown` is not a detail: reusing a port immediately makes the record of who was using it overlap with the next owner.

# Per-subscriber limits

| Command | Argument | What it limits |
|---------|----------|----------------|
| `max-blocks <n>` | `<1-255>` | how many blocks a subscriber can hold |
| `initial-allocation <ports>` | a whole number of blocks | how many ports a new subscriber of a dynamic pool receives at once |
| `block-stride <n>` | `<0-65535>` | distance between the blocks of the same subscriber; `0` lets the pool choose |
| `max-sessions <n>` | `<0-4294967295>` | maximum simultaneous sessions per subscriber; `0` = unlimited |
| `max-session-rate <n>` | `<0-4294967295>` | maximum new sessions per second, per subscriber; `0` = unlimited |
| `utilisation-alarm <pct>` | `<1-100>` | logs once when a subscriber's block reaches this percentage |

`max-sessions` and `max-session-rate` are the defense against an infected machine consuming the entire pool. `utilisation-alarm` warns **before** exhaustion, not after.

# Bypass — what is not translated

| Command | Argument | Effect |
|---------|----------|--------|
| `bypass source <prefix>` | `<A.B.C.D/M>` | source that needs to keep its own address |
| `bypass destination <prefix>` | `<A.B.C.D/M>` | destination that needs to see the real source |

Bypassed traffic leaves **untranslated and without allocating anything**.

# Port forward

```
forward tcp <public-port> to <private-ip> <private-port>
forward udp <public-port> to <private-ip> <private-port>
```

Pins an inbound port to a subscriber. **The public address is the subscriber's own** — not an arbitrary IP from the pool.

# NAT behavior

| Command | Effect |
|---------|--------|
| `filter endpoint-independent` | anyone can reach an open mapping (*full cone*) — **default** |
| `filter address-dependent` | only the remote the subscriber contacted (*restricted cone*) |

Corresponds to REQ-8 of RFC 4787.

# MSS clamping

```
tcp-mss <536-9000>
tcp-mss auto
```

Lowers the MSS of handshakes so that segments fit the path. `auto` derives the value from the MTUs of the interfaces with `cgnat inside` or `cgnat outside` (the smallest of them minus 40: with interfaces at the box default, 1500, that gives 1460); while no interface is in CGNAT, it has nothing to derive from and lowers nothing. Below 536 (the MSS every IPv4 host accepts) the value is useless, and above 9000 it describes no path at all: both are refused. `no tcp-mss` turns it off.

It is worth noting the failure mode this fixes: without clamping, the peer discards the segment and the connection hangs — silently, with a counter claiming everything was applied.

# ALGs

```
alg ftp  <on|off>
alg rtsp <on|off>
alg pptp <on|off>
alg esp  <on|off>
alg sip  <on|off>
```

| ALG | What it rewrites |
|-----|------------------|
| `ftp` | PORT/EPRT and the 227/229 replies |
| `rtsp` | the `client_port` of the Transport header |
| `pptp` | the control channel and the GRE data channel |
| `esp` | nothing in the payload: binds the IPsec tunnel to the remote gateway |
| `sip` | `Via`, `Contact` and the SDP of SIP over UDP, and opens the RTP/RTCP pair |

These are the protocols that carry an address inside the payload — or, in the case of `esp`, that have no port at all for CGNAT to use. Without the corresponding ALG, they announce the private address to the other side and the data connection is never established.

All five come **on**. `alg <name> off` is the exception written into the pool, and `no alg <name>` returns the ALG to the box default instead of pinning it to a value.

# See also

* [Day-to-day recipes](/s/wiki-en/doc/day-to-day-recipes-KCc5cOuBip) — these fields applied to real tasks
* [Deterministic and BPA — concepts and mapping](/s/wiki-en/doc/deterministic-and-bpa-concepts-and-mapping-NMOHVImQiU) — why some fields drop sessions
* [NAT64 — IPv6-only subscribers in the same public space](/s/wiki-en/doc/nat64-ipv6-only-subscribers-in-the-same-public-space-ryyEIrqWdV) — the NAT64 pool put into service: routes, PREF64, DNS64, records and the pair
