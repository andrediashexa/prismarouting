# Interface: address by DHCP

This page shows how the box requests its own address by DHCP, which is common on a branch link. It also helps you set up two links, one of them as a backup.


:::info
**In short:** `ipv4 address dhcp` makes the dataplane request a **lease** (an address "loaned" for a period of time) on that interface. The lease brings the address, the default route and the DNS servers. `dhcp default-route distance` decides which link wins when there are two.

:::

# Example: two links by DHCP

```
interface enp3s0
 ipv4 address dhcp
 dhcp default-route distance 10
 exit
interface enp4s0
 ipv4 address dhcp
 dhcp default-route distance 20
 exit
```

* Both interfaces request a lease.
* `enp3s0` has distance 10, so its default route wins.
* `enp4s0`, with distance 20, stays as a backup.

# What comes with the lease

| What | Where it goes |
|------|---------------|
| **The address** | To the dataplane interface and its pair in Linux. Routing sees it as a connected network |
| **The default route** | To the router the server named, handed to routing with the distance from `dhcp default-route distance` |
| **The DNS servers** | Those of the preferred lease, written to `/etc/resolv.conf`, unless `dns server` is configured: it overrides any lease |

## The default route distance

The **distance** says which route wins when two lead to the same destination: the lower one wins.

* Without `dhcp default-route distance`, the distance is 254. Any configured route (a static one, BGP over a tunnel) wins over the lease.
* With two links by DHCP, give each one a distance. The lower one wins, and the other link stays as a backup.
* When the preferred lease ends, its route leaves and traffic moves to the other link by itself.

# Rules and limits

* The lease address does not appear in `show running-config` and does not go to the saved file. What you configure is `ipv4 address dhcp`.
* An interface has its IPv4 address by DHCP or typed in, not both. `commit check` refuses it.
* Loopbacks and tunnels do not request a lease.
* A tunnel can follow the address the lease gives: see `tunnel source <interface>` in [GRE and IPIP tunnels](/s/wiki-en/doc/gre-and-ipip-tunnels-HVTdzZtzsV).

Measured in the lab:

* the lease arrived 4.4 to 4.6 seconds after `commit`;
* when the server changed the address, the interface stayed 3.1 seconds without an address and came back with the new one;
* when the server disappeared, the lease expired at the end of its period and the default route moved to the other link.

# How to know it worked

`show dhcp client` shows the lease of each interface:

```
prisma> show dhcp client
  enp3s0  bound
    address       192.0.2.106/24
    router        192.0.2.1, default route at distance 10, preferred
    server        192.0.2.1
    resolvers     192.0.2.53
    lease         120 s, renewed at 60 s, expires in 117 s
    followed by   tun0

  enp4s0  bound
    address       198.51.100.107/24
    router        198.51.100.1, default route at distance 20
    server        198.51.100.1
    resolvers     198.51.100.53
    lease         120 s, renewed at 60 s, expires in 117 s
```

How to read it:

| Field | What it means |
|-------|---------------|
| `bound`, next to the name | The interface has a valid lease |
| `address` | The address received |
| `router` | The router of the default route and its distance. `preferred` marks the route that is winning |
| `server` | The DHCP server that gave the lease |
| `resolvers` | The DNS servers of the lease |
| `lease` | The lease period, when it was renewed and when it expires |
| `followed by` | The tunnels that follow this interface's address |

These also help:

* `show interface <name>` shows the lease on a `dhcp` line;
* `show log kind dhcp` records a lease obtained, an address changed, a lease lost, and the tunnels that followed the change.

# Next step

* [Interface: address by PPPoE](/s/wiki-en/doc/interface-address-by-pppoe-aq3TjrkijR) — when the provider delivers the link over PPPoE
