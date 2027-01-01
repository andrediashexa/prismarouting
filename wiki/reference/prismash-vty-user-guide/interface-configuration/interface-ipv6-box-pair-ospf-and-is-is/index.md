# Interface: IPv6, box pair, OSPF and IS-IS

This page brings together four interface topics: the IPv6 router advertisement and PREF64, the address that moves from one box to the other (VRRP), OSPF and IS-IS on the port, and the cards the dataplane receives. It is part of [Interface configuration](/s/wiki-en/doc/interface-configuration-1Pq7NRieCn).


:::info
**In short:** each topic has a short page, listed below. All the lines go inside the `interface` block, except the choice of cards, which goes in `system` > `dataplane`.

:::

# An example that combines the topics

```
interface enp3s0
 ipv4 address 100.64.3.252/22
 vrrp 1 address 100.64.3.254
 vrrp 1 priority 200
 vrrp 1 track enp4s0 decrement 150
 exit
```

* The three `vrrp 1` lines make this box contend for the gateway `100.64.3.254` with a peer box.
* `priority 200` says this box should keep the address when both are healthy.
* `track enp4s0 decrement 150` drops the priority if the uplink `enp4s0` goes down, so the peer takes over.

# Page guide

| Page | What it answers |
|------|-----------------|
| [Interface: IPv6 router advertisement and PREF64](/s/wiki-en/doc/interface-ipv6-router-advertisement-and-pref64-dbCsoPaP2n) | When the box advertises itself as an IPv6 router, and how it tells the subscriber which NAT64 prefix to use |
| [Interface: a pair of boxes (VRRP)](/s/wiki-en/doc/interface-a-pair-of-boxes-vrrp-id1dFJTdUK) | How two boxes share a gateway address, and how to see which one holds it |
| [Interface: OSPF and IS-IS on the port](/s/wiki-en/doc/interface-ospf-and-is-is-on-the-port-uqsfzqBdgd) | All the OSPF, OSPFv3 and IS-IS lines inside an interface |
| [Interface: the dataplane cards](/s/wiki-en/doc/interface-the-dataplane-cards-1Rx96eSEZs) | How to hand a card to the dataplane, and what happens to a card added while the box is running |

# See also

* [Interface configuration](/s/wiki-en/doc/interface-configuration-1Pq7NRieCn) — the page that groups this topic
