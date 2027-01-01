# WireGuard: screens, monitoring and refusals

This page shows what `show tunnel`, SNMP and the API say about a WireGuard tunnel, and what `commit check` refuses.


:::info
**In short:** in `show tunnel`, look at `peer state` (it should be `established`) and `handshake` (more than 3 minutes is a peer that stopped answering).

:::

# The tunnel's screen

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
| `peer now` | the address and port the box sends to now; here, the NAT in front of the peer |
| `peer state` | `established` (keys agreed and current), `handshaking` (not yet) or `dead` (no route to the peer) |
| `handshake` | seconds since the last completed handshake; WireGuard renews keys every 2 minutes while anything flows, so more than 3 minutes is a peer that stopped answering |
| `received` | seconds since the last packet from the peer, keepalives included |
| `bytes` | what the tunnel received and sent |

# Where else to follow it

| Where | What it shows |
|-------|---------------|
| SNMP  | PRISMA-ROUTING-MIB's `prWgPeerTable` has one row per WireGuard tunnel: the tunnel, the peer's state, its current address, the handshake age, the last packet received and the bytes. The Zabbix template discovers it and raises a problem for a peer that is not established and for a handshake older than 3 minutes. The tunnel is also an IF-MIB row, `ifType` `tunnel(131)` |
| Management API | `ListTunnels` gives the same as `show tunnel`; the tunnel in the configuration says `private_key_set` and `preshared_key_set` and gives `public_key`, never the keys |

# What `commit check` refuses

| Refusal | Why |
|---------|-----|
| `no tunnel wireguard private-key` (or `peer-public-key`, `source`) | the tunnel is created with all three |
| `tunnel underlay vrf on a WireGuard tunnel` | the WireGuard tunnel works in the main table only |
| `10.255.2.1/24 has no far end` | the tunnel's addresses are `/30` or `/31` (`/126`, `/127`) |
| `a tunnel already made` | two WireGuard tunnels on one port, or with one peer key |
| `tunnel wireguard keepalive on a gre tunnel` | the `tunnel wireguard` lines are for `tunnel mode wireguard` only |

# How to know it worked

In `show tunnel`: `peer state established`, `handshake` under 3 minutes, and `bytes` going up while traffic flows.

# See also

* [WireGuard tunnels](/s/wiki-en/doc/wireguard-tunnels-XwOVnIMyo2): the overview
