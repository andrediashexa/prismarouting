# IPsec tunnels

This page shows how to configure an IPsec (IKEv2) tunnel on the box. Use it to join the box to another box, or to a router or firewall of another vendor, by an encrypted tunnel, and to run BGP inside it.


:::info
**In short:** an IPsec tunnel is a `tun<n>` interface with `tunnel mode ipsec`. The two ends authenticate with a preshared key or with a certificate. The tunnel is **route-based**: it is an interface, and the routing decides what crosses it.

:::

Addresses, VRF, MTU, MSS and routing work as on a GRE, IPIP or WireGuard tunnel (see [GRE and IPIP tunnels](/s/wiki-en/doc/gre-and-ipip-tunnels-HVTdzZtzsV)). These pages cover what is different.

A few terms:

* **IKE** is the conversation in which the two ends authenticate and agree on keys. The box speaks only version 2 (IKEv2).
* **SA** (security association) is the resulting agreement: keys, cipher suite and lifetime. There is one IKE SA and the data SAs (**ESP**, the part that encrypts the packets).
* **Preshared key** is a password that is the same on both ends.

# A tunnel, from start to finish

At the headquarters, a tunnel to a branch whose address it knows, with a preshared key:

```
configure
 interface tun0
  tunnel mode ipsec
  tunnel source 192.0.2.1
  tunnel destination 192.0.2.2
  tunnel ipsec preshared-key generate
  ipv4 address 10.255.0.1/30
  mtu 1400
  exit
 commit
```

`preshared-key generate` makes the key on the box itself and shows it **once**, at that prompt. The other end needs the same one:

```
  tun0: a preshared key was generated.
  The peer needs the same one, and this is the only time this box shows it:
    Zk3x9pQ2-vB7sT4mN8wR1yC6dF0hJ5aLeU2iO7gK3c
```

At the other end the tunnel is the mirror: `tunnel destination 192.0.2.1` and the same key in `tunnel ipsec preshared-key`.

# The pages on this topic

| Page | What it answers |
|------|-----------------|
| [IPsec: the tunnel's statements and the suites](/s/wiki-en/doc/ipsec-the-tunnels-statements-and-the-suites-fLJm9FyL6R) | Each `tunnel ipsec` statement, the defaults and the suites the box refuses |
| [IPsec: certificates](/s/wiki-en/doc/ipsec-certificates-IFdliruAr3) | Importing a certificate and a CA, and a tunnel that uses them |
| [IPsec: policy-based peer and GRE over IPsec](/s/wiki-en/doc/ipsec-policy-based-peer-and-gre-over-ipsec-Pi7YUNwWkm) | How to talk to a router or firewall that protects only two networks, or expects encrypted GRE |
| [IPsec: branch behind NAT, on DHCP, and rekey](/s/wiki-en/doc/ipsec-branch-behind-nat-on-dhcp-and-rekey-Hi4ZeBWWnX) | A branch whose address changes, key renewal and dead peer |
| [IPsec: screens, monitoring and refusals](/s/wiki-en/doc/ipsec-screens-monitoring-and-refusals-pS87RGwmVi) | `show tunnel`, `show ipsec`, log, SNMP, API, CGNAT and what `commit check` refuses |

# See also

* [GRE and IPIP tunnels](/s/wiki-en/doc/gre-and-ipip-tunnels-HVTdzZtzsV): the tunnel interface, the tables, MTU and MSS
* [WireGuard tunnels](/s/wiki-en/doc/wireguard-tunnels-XwOVnIMyo2): the other encrypted tunnel
* [BGP configuration](/s/wiki-en/doc/bgp-configuration-ykey7SaE44): the neighbor
