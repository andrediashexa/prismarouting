# SSH: port, addresses and root login

This page lists the box's SSH settings: port, listen addresses, root login and password. Every change here becomes `commit confirmed 10` on its own, because it can cut your session.


:::info
**In short:** by default SSH listens on all addresses, IPv4 and IPv6, on port 22, with root by key only. `commit` refuses a configuration where nobody can log in, or where nobody who logs in can change anything.

:::

# The commands

```
configure
 ssh port <1-65535>
 ssh listen-address <address> [<address> ...]
 no ssh listen-address
 ssh permit-root-login yes|no|prohibit-password|forced-commands-only
 ssh password-authentication yes|no
```

| Setting | Default | What it does |
|---------|---------|--------------|
| `ssh port` | `22`    | the SSH port |
| `ssh listen-address` | `0.0.0.0 [::]` (all addresses, IPv4 and IPv6) | which addresses SSH answers on |
| `ssh permit-root-login` | `prohibit-password` | how root can log in |
| `ssh password-authentication` | `yes`   | whether a password is accepted |

| `permit-root-login` value | Meaning |
|-------------------------|---------|
| `yes`                   | password or key |
| `no`                    | not at all |
| `prohibit-password`     | key only |
| `forced-commands-only`  | forced commands only |

# Listen addresses

**Since version 0.152.5,** `**ssh listen-address**` **takes a list**, IPv4 and IPv6 together, like `snmp listen-address` and `api listen-address` since 0.151.8:

```
configure
 ssh listen-address 192.0.2.166 2001:db8:1000:6::166
 commit
```

SSH then answers on each address in the list, and only on them. `show running-config` shows the IPv6 address in brackets, the way sshd itself writes it: `ssh listen-address 192.0.2.166 [2001:db8:1000:6::166]`.

* `listen-address` must be an address. Anything else is refused at the prompt, because SSH would refuse its own file and not start — on a box whose other way in is a serial cable.
* **Without** `**listen-address**` — or after `no ssh listen-address` — SSH answers on all of the box's addresses, **IPv4 and IPv6** (`0.0.0.0 [::]`), which is sshd's own default. Up to 0.152.4, any `commit` that touched `ssh` wrote `ListenAddress 0.0.0.0` and SSH over IPv6 stopped answering.
* **An address the box does not have is refused at** `**commit**`, before sshd is told: `error: ssh listen-address 192.0.2.99: not an address of this box`.
* An address of an interface that is in a VRF is only accepted when management is in that VRF (`system` > `management` > `vrf`), which is what lets sshd listen on it.
* A `0.0.0.0` (or `::`) together with an address of the same family is refused: the wildcard already listens on all of them.
* **A configuration saved before 0.152.5 loads the same.** A single address is still a single address. A box that never had an `ssh` `commit` saved `ssh listen-address [::]` — the first address of sshd's default, read on its own. Loaded on a box where sshd is at its default, that line still means IPv4 and IPv6, instead of taking SSH over IPv4 away at boot.

# The locks against locking yourself out

`**commit**` **refuses a configuration where nobody can log in over SSH anymore**, or where nobody who logs in can change anything — removing the role of the last administrator, for example. The console does not count: it may be out of reach of whoever is configuring. The messages are in [Access refusals: SSH and accounts](/s/wiki-en/doc/access-refusals-ssh-and-accounts-zDdKadoCsz).

On top of that, any change to `ssh` is applied as `commit confirmed 10` ([commit confirmed](/s/wiki-en/doc/commit-confirmed-the-safety-net-for-remote-changes-6KyqQWzlwa)).

# How to know it worked

Open a **second** SSH session to the new address before confirming with `commit`. `show running-config` shows the configured addresses.

# Next step

* [Box name and DNS](/s/wiki-en/doc/box-name-and-dns-7visFUKWBV)
