# GRE and IPIP: a source that follows an interface

This page shows how to build a GRE or IPIP tunnel on a link whose address comes by DHCP and changes, and what to do at the far end when it changes.


:::info
**In short:** `tunnel source <interface>` makes the tunnel use whatever address the interface holds now. This end rebuilds itself; the far end of a GRE or IPIP tunnel is **not** told, and its `tunnel destination` must be changed by hand. For a link whose address changes, prefer WireGuard or IPsec.

:::

# Example

```
interface tun0
 tunnel mode gre
 tunnel source enp3s0
 tunnel destination 203.0.113.2
 ipv4 address 10.255.0.1/30
 exit
```

The tunnel's source is whatever address `enp3s0` holds.

# What the box does on its own

| Situation | What happens |
|-----------|--------------|
| the lease changes the address | the box makes the tunnel again from the new one, by itself, in 1.4 to 2 seconds |
| tunnel configured before the lease arrives | it is created with no source, sends nothing, and is made again when the address appears |
| the interface has no address | the tunnel stays as it is |

`show tunnel` shows the source and whose it is: `192.0.2.106, enp3s0's, followed`.

# The far end is not told


:::warning
**The far end of a GRE or IPIP tunnel does not learn the new address.** It identifies the tunnel by both ends, and packets from the new address match nothing there until its `tunnel destination` is changed.

:::

`commit check` warns:

```
warning: a tunnel waits for its source's address
    tun0: enp3s0 holds none now; the tunnel is made, sends nothing, and is made
    again from the address enp3s0 takes
warning: a tunnel's far end is not told a new lease
    tun0 follows enp3s0's lease on this end; a GRE far end has no way to learn
    the new address, and its 'tunnel destination' must be changed there;
    WireGuard and IPsec learn it
```

Measured in the lab: with the far end changed right after, traffic came back 3.5 to 5 seconds after the address changed, on GRE and on IPIP. For a link whose address changes, prefer WireGuard or IPsec, which learn the new address by themselves.

# Next step

[GRE and IPIP: tables, MTU and MSS](/s/wiki-en/doc/gre-and-ipip-tables-mtu-and-mss-2BwcOuyvW2)
