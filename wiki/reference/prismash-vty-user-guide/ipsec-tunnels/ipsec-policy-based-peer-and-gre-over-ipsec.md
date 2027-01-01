# IPsec: policy-based peer and GRE over IPsec

This page shows how to join the box to routers and firewalls of other vendors that do not work with route-based tunnels: the ones that protect only the traffic between two given networks, and the ones that expect GRE protected by IPsec.


:::info
**In short:** for a policy-based peer, tell it which networks to protect with `local-selector` and `remote-selector`, and point the route at the other address of the tunnel's subnet. For GRE over IPsec, use a GRE tunnel with `tunnel protection ipsec`.

:::

# With a policy-based peer

Many routers and firewalls are configured by policy: they protect only the traffic between two given networks (for example `10.20.0.0/24` on their side and `10.1.0.0/24` on this one). When the box initiates, it proposes everything, and such a peer refuses (`TS_UNACCEPTABLE`).

**1. Tell it what its policy expects:**

```
configure
 interface tun0
  tunnel ipsec local-selector 10.1.0.0/24
  tunnel ipsec remote-selector 10.20.0.0/24
  exit
 commit
```

**2. Create the route to the network on the other side.** The next hop is the other address of the tunnel's subnet, which need not exist on the other side:

```
configure
 router static
  10.20.0.0/24 next-hop 10.255.0.2
  exit
 commit
```

`commit check` refuses a route that points at the tunnel by its name alone: the dataplane would drop everything it carries.

# GRE over IPsec

For a peer that expects GRE protected by IPsec (transport mode), use a GRE tunnel with `tunnel protection ipsec` and the same `tunnel ipsec` statements:

```
configure
 interface tun2
  tunnel mode gre
  tunnel source 192.0.2.1
  tunnel destination 192.0.2.2
  tunnel protection ipsec
  tunnel ipsec preshared-key generate
  tunnel ipsec local-id hub-gre
  tunnel ipsec remote-id branch-gre
  ipv4 address 10.255.2.1/30
  exit
 commit
```

* **Protected GRE never leaves in clear.** From the moment it is created until IKE agrees on SAs, and whenever it has none, what it would carry is dropped.
* An IPsec tunnel and a GRE over IPsec tunnel between the same two boxes need different identities (`local-id`, `remote-id`).

# Next step

[IPsec: branch behind NAT, on DHCP, and rekey](/s/wiki-en/doc/ipsec-branch-behind-nat-on-dhcp-and-rekey-Hi4ZeBWWnX)
