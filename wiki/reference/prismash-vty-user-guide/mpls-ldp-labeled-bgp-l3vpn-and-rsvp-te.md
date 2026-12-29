# MPLS: LDP, labeled BGP, L3VPN and RSVP-TE

What the box does with MPLS and the lines that turn each part on. For whoever runs an MPLS core, or delivers layer 3 VPNs to customers.

## Choose what you need

| You want | Use |
|----------|-----|
| Automatic labels across the core, following OSPF or IS-IS | LDP |
| To exchange labels with a BGP neighbour | BGP labeled-unicast |
| To keep customers apart, each with its own routing table | L3VPN |
| To choose the path some traffic takes | RSVP-TE |

## Turn MPLS on, per interface

Every port that carries labelled packets needs the line `mpls`. Without it, a packet that arrives with a label is dropped.

```
interface enp1s0
 mpls
 exit
```

## LDP

LDP gives a label to each OSPF or IS-IS route. Routing has to work first.

```
mpls ldp
 router-id 10.0.0.1
 address-family ipv4
  discovery transport-address 10.0.0.1
  interface enp1s0
  exit
 exit-address-family
 exit
```

Include the interface that faces the subscribers too. Without it the neighbour gets no label for their network, and the return traffic is dropped.

```
prisma> show mpls ldp neighbor
  family id               state        transport        uptime
  ipv4   10.0.1.1         OPERATIONAL  10.0.1.1         00:00:01
```

`OPERATIONAL` means the session is up. `show mpls ldp binding` lists the labels exchanged, `show mpls ldp discovery` the interfaces that found neighbours, and `show mpls table` what the box swaps:

```
prisma> show mpls table
    label type   next hop         interface    out
       16 LDP    10.0.0.2         enp1s0       16
```

## Labeled BGP

```
router bgp 65001
 no bgp default ipv4-unicast
 neighbor 10.0.0.2 remote-as 65002
 address-family ipv4 labeled-unicast
  neighbor 10.0.0.2 activate
  redistribute connected
  exit
 exit
```

Two things to watch:

* `no bgp default ipv4-unicast` comes first. Without it the neighbour joins IPv4 unicast and BGP refuses the labeled family.
* Use `redistribute connected`, not `network`. In this family `network` is accepted and announces nothing.

## L3VPN: one table per customer

The VRF keeps the customer apart. BGP carries its routes to the other PE with a label of their own, on top of the core's.

```
vrf red table 10
interface enp2s0
 vrf 10
 ipv4 address 10.7.7.1/24
 exit
router bgp 65001
 bgp router-id 10.0.0.1
 no bgp default ipv4-unicast
 neighbor 10.255.0.2 remote-as 65001
 neighbor 10.255.0.2 update-source enp1s0
 address-family ipv4 vpn
  neighbor 10.255.0.2 activate
  exit
 exit
router bgp 65001 vrf red
 address-family ipv4 unicast
  redistribute connected
  rd vpn export 65001:1
  rt vpn export 65001:10
  rt vpn import 65001:20
  label vpn export auto
  export vpn
  import vpn
  exit-address-family
 exit
```

| Line | What it does |
|------|--------------|
| `rd vpn export` | tells apart equal prefixes of different customers |
| `rt vpn export` | the mark this VRF's routes leave with |
| `rt vpn import` | the marks this VRF accepts |
| `label vpn export auto` | the box chooses the VRF's label |

Always type `bgp router-id` in the main BGP. Without it, the export mark (`rt vpn export`) may be replaced by the `rd`.

IPv6 customers use the same lines in `address-family ipv6 vpn` and, in the VRF, `address-family ipv6 unicast`. The core and the sessions between the PEs then have to be IPv6.

## RSVP-TE: the path you choose

```
mpls traffic-eng router-id 10.0.0.1
mpls traffic-eng tunnel to-tail destination 10.0.1.2
mpls traffic-eng tunnel to-tail path 10.0.0.2 10.0.1.2
mpls traffic-eng tunnel to-tail steer 10.8.8.8/32
mpls traffic-eng tunnel to-tail refresh 5
```

| Line | What it does | Default |
|------|--------------|---------|
| `destination` | where the tunnel ends | required |
| `path` | each router of the path, in order, by its address on the link; the last is the destination | required |
| `steer` | a prefix that goes through the tunnel; may repeat | none    |
| `refresh` | seconds between the messages that keep the tunnel | 30      |

```
prisma> show mpls traffic-eng tunnel
  name         role     state to                    in      out next
  to-tail      ingress  up    10.0.1.2               -     1000 10.0.0.2
```

`role` is the box's part in that tunnel: `ingress` at the start, `transit` in the middle, `egress` at the end.


:::warning
With `refresh 30` the box takes up to 158 seconds to notice a router that died without a word, and the tunnel's traffic is lost in the meantime. With `refresh 5` it is 27 seconds.

:::

## When a neighbour goes away

| What happened | What the box does |
|---------------|-------------------|
| The link goes down | takes the label out at once |
| The LDP session closes | takes the label out at once, and the traffic goes on as IP |
| A router of the RSVP-TE tunnel stops answering | takes the label out within five times the `refresh`, and a little more |
| An LDP neighbour stops answering without closing the session | waits for LDP's own time to run out, then does the same |
| The neighbour comes back | the label and the tunnel come back by themselves |

## What does not exist yet

* EVPN.
* 6PE, and an IPv6 VPN over an IPv4-only core.
* In RSVP-TE: automatic path calculation, bandwidth reservation, fast reroute and IPv6.
* RSVP-TE was tested between Prisma boxes, not with other vendors' routers.

## See also

* [Interface: sub-interfaces, VRF, tunnels, bundles and loopbacks](/s/wiki/doc/interface-sub-interfaces-vrf-tunnels-bundles-and-loopbacks-3jCVSe2w8E)
* [BGP configuration](/s/wiki/doc/bgp-configuration-ykey7SaE44)
