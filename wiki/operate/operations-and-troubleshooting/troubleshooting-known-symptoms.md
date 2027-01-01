# Troubleshooting: known symptoms

This page lists symptoms that have already shown up in production, with the likely cause and what to do. Look for your symptom in the right group.

# Link and physical layer

| Symptom | Likely cause | What to do |
|---------|--------------|------------|
| one side complains about a drop and the configuration is up | the cable, the transceiver or the other side | `show interface terse`: `Admin up` with `Link down` confirms it |
| `show interface` notes CRC errors on a port | dirty or damaged fiber, connector, or one of the modules | compare the RX power from `show interface <name> transceiver` with the other side's TX; see [CRC errors](/s/wiki-en/doc/troubleshooting-crc-errors-on-an-optical-port-o5mQ3LnHSK) |
| `show interface` notes `rx power ... below its low warning` | little light arriving: fiber, connector, a span that is too long, or the laser on the other side | see [CRC errors](/s/wiki-en/doc/troubleshooting-crc-errors-on-an-optical-port-o5mQ3LnHSK) |
| a port that went down and came back too fast for anyone to see | —            | `show log kind link`: `went down and came back between two readings (N time(s))`. The dataplane counts each link drop of the port, and Linux, those of the cards that stayed with it; the drop is recorded even if both readings saw the link up |
| the module of the management card (the one that stayed with Linux) | —            | `show log kind transceiver`: module inserted, removed, light below the warning, with the card named `(held by Linux)` and source `host`. A virtio card, which has no module, produces no event at all |

# CGNAT and subscribers

| Symptom | Likely cause | What to do |
|---------|--------------|------------|
| FTP/RTSP/PPTP connect, but the transfer does not start | the corresponding ALG is turned off in the pool | turn the ALG back on in the pool |
| connections hang with no error, on certain paths | MSS not clamped | configure `tcp-mss auto` |
| subscriber without translation, and the pool does not fill | their prefix is covered by a `bypass source` | check the bypass lists |
| everything dropped at the same time, with no alarm | a mapping change applied with `commit remap` | check `show cgnat history` |
| new sessions refused with the box up | CGNAT memory filled up, and the box refuses instead of crashing | `show cgnat memory`. `memory` under `nat` > `cgnat` gives more, from the next boot |
| subscriber cannot reach the box itself (gateway, DNS, SSH) | versions before 0.136.1 translated traffic to the box's addresses | upgrade    |
| the PPPoE subscribers all dropped together | the PPPoE control plane stopped | `show log kind exit` says why (the code, the signal, a commit); `show log kind start` says who brought it back up |

# Routing

| Symptom | Likely cause | What to do |
|---------|--------------|------------|
| OSPF adjacency stuck in Exchange | MTU inherited from the TAP (the box default, 1500; 9000 on a box installed before 0.152.1) | adjust with `mtu` inside `interface` |
| `show bgp` (or `ospf`, or `isis`) does not answer | a stopped daemon receives configuration and gets nowhere | `show version` names the stopped daemons |
| a BGP session dropped and came back without anyone seeing | —            | `show log kind bgp`: each drop with FRR's reason, and `went down and came back between two readings` when it dropped and came back between two readings |

# Boot and dataplane

| Symptom | Likely cause | What to do |
|---------|--------------|------------|
| a service does not come up at first boot | failure in `prisma-routing.service` | see `prisma-routing.service`; the self-test prints its last message |
| the self-test says `the records mirror is DEGRADED` | one of the two records disks died | the box works, but retention is hanging by a thread |
| the box came up, routes and does not forward; `show interface` without the cards | the dataplane gave up coming up | read `/var/log/prisma-routing/why-the-dataplane-stopped`; see [The box came up and does not forward](/s/wiki-en/doc/the-box-came-up-and-does-not-forward-TecpM6vyxR) |
| the box came up and part of the configuration was not applied | a card the saved configuration names was not there at boot; the rest was applied | `show configuration pending` says what waits for it. `save` is refused while anything is pending; when the card appears, the box applies what was missing, and `clear configuration pending` gives it up |
| the box was left without cards after a restart | the abandoned dataplane, or the `system dataplane restart` that did not finish | `show log kind gave-up` says which and why |
| `show system uptime` says `restarted after the boot` | a `system dataplane restart` (by whom), an upgrade, or `unexpected` (nobody asked) | `show log source dataplane` gives the cause; in the `unexpected` case, `why-the-dataplane-stopped` usually has the reason |

# Two troubleshooting traps

* **The dataplane's text CLI exits with code 0 even when it fails.** That is why the VTY does not talk to the dataplane through text: it uses the binary API, which answers whether it worked. Nothing in this wiki asks you to go down there, and the return code you would see there proves nothing.
* **A counter is not evidence.** An ALG increments its counter whether the rewrite came out right or not. Check the packet, not the counter.

# See also

* [Troubleshooting: which command answers each question](/s/wiki-en/doc/troubleshooting-which-command-answers-each-question-XBuBJD0Sqm)
* [Operations and troubleshooting](/s/wiki-en/doc/operations-and-troubleshooting-kql3GmIqmX)
