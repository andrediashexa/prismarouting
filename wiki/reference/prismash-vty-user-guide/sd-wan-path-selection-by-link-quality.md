# SD-WAN: path selection by link quality

How to have the box measure the loss, latency and jitter of each tunnel and take the traffic off a bad path before it fails, back when it recovers, without flapping at the limit. For whoever already has a branch joined to the hub by two or more tunnels running eBGP.


:::info
This page builds on the design of *SD-WAN: hub and branches with BGP*: tunnels, eBGP with one AS per site and the `OVERLAY-IN`/`OVERLAY-OUT` policy. BFD still says when a path is **dead**; quality only orders the paths that are **alive**.

:::

## The design

```mermaid
flowchart LR
    P["probes on every path"] --> M["loss, latency, jitter"]
    M --> J{"inside the<br/>thresholds?"}
    J -- "no, for the hold time" --> D["the path's routes<br/>lose preference"]
    J -- "yes, under the threshold less the hysteresis,<br/>for the hold time" --> R["preference restored"]
    D --> C["prepend and a community<br/>ask the far end to do the same"]
```

* **A path is a tunnel.** A branch with two WANs has one tunnel per WAN to the hub; each is measured on its own.
* **Measured all the time**: one probe every 100 ms, and the figures are those of the last 5 seconds (50 probes: one lost is 2 %).
* **Nothing is withdrawn.** A bad path still carries traffic when there is nothing better, and with every path bad the traffic stays on the least bad.

## 1. Measuring a tunnel

On the branch, on each tunnel to the hub:

```
configure
 interface tun0
  quality probe stamp
  quality threshold loss 5 latency 60 jitter 30
  quality hold 5
  exit
 interface tun1
  quality probe stamp
  quality threshold loss 5 latency 60 jitter 30
  quality hold 5
  exit
 commit
```

| Statement | What it does | Default |
|-----------|--------------|---------|
| `quality probe stamp` | measures with STAMP (RFC 8762): the round trip, and the loss and jitter of **each direction**. For a Prisma box at the far end | not measured |
| `quality probe icmp` | measures with ping (ICMP echo): **the round trip only**, no one-way figure. For a router of another vendor | not measured |
| `... destination <address>` | where the probes go; without it, the far end of the tunnel's /30 or /31 | the far end |
| `quality threshold loss <1-100>` | the loss past which the path is bad, in % | none    |
| `quality threshold latency <1-60000>` | the mean round trip, in ms | none    |
| `quality threshold jitter <1-60000>` | the mean difference between two consecutive round trips, in ms | none    |
| `quality hold <0-3600>` | seconds a path must stay bad - or good again - before it moves | 10      |
| `quality hysteresis <0-90>` | how far under each threshold, in %, the path must be to come back | 20      |

The three thresholds may go on one line or on separate lines, and any of them may be left out. With no threshold the tunnel is **measured and never demoted**: useful to look before deciding the numbers.

**Every box answers STAMP on every tunnel**, by itself: the hub needs no configuration for the branch to measure it, and the other way round. A device of another vendor that speaks STAMP or TWAMP Light is answered too, on a tunnel. On the WAN, never.

`commit check` refuses `quality` statements with no `quality probe`, and a tunnel with no address to probe (a /24 with no `destination`). It warns when a BGP session over the tunnel has no import policy: that is how the demotion reaches the routes.

## 2. What a demoted path does to the routing

The demoted paths are kept in order, from the least bad to the worst:

|     | Routes learned over the path | Routes announced over the path |
|-----|------------------------------|--------------------------------|
| the least bad | `local-preference 99`        | the box's AS prepended once, community `65535:0` |
| the next | 98                           | twice, `65535:0`               |

All of it under the default 100: a good path wins over a demoted one, and between two demoted ones the less bad wins. **With every path bad, the traffic stays on the best of them.** Two demoted paths swap places only when the second has been better than the first by more than the hysteresis, for the hold time.

`65535:0` is the GRACEFUL_SHUTDOWN community (RFC 8326), the one that asks "prefer another route to this one": a Prisma box - and any FRR - at the far end lowers the route to `local-preference 0` by itself; other vendors do it with one line of policy. A router that ignores the community still sees the longer AS path. **A router of another vendor that ignores both may send the traffic back over the bad path**: each end chooses the path it sends on.

* **On a hub that accepts its branches from a listen range**, the demotion applies to what the hub learns only: BGP has no way to change what is announced to one neighbour of a range alone. The branch measures the same path itself and corrects what the hub sends back. The screen says so under the path.
* The demotion is made with route-maps the box creates and that can be read in the routing (`show bgp`), but **it is not configuration**: `show running-config` and `save` never show them, and a `commit` in the middle of a demotion does not undo it.

## 3. Looking

```
prisma> show quality
  tunnel  by       loss   latency   jitter  state
  tun0    stamp      0%   13.3 ms   4.1 ms  good
  tun1    stamp      0%   13.2 ms   4.1 ms  good
```

A demoted tunnel, why, and what it did:

```
prisma> show tunnel tun0
  ...
    quality       probe stamp to 10.255.1.1
                  STAMP (RFC 8762), round trip and each direction
    thresholds    loss 5%, latency 60 ms, jitter 30 ms; hold 5 s, hysteresis 20%
    measured      loss 0%, latency 92.5 ms, jitter 3.5 ms (50 probes)
    each way      out: loss 0%, jitter 4.0 ms; back: loss 0%, jitter 3.4 ms
    path          DEMOTED 1 s ago: latency 92.6 ms over 60 ms
    routes        learned over it: local-preference 99
                  announced over it: prepended 1x, community 65535:0
```

Measured by ICMP, the screen says there is no one-way figure:

```
prisma> show tunnel tun2
  ...
    quality       probe icmp to 10.255.3.2
                  ICMP echo, round trip only: no one-way figure
```

* `show bgp ipv4 unicast <prefix>`: the route over the demoted path with `localpref 99`.
* `show log kind quality`: each demotion, each return and each change of order, with the reason; and "every measured path is bad; traffic stays on the best of them" when they all are.
* SNMP: PRISMA-ROUTING-MIB's `prPathQualityTable`, and the Zabbix template raises a problem for a demoted path.
* API: `ListTunnels` carries the figures, the state and the reason; `TunnelConfig` the statements.

## What it costs and how long it takes

Measured in a lab, with a branch and a hub joined by two tunnels over two WANs, thresholds loss 5 %, latency 60 ms and jitter 30 ms, `quality hold 5`:

| Change | The traffic changed path after |
|--------|--------------------------------|
| \+80 ms on one WAN | 10\.7 s: 4.8 s for the mean of the last 5 s to pass 60 ms, the 5 s hold, and 0.9 s for the routing and the dataplane |
| the WAN back to normal | 9\.6 s                         |
| 10 % loss on one WAN | 8\.7 to 19.1 s: 10 % of 50 probes swings, the 5 s figure sometimes falls under 5 % and the hold starts again |
| both bad, and the better one becomes the worse | 10\.2 s                        |

* **At the threshold**: with the latency set so that the figure was over 60 ms in half the readings for 90 s, the traffic changed path **once** and did not come back - it comes back only under 48 ms. With no hold and no hysteresis, it flaps.
* **Accuracy**: the probe passes through Linux at both ends, and even so it stayed within 2.1 ms of the round trip the dataplane itself measured, against thresholds of tens of milliseconds.
* **Cost**: 1 % of a core for three paths.

After a reboot every path starts good and is measured again.

# How to check

* `show quality` on each end: every path `good`, with similar figures on both sides;
* `show tunnel tun0` shows `STAMP` for a tunnel to another Prisma box and `ICMP echo` for one to another vendor;
* `show log kind quality` empty on a steady link - a path that goes in and out of demotion asks for a longer `quality hold` or looser thresholds.

# See also

* [SD-WAN: hub and branches with BGP](/s/wiki-en/doc/sd-wan-hub-and-branches-with-bgp-OdC7VMFFDa) — the design this page builds on
* [GRE and IPIP tunnels](/s/wiki-en/doc/gre-and-ipip-tunnels-HVTdzZtzsV) — the tunnels
* [Routing policy (policy-options)](/s/wiki-en/doc/routing-policy-policy-options-WXZOz2enzp) — the import policy the demotion goes through
