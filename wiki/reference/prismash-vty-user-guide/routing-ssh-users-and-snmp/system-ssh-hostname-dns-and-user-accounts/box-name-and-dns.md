# Box name and DNS

This page shows how to name the box and choose the DNS servers it queries, without editing system files by hand.


:::info
**In short:** `hostname <name>` changes the Linux name, the SNMP `sysName` and the prompt. `dns server <address>` sets up to three DNS servers; while there is one, DHCP stops touching DNS.

:::

# Box name (hostname)

```
configure
 hostname cgnat-sp1
 commit
```

The box name lives in a single place: the Linux one (what `hostname` answers, `/etc/hostname` and the `127.0.1.1` line in `/etc/hosts`) and the `sysName` SNMP answers. Before version 0.145.0, changing the name meant editing these files by hand.

| Command | What it does |
|---------|--------------|
| `hostname <name>` | names the box |
| `no hostname` | returns to the installation's default name, `prisma-routing` |

**The name rules:** letters, digits and hyphens, with dots separating the parts, up to 64 characters, and **starting with a letter** — FRR refuses anything else.

* `show running-config` shows the name the box has now.
* A configuration saved before 0.145.0 does not have this line and does not change the box name when it loads; the first `save` after the upgrade starts writing it.
* The FRR daemons get the name at `commit`, but keep showing the name they were started with.

## The prompt shows the name

Since version 0.148.0, **the prompt shows the box name**: `cgnat-sp1>` in operational mode and `cgnat-sp1# [edit]` in configuration mode.

* It changes right after the `commit` that renames the box, in the same session.
* A box with the installation's default name (`prisma-routing`) still shows `prisma>`, as in this guide's screens.
* A name longer than 20 characters appears cut, with a `~` at the end.

# DNS

```
configure
 dns server 1.1.1.1
 dns server 2606:4700::1111
 commit
```

The DNS servers the box queries, without editing `/etc/resolv.conf` by hand.

| Command | What it does |
|---------|--------------|
| `dns server <address>` | adds a server; up to three, queried in the order they were typed |
| `no dns server <address>` | removes one  |

* A fourth server is refused, because the system only queries the first three, and a fourth would appear in the configuration without ever being used.
* **On a box with management over DHCP, DHCP stops touching DNS while a** `**dns server**` **is configured.** Without this, the next lease renewal would put DHCP's servers back, with no warning. Once the last `dns server` is removed, the box goes back to using what DHCP (or the installation) had set.
* `show running-config` shows the `dns server` entries configured through the VTY. Servers received from DHCP do not appear there, because they are not your configuration.

# A command over ssh lands in the VTY

`ssh <account>@<box> "show cgnat pool"` is executed by the VTY, with the account's role.

* Only root and administrators (`prisma-admin`) get a system shell, whether by direct command, by `scp`/`rsync` or when the VTY fails.
* A CGNAT or read-only account that tries a system command gets an explanation, and the session ends.

# How to know it worked

After `commit`, the prompt shows the new name, and `show running-config` shows the `hostname` and the `dns server` entries.

# Next step

* [User accounts and roles](/s/wiki-en/doc/user-accounts-and-roles-DgKcPtPbci)
