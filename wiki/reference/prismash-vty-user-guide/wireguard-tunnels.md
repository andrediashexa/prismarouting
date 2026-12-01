# WireGuard tunnels

How a WireGuard tunnel is configured on the box, how its keys are made and kept, and what the screens, SNMP and the management API show about it. For whoever is joining two boxes - or the box and a Linux server, a router of another vendor or a branch behind NAT - by an encrypted tunnel and running BGP inside it.


:::info
A WireGuard tunnel is the same `tun<n>` interface as a GRE or IPIP one, with `tunnel mode wireguard`. Addresses, VRF, MTU, MSS and routing work as on the *GRE and IPIP tunnels* page; this page covers what is different.

:::

## A tunnel, from start to finish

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

`private-key generate` makes this end's key on the box and prints its **public** key - the one the other side is given:

```
  tun0: a private key was generated, never shown.
  Give the peer this end's public key:
    hSDwCYkwp1R0i33ctD73Wg2/Og0mOBr066SpjqqbTmo=
```

On the other side the tunnel is the mirror image: its own key, this box's public key as `peer-public-key`, and `tunnel destination 192.0.2.1`.

## The tunnel's lines

| Command | What it does | Default |
|---------|--------------|---------|
| `tunnel mode wireguard` | a WireGuard tunnel | none; required |
| `tunnel source <address\|interface>` | this end's address, the one the peer sends to. With an interface's name, the source is whatever address it holds. | none; required |
| `tunnel destination <address>` | the peer's address | none: the box learns it from the peer's first handshake |
| `tunnel wireguard listen-port <1-65535>` | the UDP port this end listens on | `51820`; one tunnel per port |
| `tunnel wireguard private-key <key>` or `generate` | this end's key | none; required |
| `tunnel wireguard peer-public-key <key>` | the peer's public key | none; required |
| `tunnel wireguard peer-port <1-65535>` | the peer's port, when there is a destination | `51820` |
| `tunnel wireguard allowed-prefix <prefix>` | a prefix the peer may send from; may repeat | any address |
| `tunnel wireguard keepalive <1-65535>` | seconds between keepalives | off     |
| `tunnel wireguard preshared-key <key>` or `generate` | an optional second key, the same on both ends | none    |
| `no tunnel wireguard ...` | removes the line |         |

**One peer per tunnel.** Each tunnel is a point-to-point link with its own counters; a hub with several branches has one tunnel per branch, each on a port of its own.

**Changing any of these lines rebuilds the tunnel** in the same `commit`: the peer shakes hands again and the tunnel's counters start from zero.

## The keys


:::warning
**The private key and the preshared key are never shown.** Every screen - `show running-config`, `show configuration`, `show this`, `show configuration compare` - writes `<set, not shown>` in their place, and the management API never returns them: it says only whether each is set, and gives the public key. A key changed in the candidate shows in `show configuration compare` as a `-` line and a `+` line, both masked.

:::

* `**private-key generate**` is typed at the prompt and prints only the public key. The configuration file keeps the key itself, so the box can load it at boot; the file is readable by the box's administrators only.
* `**preshared-key generate**` prints the key **once**, at that prompt: the other side needs the same key, and no screen shows it again.
* A key can also be typed whole - 44 characters of base64, the format of `wg genkey` and of other vendors.
* `show tunnel` gives this end's public key at any time.

## Behind NAT

The side behind NAT is the one with `tunnel destination` and `keepalive`; the side with the public address can leave `tunnel destination` out and learns the NAT's address and port from the first handshake.


:::tip
**Behind NAT, the keepalive is what keeps the tunnel reachable.** A NAT forgets an idle flow after its UDP timeout, and from then on the side outside cannot reach the one inside. Measured in a lab, a NAT with a 20-second timeout and the tunnel idle for 45 seconds: with `keepalive 10` on the side behind it, 5 of 5 pings crossed; without a keepalive, 0 of 5. Use a keepalive shorter than the NAT's timeout - 25 seconds is the usual value.

:::

## Routing inside it

BGP runs over a WireGuard tunnel as over any interface:

```
router bgp 4200000001
 neighbor 10.255.0.2 remote-as external
 exit
```

* **The tunnel's addresses are** `**/30**` **or** `**/31**` (`/126` or `/127` in IPv6): the box reaches the peer through the other address of that subnet, and `commit check` refuses any other length.
* **OSPF's ordinary hellos do not cross WireGuard**: they go to a multicast address, which the tunnel does not carry. OSPF works with `ip ospf network non-broadcast` on the tunnel and a `neighbor` under `router ospf`; `commit check` warns when that is missing. BGP needs nothing.
* `**tunnel underlay vrf**` **is refused**: the WireGuard tunnel sends and receives in the main table, so its WAN must be in the main table.

Measured in a lab: eBGP between two boxes and between a box and a Linux server behind NAT, the routes in the forwarding table and traffic between the networks on each side - and again, the same, after `save`, both boxes restarted and the saved configuration loaded, with the same public keys.

## A source by DHCP

With `tunnel source <interface>` the source is whatever address that interface holds, and the tunnel follows a DHCP lease that changes its address: the box makes the tunnel again from the new address, and the far end learns the address from the next handshake, with nobody touching it. Measured in a lab: traffic came back 5 seconds after the address changed. It is the mode for a branch link whose address changes.

## MTU

WireGuard adds 60 bytes to each packet over IPv4 (80 over IPv6). `mtu 1420` on a 1500-byte WAN makes full-size packets fit without fragmenting.

## What the screens show

```
prisma> show tunnel
  tun1  wireguard
    source        192.0.2.1
    destination   -
    underlay vrf  0 (default)
    listen-port   51821
    public key    hSDwCYkwp1R0i33ctD73Wg2/Og0mOBr066SpjqqbTmo=
    private key   set, not shown
    peer          3p7bfXt9wbTTW2HC7OQ1Nz+DQ8hbeGdNrfx+FG+IK08=
    peer port     learned from its handshake
    allowed       any (0.0.0.0/0, ::/0)
    keepalive     off
    preshared key none
    peer now      192.0.2.3:51149
    peer state    established
    handshake     4 s ago
    received      0 s ago
    bytes         in 1968, out 2814 (23 and 19 packets)
    state         up
    addresses     10.255.1.1/30
    mtu           1420, 1480 on the underlay (60 bytes of wireguard)
    linux         tun4097 tun1
    tcp-mss       not clamped
    encryption    WireGuard: ChaCha20-Poly1305, keys agreed by Curve25519
```

| Row | What it says |
|-----|--------------|
| `peer now` | the address and port the box sends to now - here the NAT in front of the peer |
| `peer state` | `established` (keys agreed and current), `handshaking` (not yet) or `dead` (no route to the peer) |
| `handshake` | seconds since the last completed handshake; WireGuard renews keys every 2 minutes while anything flows, so more than 3 minutes is a peer that stopped answering |
| `received` | seconds since the last packet from the peer, keepalives included |
| `bytes` | what the tunnel received and sent |

* **SNMP**: PRISMA-ROUTING-MIB's `prWgPeerTable` has one row per WireGuard tunnel - the tunnel, the peer's state, its current address, the handshake age, the last packet received and the bytes. The Zabbix template discovers it and raises a problem for a peer that is not established and for a handshake older than 3 minutes. The tunnel is also an IF-MIB row, `ifType` `tunnel(131)`.
* **Management API**: `ListTunnels` gives the same as `show tunnel`; the configuration's tunnel says `private_key_set` and `preshared_key_set` and gives `public_key`, never the keys.

## What `commit check` refuses

| Refusal | Why |
|---------|-----|
| `no tunnel wireguard private-key` (or `peer-public-key`, `source`) | the tunnel is created with all three |
| `tunnel underlay vrf on a WireGuard tunnel` | the WireGuard tunnel works in the main table only |
| `10.255.2.1/24 has no far end` | the tunnel's addresses are `/30` or `/31` (`/126`, `/127`) |
| `a tunnel already made` | two WireGuard tunnels on one port, or with one peer key |
| `tunnel wireguard keepalive on a gre tunnel` | the `tunnel wireguard` lines are for `tunnel mode wireguard` only |

# See also

* [GRE and IPIP tunnels](/s/wiki-en/doc/gre-and-ipip-tunnels-HVTdzZtzsV) — the tunnel interface, its tables, MTU and MSS
* [IPsec tunnels](/s/wiki-en/doc/ipsec-tunnels-ldcUgBR7wA) — the IKEv2 tunnel, for peers of other vendors
* [BGP configuration](/s/wiki-en/doc/bgp-configuration-ykey7SaE44) — the neighbour
* [Interface configuration](/s/wiki-en/doc/interface-configuration-1Pq7NRieCn) — addresses, VRF, MTU and the rest of the block
