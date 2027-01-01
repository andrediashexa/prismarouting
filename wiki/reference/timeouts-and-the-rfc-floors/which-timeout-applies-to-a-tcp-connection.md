# Which timeout applies to a TCP connection

This page explains how a TCP session changes timeout over its life. That is what decides how long a port stays out of circulation after the connection ended.


:::info
**In short:** a connection ended with a **reset** gives the port back almost at once; one ended with the normal close waits for the transitory timeout (240 s), not the two hours. Only a connection **nobody closed** stays on `tcp-established`.

:::

# The states

The four floors do not all apply at the same time. A TCP session changes timeout according to what passes through it.

In the drawing, notice that only the "nobody closed it" path holds the port for the long time.

```mermaid
%%{init: {"theme": "base", "themeVariables": {"fontSize": "15px", "primaryColor": "#FFFFFF", "primaryBorderColor": "#B9C8BE", "primaryTextColor": "#14211A", "lineColor": "#6F8277", "edgeLabelBackground": "#FFFFFF", "clusterBkg": "#F5F8F6", "clusterBorder": "#D5E0D8", "actorBkg": "#FFFFFF", "actorBorder": "#B9C8BE", "noteBkgColor": "#FFF6DF", "noteBorderColor": "#E5B84A", "signalColor": "#4F6157", "signalTextColor": "#14211A", "sequenceNumberColor": "#FFFFFF"}, "flowchart": {"curve": "basis", "padding": 14, "nodeSpacing": 36, "rankSpacing": 70}}}%%
flowchart LR
    S["SYN sent<br/><small>tcp-syn, 20 s</small>"]
    E["Established<br/><small>tcp-established</small>"]
    T["Closing<br/><small>tcp-transitory</small>"]
    L(["<b>Port released</b>"])
    S -- "handshake completes" --> E
    S -- "never established: expires" --> L
    E -- "FIN from either side" --> T
    T -- "expires" --> L
    E -- "RST from either side" --> L
    E -. "nobody closed it: waits<br/>the whole tcp-established" .-> L
    classDef prisma fill:#2FB52F,stroke:#1E8F1E,color:#FFFFFF
    class L prisma
```

| Connection state | Timeout that applies | Why |
|------------------|----------------------|-----|
| SYN sent, never established | `tcp-syn` (20 s by default) | A host scanning the internet produces one of these per probe; held by the transitory timeout, they would exhaust the subscriber's own block |
| Established      | `tcp-established`    | The connection is alive, even if idle |
| FIN seen, from either side | `tcp-transitory`     | Someone started closing: it leaves the long timeout at once |
| RST seen, from either side | None: the port is released | A reset ended the connection; there is nothing to hold |

Tracking works **in both directions**: the reset or the close counts wherever it comes from, because whoever ends a connection can be the subscriber or the other side.

# What this says about a full block


:::info
This matters when a subscriber fills their block with no traffic to justify it. If the ports were held by connections that had already ended, the number would drop on its own in a few minutes. A block that does not empty is a block full of sessions nobody closed (an application that abandons sockets, or an infected host), and not of leftovers from what has already finished.

:::

# Next step

* [Configuring timeouts and block retention](/s/wiki-en/doc/configuring-timeouts-and-block-retention-HePnPQ5Gmo)
