# GRE and IPIP tunnels

This page shows how to configure a GRE or IPIP tunnel on the box and what each of its lines does. It is for whoever is joining two boxes, or the box and another vendor's router, by a tunnel and running BGP or OSPF inside it.


:::info
**In short:** a tunnel is a `tun<n>` interface with three required lines: `tunnel mode`, `tunnel source` and `tunnel destination`. The rest is the same as any interface. GRE and IPIP encrypt nothing.

:::


:::warning
**GRE and IPIP encrypt nothing.** What crosses the tunnel crosses the network underneath in clear. On a private circuit (MPLS, a fiber of your own) that is the design; over the internet, whoever is on the path reads and changes the traffic. The box says `NOT ENCRYPTED` on every screen that shows such a tunnel. For an encrypted tunnel, `tunnel mode wireguard` has a page of its own, [WireGuard tunnels](/s/wiki-en/doc/wireguard-tunnels-XwOVnIMyo2); so do `tunnel mode ipsec` and GRE protected by IPsec: [IPsec tunnels](/s/wiki-en/doc/ipsec-tunnels-ldcUgBR7wA).

:::

A **tunnel** is a virtual link: each packet gains an extra header with the addresses of the two ends, and crosses the network underneath as if it were a direct cable between them. **GRE** and **IPIP** are two formats of that header.

# A tunnel, from start to finish

A tunnel is a `tun<n>` interface, `tun0` to `tun1023`. It exists once it is named, like a loopback or a bundle, and goes away with `no interface tun<n>`:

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

Here the WAN (`enp1s0`) is in table 10, and the tunnel uses that table for its outer packets. The tunnel's own address, and the routes through it, are in the main table.

# The tunnel's lines

Only a `tun<n>` takes these lines; on a port they are refused.

| Command | What it does | Default |
|---------|--------------|---------|
| `tunnel mode gre\|ipip` | the kind of tunnel: GRE (RFC 2784) or IP in IP (RFC 2003) | none; required |
| `tunnel source <address\|interface>` | this box's end, the source address of the outer packets. With an interface's name, the source is whatever address it holds. | none; required |
| `tunnel destination <address>` | the far end  | none; required, of the source's family |
| `tunnel underlay vrf <id>` | the table the outer packets are routed in | `0`, the main table |
| `no tunnel mode`, `no tunnel source`, `no tunnel destination`, `no tunnel underlay` | removes the line |         |

The rest of the block is any interface's, and means the same thing: `ipv4 address` and `ipv6 address` (may repeat), `vrf <id>` (the table the tunnel's addresses, and what travels inside it, are in), `mtu`, `shutdown`, `description`, `urpf`, and the interface's OSPF (`ip ospf ...`).


:::warning
**Changing the kind, either end or the underlay table rebuilds the tunnel** in the same `commit`: it is deleted and created again, and comes back with the addresses, MTU, MSS and VRF it had. Sessions through it drop for a moment.

:::

# The pages on this topic

| Page | What it answers |
|------|-----------------|
| [GRE and IPIP: a source that follows an interface](/s/wiki-en/doc/gre-and-ipip-a-source-that-follows-an-interface-brp1ergAjn) | A tunnel on a link with an address by DHCP, and what the far end needs |
| [GRE and IPIP: tables, MTU and MSS](/s/wiki-en/doc/gre-and-ipip-tables-mtu-and-mss-2BwcOuyvW2) | The table underneath and the one on top, and the right packet size |
| [GRE and IPIP: routing, CGNAT, screens and refusals](/s/wiki-en/doc/gre-and-ipip-routing-cgnat-screens-and-refusals-Wy1rZY9WXx) | BGP, OSPF and BFD inside it, the care with CGNAT, `show tunnel` and `commit check` |

# See also

* [Interface configuration](/s/wiki-en/doc/interface-configuration-1Pq7NRieCn): addresses, VRF, MTU and the rest of the block
* [Multi-tenant with VRF](/s/wiki-en/doc/multi-tenant-with-vrf-SUKv4RMvfr): separate tables on one box
* [BGP configuration](/s/wiki-en/doc/bgp-configuration-ykey7SaE44): the neighbor and BFD
* [Pool configuration](/s/wiki-en/doc/pool-configuration-wkJ1DcmG2Y): `bypass destination`
