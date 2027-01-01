# Interface: loopbacks, LACP bundles and tunnels

This page shows three interfaces you create just by naming them: the loopback, the LACP bundle and the tunnel. Use them to have an address that never goes down, to combine ports, or to carry traffic over another network.


:::info
**In short:** `interface loop<n>` creates a loopback, `interface ae<n>` creates a bundle and `interface tun<n>` creates a tunnel. `no interface <name>` undoes each one, entirely.

:::

# Loopbacks

A **loopback** is a virtual interface that is always up, because it does not depend on a cable.

**What it is for.** An address on a physical port goes away with the port. Several uses need an interface that is always up:

* a BGP, OSPF or IS-IS `router-id`;
* an iBGP `update-source` that survives a link going down;
* a source address for SNMP or logs that does not move.

**Naming a loopback is what creates it**, the same way as naming a sub-interface: there is nothing else on the box to create it from.

```
configure
 interface loop0
  ipv4 address 10.99.0.1/32
  description router-id, que uma porta não leva junto
  exit
 commit
```

* The loopback enters Linux and routing with its own name, `loop0`, without any extra line, like any other interface.
* `loop<n>` is the dataplane's own spelling, and the number you write is the number it gets: `loop3` produces `loop3`, not the next free one. This way the configuration and `show interface` cannot disagree about what the thing is called.
* `no interface loop0` undoes the whole path: address, pair and interface.
* `no interface` on a **physical port** is still refused: a port is not something a configuration can remove, and accepting the words would promise what `commit` does not deliver.

# LACP bundles (802.3ad)

A **bundle** joins two or more ports into a single interface, `ae<n>`, as in Junos. **LACP** is the protocol the two ends use to agree on which ports are in the group.

The bundle is created when it is named, like a loopback, and each port joins with `member`:

```
configure
 interface ae0
  member enp4s0
  member enp5s0
  lacp rate fast
  ipv4 address 10.9.0.1/24
  exit
 commit
```

| Command | What it does | Default |
|---------|--------------|---------|
| `member <port>` | Puts a port in the bundle. Can repeat |         |
| `lacp mode active\|passive` | Who starts the negotiation | `active` |
| `lacp rate fast\|slow` | LACP every second or every 30 seconds | `slow`  |
| `load-balance l2\|l23\|l34` | How flows are spread across the members | `l34`   |
| `no member <port>` | Takes the port out of the bundle |         |
| `no interface ae0` | Undoes the bundle. The ports go back to being ports |         |

**Where each thing goes.** Addresses, MTU, description, OSPF, BGP and the CGNAT side go on `ae0`, never on the members.

`commit` refuses:

* a member the box does not have;
* a port in two bundles;
* a member with configuration of its own.


:::warning
Changing `lacp mode`, `lacp rate` or `load-balance` **rebuilds the bundle**: load balancing is fixed at creation, and the mode and rate when each member joins. That is why the change brings the bundle down for an instant. It is better done in a maintenance window.

:::

**How to check.** `show lacp` shows the state of each member. A member that is in the bundle appears with `MUX-state: COLLECTING_DISTRIBUTING`.

Measured in a lab against a Linux 802.3ad bond: both members negotiated and stayed aggregated on both sides, traffic crossed the bundle and kept crossing with one member cut.

# GRE and IPIP tunnels

`interface tun<n>` (from `tun0` to `tun1023`) creates a tunnel, like a loopback or a bundle. The tunnel is created when it is named and goes away with `no interface tun<n>`.

* What it is comes from the `tunnel` lines: GRE or IPIP, its two ends and the table its outer packets travel in.
* Everything else (addresses, `vrf`, `mtu`, `tcp-mss`, OSPF) is the same as on any interface.
* With `tunnel source <interface>`, the tunnel's source is whatever address that interface holds, and the tunnel follows a DHCP lease that changes its address.


:::warning
**GRE and IPIP encrypt nothing**, and the box says so on every screen that shows a tunnel.

:::

The page [GRE and IPIP tunnels](/s/wiki-en/doc/gre-and-ipip-tunnels-HVTdzZtzsV) has the full reference.

# See also

* [Interface: sub-interfaces, VRF, tunnels, bundles and loopbacks](/s/wiki-en/doc/interface-sub-interfaces-vrf-tunnels-bundles-and-loopbacks-3jCVSe2w8E) — the overview of these topics
* [GRE and IPIP tunnels](/s/wiki-en/doc/gre-and-ipip-tunnels-HVTdzZtzsV) — the full tunnel reference
