# Turning the API on: the api block and the certificates

This page shows how to turn the API on in the VTY and which certificates the box needs to have.


:::info
**In short:** there are three things: the certificates on the box's disk, the account the client will be, and the `api` block in the configuration. Without `listen-address`, `commit` refuses.

:::

# The `api` block

| Command | Default | What it does |
|---------|---------|--------------|
| `api enabled yes` | `no`    | Serves the API. Without `listen-address`, the commit refuses |
| `api listen-address <address> [<address> ...]` | none    | The management address to listen on; takes a list, IPv4 and IPv6 together, since 0.151.8 |
| `api port <1-65535>` | `50051` | The TCP port |
| `api permit-root yes` | `no`    | Serves a certificate naming root; since 0.156.4, without it root is refused (see [The certificate's account and root](/s/wiki-en/doc/the-certificates-account-and-root-zvme3DwHol)) |
| `no api enabled` | —       | Turns it off |
| `no api listen-address` | —       | Removes the address |
| `no api port` | —       | Back to 50051 |
| `no api permit-root` | —       | Refuses root again |

Example:

```
configure
api enabled yes
api listen-address 192.0.2.10 2001:db8:6::10
commit
```

Enabling it without an address is refused at the commit:

```
error: api enabled yes needs 'api listen-address <management address>'
```

* `listen-address` completes with `?` to the box's own addresses. Use the management ones, because the API belongs to the management network.
* With management in a VRF of its own (since 0.152.4), the API stays reachable through the management gateway.

# The certificates

There is no token or password in the API: **the identity is the client certificate**.

| File on the box, in `/etc/prisma-routing/api/` | What it is |
|----------------------------------------------|------------|
| `server.key`, `server.crt`                   | The box's certificate. The name the client checks must be in it (the `subjectAltName` with the address dialled, or the name the client passes as authority) |
| `clients-ca.crt`                             | The clients' **CA** (the authority that signs certificates). Only a client presenting a certificate signed by it is served |

* The server does not start without the three files.
* It refuses the handshake of a client with no certificate, the health check included.
* The CA's key stays **off** the box.

The `openssl` commands to create the CA, the box's certificate and a client one are in [Routing, SSH, users and SNMP](/s/wiki-en/doc/routing-ssh-users-and-snmp-jjxcPssV72).

# Next step

* [The certificate's account and root](/s/wiki-en/doc/the-certificates-account-and-root-zvme3DwHol)
