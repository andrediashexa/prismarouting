# Interface: all commands

This page is the quick reference: everything an interface understands, grouped by topic, with what each command does. Use it when you know what you want to change and only need the right spelling.


:::info
**In short:** inside `interface <name>`, `?` or TAB show the commands from this list that are valid there. The details of each topic are on the pages named in each section.

:::

# An example before the list

```
interface enp3s0
 description uplink-transito
 ipv4 address 198.51.100.1/24
 mtu 9000
 urpf strict
 tcp-mss 1400
 exit
```

* `description` gives the port a human name.
* `ipv4 address` sets the address.
* `mtu 9000` raises the maximum frame size.
* `urpf strict` drops packets whose source does not route back through this port.
* `tcp-mss 1400` lowers the segment size of the TCP connections that pass through here.

# Identification and state

| Command | Argument | What it does |
|---------|----------|--------------|
| `description` | `<text>` | Says what the interface is for, up to 63 characters. It appears in `show interface description` |
| `shutdown` |          | Brings the interface down administratively |
| `no shutdown` |          | Brings the interface back up |
| `mac-address` | `<xx:xx:xx:xx:xx:xx>` | The MAC the interface answers to |
| `linux-name` | `<name>` | **Another** name by which routing and `ip` see this interface. Without it, every interface already enters Linux with its own name. See [Interface: the name in Linux](/s/wiki-en/doc/interface-the-name-in-linux-linux-name-jDDNIs9jPB) |
| `exit`  |          | Leaves the interface |

# Addresses

| Command | Argument | What it does |
|---------|----------|--------------|
| `ipv4 address` | `<prefix>` | IPv4 address. Can be repeated |
| `ipv6 address` | `<prefix>` | IPv6 address. Can be repeated |
| `no ipv4 address` | `<prefix>` | Removes **one** address, without touching the others |
| `ipv4 address dhcp` |          | The IPv4 address, the default route and the DNS servers come from a DHCP lease. See [Interface: address by DHCP](/s/wiki-en/doc/interface-address-by-dhcp-3BnZaME1oG) |
| `dhcp default-route distance` | `<1-255>` | The distance of the default route the lease gives. Without it, 254 |
| `ipv4 address pppoe` and the `pppoe ...` lines |          | The IPv4 address comes from a PPPoE session that the box dials. See [Interface: address by PPPoE](/s/wiki-en/doc/interface-address-by-pppoe-aq3TjrkijR) |

More details in [Interface: addresses and MTU](/s/wiki-en/doc/interface-addresses-and-mtu-Ih9nafBVI7).

# Packet size

The **MTU** is the largest packet the interface accepts at once. The **MSS** is the largest chunk of data a TCP connection puts in each packet.

| Command | Argument | What it does |
|---------|----------|--------------|
| `mtu`   | `<576-9216>` | MTU, on the interface and on its Linux pair. Without it, 1500 |
| `tcp-mss` | `<536-9000>` | Lowers the MSS of every TCP connection that crosses the interface, in both directions. IPv6 stays 20 lower. `no tcp-mss` removes it |

# Routing table, VLAN and MPLS

A **VRF** is a separate routing table, like a router inside the router.

| Command | Argument | What it does |
|---------|----------|--------------|
| `vrf`   | `<1-4294967295>` | The routing table where the addresses live. `0` takes the interface out of one |
| `vlan`  | `<1-4094> [inner <1-4094>]` | The sub-interface tag |
| `mpls`  |          | Forwards MPLS labels on this interface, in the dataplane and on the kernel pair. `no mpls` turns both off. The kernel must have `mpls_router` loaded and `net.mpls.platform_labels` set to a non-zero value, otherwise the box refuses and says which one is missing |

VLAN and VRF are covered in [Interface: sub-interfaces, VRF, tunnels, bundles and loopbacks](/s/wiki-en/doc/interface-sub-interfaces-vrf-tunnels-bundles-and-loopbacks-3jCVSe2w8E).

# Security and CGNAT

**uRPF** checks whether the source of each packet would route back through the same port. This blocks spoofed source addresses.

| Command | Argument | What it does |
|---------|----------|--------------|
| `urpf`  | `strict\|loose\|off` | Drops packets whose source does not route back through here |
| `cgnat` | `inside\|outside` | This interface's side in the CGNAT: `inside` is where subscribers come in, `outside` is where translated traffic goes out |
| `no cgnat` |          | Takes the interface out of the CGNAT |

# IPv6 router advertisement

| Command | Argument | What it does |
|---------|----------|--------------|
| `no ipv6 nd suppress-ra` |          | Advertises this box as a router on this port (by default it does not advertise) |
| `ipv6 nd suppress-ra` |          | Returns to the default: does not advertise |
| `ipv6 nd nat64` | `[<X:X::X:X/M>]` | Puts the NAT64 prefix in the advertisements (PREF64, RFC 8781), for the subscriber's CLAT. Without a prefix, `64:ff9b::/96`. Can be repeated |
| `no ipv6 nd nat64` | `[<X:X::X:X/M>]` | Removes that prefix from the advertisements, or all of them |

Details in [Interface: IPv6, box pair, OSPF and IS-IS](/s/wiki-en/doc/interface-ipv6-box-pair-ospf-and-is-is-Tu532lp6ew).

# Box pair (VRRP)

**VRRP** lets two boxes compete for the same gateway address: if one fails, the other takes over.

| Command | Argument | What it does |
|---------|----------|--------------|
| `vrrp`  | `<1-255> address <A.B.C.D\|X:X::X:X>` | A service address that this box competes for with its pair (RFC 5798). IPv4 or IPv6, without a mask. Can be repeated |
| `vrrp`  | `<1-255> priority <1-254>` | Who keeps the address when both boxes are healthy. The higher one wins |
| `vrrp`  | `<1-255> track <interface> decrement <1-254>` | How much the priority drops when that other port goes down |
| `no vrrp` | `<1-255>` | Removes the whole virtual router from this interface |

Details in [Interface: IPv6, box pair, OSPF and IS-IS](/s/wiki-en/doc/interface-ipv6-box-pair-ospf-and-is-is-Tu532lp6ew).

# Routing protocols

| Command | Argument | What it does |
|---------|----------|--------------|
| `ip ospf ...`, `ipv6 ospf6 ...` |          | OSPF and OSPFv3 on this interface |
| `ip router isis`, `ipv6 router isis` | `<instance>` | IS-IS on this interface, for IPv4 and for IPv6 |
| `isis ...` |          | IS-IS settings on this interface |

The full list for each protocol is in [Interface: IPv6, box pair, OSPF and IS-IS](/s/wiki-en/doc/interface-ipv6-box-pair-ospf-and-is-is-Tu532lp6ew).

# Only on bundles and tunnels

| Command | Valid on | What it does |
|---------|----------|--------------|
| `member`, `lacp`, `load-balance` | bundle `ae<n>` | The bundle ports, and how the bundle negotiates and spreads the flows. See [Interface: sub-interfaces, VRF, tunnels, bundles and loopbacks](/s/wiki-en/doc/interface-sub-interfaces-vrf-tunnels-bundles-and-loopbacks-3jCVSe2w8E) |
| `tunnel mode`, `tunnel source`, `tunnel destination`, `tunnel underlay vrf` | tunnel `tun<n>` | The tunnel type and its two ends. See [GRE and IPIP tunnels](/s/wiki-en/doc/gre-and-ipip-tunnels-HVTdzZtzsV) |
| `quality probe`, `quality threshold`, `quality hold`, `quality hysteresis` | tunnel `tun<n>` | Measures the tunnel as a path and demotes it when it is bad. See [SD-WAN: path selection by link quality](/s/wiki-en/doc/sd-wan-path-selection-by-link-quality-qRnqztAYNo) |

# See also

* [Interface configuration](/s/wiki-en/doc/interface-configuration-1Pq7NRieCn) — the overview and the page guide
