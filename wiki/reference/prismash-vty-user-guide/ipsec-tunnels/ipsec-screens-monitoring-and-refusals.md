# IPsec: screens, monitoring and refusals

This page shows what the screens, the record of events, SNMP and the API say about an IPsec tunnel. It also covers the care needed on a box that also does CGNAT, and what `commit check` refuses.


:::info
**In short:** `show tunnel tun<n>` gives everything about one tunnel; `show ipsec` gives a summary of all of them. The preshared key never appears on any screen.

:::

# One tunnel in detail: `show tunnel`

```
prisma> show tunnel tun1
  tun1  ipsec
    source        192.0.2.1
    destination   -: any peer that authenticates
    underlay vrf  0 (default)
    ike           IKEv2, certificate hub, CA lab-ca
    local id      hub.example
    remote id     s.example
    ike proposals aes256gcm16-prfsha384-ecp384 and 3 more
    esp proposals aes256gcm16, aes256-sha256
    lifetimes     IKE 14400 s, CHILD 3600 s, dpd 10 s
    ike sa        ESTABLISHED, 5 s old, rekey in 3 h 55 min
    peer now      192.0.2.3:23391 (behind NAT)
    ike suite     AES_GCM_16-256/PRF_HMAC_SHA2_384/ECP_384
    child sa      in ca6db95d out cadec115, INSTALLED, 5 s old
                  AES_GCM_16-256, rekey in 55 min
    bytes         in 2228, out 2076 (18 and 20 packets)
    last failure  none recorded
    state         up
    addresses     10.255.1.1/30
    mtu           1400, 1465 on the underlay (65 bytes of ipsec)
    linux         tun4098 tun1
    tcp-mss       not clamped
    encryption    IPsec ESP, AES_GCM_16-256
```

| Row | What it says |
|-----|--------------|
| `ike sa` | the IKE SA's state, its age and the time to its rekey |
| `peer now` | the peer's address and port as IKE sees it; here, the NAT in front of it |
| `child sa` | the data SAs: their SPIs, state, age and suite |
| `bytes` | what the dataplane encrypted and decrypted on those SAs; a rekey starts new SAs from zero |
| `last failure` | the last negotiation that failed on this tunnel, in the box's words |

Between two Prisma boxes that both have `tunnel destination`, both initiate at the same time, and the screen shows two IKE SAs. Both are valid, and that is normal.

# All tunnels: `show ipsec`

```
prisma> show ipsec
IKE daemon: strongSwan up, 10 SAs in the dataplane
  tunnel  IKE SA      peer                   age       SAs  last failure
  tun0    ESTABLISHED 192.0.2.2:500          6 s       2    -
  tun1    ESTABLISHED 192.0.2.3:23391        5 s       1    -
  tun2    ESTABLISHED 192.0.2.2:500          6 s       2    -
```

# Where else to follow it

| Where | What it shows |
|-------|---------------|
| `show log kind ipsec` | each IKE SA established (with the peer's address, which is how the headquarters learns where a branch came from), each IKE SA lost with its reason, and each negotiation that failed |
| SNMP  | PRISMA-ROUTING-MIB's `prIpsecTunnelTable` has one row per IPsec tunnel: the IKE SA's state, the peer, its age, the data SAs, their bytes and packets and the last failure. The Zabbix template discovers it and raises a problem for a tunnel with no IKE SA |
| Management API | `ListTunnels` gives the same as `show tunnel`; the tunnel in the configuration says `ike_preshared_key_set`, never the key; `ListIpsecPki`, `ImportIpsecPki` and `DeleteIpsecPki` are the certificate store |

**The preshared key never appears.** Every screen (`show running-config`, `show configuration`, `show this`, `show configuration compare`) writes `<set, not shown>`, and the API never returns it.

# On a box that also does CGNAT


:::warning
A subscriber's traffic into the tunnel is translated, as in any tunnel, unless the pool has `bypass destination` for the network on the other side. `show tunnel` warns about it on a box with a pool.

:::

# What `commit check` refuses

| Refusal | Why |
|---------|-----|
| `no tunnel ipsec preshared-key or certificate` | the tunnel authenticates by key or by certificate |
| `both a preshared key and a certificate` | one way to authenticate per tunnel |
| `a certificate and no tunnel ipsec ca` | the peer's certificate is checked against a CA |
| `a certificate this box does not hold` | import it first with `ipsec pki import` |
| `IKEv1 is refused` | IKEv1 is deprecated |
| `3des is refused in an ike-proposal` (and the like) | weak suites, with the reason |
| `tunnel underlay vrf on an IPsec tunnel` | IKE runs in the main table; the WAN must be in it |
| `a route into it with no next hop` | a route into the tunnel needs the other address of its subnet as the next hop |
| `an IPsec tunnel already made` | the same source, destination and `remote-id` as another tunnel |

# How to know it worked

`show ipsec`: each tunnel with `ESTABLISHED` and `-` under `last failure`. In `show tunnel tun<n>`, `state up` and `bytes` going up while traffic flows.

# See also

* [IPsec tunnels](/s/wiki-en/doc/ipsec-tunnels-ldcUgBR7wA): the overview
* [Pool configuration](/s/wiki-en/doc/pool-configuration-wkJ1DcmG2Y): `bypass destination`
