# Link quality: looking, timing and checking

This page shows the measured-quality screens, where else to follow it (log, SNMP, API), and how long the path switch takes, measured in a lab.


:::info
**In short:** `show quality` gives the summary of all tunnels; `show tunnel tun<n>` says why a tunnel was demoted and what that did. The switch takes about 10 seconds with `quality hold 5`.

:::

# The screens

The summary, one tunnel per line:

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

| Where else to look | What it shows |
|--------------------|---------------|
| `show bgp ipv4 unicast <prefix>` | the route over the demoted path with `localpref 99` |
| `show log kind quality` | each demotion, each return and each change of order, with the reason; and "every measured path is bad; traffic stays on the best of them" when they all are bad |
| SNMP               | the `prPathQualityTable` table of PRISMA-ROUTING-MIB; the Zabbix template raises a problem for a demoted path |
| API                | `ListTunnels` carries the figures, the state and the reason; `TunnelConfig` the statements |

# How long it takes and what it costs

Measured in a lab, with a branch and a hub joined by two tunnels over two WANs, thresholds loss 5 %, latency 60 ms and jitter 30 ms, `quality hold 5`:

| Change | The traffic changed path after |
|--------|--------------------------------|
| \+80 ms on one WAN | 10\.7 s: 4.8 s for the mean of the last 5 s to pass 60 ms, the 5 s hold, and 0.9 s for the routing and the dataplane |
| the WAN back to normal | 9\.6 s                         |
| 10 % loss on one WAN | 8\.7 to 19.1 s: 10 % of 50 probes swings, the 5 s mean sometimes falls under 5 % and the hold starts again |
| both bad, and the better one becomes the worse | 10\.2 s                        |

* **At the threshold**: with the latency set so that the mean was over 60 ms in half the readings for 90 s, the traffic changed path **once** and did not come back: it comes back only under 48 ms. With no hold time and no hysteresis, it flaps.
* **Accuracy**: the probe goes through Linux at both ends, and even so it stayed within 2.1 ms of the round trip measured by the dataplane itself, against thresholds of tens of milliseconds.
* **Cost**: 1 % of a core for three paths.
* **After a reboot**, every path starts good and is measured again.

# How to know it worked

* `show quality` on each end: every path `good`, with similar figures on both sides.
* `show tunnel tun0` shows `STAMP` for a tunnel to another Prisma box and `ICMP echo` for one to another vendor.
* `show log kind quality` empty on a steady link. A path that goes in and out of demotion asks for a longer `quality hold` or looser thresholds.

# See also

* [SD-WAN: path selection by link quality](/s/wiki-en/doc/sd-wan-path-selection-by-link-quality-qRnqztAYNo): the overview
* [Traffic steering: when the tunnel fails and how to follow it](/s/wiki-en/doc/traffic-steering-when-the-tunnel-fails-and-how-to-follow-it-edooEJPjke): demotion also takes a steering rule off its tunnel
