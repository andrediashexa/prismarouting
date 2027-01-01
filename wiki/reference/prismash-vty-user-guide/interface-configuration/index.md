# Interface configuration

This page shows how to configure an interface in the VTY: addresses, VLAN, VRF, MTU, MAC, administrative state, source filter, the CGNAT side, VRRP, OSPF and IS-IS on the port, loopbacks, LACP bundles and tunnels. Use it when you bring up a link, terminate subscribers on a VLAN, or investigate a port that does not pass traffic.


:::info
**In short:** you enter the interface with `interface <name>`, type the lines you want, leave with `exit` and apply with `commit`. Each topic has its own page, listed in the guide below.

:::

# How to enter an interface

You enter an interface from configuration mode, and you leave with `exit`:

```
prisma> configure
prisma# [edit] interface enp3s0
prisma# [edit interface enp3s0]
```

The prompt tells you which interface you are in. `?` or TAB list what is valid in there, and nothing else.

Changing an interface requires the **administrator** capability. The exception is the CGNAT side (`cgnat inside|outside`), which a `cgnat-operator` account can also change.

# A complete example

This example brings up an uplink with a description, an IPv4 and an IPv6 address, and a larger MTU. Each line is explained right below.

```
prisma> configure
prisma# [edit] interface enp3s0
prisma# [edit interface enp3s0] description uplink-transito
prisma# [edit interface enp3s0] ipv4 address 198.51.100.1/24
prisma# [edit interface enp3s0] ipv6 address 2001:db8::1/64
prisma# [edit interface enp3s0] mtu 9000
prisma# [edit interface enp3s0] no shutdown
prisma# [edit interface enp3s0] exit
prisma# [edit] commit
```


1. `interface enp3s0` enters the interface. The name is the one the dataplane (the part of the box that forwards packets) gives the port.
2. `description` says what the port is for. It appears in `show interface description`.
3. `ipv4 address` and `ipv6 address` set the addresses. Each one can be repeated.
4. `mtu 9000` accepts larger frames. Without this line, the interface stays at 1500.
5. `no shutdown` makes sure the interface is up.
6. `exit` leaves the interface, and `commit` applies everything at once.

To check, use `show interface enp3s0`. The page [Interface: how to check](/s/wiki-en/doc/interface-how-to-check-CWeiufJNil) explains how to read the answer.

# Page guide

| Page | What it answers |
|------|-----------------|
| [Interface: all commands](/s/wiki-en/doc/interface-all-commands-7PnhY0CRhw) | The list of everything an interface understands, by topic, with the effect of each command |
| [Interface: addresses and MTU](/s/wiki-en/doc/interface-addresses-and-mtu-Ih9nafBVI7) | How to add and remove addresses, and which MTU the interface uses |
| [Interface: address by DHCP](/s/wiki-en/doc/interface-address-by-dhcp-3BnZaME1oG) | How the box asks a provider for an address, default route and DNS by DHCP |
| [Interface: address by PPPoE](/s/wiki-en/doc/interface-address-by-pppoe-aq3TjrkijR) | How the box dials a PPPoE session on a provider link |
| [Interface: the name in Linux (linux-name)](/s/wiki-en/doc/interface-the-name-in-linux-linux-name-jDDNIs9jPB) | How routing sees each port, and when to give it another name |
| [Interface: shutdown and no](/s/wiki-en/doc/interface-shutdown-and-no-zzE6vNGoUL) | What happens when you bring a port down and when you remove a setting |
| [Interface: how to check](/s/wiki-en/doc/interface-how-to-check-CWeiufJNil) | How to read an interface report, and which commands to use to check |
| [Interface: sub-interfaces, VRF, tunnels, bundles and loopbacks](/s/wiki-en/doc/interface-sub-interfaces-vrf-tunnels-bundles-and-loopbacks-3jCVSe2w8E) | VLAN, VRF, GRE and IPIP tunnels, LACP bundles and loopbacks |
| [Interface: IPv6, box pair, OSPF and IS-IS](/s/wiki-en/doc/interface-ipv6-box-pair-ospf-and-is-is-Tu532lp6ew) | Router advertisement, PREF64, the box pair, OSPF and IS-IS, and the dataplane cards |

# See also

* [CGNAT configuration](/s/wiki-en/doc/cgnat-configuration-MXpSfxcJsb) — the `cgnat` level, and what each interface side means
* [Routing, SSH, users and SNMP](/s/wiki-en/doc/routing-ssh-users-and-snmp-jjxcPssV72) — the `router ospf`, `router ospf6` and `router isis` blocks
* [High availability](/s/wiki-en/doc/high-availability-cMUVBBTFgL) — the box pair and what VRRP preserves
* [uRPF and spoofed sources](/s/wiki-en/doc/urpf-and-spoofed-sources-UlWGqYZ6T6) — when to use `strict` and when to use `loose`
* [Multi-tenant with VRF](/s/wiki-en/doc/multi-tenant-with-vrf-SUKv4RMvfr) — when each customer has its own table
