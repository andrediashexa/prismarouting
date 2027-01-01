# Interface: addresses and MTU

This page shows how to add and remove addresses on an interface, and which MTU it uses. It is the first step to bring up any link.


:::info
**In short:** `ipv4 address` and `ipv6 address` can be repeated, and `no ipv4 address <prefix>` removes only that one. Without `mtu`, the interface stays at 1500 (since 0.152.1).

:::

# Addresses

```
interface enp3s0
 ipv4 address 200.150.0.1/24
 ipv4 address 200.150.1.1/24
 ipv6 address 2001:db8::1/64
 exit
```

In this example the interface gets two IPv4 addresses and one IPv6 address.

## The keyword and the prefix must match

`ipv6 address 10.0.0.1/24` is refused:

```
error: '10.0.0.1/24' is not an IPv6 prefix
```

This is not pickiness. Without this check, the address would be accepted and configured the wrong way, with no warning.

## The FRR spelling is refused

**FRR** is the routing program of the box (BGP, OSPF, IS-IS). Its spelling, `ip address <prefix>`, is refused inside the block, with a hint to use `ipv4 address`. The reason: `ipv4 address` is what puts the address on the dataplane, and routing sees the address through the Linux pair.

`no ip address` is still accepted, to clean up a line that is already in routing.

## Remove an address

`no ipv4 address 200.150.1.1/24` removes **that** address. The others stay.


:::info
When you replace one address with another, the old one leaves before the new one comes in. If you write both lines in the same commit, you end up with one address, not with two for a moment.

:::

# MTU

The **MTU** is the maximum packet size the interface accepts at once.

An interface without `mtu` stays at **1500**, the box default since 0.152.1. `no mtu` returns to it. This also applies to what `commit` creates: a VLAN, a loopback, a bundle. On a card that cannot handle 1500, the default is the card's maximum.

```
interface enp3s0
 mtu 9000
 exit
```

`mtu` changes the dataplane interface and its Linux pair together.

A pool's `tcp-mss auto` is derived from the MTU of the CGNAT interfaces: at 1500, it gives 1460.


:::warning
**Box installed before 0.152.1:** the interfaces stay at 9000. The upgrade wrote `mtu 9000` on each interface that had no `mtu`, and the card keeps accepting frames of up to 9000. There, `no mtu` also takes the interface to 1500.

:::

# How to know it worked

* `show interface <name>` shows the `addresses` line with each address, and the `mtu` line with the value in effect.
* `show running-config` shows the interface block as the box reads it back.

# Next step

* [Interface: address by DHCP](/s/wiki-en/doc/interface-address-by-dhcp-3BnZaME1oG) — when the address comes from the provider
