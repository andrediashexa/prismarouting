# IPsec tunnels

How an IPsec (IKEv2) tunnel is configured on the box, with a preshared key or certificates, how it finds a branch behind NAT or on a dynamic address, and what the screens, the record of events, SNMP and the management API show about it. For whoever is joining the box to another box, or to a router or firewall of another vendor, by an encrypted tunnel and running BGP inside it.


:::info
An IPsec tunnel is the same `tun<n>` interface as a GRE, IPIP or WireGuard tunnel, with `tunnel mode ipsec`. Addresses, VRF, MTU, MSS and routing work as on the *GRE and IPIP tunnels* page; this page covers what is different. The tunnel is **route-based**: it is an interface, and the routing decides what crosses it.

:::

## A tunnel, from start to finish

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

`preshared-key generate` makes the key on the box itself and shows it **once**, at that prompt - the other end needs the same one:

```
  tun0: a preshared key was generated.
  The peer needs the same one, and this is the only time this box shows it:
    Zk3x9pQ2-vB7sT4mN8wR1yC6dF0hJ5aLeU2iO7gK3c
```

At the other end the tunnel is the mirror: `tunnel destination 192.0.2.1` and the same key in `tunnel ipsec preshared-key`.

## The tunnel's statements

| Command | What it does | Default |
|---------|--------------|---------|
| `tunnel mode ipsec` | an IPsec tunnel | none; required |
| `tunnel source <address\|interface>` | this end's address, where IKE listens. With an interface's name, the source is whatever address it holds. | none; required |
| `tunnel destination <address>` | the other end's address; with it, this end initiates and keeps the tunnel up | none: **it accepts the peer that authenticates**, from wherever it comes |
| `tunnel ipsec preshared-key <key>` or `generate` | the key both ends hold, 16 to 128 characters | none; this or a certificate |
| `tunnel ipsec certificate <name>` | this end's certificate (and its private key), by name in the box's store | none    |
| `tunnel ipsec ca <name>` | the CA the peer's certificate is checked against | none; required with a certificate |
| `tunnel ipsec local-id <id>` | the identity this end presents | the `tunnel source` address |
| `tunnel ipsec remote-id <id>` | the identity the peer must present | any     |
| `tunnel ipsec ike-proposal <proposal>` | an IKE suite; may repeat, in order of preference | AES-256-GCM first |
| `tunnel ipsec esp-proposal <proposal>` | an ESP suite; may repeat; a DH group in it turns on PFS | `aes256gcm16`, `aes256-sha256` |
| `tunnel ipsec ike-lifetime <60-86400>` | seconds between rekeys of the IKE SA | 14400   |
| `tunnel ipsec sa-lifetime <20-86400>` | seconds between rekeys of the data SAs | 3600    |
| `tunnel ipsec dpd <0-3600>` | seconds between dead-peer checks; `0` turns it off | 10      |
| `tunnel ipsec local-selector <prefix>`, `remote-selector <prefix>` | the traffic selectors, for a policy-based peer; may repeat | everything |
| `tunnel protection ipsec` | on a `tunnel mode gre` tunnel: protects the GRE with IPsec | none    |
| `no tunnel ipsec ...` | removes the statement |         |

Proposals use strongSwan's syntax, the same as many vendors': `aes256gcm16-prfsha384-ecp384` is AES-256-GCM, PRF SHA-384 and DH group 20. The ones the box offers by default, in this order, are `aes256gcm16-prfsha384-ecp384`, `aes256gcm16-prfsha256-ecp256`, `aes256gcm16-prfsha256-modp2048` and `aes256-sha256-modp2048`: AES-256-GCM first, the cheapest per packet, and AES-256-CBC with SHA-256 last, for a peer without GCM.

**Changing a** `**tunnel ipsec**` **statement does not take the interface down**: addresses, routes and BGP stay; that tunnel's IKE SA is ended and negotiated again with the new configuration, in a few seconds.

## The suites the box refuses

Only AES-GCM, or AES-CBC with SHA-2, with DH groups 14, 19, 20 or higher. A weak proposal is taken at the prompt and **refused by** `**commit check**`**, saying why**:

```
error: interface tun0: 3des is refused in an ike-proposal
    3des-sha1-modp1024: 3DES is a 64-bit block cipher (RFC 8221: SHOULD NOT;
    refused here)
```

The same goes for DES, MD5, SHA-1, DH groups 1, 2, 5 and 22 to 24, null encryption and ChaCha20-Poly1305, each with its reason; for an AES-CBC proposal without SHA-2, an IKE proposal with no DH group; and for `tunnel ipsec ike-version 1`: IKEv1 is deprecated, and the box speaks IKEv2 only.

## With a policy-based peer

Many routers and firewalls are configured by policy: they protect only the traffic between two given networks (for example `10.20.0.0/24` on their side and `10.1.0.0/24` on this one). When the box initiates it proposes everything, and such a peer refuses (`TS_UNACCEPTABLE`). Tell it what its policy expects:

```
configure
 interface tun0
  tunnel ipsec local-selector 10.1.0.0/24
  tunnel ipsec remote-selector 10.20.0.0/24
  exit
 commit
```

And the route to the network on the other side takes as its next hop the other address of the tunnel's subnet - which need not exist on the other side:

```
configure
 router static
  10.20.0.0/24 next-hop 10.255.0.2
  exit
 commit
```

`commit check` refuses a route that points at the tunnel by its name alone: the dataplane would drop everything it carries.

## Certificates

A certificate and its private key **are not kept in the configuration**: they are kept in a store on the box, and the tunnel names them. So the configuration - and every backup of it - never carries a private key. The certificate (with its key) and the CA are pasted at the prompt, as PEM, ended by an empty line:

```
prisma> ipsec pki import ca lab-ca
prisma> ipsec pki import certificate hub
```

```
prisma> show ipsec pki
  hub  certificate, private key held, not shown
    subject   CN=hub.example
    issuer    CN=Lab CA
    expires   Dec  3 17:26:10 2027 GMT
    sha256    1A:12:E7:A2:68:58:FE:16:63:C7:F7:D0:0B:0E:21:E4
              :90:D9:F5:EB:FD:BD:96:1F:EB:79:DD:1E:1F:6E:28:95
  lab-ca  ca
    subject   CN=Lab CA
    issuer    CN=Lab CA
    expires   Dec  3 17:26:10 2027 GMT
    sha256    DA:68:C2:50:42:0C:1C:88:63:F0:05:3E:A7:31:23:83
              :C5:44:3C:CB:2B:25:1A:F9:09:54:6F:93:58:9C:80:F7
```

* The private key never appears on any screen; `show ipsec pki` only says it is held.
* The import refuses a key that is not the certificate's, and an encrypted key (with a passphrase).
* `ipsec pki delete <name>` removes a certificate no tunnel uses.
* Restoring the configuration onto another box needs the certificates imported again; until then `commit check` refuses the tunnel that names them.
* Importing and removing are for administrators only, at the prompt and over the API.

A tunnel with certificates:

```
configure
 interface tun1
  tunnel mode ipsec
  tunnel source 192.0.2.1
  tunnel ipsec certificate hub
  tunnel ipsec ca lab-ca
  tunnel ipsec local-id hub.example
  tunnel ipsec remote-id branch1.example
  ipv4 address 10.255.1.1/30
  mtu 1400
  exit
 commit
```

## A branch behind NAT or on a dynamic address

**The headquarters leaves** `**tunnel destination**` **out.** The tunnel accepts the peer that authenticates, from wherever it comes, and follows it when its NAT changes port or its line changes address. With several such tunnels on the same `tunnel source`, each needs its own `tunnel ipsec remote-id`: the identity is how the box picks the tunnel.

**The branch is the one with** `**tunnel destination**`: it initiates, and its NAT is held open by the keepalives the box sends every 10 seconds.


:::tip
Measured in the lab, with the branch behind a NAT that changed first its port and then its address: the headquarters followed the branch both times with nobody touching it: 12 seconds after the port changed and 45 seconds after the address did - the time until the branch's next IKE messages.

:::

## A branch whose address comes by DHCP

On the branch, `tunnel source <interface>` makes the source whatever address that interface holds. When the lease changes the address, the box rewrites the IKE configuration with the new address, ends the IKE SA and negotiates again from it; the hub, with no `tunnel destination`, accepts the branch from wherever it comes. Measured in a lab: traffic came back 9.5 to 11 seconds after the address changed. Without `tunnel ipsec local-id`, the branch's identity is its address and changes with it: at the hub, leave `remote-id` out or give the branch a fixed `local-id`.

## Rekey, dead peer and restart

* SAs are rekeyed on their own (`ike-lifetime`, `sa-lifetime`). Measured with rekeys every 30 seconds, both ways: at most 3 of 600 pings lost.
* With `dpd 10`, a peer that stopped answering is declared dead in about 20 to 35 seconds. With `tunnel destination`, the box keeps trying until the peer is back; measured, the tunnel was back 4 seconds after the path.
* A peer that restarts and negotiates again is taken at once: the old SA is dropped.

## GRE over IPsec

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

* **Protected GRE never leaves in clear**: from the moment it is created until IKE agrees SAs - and whenever it has none - what it would carry is dropped.
* An IPsec tunnel and a GRE over IPsec tunnel between the same two boxes need different identities (`local-id`, `remote-id`).

## What the screens show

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
| `peer now` | the peer's address and port as IKE sees it - here, the NAT in front of it |
| `child sa` | the data SAs: their SPIs, state, age and suite |
| `bytes` | what the dataplane encrypted and decrypted on those SAs; a rekey starts new SAs from zero |
| `last failure` | the last negotiation that failed on this tunnel, in the box's words |

Between two Prisma boxes that both have `tunnel destination`, both initiate at the same time, and the screen shows two IKE SAs: both are valid, and that is normal.

```
prisma> show ipsec
IKE daemon: strongSwan up, 10 SAs in the dataplane
  tunnel  IKE SA      peer                   age       SAs  last failure
  tun0    ESTABLISHED 192.0.2.2:500          6 s       2    -
  tun1    ESTABLISHED 192.0.2.3:23391        5 s       1    -
  tun2    ESTABLISHED 192.0.2.2:500          6 s       2    -
```

* **The preshared key never appears**: every screen - `show running-config`, `show configuration`, `show this`, `show configuration compare` - writes `<set, not shown>`, and the API never returns it.
* **Record of events**: `show log kind ipsec` has each IKE SA established (with the peer's address, which is how the headquarters learns where a branch came from), each IKE SA lost with its reason, and each negotiation that failed.
* **SNMP**: PRISMA-ROUTING-MIB's `prIpsecTunnelTable` has a row per IPsec tunnel - the IKE SA's state, the peer, its age, the data SAs, their bytes and packets and the last failure. The Zabbix template discovers it and raises a problem for a tunnel with no IKE SA.
* **Management API**: `ListTunnels` gives what `show tunnel` gives; the tunnel in the configuration says `ike_preshared_key_set`, never the key; `ListIpsecPki`, `ImportIpsecPki` and `DeleteIpsecPki` are the certificate store.

## On a box that also does CGNAT

A subscriber's traffic into the tunnel is translated, as in any tunnel, unless the pool has `bypass destination` for the network on the other side. `show tunnel` says so on a box with a pool.

## What `commit check` refuses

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

# See also

* [GRE and IPIP tunnels](/s/wiki-en/doc/gre-and-ipip-tunnels-HVTdzZtzsV) — the tunnel interface, its tables, MTU and MSS
* [WireGuard tunnels](/s/wiki-en/doc/wireguard-tunnels-XwOVnIMyo2) — the other encrypted tunnel
* [BGP configuration](/s/wiki-en/doc/bgp-configuration-ykey7SaE44) — the neighbour
