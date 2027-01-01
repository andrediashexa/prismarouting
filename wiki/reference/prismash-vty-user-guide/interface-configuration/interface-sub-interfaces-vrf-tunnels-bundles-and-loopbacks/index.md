# Interface: sub-interfaces, VRF, tunnels, bundles and loopbacks

This page brings together the interfaces that are more than a physical port: sub-interfaces with VLAN, interfaces in a VRF, tunnels, LACP bundles and loopbacks. It is part of [Interface configuration](/s/wiki-en/doc/interface-configuration-1Pq7NRieCn).


:::info
**In short:** loopbacks, bundles, tunnels and sub-interfaces **are created when you name them** (`interface loop0`, `interface ae0`, `interface tun0`, `interface enp3s0.100`) and go away with `no interface <name>`. The VRF is one line (`vrf <n>`) inside any interface.

:::

# One example that ties the topics together

```
configure
 interface loop0
  ipv4 address 10.99.0.1/32
  description router-id, que uma porta não leva junto
  exit
 commit
```

* `interface loop0` creates the loopback just by naming it.
* `ipv4 address 10.99.0.1/32` gives it an address that never goes down with a port.
* `commit` applies it. The loopback enters Linux and routing as `loop0`, with no extra line.

# Page guide

| Page | What it answers |
|------|-----------------|
| [Interface: loopbacks, LACP bundles and tunnels](/s/wiki-en/doc/interface-loopbacks-lacp-bundles-and-tunnels-8wj1Gag1Hh) | How to create an interface that is always up, join ports into a bundle and create a tunnel |
| [Interface: sub-interfaces and VLAN](/s/wiki-en/doc/interface-sub-interfaces-and-vlan-8UxLevI7Fd) | How to create a tagged sub-interface, from start to finish, and what is refused |
| [Interface: VRF](/s/wiki-en/doc/interface-vrf-G7bs3jUoxE) | How to put an interface in a separate routing table and create the Linux VRF |
| [Interface: management in its own VRF](/s/wiki-en/doc/interface-management-in-its-own-vrf-VJYx08XT82) | How to isolate management in a VRF and which way each of the box's services goes out |

# See also

* [Interface configuration](/s/wiki-en/doc/interface-configuration-1Pq7NRieCn) — the page that brings this subject together
