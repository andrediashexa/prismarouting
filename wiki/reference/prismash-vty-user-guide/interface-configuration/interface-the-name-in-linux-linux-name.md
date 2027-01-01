# Interface: the name in Linux (linux-name)

This page explains how routing sees each dataplane port, and when you need to give a port another name. On most boxes, there is nothing to write.


:::info
**In short:** every interface that has an `interface` block enters Linux with its own name, on its own. `linux-name` only serves to give it a **different** name, for example to a card whose name has slashes.

:::

# Two worlds and the pair that links them

The dataplane (the part that forwards the packets) and the operating system are two worlds, and routing lives in the second one. What links the two is the **pair**: the interface through which the kernel, `ip` and FRR (the routing program) see the dataplane port.

In the diagram, notice that routing never talks directly to the dataplane port: it talks to the pair.

```mermaid
%%{init: {"theme": "base", "themeVariables": {"fontSize": "15px", "primaryColor": "#FFFFFF", "primaryBorderColor": "#B9C8BE", "primaryTextColor": "#14211A", "lineColor": "#6F8277", "edgeLabelBackground": "#FFFFFF", "clusterBkg": "#F5F8F6", "clusterBorder": "#D5E0D8", "actorBkg": "#FFFFFF", "actorBorder": "#B9C8BE", "noteBkgColor": "#FFF6DF", "noteBorderColor": "#E5B84A", "signalColor": "#4F6157", "signalTextColor": "#14211A", "sequenceNumberColor": "#FFFFFF"}, "flowchart": {"curve": "basis", "padding": 14, "nodeSpacing": 36, "rankSpacing": 70}}}%%
flowchart LR
    subgraph dp["Dataplane"]
        D(["<b>enp3s0</b><br/><small>forwards the packets</small>"])
    end
    subgraph lx["Linux"]
        L["Linux pair<br/><small>enp3s0, or the linux-name</small>"]
        F["Routing (FRR)<br/>and the ip command"]
    end
    D -- "the box creates the pair<br/>with the same name" --> L
    L -- "routing sees<br/>the port through here" --> F
    classDef prisma fill:#2FB52F,stroke:#1E8F1E,color:#FFFFFF
    classDef ext fill:#FFF6DF,stroke:#E5B84A,color:#3A2A05
    class D prisma
```

**Every interface enters Linux with its own name, on its own.** As soon as an interface has an `interface` block, with anything inside (even just a `no shutdown`), it appears in `ip` and in routing with the same name.

* This applies to cards, sub-interfaces, loopbacks, and cards added while the box is running.
* The dataplane's `enp3s0` is FRR's `enp3s0`.
* None of this appears in the configuration: there is no line to write.

# When to use `linux-name`

The name belongs to Linux, and its rules apply: **at most 15 characters and no slash**. A card that nobody named keeps the spelling the dataplane gives it, full of slashes, and Linux does not accept that one. For that card, and for anyone who wants another name, there is `linux-name`:

```
interface enp3s0
 linux-name vppwan0
 ipv4 address 200.150.0.1/24
 exit
```

Here, routing now sees `enp3s0` as `vppwan0`.

The line only appears in the configuration in this case: when it gives a name **different** from the interface's.

# What is refused

A name that Linux does not accept is refused, and the box says why:

```
error: linux-name: 'GigabitEthernet0/12/0' cannot be a Linux interface name (15 characters, no '/')
```

* **Name in use:** the box does not take a name that Linux already uses for something else. Requesting the pair with a name in use fails, and would bring down the whole `commit`.
* **Name too long for routing:** a port with more than 16 characters (what an unnamed card gets from the dataplane) is refused at `commit`, with the limit in the message, before anything is applied. On an installed box this does not happen: every claimed card keeps the name it had.

# Configuration saved by an earlier version

The pair is **read back** from the box, not remembered by the VTY. A configuration saved by an earlier version, which carries `linux-name enp3s0` in `interface enp3s0`, is read normally. The next `save` writes the file without the line. The box stays exactly the same.

# How to know it worked

`show interface <name>` shows the pair on the `linux` line. In `show interface`, the `Linux` column shows the pair of each interface.

# Next step

* [Interface: shutdown and no](/s/wiki-en/doc/interface-shutdown-and-no-zzE6vNGoUL) — bring a port down and remove a setting
