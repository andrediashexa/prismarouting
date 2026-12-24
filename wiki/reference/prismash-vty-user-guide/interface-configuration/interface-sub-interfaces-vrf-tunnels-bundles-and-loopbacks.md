# Interface: sub-interfaces, VRF, tunnels, bundles and loopbacks

Interfaces that are more than a port: sub-interfaces and VLANs, VRFs, tunnels, LACP bundles and loopbacks. This page is part of [Interface configuration](/s/wiki/doc/interface-configuration-1Pq7NRieCn).

## Loopbacks

An address on a physical port disappears together with the port. A BGP, OSPF or IS-IS `router-id`, an iBGP `update-source` that survives a link going down, an SNMP or log source address that does not move — they all want an interface that is always up.

**Naming a loopback is what creates it**, the same way as naming a sub-interface: there is nothing else on the box to create it from.

```
configure
 interface loop0
  ipv4 address 10.99.0.1/32
  description router-id, que uma porta não leva junto
  exit
 commit
```

The loopback enters Linux and routing with its own name, `loop0`, without any extra line — like any other interface.

`loop<n>` is the dataplane's own spelling, and the number you write is the number it gets: `loop3` produces `loop3`, and not the next free one. That way the configuration and `show interface` cannot disagree about what the thing is called.

`no interface loop0` undoes the whole path — address, pair and interface. A **physical port** is still refused: it is not something a configuration can remove, and accepting the words would promise what `commit` does not deliver.

## LACP bundles (802.3ad)

Two or more ports become a single interface, `ae<n>`, as in Junos. The bundle is created when it is named, like a loopback, and each port joins with `member`:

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
| `member <port>` | a port in the bundle; can repeat |         |
| `lacp mode active\|passive` | who starts the negotiation | `active` |
| `lacp rate fast\|slow` | LACP every second or every 30 | `slow`  |
| `load-balance l2\|l23\|l34` | how flows spread across the members | `l34`   |
| `no member <port>` | takes the port out of the bundle |         |
| `no interface ae0` | undoes the bundle; the ports go back to being ports |         |

Addresses, MTU, description, OSPF, BGP and the CGNAT side go on `ae0`, never on the members. `commit` refuses a member the box does not have, a port in two bundles and a member with configuration of its own.

Changing `lacp mode`, `lacp rate` or `load-balance` rebuilds the bundle: load balancing is fixed at creation, and the mode and rate when each member joins. That is why the change brings the bundle down for an instant, and it is better done in a window.

`show lacp` shows the state of each member. A member that is in the bundle appears with `MUX-state: COLLECTING_DISTRIBUTING`.

Measured in a lab against a Linux 802.3ad bond: both members negotiated and stayed aggregated on both sides, traffic crossed the bundle and kept crossing with one member cut.

## GRE and IPIP tunnels

`interface tun<n>` (`tun0` to `tun1023`) creates a tunnel, the way a loopback or a bundle is created: the tunnel exists once it is named and goes with `no interface tun<n>`. What it is - GRE or IPIP, its two ends and the table its outer packets travel in - comes from its `tunnel` lines; everything else (addresses, `vrf`, `mtu`, `tcp-mss`, OSPF) is the same as on any interface. **GRE and IPIP encrypt nothing**, and the box says so on every screen that shows a tunnel. The page [GRE and IPIP tunnels](/s/wiki-en/doc/gre-and-ipip-tunnels-HVTdzZtzsV) has the full reference. With `tunnel source <interface>` the tunnel's source is whatever address that interface holds, and the tunnel follows a DHCP lease that changes its address.

## Sub-interfaces and VLAN

**How to create one, from start to finish.** Just type a name the box does not have yet, in the `<parent>.<tag>` format: that is what creates the sub-interface. `?` says so on the line below the interface list — it offers the ones that exist, and the note underneath says which names create a new one.

```
prisma> configure
prisma# [edit] interface enp3s0.100
prisma# [edit interface enp3s0.100] vlan 100
prisma# [edit interface enp3s0.100] ipv4 address 100.64.0.1/22
prisma# [edit interface enp3s0.100] exit
prisma# [edit] commit
commit complete
```

After that the sub-interface exists in the dataplane, carries the tag, and gets its own Linux pair with the same name, like every interface that has a block — so Linux and routing see it with its address:

```
prisma> show interface
  Interface                  State  MTU    Address             Linux
  enp3s0                     up     1500   192.0.2.198/24      tap4096 enp3s0
  enp3s0.100                 up     1500   100.64.0.1/22       tap4096.100 enp3s0.100
```

**If the parent is** `**shutdown**`**, the sub-interface waits — and the** `**commit**` **goes through anyway.** VPP does not bring a sub-interface up while the parent interface is down, so the box does not try and says so:

```
warning: interface enp4s0.100: left shut down
    the dataplane will not bring a sub-interface up while its parent is down,
    and enp4s0 is shut down; 'no shutdown' on enp4s0 brings both up
```

A `no shutdown` on the parent brings both up. It is a warning and not a refusal: `commit` applies the rest normally.

**The parent must exist.** `interface ens99.100` on a box without `ens99` is refused at `commit`, naming the parent:

```
error: interface ens99.100: its parent ens99 is not on this box
error: candidate did not pass validation; nothing applied
```

A sub-interface is an interface: everything in the table above applies inside it.

```
interface enp3s0.100
 vlan 100
 ipv4 address 100.64.0.1/22
 exit

interface enp3s0.200
 vlan 200 inner 10
 exit
```

`no interface enp3s0.100` removes the sub-interface **and what was on it** — an address left behind would describe a port that does not exist.


:::warning
**The number after the dot must equal the outer tag.** `enp3s0.7` with `vlan 100` is refused.

The box names the sub-interface by the tag, and the running configuration is read from the box. If the two names could diverge, you would read one name and the box would have another.

:::


:::warning
**The tag goes from 1 to 4094, in both positions.** `vlan 0`, `vlan 4095` and any number above that are refused as you type - and the same goes for the inner tag, `vlan 100 inner 0` and `vlan 100 inner 4095`.

```
error: vlan 4095 out of range (1-4094): 802.1Q reserves 0 and 4095
```

Zero and 4095 are reserved by 802.1Q itself: zero is priority tagging, a frame that carries the tag header and no VLAN inside, and 4095 is not assignable. No switch on the other side delivers either one, so a sub-interface built on top of them looks configured and carries nothing.

:::

On a double-tagged sub-interface (`inner`), frames arriving with **more** than two tags and the same outer/inner pair also match. If your design depends on matching exactly two, confirm the behavior before putting it into production.

## VRF

```
interface enp3s0
 vrf 7
 ipv4 address 10.7.0.1/24
 exit
```

The table is numeric, like a pool's — one number, one meaning. Table 0 is the default and does not need to be written.

Moving an interface to another VRF **takes the addresses with it**: they are removed, the interface changes table, and the addresses come back. You write only the `vrf` line; the rest follows.

### The Linux VRF: `vrf <name> table <n>`

```
vrf red table 10
interface enp3s0
 vrf 10
 ipv4 address 10.10.0.1/24
 exit
```

Routing calls a VRF by **name** — `router bgp 65000 vrf red`, the `vrf red` block with its statics — and finds its table through a Linux VRF device with that name. `vrf red table 10` creates that device on table 10, the same as the interfaces' `vrf 10`, and puts into it the Linux side of each of those interfaces (the linux_cp pair, or the `linux-name`). After the commit the VRF's BGP comes up without any step in Linux.

| You do | In Linux |
|--------|----------|
| `vrf red table 10` | creates `red` on table 10 and brings it up |
| `vrf 10` on an interface | its Linux side joins `red` |
| `no vrf` on an interface | its Linux side leaves `red` |
| `no vrf red table` | removes `red`; the interfaces leave with it |

Without `table`, `vrf red` is still the routing block, as before.

Refused: names starting with `prisma-` (`prisma-bp` belongs to the box itself), the name `default`, Linux's own tables 253 to 255, a table that already belongs to another VRF and the `prisma-bp` table (128). `prisma-bp` does not appear in `show running-config` and is never touched.

VRFs appear in `show running-config` read from Linux, and the saved file creates them again at boot, before routing needs them.

### Management in its own VRF

The step by step is in [Management in a VRF of its own](/s/wiki-en/doc/management-in-a-vrf-of-its-own-tTlK811qdt).

For the main table to carry the subscribers' default and management to remain reachable through its own gateway, the management card goes into a VRF like any interface, with its routes (both defaults, IPv4 and IPv6, and any other management network) in the routing `vrf` block, and `system` > `management` > `vrf` tells the box that its services live there:

```
vrf mgmt table 100
interface enp1s0
  vrf 100
  exit
vrf mgmt
 ip route 0.0.0.0/0 192.0.2.1
 ip route 198.51.100.0/24 192.0.2.1
 ipv6 route ::/0 2001:db8:6::1
 exit
router static
 0.0.0.0/0 next-hop 203.0.113.254
 exit
system
 management
  vrf mgmt
  exit
 exit
```

`router static` is only the main table. A VRF's static route goes in its `vrf <name>` block, closed with `exit` or `exit-vrf`.

Do it with `commit confirmed 10` and confirm with `commit` after logging in again through the management address, over IPv4 and over IPv6. If the session drops, nobody confirms and the rollback undoes everything: the VRF, the rules and the kernel settings. The box goes back to answering through the main table.

Up to 0.152.5, right after the card joined the VRF its IPv6 address could go unanswered for more than 20 seconds, sometimes until the box spoke to the gateway first: the dataplane dropped neighbor solicitations arriving by multicast for an interface moved to another table. From 0.152.6 on it answers the very first one, in this VRF and in any other.

Up to 0.152.6, on a busy box, removing the VRF (a `commit confirmed` that expired, for example) and putting it back could leave the VRF's IPv6 default out of Linux until FRR restarted: zebra kept the connected route of the inactive card. From 0.152.7 on the box moves the card to the VRF with no address on it, waits for zebra to catch up before giving the addresses back, and only removes a VRF after zebra lets go of it. This applies to management and to any customer's VRF. If zebra takes more than 10 seconds, the commit proceeds and warns, and `show log` keeps what zebra still had.

**A management card the dataplane does not own** (from 0.155.19). In a virtual machine the management card is usually a virtio NIC that Linux keeps next to the cards the dataplane takes, such as `enp1s0` with the address the installer put in `/etc/network/interfaces.d/prisma-routing`. It goes into the VRF the same way, with `interface enp1s0` and `vrf 100`: the box moves only its Linux side, takes its addresses and the installer's default route along, and puts that default into the VRF's table as the way back. A `commit confirmed` that expires takes it out again, with the default back in the main table, and SSH answers there as before. Up to 0.155.18 that commit passed `commit check` and failed when applied (`the dataplane does not have it`), and with management in the main table the installer's default won over the `router static` one: the dataplane was left without a default for the subscribers. On such a card the block takes only `vrf`; addresses, MTU, description and routing protocols stay in Linux, and `commit check` refuses them, as it refuses a name that neither the dataplane nor Linux has and a `vrf` whose table no `vrf <name> table <n>` creates. By the same path, a Linux interface put into a VRF by hand becomes part of the configuration: a `rollback` to a revision without it takes it out of the VRF.

| What | Which way it goes |
|------|-------------------|
| SSH, API, SNMP and prisma-web coming in, IPv4 and IPv6 | through the management VRF; the reply follows the connection |
| DNS, NTP, the `system upgrade` download, traps, `system logging`, the log container's export | through the management routes, unless the main table has a specific route to the destination |
| IPFIX over UDP generated by the dataplane | through the main table: VPP sends it on its own. A collector behind management needs a specific route in the main table, or the TCP export |

Without `system` > `management` > `vrf mgmt` the card stays in the VRF and the box does **not** answer through it: the services listen on the main table, and the snmpd and sshd that listen on the management address do not even come up. With it, the box turns on `tcp_l3mdev_accept`/`udp_l3mdev_accept`, `ip_nonlocal_bind` (IPv4 and IPv6) and IPv6 `keep_addr_on_down`, and puts in two rules per family for its own traffic - at commit and at every boot, before snmpd, sshd and the API come up. `show system management` shows what is configured and what is in effect on the host. `no vrf` inside `management` puts everything back on the main table. `commit check` refuses a VRF the configuration does not create, or one with no interface in it.

For SSH to answer only on management, IPv4 and IPv6, list both its addresses in `ssh listen-address` (since 0.152.5), as with `snmp` and `api`: `ssh listen-address 192.0.2.10 2001:db8:6::10`. With management in the VRF, `commit` accepts these addresses even though they are in the VRF, because `ip_nonlocal_bind` lets sshd listen on them; without `vrf` under `management`, it refuses.

# See also

* [Interface configuration](/s/wiki/doc/interface-configuration-1Pq7NRieCn) — the page that brings this subject together
