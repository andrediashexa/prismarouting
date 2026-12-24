# How much machine and how many IPs do I need

The quick math for anyone evaluating the product or about to buy the machine: the minimum hardware, how many public addresses your number of subscribers requires and how much log that generates. The detail, with cores, memory and buffers, is in [Sizing and requirements](/s/wiki/doc/sizing-and-requirements-IHPnUSMSom).

## The machine

| Resource | Minimum | Why |
|----------|---------|-----|
| RAM      | **6 GB** (8 GB recommended) | with less, the box boots and does not forward: measured with 4 GB, the dataplane ends up with no card at all |
| CPU      | **SSE4.2** | the VPP binary assumes SSE4.2 and uses AVX when present |
| Network cards | **1**   | one is enough, and the box hands that same card to the dataplane, taking the management address with it; two is the shape of a rack appliance |
| Disk     | **8 GB root, plus the log volume** | the installer never leaves the root with less than 8 GB; the log volume is 30 GB by default and can be smaller |


:::warning
**Below 6 GB the box does not forward.** On a 4 GB VM it boots in the conservative profile, without hugepages, and the dataplane gets no card at all.

:::

## How many public addresses

In **deterministic mode** every subscriber occupies its block whether online or not. The math is direct:

```
endereços públicos = assinantes × block-size ÷ 64512
```

(64512 is the usable port range, from 1024 to 65535.)

| Subscribers | Block | Addresses | Prefix |
|------------:|------:|----------:|--------|
| 50\.000     | 512   | \~397     | `/23`  |
| 100\.000    | 512   | \~794     | `/22`  |
| 200\.000    | 512   | \~1.588   | `/21`  |
| 200\.000    | 256   | \~794     | `/22`  |
| 200\.000    | 1024  | \~3.175   | `/20`  |

**Dynamic mode** allocates only for those who are using, so oversubscription fits and the need drops a lot — in exchange for generating logs again. In that mode, size by the number the equipment guarantees and not by the ceiling: [Sizing and requirements](/s/wiki/doc/sizing-and-requirements-IHPnUSMSom) explains the difference.

```mermaid
flowchart TD
    Q{"Do you have a public address for<br/>ALL subscribers at the same time?"}
    Q -->|Yes| DET["mode deterministic<br/>zero allocation log<br/>the proof is the configuration"]
    Q -->|No| DIN["mode bpa<br/>oversubscription possible<br/>one IPFIX record per block"]
```

## How much log

Explicit assumptions, for an order of magnitude and not for precision: 200 thousand subscribers, dynamic mode, a block renegotiated \~5 times a day per active subscriber, \~40 bytes per record with the IPFIX framing.

| Scenario | Records/day | Raw volume/day | One year |
|----------|------------:|---------------:|---------:|
| BPA (allocation + release) | \~2 million | \~80 MB        | tens of GB |
| Per-flow NAT (reference) | \~40 million | \~1.6 GB       | tens of TB |
| Deterministic | 0           | 0              | 0        |

Keeping a year of records goes from tens of terabytes to tens of gigabytes, or to nothing. This is an argument about the disk of the **collector**, not about this box's.

# How to check

After installing, the boot self-test reports RAM, instruction set, VPP, tuning state, FRR and the configured pools. Ready, with no missing-instruction warning and no restart counter climbing: the machine is sized for what you asked of it.

# See also

* [Sizing and requirements](/s/wiki/doc/sizing-and-requirements-IHPnUSMSom) — cores, memory, buffers and the detail of each calculation
* [Getting started](/s/wiki/doc/getting-started-WksYlCtcGd) — from the ISO to the prompt
* [Pool configuration](/s/wiki/doc/pool-configuration-wkJ1DcmG2Y) — where `block-size` and the mode are chosen
