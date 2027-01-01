# User accounts and roles

This page shows how to create accounts on the box and decide what each one can change. Every change to `user` becomes `commit confirmed 10` on its own, because it can cut your session.


:::info
**In short:** `role administrator` changes everything; `role cgnat-operator` changes only CGNAT; without `role`, the account only reads. `operator` is separate: it grants the right to upgrade, reboot and shut down the box. The password is always a **hash**, never clear text.

:::

# Example: the full syntax

```
configure
 user <name>
  role administrator|cgnat-operator
  operator
  ssh-key <type> <key> [comment]
  password <hash>
  no role
  no operator
  no ssh-key <key>
  no password
  exit
 no user <name>
```

Generate the password hash with:

```sh
openssl passwd -6
```

# The commands

| Command | What it does |
|---------|--------------|
| `role administrator\|cgnat-operator` | what the account can change; without a role, read-only |
| `no role` | returns the account to read-only |
| `operator` | the account can upgrade, reboot and shut down the box and restart the dataplane |
| `no operator` | removes that right |
| `ssh-key <type> <key> [comment]` | an authorized public key, as it appears in `authorized_keys`; can repeat |
| `no ssh-key <key>` | removes a key; its beginning is enough |
| `password <hash>` | a crypt hash; clear text is refused |
| `no password` | removes the password |
| `no user <name>` | removes the account; `root` cannot be removed — restrict it with `ssh permit-root-login` |

`**password**` **takes a crypt hash, never a clear-text password.** The hash appears as `password <set, not shown>` in `show this` and `show configuration`.

# `role` — what the account can change

| Value | What the account can change |
|-------|-----------------------------|
| `role administrator` | routing, CGNAT, accounts and the machine itself |
| `role cgnat-operator` | CGNAT configuration only    |
| no `role` | read-only                   |

**The configuration is what decides.** The role is written in the user block, shows in `show running-config` and survives `save`. `commit` materializes it in the system groups, adding the ones the role requires and **removing** the ones it no longer requires. A promotion made from outside, directly in the group, is undone at the next commit: this is where it gets written.

Besides the role's group, every account created here joins the groups that give **reach** — the dataplane sockets and the routing ones. Without them the account has the rank and cannot use it: every command fails on permission, even read commands. That is why reapplying the role through the VTY fixes an account whose memberships went out of place.

# `operator` — rebooting and upgrading

**Upgrading, rebooting, shutting down the box and restarting the dataplane come from no role.** Since 0.149.26 it is `operator`, beside the role. It grants exactly `system upgrade <version>`, `system reboot`, `system shutdown` and `system dataplane restart`, at the VTY and through the API, and nothing else of root's.

* It works with any role, or none: a NOC account that only reads the configuration can be the one that reboots the box.
* An administrator without `operator` is refused those four commands, by name.
* `root` can already do all of this and is not given `operator`.

# The refusals

A role that does not exist is refused with the list of the ones that exist:

```
error: role 'supervisor': expected one of administrator, cgnat-operator
```

`root` is not given a role — its rights come from being root, not from a group:

```
error: root's rights come from being root, not from a group
    this VTY does not manage root's memberships
```

* The verdict is on the first line and the reason on the second, within the console width. As a single sentence it went over a hundred columns, and the terminal broke it wherever it happened to.
* The refusal applies to any role given to `root`, even the right name of a role that exists: it is not the role that is wrong, it is the account.

If the change leaves nobody able to log in or to configure, `commit` refuses: see [Access refusals: SSH and accounts](/s/wiki-en/doc/access-refusals-ssh-and-accounts-zDdKadoCsz).

# How to know it worked

`show running-config` shows the `user` block with the `role` and `operator`. Log in with the new account in a **second** session before confirming with `commit`.

# See also

* [System, SSH, hostname, DNS and user accounts](/s/wiki-en/doc/system-ssh-hostname-dns-and-user-accounts-MZqvVmM9IE) — the overview
* [Access, login and roles](/s/wiki-en/doc/access-login-and-roles-uVm2WUy5xB) — what each group can change
