# WireGuard: the tunnel's lines and the keys

This page lists each line a WireGuard tunnel accepts, with its default, and explains how the keys are made, shown and kept.


:::info
**In short:** `tunnel mode wireguard`, `tunnel source`, the private key and the peer's public key are required. One peer per tunnel. Changing any line rebuilds the tunnel.

:::

# Example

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

# The tunnel's lines

**Ends**

| Command | What it does | Default |
|---------|--------------|---------|
| `tunnel mode wireguard` | a WireGuard tunnel | none; required |
| `tunnel source <address\|interface>` | this end's address, the one the peer sends to. With an interface's name, the source is whatever address it holds. | none; required |
| `tunnel destination <address>` | the peer's address | none: the box learns it from the peer's first handshake |
| `tunnel wireguard listen-port <1-65535>` | the UDP port this end listens on | `51820`; one tunnel per port |
| `tunnel wireguard peer-port <1-65535>` | the peer's port, when there is a destination | `51820` |

**Keys**

| Command | What it does | Default |
|---------|--------------|---------|
| `tunnel wireguard private-key <key>` or `generate` | this end's key | none; required |
| `tunnel wireguard peer-public-key <key>` | the peer's public key | none; required |
| `tunnel wireguard preshared-key <key>` or `generate` | an optional second key, the same on both ends | none    |

**Traffic and upkeep**

| Command | What it does | Default |
|---------|--------------|---------|
| `tunnel wireguard allowed-prefix <prefix>` | a prefix the peer may send from; may repeat | any address |
| `tunnel wireguard keepalive <1-65535>` | seconds between keepalives (small packets that keep the path open) | off     |
| `no tunnel wireguard ...` | removes the line |         |

**One peer per tunnel.** Each tunnel is a point-to-point link with its own counters. A hub with several branches has one tunnel per branch, each on a port of its own.


:::warning
**Changing any of these lines rebuilds the tunnel** in the same `commit`: the peer shakes hands again and the tunnel's counters start from zero.

:::

# The keys

| How | What happens |
|-----|--------------|
| `private-key generate` | typed at the prompt, it prints only the public key. The configuration file keeps the key itself, so the box can load it at boot; the file is readable by the box's administrators only |
| `preshared-key generate` | prints the key **once**, at that prompt: the other side needs the same key, and no screen shows it again |
| key typed whole | 44 characters of base64, the format of `wg genkey` and of other vendors |
| `show tunnel` | gives this end's public key at any time |


:::warning
**The private key and the preshared key never appear.** Every screen (`show running-config`, `show configuration`, `show this`, `show configuration compare`) writes `<set, not shown>` in their place, and the management API never returns them: it says only whether each one is set, and gives the public key. A key changed in the candidate shows in `show configuration compare` as a `-` line and a `+` line, both masked.

:::

# Next step

[WireGuard: NAT, DHCP, routing and MTU](/s/wiki-en/doc/wireguard-nat-dhcp-routing-and-mtu-Ec8DQgMluy)
