# IPsec: certificates

This page shows how to store a certificate and a CA on the box and use them in an IPsec tunnel, instead of a preshared key.


:::info
**In short:** the certificate and its private key live in a store on the box, outside the configuration. You import them with `ipsec pki import`, pasting them as PEM, and the tunnel names them.

:::

A **CA** (certificate authority) is who signs the certificates. The box checks the other end's certificate against it.

# Why outside the configuration

A certificate and its private key **are not kept in the configuration**: they are kept in a store on the box, and the tunnel names them. So the configuration, and every backup of it, never carries a private key.

# Import and check

You paste the certificate (with its key) and the CA at the prompt, as PEM, ended by an empty line:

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

| Command | What it does |
|---------|--------------|
| `ipsec pki import ca <name>` | stores a CA  |
| `ipsec pki import certificate <name>` | stores a certificate with its private key |
| `show ipsec pki` | lists what is stored; about the private key it only says it is held |
| `ipsec pki delete <name>` | removes a certificate no tunnel uses |

* The private key never appears on any screen.
* The import refuses a key that is not the certificate's, and an encrypted key (with a passphrase).
* Importing and removing are for administrators only, at the prompt and over the API.


:::warning
**Restoring the configuration onto another box needs the certificates imported again.** Until then, `commit check` refuses the tunnel that names them.

:::

# A tunnel with certificates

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

* `certificate hub` and `ca lab-ca` name what you imported.
* `local-id` is the identity this end presents; `remote-id` is the one the other end must present.
* Without `tunnel destination`, the box accepts the peer that authenticates, from wherever it comes.

# Next step

[IPsec: policy-based peer and GRE over IPsec](/s/wiki-en/doc/ipsec-policy-based-peer-and-gre-over-ipsec-Pi7YUNwWkm)
