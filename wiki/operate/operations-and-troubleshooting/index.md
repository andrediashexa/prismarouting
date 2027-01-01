# Operations and troubleshooting

Where to start when someone complains, the rules that prevent incidents and the order in which the machine comes up. It is for whoever has the box in production.


:::info
**In short:** first find out **how many** were affected (one subscriber, everyone, or one service). That already points at the right command. Then use the questions table and the known-symptoms table.

:::

# First: how many were affected?

| Who complained | Start with | What to look for |
|----------------|------------|------------------|
| one subscriber | `show cgnat subscriber <ip>` | `not inside any configured pool`: the pool's inside prefix does not cover the IP. Block full: `max-blocks` / `block-size`. Normal: move on to `show cgnat drops`, and look for `no pool for source address` or uRPF blocking |
| everyone, at once | `show cgnat history` | a mapping change |
| one specific service | the customer's pool | FTP/RTSP/PPTP: ALG. Hangs halfway: `tcp-mss` |

# Roadmap

| Page | What it answers |
|------|-----------------|
| [Troubleshooting: which command answers each question](/s/wiki-en/doc/troubleshooting-which-command-answers-each-question-XBuBJD0Sqm) | The ticket's question next to the command that answers it |
| [Troubleshooting: known symptoms](/s/wiki-en/doc/troubleshooting-known-symptoms-ReQUOz8F5b) | Symptom, likely cause and what to do, plus two traps |
| [Troubleshooting: CRC errors on an optical port](/s/wiki-en/doc/troubleshooting-crc-errors-on-an-optical-port-o5mQ3LnHSK) | How to compare the light on both sides to find the bad fiber or module |
| [Rules that prevent incidents](/s/wiki-en/doc/rules-that-prevent-incidents-FVMfWHIPYy) | The rules that prevent incidents |
| [Services and boot order](/s/wiki-en/doc/services-and-boot-order-6o3LBNZrIP) | The services, the boot order and what each one does |

# Known absences

Do not report these items as failures: they are recorded decisions.

| Absence | Why |
|---------|-----|
| **Session sync on failover** | refused due to cost. The active/standby pair exists and preserves the public address and port block; connections in progress drop, as with any NAT |
| **Throughput numbers** | bits per second were not measured on a card DPDK controls natively. What **was** measured is how much a packet costs the translation nodes, in CPU cycles. Any figure in bit/s is unverified |
| **Per-flow logging** | refused by design |
| **Graceful pool migration** | it would give one subscriber two mappings, and the reverse arithmetic could not tell them apart. That would give up exactly the property deterministic mode exists to provide |

# See also

* [show commands](/s/wiki-en/doc/show-commands-3WvebaLZkm): the reference for each troubleshooting command
* [Monitoring and SNMP](/s/wiki-en/doc/monitoring-and-snmp-GxrrkTSEJT): the same numbers in the NMS
* [Day-to-day recipes](/s/wiki-en/doc/day-to-day-recipes-KCc5cOuBip): the fix, after the diagnosis
