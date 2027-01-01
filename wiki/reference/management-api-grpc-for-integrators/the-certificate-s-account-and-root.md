# The certificate's account and root

This page explains how the box decides who the API client is, and why root is refused by default.


:::info
**In short:** the **CN** of the client certificate is the name of an account on the box, and each call runs as that account. Create a dedicated account per system. Root (any account with uid 0) only gets through with `api permit-root yes`.

:::

# How the certificate becomes an account

The client certificate's **Common Name (CN)** is the name of an account on the box. Each call runs **as that account**, in a process of its own that has already taken the account's uid and groups before opening the VTY.

Create a dedicated account for each integrating system (`user <name>` in the VTY), with the role it needs and nothing more.

| Situation | What happens |
|-----------|--------------|
| A CN that is not a valid account name, or more than one CN | The call is refused with `UNAUTHENTICATED` |
| A CN that is no account on this box | Refused up front with `UNAUTHENTICATED`, saying the CN names no account on the box (since 0.156.4; before, the call came back `UNAVAILABLE`, as if the box were at fault) |
| The CN `root`, or any account with uid 0 | Refused with `UNAUTHENTICATED`, saying it only gets through with `api permit-root yes` (since 0.156.4) |
| A role or `operator` given to or taken from the account | It holds from the next call. A candidate opened before the change reads as expired, so no commit runs with rights the account no longer has |
| A system that must lose access | The box consults no revocation list: the certificate holds as long as the CA signed it and it has not expired. To cut it off, remove the account from the box, or take its role away to leave it read-only |

# Why root is refused

The VTY lets nobody act as root by name: root cannot be given `operator`, and `no user root` is refused. And a certificate is a file, easier to copy than a shell session.

The refusal goes **by uid, not by name**: an alias account with uid 0 is refused the same way.

The right way is an account of the system's own, with `role administrator` (the `prisma-admin` group) if it configures everything. It does through the API everything an administrator does at the prompt, and the revision history shows the system's name, not "root".

# When root is needed

Root keeps one thing no other account has: the system files the VTY changes through root-only doors. They are:

* the `dns server` resolvers;
* the SSH settings;
* the SNMP agent's configuration;
* the SNMPv3 users;
* another account's keys.

An integrator who needs those through the API sets `api permit-root yes`; `no api permit-root` refuses it again.

* The server reads the change at the next call, with no restart.
* Changing only that does not drop the open connections.
* This setting is read and written as a line (`Edit`, `GetRunning`): the `api` block's typed read does not carry it.

# Next step

* [Roles: who may call what](/s/wiki-en/doc/roles-who-may-call-what-PeTG5yueJG)
