# WireGuard: NAT, DHCP, routing and MTU

This page shows how to keep a WireGuard tunnel stable behind NAT or with an address by DHCP, how to run BGP and OSPF inside it, and which MTU to use.


:::info
**In short:** the side behind the NAT has `tunnel destination` and `keepalive`. The tunnel's addresses are /30 or /31. BGP works as is; OSPF needs `non-broadcast`. Use `mtu 1420` on a 1500-byte WAN.

:::

# Behind NAT

| Side | What to configure |
|------|-------------------|
| behind the NAT | `tunnel destination` and `keepalive` |
| with a public address | can leave `tunnel destination` out: it learns the NAT's address and port from the first handshake |


:::info
**Behind NAT, the keepalive is what keeps the tunnel reachable.** A NAT forgets an idle flow after its UDP timeout, and from then on the side outside cannot reach the one inside. Measured in the lab, with a NAT with a 20-second timeout and the tunnel idle for 45 seconds: with `keepalive 10` on the side behind the NAT, 5 of 5 pings crossed; without a keepalive, 0 of 5. Use a keepalive shorter than the NAT's timeout; 25 seconds is the usual value.

:::

# A source by DHCP

With `tunnel source <interface>`, the source is whatever address that interface holds, and the tunnel follows a DHCP lease that changes its address:

* the box makes the tunnel again from the new address;
* the far end learns the address from the next handshake, with nobody touching it.

Measured in the lab: traffic came back 5 seconds after the address changed. It is the mode for a branch link whose address changes.

# Routing inside it

BGP runs over a WireGuard tunnel as over any interface:

```
router bgp 4200000001
 neighbor 10.255.0.2 remote-as external
 exit
```

| Rule | Why |
|------|-----|
| **The tunnel's addresses are** `**/30**` **or** `**/31**` (`/126` or `/127` in IPv6) | the box reaches the peer through the other address of that subnet; `commit check` refuses any other length |
| **OSPF's ordinary hellos do not cross WireGuard** | they go to a multicast address, which the tunnel does not carry. OSPF works with `ip ospf network non-broadcast` on the tunnel and a `neighbor` under `router ospf`; `commit check` warns when that is missing. BGP needs nothing |
| `**tunnel underlay vrf**` **is refused** | the WireGuard tunnel sends and receives in the main table, so its WAN must be in the main table |

Measured in the lab: eBGP between two boxes and between a box and a Linux server behind NAT, the routes in the forwarding table, and traffic between the networks on each side. And again, the same, after `save`, both boxes restarted and the saved configuration loaded, with the same public keys.

# MTU

**MTU** is the largest packet that passes without being split. WireGuard adds 60 bytes to each packet over IPv4 (80 over IPv6). `mtu 1420` on a 1500-byte WAN makes full-size packets fit without fragmenting.

# Next step

[WireGuard: screens, monitoring and refusals](/s/wiki-en/doc/wireguard-screens-monitoring-and-refusals-99MA9eim0s)
