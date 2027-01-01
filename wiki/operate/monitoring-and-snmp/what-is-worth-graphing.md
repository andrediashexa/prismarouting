# What is worth graphing

This page lists the metrics that warn of problems early and deserve a graph or alarm on the NMS, and the commands that show the same through the VTY.


:::info
**In short:** watch first the subscribers close to filling their block, refused ports, pool occupancy and lost connection records. For an immediate answer, without an NMS, use `show cgnat ...` and `show interface utilization`.

:::

# The metrics

## CGNAT

| Metric | Why |
|--------|-----|
| subscribers at 90% of their block (`prSubscribersNearFull`) | it is the early alarm; by the time it reaches 100% the customer has already called |
| refused port (`prPortRefusals`) | any increase is a subscriber unable to open a connection |
| pool occupancy (`prPoolUtilisation`) above 80% | the pool is running out of blocks to hand out |
| pool subscribers (`prPoolSubscribers`) close to `prPoolGuaranteed` | the pool is close to what it can guarantee |
| `prSessionsFit` close to zero | new sessions are going to be refused for lack of memory |
| the lowest `prWorkerBlocksFree` close to zero | one worker's slice is about to start refusing subscribers, with blocks free in the others |

## Connection records (log)

| Metric | Why |
|--------|-----|
| transport enabled and **not connected** (`prLogTransportConnected`) | connection records are going to the spill file (the local holding file) |
| lost records (`prLogTransportDropped`, `prLogIpfixDropped`) going up | it is a hole in the retention log |

## The box, HA and the ports

| Metric | Why |
|--------|-----|
| `prSystemDataplaneCurrent` false | an upgrade waiting for a reboot |
| `prVrrpState` changing | there was a role switch in HA |
| `prBundleActiveMembers` less than `prBundleMembers` | the bundle is running on fewer legs than it has |
| a port's packets a second (`prInterfacePpsIn`, `prInterfacePpsOut`) climbing while its bits do not | it is how an attack of small packets looks: it fills the card or a worker with little traffic |
| bytes between the processors (`prProcessorLinkSent`) high | the card is on one processor and the worker or the memory on the other |
| packets not let through (`prPacketsDropped`) | a sudden increase is usually a configuration or route change; `prDropTable` says the reason |

## PPPoE and RADIUS

| Metric | Why |
|--------|-----|
| `prRadiusRefused` going up | the BNG is sending accounting the box does not accept |
| PPPoE sessions up (`prBngSessionsActive`) dropping all at once | an access link, the control plane, or RADIUS refusing the subscribers coming back |
| unanswered Access-Requests (`prBngRadiusAuthTimeouts`) going up | the RADIUS server, the path to it, or a different secret |
| `prBngRadiusState` at `failed` | the server is being skipped; with no server alive, nobody gets in |
| `prBngShaperDroppedBoxBuffers` going up | subscribers losing packets their plan had room for: the queues hold every buffer the box sets aside for them |

# The same through the VTY, without an NMS

```
show cgnat top                              who is closest to filling their block
show cgnat pool                             how many are near the end, by usage band
show cgnat drops                            what did not get through, and why
show cgnat memory                           how many sessions still fit in CGNAT memory
show interface utilization <name>           how much is going through the port, right now
```

## Is the link full? `show interface utilization`

`show interface utilization` samples the dataplane counters several times and shows the rate in bit/s of each port, receiving and transmitting, with a small bar chart of that run's samples.

* By default it is 5 samples every 2 seconds.
* `interval <seconds>` (0.1 to 60) and `count <n>` (1 to 120) change that.
* The port name at the end limits it to a single port:

```
show interface utilization interval 1 count 30 enp2s0
```

How to read it:

* Where the dataplane reports the link speed, the bars and the percentage are of that port's line rate.
* Where it does not (every virtual interface), the bars are scaled by the run's highest sample, and the footer says so instead of making up a percentage.
* Ctrl-C ends the sampling early and shows what has already been measured.

It is the answer to *"is the link full?"* without waiting for the NMS graph to close the interval. But it keeps no history between one run and another: history is the NMS's job.

# See also

* [Monitoring and SNMP](/s/wiki-en/doc/monitoring-and-snmp-GxrrkTSEJT) — the overview
* [The Prisma MIB: CGNAT, records and the box](/s/wiki-en/doc/the-prisma-mib-cgnat-records-and-the-box-LNyhuhtcwu) — what each object means
* [Zabbix and what the agent does not serve](/s/wiki-en/doc/zabbix-and-what-the-agent-does-not-serve-WXFRmKvZj6) — the template that already watches this
