# IPsec: the tunnel's statements and the suites

This page lists each statement an IPsec tunnel accepts, with its default, and the cipher suites the box offers and refuses.


:::info
**In short:** `tunnel mode ipsec`, `tunnel source` and one way to authenticate (key or certificate) are required. Everything else has a default. `commit check` refuses weak suites and gives the reason. Changing a `tunnel ipsec` statement does not take the interface down.

:::

# Example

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

# The tunnel's statements

**Ends and authentication**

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

**Ciphers and lifetimes**

| Command | What it does | Default |
|---------|--------------|---------|
| `tunnel ipsec ike-proposal <proposal>` | an IKE suite; may repeat, in order of preference | AES-256-GCM first |
| `tunnel ipsec esp-proposal <proposal>` | an ESP suite; may repeat; a DH group in it turns on PFS (new keys at each rekey, independent of the earlier ones) | `aes256gcm16`, `aes256-sha256` |
| `tunnel ipsec ike-lifetime <60-86400>` | seconds between rekeys of the IKE SA | 14400   |
| `tunnel ipsec sa-lifetime <20-86400>` | seconds between rekeys of the data SAs | 3600    |
| `tunnel ipsec dpd <0-3600>` | seconds between dead-peer checks; `0` turns it off | 10      |

**Special cases**

| Command | What it does | Default |
|---------|--------------|---------|
| `tunnel ipsec local-selector <prefix>`, `remote-selector <prefix>` | the traffic selectors, for a policy-based peer; may repeat | everything |
| `tunnel protection ipsec` | on a `tunnel mode gre` tunnel: protects the GRE with IPsec | none    |
| `no tunnel ipsec ...` | removes the statement |         |

**Changing a** `**tunnel ipsec**` **statement does not take the interface down.** Addresses, routes and BGP stay. That tunnel's IKE SA is ended and negotiated again with the new configuration, in a few seconds.

# The proposals

Proposals use strongSwan's syntax, the same as many vendors': `aes256gcm16-prfsha384-ecp384` is AES-256-GCM, PRF SHA-384 and DH group 20.

The ones the box offers by default, in this order:


1. `aes256gcm16-prfsha384-ecp384`
2. `aes256gcm16-prfsha256-ecp256`
3. `aes256gcm16-prfsha256-modp2048`
4. `aes256-sha256-modp2048`

AES-256-GCM comes first because it is the cheapest per packet. AES-256-CBC with SHA-256 comes last, for a peer without GCM.

# The suites the box refuses

The box accepts only AES-GCM, or AES-CBC with SHA-2, with DH groups 14, 19, 20 or higher. A weak proposal is taken at the prompt and **refused by** `**commit check**`**, saying why**:

```
error: interface tun0: 3des is refused in an ike-proposal
    3des-sha1-modp1024: 3DES is a 64-bit block cipher (RFC 8221: SHOULD NOT;
    refused here)
```

The same goes, each with its reason, for:

* DES, MD5, SHA-1;
* DH groups 1, 2, 5 and 22 to 24;
* null encryption and ChaCha20-Poly1305;
* an AES-CBC proposal without SHA-2;
* an IKE proposal with no DH group;
* `tunnel ipsec ike-version 1`: IKEv1 is deprecated, and the box speaks IKEv2 only.

# Next step

[IPsec: certificates](/s/wiki-en/doc/ipsec-certificates-IFdliruAr3)
