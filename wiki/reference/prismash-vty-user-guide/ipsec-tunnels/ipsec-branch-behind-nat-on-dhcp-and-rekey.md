# IPsec: branch behind NAT, on DHCP, and rekey

This page shows how to build the tunnel when the branch is behind NAT or gets its address by DHCP. It also shows what the box does on its own to keep the tunnel up: rekey, detect a dead peer and accept a peer that restarted.


:::info
**In short:** the branch has `tunnel destination` and initiates. The headquarters leaves `tunnel destination` out and accepts whoever authenticates, from wherever it comes. With several such tunnels, each needs its own `remote-id`.

:::

# A branch behind NAT or on a dynamic address

The drawing shows who initiates, and how the headquarters finds the branch even when the NAT changes port or address.

```mermaid
%%{init: {"theme": "base", "themeVariables": {"fontSize": "15px", "primaryColor": "#FFFFFF", "primaryBorderColor": "#B9C8BE", "primaryTextColor": "#14211A", "lineColor": "#6F8277", "edgeLabelBackground": "#FFFFFF", "clusterBkg": "#F5F8F6", "clusterBorder": "#D5E0D8", "actorBkg": "#FFFFFF", "actorBorder": "#B9C8BE", "noteBkgColor": "#FFF6DF", "noteBorderColor": "#E5B84A", "signalColor": "#4F6157", "signalTextColor": "#14211A", "sequenceNumberColor": "#FFFFFF"}, "flowchart": {"curve": "basis", "padding": 14, "nodeSpacing": 36, "rankSpacing": 70}}}%%
flowchart LR
    F(["<b>Prisma branch</b><br/><small>has tunnel destination</small>"])
    N["NAT in front of the branch<br/><small>may change port<br/>or address</small>"]
    M(["<b>Prisma headquarters</b><br/><small>no tunnel destination</small>"])
    F -- "starts IKE and sends<br/>a keepalive every 10 s" --> N
    N -- "arrives from 192.0.2.3:23391" --> M
    M -- "accepts whoever authenticates,<br/>picks the tunnel by remote-id<br/>and answers where the NAT shows" --> N
    classDef prisma fill:#2FB52F,stroke:#1E8F1E,color:#FFFFFF
    classDef ext fill:#FFF6DF,stroke:#E5B84A,color:#3A2A05
    class F,M prisma
```

* **The headquarters leaves** `**tunnel destination**` **out.** The tunnel accepts the peer that authenticates, from wherever it comes. It follows the peer when its NAT changes port or its line changes address.
* **With several such tunnels on the same** `**tunnel source**`**, each needs its own** `**tunnel ipsec remote-id**`: the identity is how the box picks the tunnel.
* **The branch is the one with** `**tunnel destination**`**.** It initiates, and its NAT is held open by the keepalives the box sends every 10 seconds.


:::info
Measured in the lab, with the branch behind a NAT that changed first its port and then its address: the headquarters followed the branch both times with nobody touching it. It took 12 seconds after the port changed and 45 seconds after the address did: the time until the branch's next IKE messages.

:::

# A branch whose address comes by DHCP

On the branch, `tunnel source <interface>` makes the source whatever address that interface holds. When the lease changes the address, the box:


1. rewrites the IKE configuration with the new address;
2. ends the IKE SA;
3. negotiates again from the new address.

The headquarters, with no `tunnel destination`, accepts the branch from wherever it comes. Measured in the lab: traffic came back 9.5 to 11 seconds after the address changed.


:::warning
**Without** `**tunnel ipsec local-id**`**, the branch's identity is its address, and it changes with it.** At the headquarters, leave `remote-id` out or give the branch a fixed `local-id`.

:::

# Rekey, dead peer and restart

| Situation | What the box does |
|-----------|-------------------|
| rekey     | SAs are rekeyed on their own (`ike-lifetime`, `sa-lifetime`). Measured with rekeys every 30 seconds, both ways: at most 3 of 600 pings lost |
| peer that stopped answering | with `dpd 10`, it is declared dead in about 20 to 35 seconds. With `tunnel destination`, the box keeps trying until the peer is back; measured, the tunnel was back 4 seconds after the path |
| peer that restarts and negotiates again | it is taken at once: the old SA is dropped |

# Next step

[IPsec: screens, monitoring and refusals](/s/wiki-en/doc/ipsec-screens-monitoring-and-refusals-pS87RGwmVi)
