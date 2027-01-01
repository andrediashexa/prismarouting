# Hairpinning: one subscriber reaching another

This page explains **hairpinning**: two subscribers behind the same CGNAT reaching each other through the public address. It is the symptom almost nobody attributes to the CGNAT.


:::info
**In short:** the packet from A to B's public address enters Prisma, makes a U-turn (like a hairpin) and reaches B. B sees A by A's **public** address. Prisma does this on its own, with no configuration.

:::

# How the packet turns around

Notice in the diagram that the packet never goes out to the internet: Prisma sees that the destination is one of its own addresses and delivers it to B.

```mermaid
%%{init: {"theme": "base", "themeVariables": {"fontSize": "15px", "primaryColor": "#FFFFFF", "primaryBorderColor": "#B9C8BE", "primaryTextColor": "#14211A", "lineColor": "#6F8277", "edgeLabelBackground": "#FFFFFF", "clusterBkg": "#F5F8F6", "clusterBorder": "#D5E0D8", "actorBkg": "#FFFFFF", "actorBorder": "#B9C8BE", "noteBkgColor": "#FFF6DF", "noteBorderColor": "#E5B84A", "signalColor": "#4F6157", "signalTextColor": "#14211A", "sequenceNumberColor": "#FFFFFF"}, "flowchart": {"curve": "basis", "padding": 14, "nodeSpacing": 36, "rankSpacing": 70}}}%%
sequenceDiagram
    autonumber
    participant A as Subscriber A (100.64.0.5)
    participant N as Prisma
    participant B as Subscriber B (100.64.0.6)
    A->>N: To B's public address (203.0.113.18:1536)
    Note over N: Swaps A's source for A's public one (203.0.113.17:1536)
    Note over N: The destination is mine: I look up B's mapping
    N->>B: From 203.0.113.17:1536 to 100.64.0.6:5060
    Note over B: A appears as external, as REQ-9 requires
```

B sees A by A's **public** address, as the RFC requires. Showing the private address would leak the internal topology and break the answer, because B would reply to an address it does not know how to route.

# The symptom when hairpinning is missing

Without hairpinning, the packet leaves correctly translated and is routed to an address the box itself owns, with nothing to send it back. The symptom is specific and hard to attribute:

* a camera that answers from the street, but not from the neighbor;
* a service hosted at home that works for everyone **except** those on the same provider;
* a game that hosts matches for everyone, except players on the same provider.

# Packet with no session

A packet addressed to one of our public addresses **with no session on that port** is dropped, not forwarded. It is counted separately from a successful hairpin, so the two cases can be told apart.

# How to check

```
show cgnat drops
```

The drop of a packet with no session on the port shows up separately from a hairpin that worked. If the destination is subscriber B, also check `show cgnat subscriber 100.64.0.6` to see whether B has an open session on that port.

# See also

* [NAT behavior and compatibility](/s/wiki-en/doc/nat-behavior-and-compatibility-GcSwkjjgUa) — the overview
* [Filtering: who can answer](/s/wiki-en/doc/filtering-who-can-answer-hpP9wgffeb)
