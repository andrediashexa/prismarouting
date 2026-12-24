# Operations and troubleshooting

The rules that prevent incidents, the order in which the machine comes up, and where to start when someone complains. For those running the box in production.

What this page used to hold is now in three:

| Page | What it covers |
|------|----------------|
| [Rules that prevent incidents](/s/wiki/doc/rules-that-prevent-incidents-FVMfWHIPYy) | the rules that prevent incidents |
| [Services and boot order](/s/wiki/doc/services-and-boot-order-6o3LBNZrIP) | the services, boot order and what each does |

# Troubleshooting

```mermaid
flowchart TD
    P["Someone complained"] --> Q{"How many affected?"}
    Q -->|"one subscriber"| S["show cgnat subscriber &lt;ip&gt;"]
    Q -->|"everyone, at once"| T["Mapping change?<br/>show cgnat history"]
    Q -->|"one specific service"| A["FTP/RTSP/PPTP → ALG<br/>hangs midway → tcp-mss"]
    S --> S1{"answer"}
    S1 -->|"not inside any configured pool"| E1["inside prefix does not cover the IP"]
    S1 -->|"block full"| E2["max-blocks / block-size"]
    S1 -->|"normal"| E3["show cgnat drops"]
    E3 --> E4["'no pool for source address'<br/>or uRPF blocking"]
```

## Where to start

| Question | Command |
|----------|---------|
| "this subscriber cannot browse" | `show cgnat subscriber <inside-ip>` |
| "packets are being dropped" | `show cgnat drops` |
| "whose was this IP:port?" | `show cgnat translation <ip> <port>` |
| "will the pool fill up?" | `show cgnat top` |
| "how many sessions, per thread?" | `show cgnat session` |
| "is the collector receiving?" | `show cgnat logging`, and `show log kind collector` for when it went away and came back |
| "what happened on the box?" | `show log` |
| "who committed, and from where?" | `show log source vty` (or `source api`) |
| "why did the dataplane restart?" | `show log source dataplane`, and the `started by:` line of `show system uptime` |
| "did this port go down? when, and how many times?" | `show log kind link` |
| "why did the BGP session drop?" | `show log kind bgp` (FRR's reason) and `show log kind bfd` |
| "who logged in to the box, and who got the password wrong?" | `show log kind login` |
| "did the pool run out?" | `show log kind pool` |
| "what was already wrong when the box came up?" | `show log` — the `standing at start:` lines of the first reading at boot |
| "I want to watch events arriving" | `monitor log` (the same filters; Ctrl-C stops) |
| "are the events reaching my syslog?" | `show system logging` — see [Sending the box's event log to the NOC's syslog](/s/wiki-en/doc/sending-the-boxs-event-log-to-the-nocs-syslog-ZSBceClGhA) |
| "who changed the pool, and when?" | `show cgnat history` |
| "what am I about to apply?" | `show configuration compare` |
| "what version is this machine?" | `show version` |
| "which routing daemons are up?" | `show version` |
| "did the port go down or did someone shut it down?" | `show interface terse` |
| "what is this port for?" | `show interface description` |
| "is the link full?" | `show interface utilization <name>` |
| "how much light reaches this port? is the module OK?" | `show interface <name> transceiver` |
| "is there room for more sessions in CGNAT memory?" | `show cgnat memory` |
| "which ALGs are in effect?" | `show cgnat alg` |
| "has the configuration trail been tampered with?" | `show cgnat history verify` |
| "which cards does the box have, and which did it take?" | `show hardware` |
| "which cores do what?" | `show system cpu` |
| "is the box's tuning right? what should change?" | `show system tuning` and `show system tuning advice` |
| "what of the saved configuration is waiting for a card?" | `show configuration pending` |
| "how busy is each core? is there steal?" | `show system cpu cores` |
| "how is memory split?" | `show system memory` |
| "is the LACP aggregate whole?" | `show lacp` |
| "does the box reach this destination?" | `ping`, `traceroute` or `mtr` |

## Known symptoms

| Symptom | Likely cause |
|---------|--------------|
| OSPF adjacency stuck in Exchange | MTU inherited from the TAP (the box default, 1500; 9000 on a box installed before 0.152.1). Adjust with `mtu` inside `interface` |
| One side complains about a drop and the configuration is up | `show interface terse`: `Admin up` with `Link down` is the cable, the transceiver or the other side |
| `show interface` notes CRC errors on a port | dirty or damaged fiber, connector, or one of the modules: compare the RX power from `show interface <name> transceiver` with the other side's TX (below) |
| `show interface` notes `rx power ... below its low warning` | little light arriving: fiber, connector, a span that is too long, or the laser on the other side |
| FTP/RTSP/PPTP connect but the transfer does not start | corresponding ALG turned off in the pool |
| Connections hang with no error, on certain paths | MSS not clamped — configure `tcp-mss auto` |
| Subscriber without translation and the pool does not fill | their prefix covered by a `bypass source` |
| Service does not come up at first boot | see `prisma-routing.service`; the self-test prints its last message |
| Self-test says `the records mirror is DEGRADED` | one of the two records disks died; the box works, the retention is hanging by a thread |
| Everything dropped at the same time, with no alarm | mapping change applied with `commit remap` |
| `show bgp` (or `ospf`, or `isis`) does not answer | `show version` names the stopped daemons; a stopped one receives configuration and gets nowhere |
| The box came up, routes and does not forward; `show interface` without the cards | the dataplane gave up coming up: read `/var/log/prisma-routing/why-the-dataplane-stopped` |
| BGP session dropped and came back without anyone seeing | `show log kind bgp`: each drop with FRR's reason, and `went down and came back between two readings` when it dropped and came back between two readings |
| A port that went down and came back too fast for anyone to see | `show log kind link`: `went down and came back between two readings (N time(s))` — the dataplane counts each link drop of the port, and Linux, those of the cards that stayed with it; the drop is recorded even if both readings saw the link up |
| The module of the management card (the one that stayed with Linux) | `show log kind transceiver`: module inserted, removed, light below the warning, with the card named `(held by Linux)` and source `host`; a virtio card, which has no module, produces no event at all |
| The box came up and part of the configuration was not applied | a card the saved configuration names was not there at boot: the rest was applied, and `show configuration pending` says what waits for it. `save` is refused while anything is pending; when the card appears, the box applies what was missing, and `clear configuration pending` gives it up |
| The box was left without cards after a restart | `show log kind gave-up`: the abandoned dataplane, or the `system dataplane restart` that did not finish, and why |
| The PPPoE subscribers all dropped together | `show log kind exit`: the PPPoE control plane stopped, and why (the code, the signal, a commit); `show log kind start` says who brought it back up |
| `show system uptime` says `restarted after the boot` | `show log source dataplane` gives the cause: a `system dataplane restart` (by whom), an upgrade, or `unexpected` — nobody asked, and `why-the-dataplane-stopped` usually has the reason |
| New sessions refused with the box up | `show cgnat memory`: CGNAT memory filled up, and the box refuses instead of crashing. `memory` under `nat` > `cgnat` gives more, from the next boot |
| Subscriber cannot reach the box itself (gateway, DNS, SSH) | versions before 0.136.1 translated traffic to the box's addresses; upgrade |

## CRC errors on an optical port

A CRC error is a frame that arrived corrupted. On an optical port, it is almost always the physical layer: dirty, bent or damaged fiber, a badly seated connector, or a module at the end of its life — on this side or the other. That is how this diagnosis was born: an X520 port counting 0.58% of frames with CRC errors, and nobody could read the optical power on the box side to compare with the switch's.


1. `show interface` shows the note when the rate goes above 0.01% since the counters started.
2. `show interface <name> transceiver` gives the RX power on **this** side, and the TX. On the switch on the other side, `display transceiver interface <port> verbose` (Huawei) or `show interfaces diagnostics optics <port>` (Junos) gives its own.
3. Compare: the RX on one side should be the other side's TX minus the link loss (fiber and connectors, a few dB on a short link). RX far below the other side's TX is loss along the path — clean and reseat the connectors, replace the patch cord. Normal RX on both sides with CRC continuing points to one of the modules.
4. The state of each line says whether the module itself considers the value out of range: `low warn` before `low alarm`.

The reading does not stop forwarding: there is no need to give the card back to Linux to use `ethtool -m`, which was the only way before 0.151.15 and brought the dataplane down. The same value goes through SNMP (`prTransceiver`, with items and triggers in the Zabbix template) and through the API (`ListTransceivers`).

## Two troubleshooting traps

**The dataplane's text CLI exits with code 0 even when it fails.** That is why the VTY does not talk to the dataplane through text: it uses the binary API, which answers whether it worked. Nothing in this wiki asks you to go down there, and the return code you would see there proves nothing.

**A counter is not evidence.** An ALG increments its counter whether the rewrite came out right or not. Check the packet, not the counter.

# Known absences

Do not report as failures — these are recorded decisions:

* **Session sync on failover** — refused due to cost. The active/standby pair exists and preserves the public address and port block; connections in progress drop, as with any NAT.
* **Throughput numbers** — bits per second were not measured on a card DPDK controls natively. What **was** measured is how much a packet costs the translation nodes, in CPU cycles. Any figure in bit/s is unverified.
* **Per-flow logging** — refused by design.
* **Graceful pool migration** — it would give one subscriber two mappings, and the reverse arithmetic could not tell them apart, giving up exactly the property deterministic mode exists to provide.

# See also

* [show commands](/s/wiki-en/doc/show-commands-3WvebaLZkm) — the reference for each troubleshooting command
* [Monitoring and SNMP](/s/wiki-en/doc/monitoring-and-snmp-GxrrkTSEJT) — the same numbers in the NMS
* [Day-to-day recipes](/s/wiki-en/doc/day-to-day-recipes-KCc5cOuBip) — the fix, after the diagnosis
