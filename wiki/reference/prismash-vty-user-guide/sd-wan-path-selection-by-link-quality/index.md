# SD-WAN: path selection by link quality

This page shows how to have the box measure the loss, latency and jitter of each tunnel and take the traffic off a bad path before it fails. The traffic comes back when the path recovers, without flapping at the limit. It is for you if you already have a branch joined to the hub by two or more tunnels running eBGP.


:::info
**In short:** you turn on measuring on each tunnel (`quality probe`) and set thresholds. When a tunnel stays past a threshold for a while, its routes lose preference in BGP, and the traffic goes over the other one. Nothing is withdrawn: with every path bad, the traffic stays on the least bad.

:::

This page builds on the design of [SD-WAN: hub and branches with BGP](/s/wiki-en/doc/sd-wan-hub-and-branches-with-bgp-OdC7VMFFDa): tunnels, eBGP with one AS per site and the `OVERLAY-IN`/`OVERLAY-OUT` policy. BFD still says when a path is **dead**; quality only orders the paths that are **alive**.

Three terms:

* **Loss**: the percentage of probes that did not come back.
* **Latency**: the mean round-trip time, in milliseconds.
* **Jitter**: how much that time varies from one probe to the next.

# How it works

The diagram shows a branch with two tunnels to the hub. `tun1` went past the latency threshold: its routes lose preference, and the traffic goes over `tun0`.

```mermaid
%%{init: {"theme": "base", "themeVariables": {"fontSize": "15px", "primaryColor": "#FFFFFF", "primaryBorderColor": "#B9C8BE", "primaryTextColor": "#14211A", "lineColor": "#6F8277", "edgeLabelBackground": "#FFFFFF", "clusterBkg": "#F5F8F6", "clusterBorder": "#D5E0D8", "actorBkg": "#FFFFFF", "actorBorder": "#B9C8BE", "noteBkgColor": "#FFF6DF", "noteBorderColor": "#E5B84A", "signalColor": "#4F6157", "signalTextColor": "#14211A", "sequenceNumberColor": "#FFFFFF"}, "flowchart": {"curve": "basis", "padding": 14, "nodeSpacing": 36, "rankSpacing": 70}}}%%
flowchart LR
    F(["<b>Prisma branch</b><br/><small>one probe every 100 ms<br/>on each tunnel</small>"])
    subgraph caminhos["Two paths to the hub"]
        T0["tun0 over WAN 1<br/><small>within the thresholds: good</small>"]
        T1["tun1 over WAN 2<br/><small>latency over the threshold</small>"]
    end
    H(["<b>Hub</b><br/><small>answers the probes by itself</small>"])
    F -- "routes with local-preference 100<br/>the traffic goes this way" --> T0
    F -. "demoted: local-preference 99,<br/>AS prepended and community 65535:0" .-> T1
    T0 --> H
    T1 -.-> H
    classDef prisma fill:#2FB52F,stroke:#1E8F1E,color:#FFFFFF
    classDef ext fill:#FFF6DF,stroke:#E5B84A,color:#3A2A05
    class F,H prisma
```

* **A path is a tunnel.** A branch with two WANs has one tunnel per WAN to the hub; each one is measured on its own.
* **Measured all the time**: one probe every 100 ms, and the figures are those of the last 5 seconds (50 probes: one lost is 2 %).
* **To move, the path must stay bad (or good again) for a hold time.** To come back, it must stay under the threshold less a margin, the **hysteresis**. This is what stops flapping at the limit.
* **Nothing is withdrawn.** A bad path still carries traffic when there is nothing better, and with every path bad the traffic stays on the least bad.

# The pages on this subject

| Page | What it answers |
|------|-----------------|
| [Link quality: measuring a tunnel](/s/wiki-en/doc/link-quality-measuring-a-tunnel-uoqB2HcJ0T) | The `quality` statements, the thresholds and the defaults |
| [Link quality: what demotion does to BGP](/s/wiki-en/doc/link-quality-what-demotion-does-to-bgp-FY53aQLJq4) | `local-preference`, prepend, the `65535:0` community and the hub's limits |
| [Link quality: looking, timing and checking](/s/wiki-en/doc/link-quality-looking-timing-and-checking-xmxJBM6ao1) | The screens, the log, SNMP and API, and how long the switch takes |

# See also

* [SD-WAN: hub and branches with BGP](/s/wiki-en/doc/sd-wan-hub-and-branches-with-bgp-OdC7VMFFDa): the design this page builds on
* [GRE and IPIP tunnels](/s/wiki-en/doc/gre-and-ipip-tunnels-HVTdzZtzsV): the tunnels
* [Routing policy (policy-options)](/s/wiki-en/doc/routing-policy-policy-options-WXZOz2enzp): the import policy the demotion goes through
