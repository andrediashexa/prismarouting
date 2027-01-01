# GRE and IPIP: routing, CGNAT, screens and refusals

This page shows how to run BGP, OSPF and BFD inside a GRE or IPIP tunnel, the care needed on a box that also does CGNAT, what the screens show and what `commit check` refuses.


:::info
**In short:** the tunnel shows up in Linux under its own name, so the routing protocols see it with nothing more. On a box with CGNAT, subscriber traffic that enters the tunnel is translated, unless the pool has `bypass destination`.

:::

# Routing inside it

The tunnel enters Linux under its own name, like any interface with a block, so BGP, OSPF and BFD see it with nothing more:

```
interface tun0
 ip ospf network point-to-point
 ip ospf bfd
 exit
router bgp 4200000001
 neighbor 10.255.0.2 remote-as external
 neighbor 10.255.0.2 bfd
 exit
```

Measured in the lab with two boxes, the WAN in table 10, one GRE and one IPIP tunnel: BGP established and OSPF `Full` over both, BFD up over both, each protocol's routes in the forwarding table, and traffic between the boxes. And again, the same, after `save`, both boxes restarted and the saved configuration loaded.

# On a box that also does CGNAT


:::warning
**A subscriber's traffic that enters the tunnel is translated.** The other side sees the pool's address, not the subscriber's, and cannot reach the subscriber. The tunnel's own packets are not affected. For traffic into the tunnel not to be translated, the pool needs `bypass destination <the other side's network>`. The box does not do this by itself; `show tunnel` reminds you of it on a box with a pool.

:::

# What the screens show

`show tunnel`, or `show tunnel tun0` for one:

```
prisma> show tunnel
  tun0  gre, NOT ENCRYPTED
    source        192.0.2.1
    destination   192.0.2.2
    underlay vrf  10
    state         up
    addresses     10.255.0.1/30
    mtu           1476, 1500 on the underlay (24 bytes of gre)
    linux         tun4099 tun0
    tcp-mss       1436
    encryption    none: what this tunnel carries crosses the underlay in clear
```

| Where else to look | What it shows |
|--------------------|---------------|
| `show interface`   | lists the tunnel with the other interfaces and says under the table `tun0: tunnel, gre, NOT ENCRYPTED; 'show tunnel' says more` |
| `show interface tun0` | the `tunnel` row with the kind and the ends, beside the counters |
| `show running-config` | the block as the box reads it back |
| SNMP               | the tunnel is an IF-MIB row of its own, with `ifType` `tunnel(131)` and the name `tun0` |
| Management API     | the interface's `kind` is `tunnel`, and the `tunnel` lines come in the `tunnels` area |

# What `commit check` refuses

| Refusal | Why |
|---------|-----|
| `interface tun0: no tunnel mode` (or `source`, `destination`) | the tunnel is created with all three at once |
| `interface tun0: source and destination differ in family` | the outer packet has one header, IPv4 or IPv6 |
| `interface tun0: source and destination are one address` | one address cannot be both ends |
| `interface tun1: a tunnel already made` | two tunnels of one kind with the same ends and table are one tunnel to the box; a GRE and an IPIP tunnel between the same addresses can coexist |
| `only a tun<n> tunnel takes tunnel statements` | a `tunnel` line on a port, a loopback or a bundle |

# How to know it worked

`show tunnel tun0` with `state up`, and the BGP or OSPF neighbor established over the tunnel.

# See also

* [GRE and IPIP tunnels](/s/wiki-en/doc/gre-and-ipip-tunnels-HVTdzZtzsV): the overview
* [BGP configuration](/s/wiki-en/doc/bgp-configuration-ykey7SaE44): the neighbor and BFD
* [Pool configuration](/s/wiki-en/doc/pool-configuration-wkJ1DcmG2Y): `bypass destination`
