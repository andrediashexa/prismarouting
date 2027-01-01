# WireGuard tunnels

This page shows how to configure a WireGuard tunnel on the box. Use it to join two boxes, or the box and a Linux server, a router of another vendor or a branch behind NAT, by an encrypted tunnel, and to run BGP inside it.


:::info
**In short:** a WireGuard tunnel is a `tun<n>` interface with `tunnel mode wireguard`. Each end has a private key and gives its public key to the other side. There is one peer per tunnel, and private keys never appear on screen.

:::

Addresses, VRF, MTU, MSS and routing work as on a GRE or IPIP tunnel (see [GRE and IPIP tunnels](/s/wiki-en/doc/gre-and-ipip-tunnels-HVTdzZtzsV)). These pages cover what is different.

**Private key and public key**: WireGuard uses one key pair per end. The private key stays only on this box; the public key is the one you give to the other side.

# A tunnel, from start to finish

```
configure
 interface tun0
  tunnel mode wireguard
  tunnel source 192.0.2.1
  tunnel destination 192.0.2.2
  tunnel wireguard private-key generate
  tunnel wireguard peer-public-key 3p7bfXt9wbTTW2HC7OQ1Nz+DQ8hbeGdNrfx+FG+IK08=
  tunnel wireguard keepalive 10
  ipv4 address 10.255.0.1/30
  mtu 1420
  exit
 commit
```

`private-key generate` makes this end's key on the box itself and prints its **public** key, the one you give to the other side:

```
  tun0: a private key was generated, never shown.
  Give the peer this end's public key:
    hSDwCYkwp1R0i33ctD73Wg2/Og0mOBr066SpjqqbTmo=
```

On the other side the tunnel is the mirror: its own key, this box's public key in `peer-public-key`, and `tunnel destination 192.0.2.1`.

# The pages on this topic

| Page | What it answers |
|------|-----------------|
| [WireGuard: the tunnel's lines and the keys](/s/wiki-en/doc/wireguard-the-tunnels-lines-and-the-keys-kzh30GJUhT) | Each `tunnel wireguard` line, the defaults, and how the keys are made and kept |
| [WireGuard: NAT, DHCP, routing and MTU](/s/wiki-en/doc/wireguard-nat-dhcp-routing-and-mtu-Ec8DQgMluy) | A tunnel behind NAT, a source by DHCP, BGP and OSPF inside it, and the right MTU |
| [WireGuard: screens, monitoring and refusals](/s/wiki-en/doc/wireguard-screens-monitoring-and-refusals-99MA9eim0s) | `show tunnel`, SNMP, API and what `commit check` refuses |

# See also

* [GRE and IPIP tunnels](/s/wiki-en/doc/gre-and-ipip-tunnels-HVTdzZtzsV): the tunnel interface, the tables, MTU and MSS
* [IPsec tunnels](/s/wiki-en/doc/ipsec-tunnels-ldcUgBR7wA): the IKEv2 tunnel, for peers of other vendors
* [BGP configuration](/s/wiki-en/doc/bgp-configuration-ykey7SaE44): the neighbor
* [Interface configuration](/s/wiki-en/doc/interface-configuration-1Pq7NRieCn): addresses, VRF, MTU and the rest of the block
