# CGNAT: enabling it on the interface and how the box saves it

This page shows how to tell the box which port the subscribers arrive through and which port the translated traffic leaves through. It also shows how the CGNAT block looks when you read the configuration.


:::info
**In short:** the CGNAT side is a property of the interface. You write `cgnat inside` on the subscribers' port and `cgnat outside` on the outgoing port, inside each interface's block.

:::

# The two sides

Notice in the drawing that traffic enters through the `inside` port with a private address and leaves through the `outside` port already with a public address.

```mermaid
%%{init: {"theme": "base", "themeVariables": {"fontSize": "15px", "primaryColor": "#FFFFFF", "primaryBorderColor": "#B9C8BE", "primaryTextColor": "#14211A", "lineColor": "#6F8277", "edgeLabelBackground": "#FFFFFF", "clusterBkg": "#F5F8F6", "clusterBorder": "#D5E0D8", "actorBkg": "#FFFFFF", "actorBorder": "#B9C8BE", "noteBkgColor": "#FFF6DF", "noteBorderColor": "#E5B84A", "signalColor": "#4F6157", "signalTextColor": "#14211A", "sequenceNumberColor": "#FFFFFF"}, "flowchart": {"curve": "basis", "padding": 14, "nodeSpacing": 36, "rankSpacing": 70}}}%%
flowchart LR
    subgraph rede["Your network"]
        A["Subscribers<br/><small>100.64.0.0/22</small>"]
    end
    subgraph caixa["Prisma box"]
        I["enp1s0<br/><small>cgnat inside</small>"]
        P(["<b>CGNAT</b><br/><small>pool residencial</small>"])
        O["enp2s0<br/><small>cgnat outside</small>"]
    end
    subgraph inet["Internet"]
        S["Sites"]
    end
    A -- "arrive with a private address" --> I
    I -- "enters the pool" --> P
    P -- "leaves with a public address" --> O
    O -- "203.0.113.0/28" --> S
    classDef prisma fill:#2FB52F,stroke:#1E8F1E,color:#FFFFFF
    class P prisma
```

* `inside` is the port the subscribers arrive through.
* `outside` is the port the translated traffic leaves through.

# Complete example

```
prisma# [edit] interface enp1s0
prisma# [edit interface enp1s0] cgnat inside
prisma# [edit interface enp1s0] exit
prisma# [edit] interface enp2s0
prisma# [edit interface enp2s0] cgnat outside
prisma# [edit interface enp2s0] exit
```


1. `interface enp1s0` enters the block of the subscribers' port; `cgnat inside` marks the inside.
2. `interface enp2s0` enters the block of the outgoing port; `cgnat outside` marks the outside.
3. Apply with `commit` (from any level).

| Command (in the interface block) | What it does |
|----------------------------------|--------------|
| `cgnat inside`                   | subscribers arrive through this port |
| `cgnat outside`                  | translated traffic leaves through this port |
| `no cgnat`                       | takes the interface out of CGNAT |

# The old form is still accepted

The old form, `interface enp1s0 inside` inside `nat` / `cgnat`, is still accepted, so that runbooks and scripts already written keep working. The box tells you where the line will now appear:

```
prisma# [edit nat / cgnat] interface enp1s0 inside
  note: kept as 'cgnat inside' in the block of interface enp1s0
```

A file saved by an earlier version, with the lines inside `cgnat`, is read normally. The next `save` writes each one in its interface's block.


:::info
**The NIC that goes to the dataplane is not chosen here.** It is named in `system` > `dataplane` > `interface <nic>`, and `show hardware` marks which one carries the default route — the path the box is managed through. Naming that NIC is accepted, and `commit` says whether handing it over drops the session you are in. On a single-NIC box, the management address goes along to the pair the dataplane keeps. The walkthrough is in [Getting started](/s/wiki-en/doc/getting-started-WksYlCtcGd).

:::

# How the box saves it

`show running-config`, `show configuration` and the file that `save` writes carry the whole block, just as you type it:

```
! cgnat
nat
 cgnat
  pool residencial
   prefix-inside 100.64.0.0/22
   prefix-outside 203.0.113.0/28
   block-size 512
   policy interleaved
   mode deterministic
   exit
  exit
 exit
! interfaces
interface enp1s0
 cgnat inside
 exit
interface enp2s0
 cgnat outside
 exit
```

* Inside `nat` / `cgnat` come the pools and, after them, the global settings.
* Each interface's side appears in its own block, together with the address, the description and the MTU. Whoever reads a port sees right there that subscribers arrive through it.

# How to know it worked

Run `show running-config` and check that `cgnat inside` appears in the block of the subscribers' port and `cgnat outside` in the block of the outgoing port.

# Next step

* [CGNAT: exporting the record (IPFIX and syslog)](/s/wiki-en/doc/cgnat-exporting-the-record-ipfix-and-syslog-ZJROP9Rlra)
* [CGNAT configuration](/s/wiki-en/doc/cgnat-configuration-MXpSfxcJsb) — the overview
