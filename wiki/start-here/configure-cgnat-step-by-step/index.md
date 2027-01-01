# Configure CGNAT step by step

This guide takes you from an installed box to the first subscriber browsing through translation, in an order you can follow at the console. Each step shows what to type, what the box answers, and how to know it worked before moving on to the next one. The screens were taken from a box running this version, with a real subscriber behind it.

**CGNAT** lets many subscribers with private addresses go out to the internet sharing a few public addresses. Each subscriber gets a **port block** on a public address: a slice of the port range that is theirs alone.


:::info
**In short:** address the ports, create the pool, say which port is inside and which is outside, apply, announce the public prefix and save. In dynamic mode, also configure the log collector.

:::

# The example topology

Notice where the subscriber comes in, where the address is swapped, and where it goes out:

```mermaid
%%{init: {"theme": "base", "themeVariables": {"fontSize": "15px", "primaryColor": "#FFFFFF", "primaryBorderColor": "#B9C8BE", "primaryTextColor": "#14211A", "lineColor": "#6F8277", "edgeLabelBackground": "#FFFFFF", "clusterBkg": "#F5F8F6", "clusterBorder": "#D5E0D8", "actorBkg": "#FFFFFF", "actorBorder": "#B9C8BE", "noteBkgColor": "#FFF6DF", "noteBorderColor": "#E5B84A", "signalColor": "#4F6157", "signalTextColor": "#14211A", "sequenceNumberColor": "#FFFFFF"}, "flowchart": {"curve": "basis", "padding": 14, "nodeSpacing": 36, "rankSpacing": 70}}}%%
flowchart LR
    subgraph rede["Your network"]
        S["Subscriber<br/><small>100.64.0.5</small>"]
    end
    P(["<b>Prisma</b><br/><small>pool residencial<br/>203.0.113.0/28</small>"])
    subgraph inet["Internet"]
        U["Upstream<br/><small>198.51.100.1</small>"]
    end
    S -- "private address<br/>comes in on enp1s0 (inside)" --> P
    P -- "goes out as 203.0.113.x<br/>on enp2s0 (outside)" --> U
    classDef prisma fill:#2FB52F,stroke:#1E8F1E,color:#FFFFFF
    class P prisma
```

Swap the example numbers for your own:

| What | In the example | In your case |
|------|----------------|--------------|
| Subscriber network (behind the box) | `100.64.0.0/22` | Whatever your BNG/OLT delivers. `100.64.0.0/10` is the space reserved for this |
| Pool public addresses | `203.0.113.0/28` | A prefix of yours that is **not** configured on any interface |
| Subscriber port | `enp1s0`       | The card facing the BNG |
| Egress port | `enp2s0`, with `198.51.100.2/30` | The card facing the upstream |

# Before you start: three decisions

**1. Deterministic or dynamic.** This is the decision that changes what you owe the courts later.

* **Do you have a public address for all subscribers at the same time?** Use `mode deterministic`. Each subscriber's block comes from a formula, and the proof of who was using a port is the configuration itself.
* **You don't?** Use `mode bpa`. The block is handed out on demand. It requires an IPFIX collector (the server that receives the allocation records): without it, there is no way to say who was using the port.

**2. How many ports each subscriber gets** (`block-size`, a power of two). 512 is a good start for residential. Less than that fills up with a game console and a TV turned on. More than that wastes public addresses.

**3. How many public addresses you need.** In deterministic mode, each public address serves `ports ÷ block-size` subscribers. With `ports 1024 65535` there are 64,512 ports: blocks of 512 give **126 subscribers per public address**. The example's `/28` has 16 addresses, so it holds 2,016 subscribers, and the `/22` inside network has 1,024. Plenty left.

| Subscribers | block-size | Public addresses | Prefix |
|-------------|------------|------------------|--------|
| 1,000       | 512        | 8                | `/29`  |
| 10,000      | 512        | 80               | `/25`  |
| 200,000     | 512        | 1,588            | `/21`  |


:::warning
**The management interface never takes part in CGNAT**, neither as `inside` nor as `outside`. If you manage the box over the network, write down now through which card, and do not use it in any step of this guide.

:::

# Roadmap

| Step | Page | What you do |
|------|------|-------------|
| 1    | [CGNAT 1: ports and egress route](/s/wiki-en/doc/cgnat-1-ports-and-egress-route-UdViHwScAt) | See the cards, address both ports and create the default route |
| 2    | [CGNAT 2: the pool and the sides](/s/wiki-en/doc/cgnat-2-the-pool-and-the-sides-s28BSinOqW) | Create the pool and mark which port is `inside` and which is `outside` |
| 3    | [CGNAT 3: check and apply](/s/wiki-en/doc/cgnat-3-check-and-apply-EU39gKbfkn) | Review the change, validate with `commit check` and apply |
| 4    | [CGNAT 4: announce the pool and save](/s/wiki-en/doc/cgnat-4-announce-the-pool-and-save-X9jBMKrStj) | Let the internet know how to get back to the pool, and write to disk |
| 5    | [CGNAT 5: the IPFIX collector](/s/wiki-en/doc/cgnat-5-the-ipfix-collector-QMOjPnjxEK) | Dynamic mode only: export the allocation records |
| 6    | [CGNAT 6: check with a subscriber](/s/wiki-en/doc/cgnat-6-check-with-a-subscriber-UdIRPRFtlo) | See the pool and the subscriber, and answer "who was using this port" |

# How to know it worked

Before considering CGNAT ready:

- [ ] `show interface terse` shows both ports `up up`, with the right addresses
- [ ] the upstream answers the `ping`
- [ ] `commit check` passes with no error, and without the unannounced-prefix warning (or you know who announces it)
- [ ] the management port does **not** appear as an `interface` inside `nat` > `cgnat`
- [ ] `show cgnat pool` shows `usable` less than or equal to `capacity`
- [ ] `show cgnat subscriber <ip-de-teste>` shows a block and sessions after the subscriber browses
- [ ] `show cgnat translation <ip-público> <porta>` returns the subscriber
- [ ] in dynamic mode: `show cgnat logging` says `state enabled` and the collector is receiving
- [ ] `save` was run


:::success
With every item checked, the subscriber goes out to the internet with the pool's public address, and any port they use can be traced back to them.

:::

# See also

* [Pool configuration](/s/wiki-en/doc/pool-configuration-wkJ1DcmG2Y): every pool field, field by field
* [CGNAT configuration](/s/wiki-en/doc/cgnat-configuration-MXpSfxcJsb): interfaces, global timeouts and logging
* [Day-to-day recipes](/s/wiki-en/doc/day-to-day-recipes-KCc5cOuBip): open a port, limit a subscriber, expand the pool
* [Operations and troubleshooting](/s/wiki-en/doc/operations-and-troubleshooting-kql3GmIqmX): when something does not work
* [Bringing PPPoE subscribers online, step by step](/s/wiki-en/doc/bring-pppoe-subscribers-online-step-by-step-c0J39qphvJ): when subscribers arrive over PPPoE and the box is the BNG
