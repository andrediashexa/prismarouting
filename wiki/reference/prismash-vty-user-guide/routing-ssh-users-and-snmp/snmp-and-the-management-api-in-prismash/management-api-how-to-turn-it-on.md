# Management API: how to turn it on

This page shows how to turn on the box's gRPC management API: certificates, account and address. It is for whoever is connecting the web interface or another system to the box.


:::info
**In short:** the API comes **turned off**. To turn it on you need three things: the certificates in `/etc/prisma-routing/api/`, a box account with the name that goes in the CN of the client certificate, and `api listen-address` on the management network.

:::

# What the API is

Since version 0.148.4 the box offers a gRPC management API (`prisma.v1`), for the web interface and other systems that need to configure and read the box without going through the terminal.

It is **not a second way to configure**. Each configuration call is the VTY itself at work — `configure`, the lines you would type, `commit check`, `commit`, `commit confirmed`, `rollback` and `save`. So a refusal through the API is the same refusal as in the VTY, with the same words, and a change made through the API appears in `show running-config`.

If you are writing the client — roles, services, limits, health check and the behavior during an upgrade —, see [Management API (gRPC) — for integrators](/s/wiki-en/doc/management-api-grpc-for-integrators-I09RqhUqBn).

# Step 1: the certificates

The API only accepts **mutual TLS**: the box has its own certificate and only serves whoever presents a client certificate signed by the certificate authority (CA) you choose.

Put the files `server.key`, `server.crt` and `clients-ca.crt` (the clients' CA) in `/etc/prisma-routing/api/`. With OpenSSL, on any machine (the CA key, `ca.key`, stays off the box):

```sh
# the CA that signs the clients
openssl req -x509 -newkey rsa:3072 -nodes -days 3650 -subj "/CN=prisma clients" -keyout ca.key -out ca.crt
# the box's certificate, with the address the client uses
openssl req -newkey rsa:3072 -nodes -subj "/CN=prisma-api" -keyout server.key -out server.csr
printf 'subjectAltName=IP:192.0.2.166\n' > server.ext
openssl x509 -req -in server.csr -CA ca.crt -CAkey ca.key -CAcreateserial -days 825 -extfile server.ext -out server.crt
# the client certificate: the CN is the box account it uses
openssl req -newkey rsa:3072 -nodes -subj "/CN=webui" -keyout webui.key -out webui.csr
printf 'extendedKeyUsage=clientAuth\n' > client.ext
openssl x509 -req -in webui.csr -CA ca.crt -CAkey ca.key -CAcreateserial -days 825 -extfile client.ext -out webui.crt
```

| Where | Files |
|-------|-------|
| on the box, in `/etc/prisma-routing/api/` | `server.key`, `server.crt` and `ca.crt` named `clients-ca.crt` |
| on the client | `ca.crt`, `webui.crt` and `webui.key` |

# Step 2: the account

The client certificate says, in the CN field, **which box account** it is. The call has exactly the permissions that account has in the VTY:

| The account | What it can do through the API |
|-------------|--------------------------------|
| `prisma-admin` | configures everything          |
| `prisma-cgnat` | only CGNAT                     |
| any other   | read only                      |
| an account with `operator` | also upgrades, reboots and shuts down the box and restarts the dataplane |

* Everything it changes is recorded in the history under its name.
* A CN that is not a box account is refused.
* **root is refused** since 0.156.4, unless `api permit-root yes` is configured. Create an account for the system, with `role administrator` if it configures everything, instead of using root.

# Step 3: the address

The API listens **only on the management network**:

```
configure
api enabled yes
api listen-address 192.0.2.166
api port 50051
commit
```

Turning it on without giving the address is refused at commit:

```
error: api enabled yes needs 'api listen-address <management address>'
```

To turn it off, `no api enabled` and `commit`.

# How to know it worked

The client, with `ca.crt`, `webui.crt` and `webui.key`, should get the standard gRPC **health check** at the configured address and port. The API also tells the caller which account it is and that account's role.

# Next step

* [Management API: what it offers](/s/wiki-en/doc/management-api-what-it-offers-wFRUhKxj4B)
