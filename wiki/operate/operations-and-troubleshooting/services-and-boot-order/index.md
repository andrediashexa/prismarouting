# Services and boot order

This page shows the box's services, the order they come up in, and how to see each one. It is part of [Operations and troubleshooting](/s/wiki-en/doc/operations-and-troubleshooting-kql3GmIqmX).


:::info
**In short:** since 0.117.0, the dataplane (the part that forwards the packets) and routing run in **containers**, isolated environments inside the box's Linux. At boot, the machine tuning comes first, then the containers, then the saved configuration, and finally the self-test on the console.

:::

# Containers in place of the old units

The installed box enables `prisma-routing-containers.service` and disables `vpp.service` and `frr.service`. The three cannot run together, because they compete for the same sockets, the same hugepages and the same card.

# The boot order

In the drawing, look at who must be ready before whom, and at the watcher that acts only when the dataplane gives up.

```mermaid
%%{init: {"theme": "base", "themeVariables": {"fontSize": "15px", "primaryColor": "#FFFFFF", "primaryBorderColor": "#B9C8BE", "primaryTextColor": "#14211A", "lineColor": "#6F8277", "edgeLabelBackground": "#FFFFFF", "clusterBkg": "#F5F8F6", "clusterBorder": "#D5E0D8", "actorBkg": "#FFFFFF", "actorBorder": "#B9C8BE", "noteBkgColor": "#FFF6DF", "noteBorderColor": "#E5B84A", "signalColor": "#4F6157", "signalTextColor": "#14211A", "sequenceNumberColor": "#FFFFFF"}, "flowchart": {"curve": "basis", "padding": 14, "nodeSpacing": 36, "rankSpacing": 70}}}%%
flowchart LR
    T["prisma-routing-tune<br/><small>isolcpus, hugepages,<br/>card bind</small>"]
    C(["<b>prisma-routing-containers</b><br/><small>vpp + frr in containers</small>"])
    H["prisma-routing.service<br/><small>applies the saved config</small>"]
    S["prisma-routing-selftest<br/><small>report on the console</small>"]
    W["card-watch.timer<br/><small>every 5 s</small>"]
    T -- "tunes the machine first" --> C
    C -- "the dataplane now<br/>accepts commands" --> H
    H -- "then checks<br/>and reports" --> S
    W -. "if the dataplane gives up,<br/>records the reason and<br/>gives the card back" .-> C
    classDef prisma fill:#2FB52F,stroke:#1E8F1E,color:#FFFFFF
    classDef ext fill:#FFF6DF,stroke:#E5B84A,color:#3A2A05
    class C prisma
```

# The services

| Service | Function |
|---------|----------|
| `prisma-routing-tune` | boot tuning (isolcpus, hugepages). Runs at **every** boot, with no sentinel, and again at each `system dataplane restart` |
| `prisma-routing-containers` | brings up as containers the dataplane, routing, the management plane (the VTY), the CGNAT records exporter and, with PPPoE configured, the PPPoE control plane |
| `prisma-routing-doors` | runs on the host what the VTY asks for (accounts, sshd, SNMP, reboot), only in the shapes it knows; each request becomes a line in the journal. Changes are root's; upgrade, reboot, shutdown and dataplane restart also belong to whoever has `operator`; questions that only read, to any account |
| `prisma-routing-card-watch.timer` | every 5 seconds: puts the configuration back on a dataplane Docker started again after a crash, and notices a dataplane Docker gave up restarting, records the reason and gives the card back to the kernel |
| `prisma-routing-backplane` | the containers' own internal network, in a separate VRF, which does not leak into the main table |
| `prisma-routing.service` | applies the saved configuration (`prismash --load`) |
| `prisma-routing-selftest` | checks and reports on the console |

The tuning runs at every boot precisely so that a change in `tune.env` or a NIC swap is honored.

# Roadmap

| Page | What it answers |
|------|-----------------|
| [Services: the containers and the VTY](/s/wiki-en/doc/services-the-containers-and-the-vty-2aqBxj5l6h) | Which containers should be up, where the VTY runs and what the unit does before bringing them up |
| [Services: when the dataplane gives up or is slow](/s/wiki-en/doc/services-when-the-dataplane-gives-up-or-is-slow-hDyuSUmakr) | The card watchdog, the reason file and the wait of up to 60 s at boot |
| [Services: going back to the units without containers](/s/wiki-en/doc/services-going-back-to-the-units-without-containers-NN5D3V5HjF) | The two commands that take the containers out |
| [Self-test: the receive queues](/s/wiki-en/doc/self-test-the-receive-queues-w9FUg5N3Aa) | The `rx queues` line: how many queues the card really opened |
| [Self-test: is the boot tuning in effect?](/s/wiki-en/doc/self-test-is-the-boot-tuning-in-effect-BekWnXOOE0) | The self-test's answers for each kernel tuning rule |

# How to know it worked

```
docker ps --format "{{.Names}} {{.Status}}"
```

On a healthy box, all of them show as `Up`:

| Container | What it is |
|-----------|------------|
| `prisma-routing_vpp_1` | the dataplane |
| `prisma-routing_frr_1` | routing    |
| `prisma-routing_mgmt_1` | the VTY    |
| `prisma-routing_logger_1` | the exporter of the CGNAT records over TCP, syslog and UDP |
| `prisma-routing_bng_1` | only with PPPoE configured |

Without the `logger`, the box keeps recording: the dataplane itself goes back to sending the records, and `show cgnat logging` says who is sending.

# See also

* [Operations and troubleshooting](/s/wiki-en/doc/operations-and-troubleshooting-kql3GmIqmX): the page that brings this subject together
