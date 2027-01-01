# How much machine and how many IPs do I need

The quick math for anyone evaluating the product or about to buy the machine: the minimum hardware, how many public addresses your number of subscribers requires and how much log that generates. The detail, with cores, memory and buffers, is in [Sizing and requirements](/s/wiki-en/doc/sizing-and-requirements-IHPnUSMSom).


:::info
**In short:** 6 GB of RAM (8 GB recommended), a CPU with SSE4.2, one network card and an 8 GB root plus the log volume. In deterministic mode, the public addresses come from a simple calculation and the allocation log is zero.

:::

# The machine

| Resource | Minimum | Why |
|----------|---------|-----|
| RAM      | **6 GB** (8 GB recommended) | With less, the box boots and does not forward: measured with 4 GB, the dataplane ends up with no card at all |
| CPU      | **SSE4.2** | The VPP binary (the forwarding engine) assumes SSE4.2 and uses AVX when present |
| Network cards | **1**   | One is enough: the box hands that card to the dataplane, taking the management address with it. Two is the shape of a rack appliance |
| Disk     | **8 GB root, plus the log volume** | The installer never leaves the root with less than 8 GB. The log volume is 30 GB by default and can be smaller |


:::warning
**Below 6 GB the box does not forward.** On a 4 GB VM it boots in the conservative profile, without hugepages (large memory pages the dataplane uses to find each packet faster), and the dataplane gets no card at all.

:::

# How many public addresses

First choose the CGNAT mode:

* **Do you have a public address for all subscribers at the same time?** Use `mode deterministic`. Each subscriber always gets the same port block, worked out by a calculation. There is no allocation log: the proof of who used each port is the configuration itself.
* **You don't?** Use `mode bpa` (port block allocation, dynamic). It allows oversubscription, but generates one IPFIX record (the standard flow log format) per block.

## In deterministic mode

Every subscriber occupies its block, whether online or not. The math is direct:

```
public addresses = subscribers × block-size ÷ 64512
```

(64512 is the usable port range, from 1024 to 65535.)

| Subscribers | Block | Addresses | Prefix |
|------------:|------:|----------:|--------|
| 50,000      | 512   | \~397     | `/23`  |
| 100,000     | 512   | \~794     | `/22`  |
| 200,000     | 512   | \~1,588   | `/21`  |
| 200,000     | 256   | \~794     | `/22`  |
| 200,000     | 1024  | \~3,175   | `/20`  |

## In dynamic mode

**Dynamic mode** allocates only for those who are using it. So oversubscription fits and the number of addresses you need drops a lot, in exchange for generating logs again. In this mode, size by the number the equipment guarantees, not by the ceiling. [Sizing and requirements](/s/wiki-en/doc/sizing-and-requirements-IHPnUSMSom) explains the difference.

# How much log

The assumptions, for an order of magnitude and not for precision: 200 thousand subscribers, dynamic mode, a block renegotiated \~5 times a day per active subscriber, \~40 bytes per record with the IPFIX framing.

| Scenario | Records/day | Raw volume/day | One year |
|----------|------------:|---------------:|---------:|
| BPA (allocation + release) | \~2 million | \~80 MB        | tens of GB |
| Per-flow NAT (reference) | \~40 million | \~1.6 GB       | tens of TB |
| Deterministic | 0           | 0              | 0        |

Keeping a year of records goes from tens of terabytes to tens of gigabytes, or to nothing. This weighs on the disk of the **collector** (the server that receives and stores the logs), not on this box's.

# How to know it worked

After installing, the boot self-test shows the RAM, the instruction set, VPP, the tuning state, FRR and the configured pools. If it says ready, with no missing-instruction warning and no restart counter climbing, the machine is sized for what you asked of it.

# See also

* [Sizing and requirements](/s/wiki-en/doc/sizing-and-requirements-IHPnUSMSom): cores, memory, buffers and the detail of each calculation
* [Getting started](/s/wiki-en/doc/getting-started-WksYlCtcGd): from the ISO to the prompt
* [Pool configuration](/s/wiki-en/doc/pool-configuration-wkJ1DcmG2Y): where `block-size` and the mode are chosen
