# GRE and IPIP tunnels

How a GRE or IPIP tunnel is configured on the box, what each of its lines does and what the screens show about it. For whoever is joining two boxes - or the box and another vendor's router - by a tunnel and running BGP or OSPF inside it.


:::warning
**GRE and IPIP encrypt nothing.** What crosses the tunnel crosses the network underneath in clear. On a private circuit (MPLS, a fibre of your own) that is the design; over the internet, whoever is on the path reads and changes the traffic. The box says `NOT ENCRYPTED` on every screen that shows such a tunnel. For an encrypted tunnel, `tunnel mode wireguard` has a page of its own, [WireGuard tunnels](/s/wiki-en/doc/wireguard-tunnels-XwOVnIMyo2); so do `tunnel mode ipsec` and GRE protected by IPsec: [IPsec tunnels](/s/wiki-en/doc/ipsec-tunnels-ldcUgBR7wA).

:::

## A tunnel, from start to finish

A tunnel is a `tun<n>` interface, `tun0` to `tun1023`. It exists once it is named, like a loopback or a bundle, and goes with `no interface tun<n>`:

```
configure
 interface enp1s0
  vrf 10
  ipv4 address 192.0.2.1/30
  exit
 interface tun0
  tunnel mode gre
  tunnel source 192.0.2.1
  tunnel destination 192.0.2.2
  tunnel underlay vrf 10
  ipv4 address 10.255.0.1/30
  mtu 1476
  tcp-mss 1436
  exit
 commit
```

Here the WAN (`enp1s0`) is in table 10 and the tunnel uses that table for its outer packets; the tunnel's own address, and the routes through it, are in the main table.

## The tunnel's lines

Only a `tun<n>` takes these lines; on a port they are refused.

| Command | What it does | Default |
|---------|--------------|---------|
| `tunnel mode gre\|ipip` | the kind of tunnel: GRE (RFC 2784) or IP in IP (RFC 2003) | none; required |
| `tunnel source <address\|interface>` | this box's end, the source address of the outer packets. With an interface's name, the source is whatever address it holds. | none; required |
| `tunnel destination <address>` | the far end  | none; required, of the source's family |
| `tunnel underlay vrf <id>` | the table the outer packets are routed in | `0`, the main table |
| `no tunnel mode`, `no tunnel source`, `no tunnel destination`, `no tunnel underlay` | removes the line |         |

The rest of the block is any interface's and means the same thing: `ipv4 address` and `ipv6 address` (may repeat), `vrf <id>` - the table the tunnel's addresses, and what travels inside it, are in -, `mtu`, `shutdown`, `description`, `urpf`, and the interface's OSPF (`ip ospf ...`).

**Changing the kind, either end or the underlay table rebuilds the tunnel** in the same `commit`: it is deleted and created again, and comes back with the addresses, MTU, MSS and VRF it had. Sessions through it drop for a moment.

## A source that follows an interface

On a link whose address comes by DHCP, the source is not a fixed address. `tunnel source <interface>` says the source is whatever address that interface holds now:

```
interface tun0
 tunnel mode gre
 tunnel source enp3s0
 tunnel destination 203.0.113.2
 ipv4 address 10.255.0.1/30
 exit
```

When the lease changes the address, the box makes the tunnel again from the new one, by itself, in about a second and a half. A tunnel configured before the lease arrives is created with no source, sends nothing, and is made again when the address appears. While the interface has no address, the tunnel stays as it is. `show tunnel` shows the source and whose it is: `192.0.2.106, enp3s0's, followed`.

**The far end of a GRE or IPIP tunnel is not told.** It identifies the tunnel by both ends, and packets from the new address match nothing there until its `tunnel destination` is changed. `commit check` warns:

```
warning: interface tun0: no address on its source yet
    enp3s0 holds none now; tun0 is made, sends nothing, and is made again from
    the address enp3s0 takes
warning: interface tun0: the far end is not told a new lease
    tun0 follows enp3s0's lease on this end; a GRE far end has no way to learn
    the new address, and its 'tunnel destination' must be changed there;
    WireGuard and IPsec learn it
```

Measured in a lab: with the far end changed right after, traffic came back 3.5 to 5 seconds after the address changed, on GRE and on IPIP. For a link whose address changes, prefer WireGuard or IPsec, which learn the new address by themselves.

## The table underneath and the one on top

| Table | Where it is said | For what |
|-------|------------------|----------|
| underneath (*underlay*) | `tunnel underlay vrf <id>` on the tunnel, and `vrf <id>` on the WAN | where the ends' addresses and the route to the other box are |
| on top (*overlay*) | `vrf <id>` on the tunnel, or nothing for the main one | where the tunnel's address and the routes learned through it are |

Keeping the two apart stops a default route learned through the tunnel from becoming the route to the tunnel's own far end. The tunnel's source has to be an address of an interface in the underlay table; when it is not, `commit check` warns:

```
warning: interface tun0: its source is not held here
    no interface in table 0 holds 192.0.2.1; the dataplane sends from it
    anyway, and what the far end answers reaches nothing
```

## MTU and MSS

Every packet entering the tunnel gains a header:

| Kind | Over IPv4 | Over IPv6 |
|------|-----------|-----------|
| GRE  | 24 bytes  | 44 bytes  |
| IPIP | 20 bytes  | 40 bytes  |

A tunnel created without `mtu` is at 1500, like any interface; on a 1500-byte WAN full-size packets then leave in fragments. `mtu 1476` on a GRE tunnel (or `mtu 1480` on an IPIP one) makes them fit. `tcp-mss <n>` lowers the MSS TCP asks for in both directions - IPv6 gets 20 less - and works on any interface, not only a tunnel. Measured in a lab: a SYN that left with MSS 1360 arrived on the other side with 1300, under `tcp-mss 1300`.

## Routing inside it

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

Measured in a lab with two boxes, the WAN in table 10, one GRE and one IPIP tunnel: BGP established and OSPF `Full` over both, BFD up over both, each protocol's routes in the forwarding table and traffic between the boxes - and again, the same, after `save`, both boxes restarted and the saved configuration loaded.

## On a box that also does CGNAT


:::warning
**A subscriber's traffic that enters the tunnel is translated.** The other side sees the pool's address, not the subscriber's, and cannot reach the subscriber. The tunnel's own packets are not affected. For traffic into the tunnel not to be translated, the pool needs `bypass destination <the other side's network>`. The box does not do this by itself; `show tunnel` reminds you of it on a box with a pool.

:::

## What the screens show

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

* `show interface` lists the tunnel with the other interfaces and says under the table `tun0: tunnel, gre, NOT ENCRYPTED; 'show tunnel' says more`;
* `show interface tun0` has a `tunnel` row with the kind and the ends, beside the counters;
* `show running-config` shows the block as the box reads it back;
* over SNMP the tunnel is an IF-MIB row of its own, `ifType` `tunnel(131)`, named `tun0`;
* in the management API the interface's `kind` is `tunnel`, and the `tunnel` lines come in the `tunnels` area.

## What `commit check` refuses

| Refusal | Why |
|---------|-----|
| `interface tun0: no tunnel mode` (or `source`, `destination`) | the tunnel is created with all three at once |
| `interface tun0: source and destination differ in family` | the outer packet has one header, IPv4 or IPv6 |
| `interface tun0: source and destination are one address` | one address cannot be both ends |
| `interface tun1: a tunnel already made` | two tunnels of one kind with the same ends and table are one tunnel to the box; a GRE and an IPIP tunnel between the same addresses can coexist |
| `only a tun<n> tunnel takes tunnel statements` | a `tunnel` line on a port, a loopback or a bundle |

# See also

* [Interface configuration](/s/wiki-en/doc/interface-configuration-1Pq7NRieCn) — addresses, VRF, MTU and the rest of the block
* [Multi-tenant with VRF](/s/wiki-en/doc/multi-tenant-with-vrf-SUKv4RMvfr) — separate tables on one box
* [BGP configuration](/s/wiki-en/doc/bgp-configuration-ykey7SaE44) — the neighbour and BFD
* [Pool configuration](/s/wiki-en/doc/pool-configuration-wkJ1DcmG2Y) — `bypass destination`
