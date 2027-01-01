# NAT64 — IPv6-only subscribers in the same public space

This page explains what a NAT64 pool is and when to use it. It lets subscribers who get IPv6 only (FTTH or mobile access with a delegated prefix) reach the IPv4 internet through the same public space, split into port blocks, that the CGNAT already uses. It is for whoever operates the box and answers for its records.


:::info
**In short:** a NAT64 pool is the CGNAT with an IPv6 inside. The outside is the same public IPv4, shared out in port blocks. It uses the same session table, the same blocks, the same logging and the same configuration trail. The subscriber is identified by the **prefix** they get, never by a single address.

:::

# When to use it

**NAT64** is translation from IPv6 to IPv4: the subscriber speaks IPv6 and the box goes out to the internet with an IPv4 address. The question the record has to answer is the CGNAT's: who held that public address and that port at that instant.

| Situation | What to use |
|-----------|-------------|
| Subscriber with a private IPv4 address (100.64.0.0/10), with or without IPv6 | a pool under `nat` > `cgnat` |
| **IPv6-only** subscriber, with a delegated prefix, who needs to reach IPv4 destinations | a pool under `nat` > `nat64` |
| An IPv4 application inside an IPv6-only subscriber (a game, a VPN, a literal address) | the same NAT64 pool, with a CLAT on the subscriber's side (464XLAT) |

The **CLAT** is a small translator in the subscriber's router or phone: it takes the IPv4 of an old application and wraps it in IPv6 up to the box. The CLAT + NAT64 combination is called **464XLAT**.

DS-Lite, MAP-E/MAP-T and NPTv6 are not part of the product.

# The subscriber is the prefix, never the /128

Inside a /64, a device's address changes on its own (these are IPv6 privacy extensions). A deterministic mapping tied to that address could not exist.

The **delegated prefix** is stable. It is what RADIUS assigns to a person (the Delegated-IPv6-Prefix attribute). The pool cuts its inside prefixes at the `subscriber-length`, and each piece is one subscriber, with their port block.

# How the traffic flows

In the drawing, look at the two ways the subscriber reaches the box: through DNS64 (for names) and through the CLAT (for IPv4 applications).

```mermaid
%%{init: {"theme": "base", "themeVariables": {"fontSize": "15px", "primaryColor": "#FFFFFF", "primaryBorderColor": "#B9C8BE", "primaryTextColor": "#14211A", "lineColor": "#6F8277", "edgeLabelBackground": "#FFFFFF", "clusterBkg": "#F5F8F6", "clusterBorder": "#D5E0D8", "actorBkg": "#FFFFFF", "actorBorder": "#B9C8BE", "noteBkgColor": "#FFF6DF", "noteBorderColor": "#E5B84A", "signalColor": "#4F6157", "signalTextColor": "#14211A", "sequenceNumberColor": "#FFFFFF"}, "flowchart": {"curve": "basis", "padding": 14, "nodeSpacing": 36, "rankSpacing": 70}}}%%
flowchart LR
    subgraph rede["Your network"]
        S["IPv6-only subscriber<br/><small>2001:db8:1200:ab00::/56</small>"]
        C["CLAT at the subscriber<br/><small>for IPv4 apps</small>"]
    end
    D[("The ISP's<br/>DNS64 resolver")]
    P(["<b>Prisma</b><br/><small>NAT64 pool</small>"])
    subgraph inet["IPv4 internet"]
        I["IPv4 site"]
    end
    S -- "asks for the address<br/>of a name" --> D
    D -- "answers with an address<br/>in the NAT64 prefix" --> S
    S -- "sends to the<br/>NAT64 prefix" --> P
    C -- "wraps the IPv4<br/>in the NAT64 prefix" --> P
    P -- "leaves with a public address<br/>and a port of the subscriber's block" --> I
    classDef prisma fill:#2FB52F,stroke:#1E8F1E,color:#FFFFFF
    classDef ext fill:#FFF6DF,stroke:#E5B84A,color:#3A2A05
    class P prisma
    class D ext
```

# Roadmap

| Page | What it answers |
|------|-----------------|
| [NAT64: creating the pool](/s/wiki-en/doc/nat64-creating-the-pool-TZtAZu4fqS) | What to decide first, the interface, the pool, the routes and the `commit` |
| [NAT64: PREF64 and DNS64 for the subscribers](/s/wiki-en/doc/nat64-pref64-and-dns64-for-the-subscribers-uWCMvNpes2) | How the subscriber's CLAT and resolver discover the NAT64 prefix |
| [NAT64: the pool's fields](/s/wiki-en/doc/nat64-the-pools-fields-eZLfaCRMZA) | Each field of `nat` > `nat64` and what changing it does |
| [NAT64: records and lookups](/s/wiki-en/doc/nat64-records-and-lookups-T46ZP8Xjiz) | How the subscriber appears in IPFIX and syslog, and the `show nat64` commands |
| [NAT64 in an active/standby pair](/s/wiki-en/doc/nat64-in-an-activestandby-pair-fciefTyza0) | The IPv6 gateway that follows the master, and what was measured in a switchover |
| [NAT64: limits](/s/wiki-en/doc/nat64-limits-YsmvhgdTS7) | What the NAT64 pool refuses, and why |

# See also

* [Pool configuration](/s/wiki-en/doc/pool-configuration-wkJ1DcmG2Y)
* [IPFIX logging and audit trail](/s/wiki-en/doc/ipfix-logging-and-audit-trail-mrQPyuvc8g)
