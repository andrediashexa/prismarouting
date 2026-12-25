# System, SSH, hostname, DNS and user accounts

The card handed to the dataplane, SSH access, the box's name, DNS and the accounts. This page is part of [Routing, SSH, users and SNMP](/s/wiki/doc/routing-ssh-users-and-snmp-jjxcPssV72).

# System: the card handed to the dataplane

```
configure
 system
  dataplane
   interface enp2s0
   exit
  exit
 commit
```

| Command | Where | What it does |
|---------|-------|--------------|
| `interface <card>` | `system` > `dataplane` | hands this card, by the name **Linux** gives it, to the dataplane at its next start; a name Linux does not have is refused with the list of the ones it has |
| `no interface` | `system` > `dataplane` | the box stops taking a card at the next dataplane start |
| `control-plane`, `main-thread`, `workers`, `cgnat-workers` | `system` > `cpu` | the cores per role |
| `control-plane`, `buffers` | `system` > `memory` | the memory per role |
| `unsupported-sfp allow` | `system` > `hardware` | the ixgbe card (X520 and family) accepts an SFP+ module Intel has not qualified; `no unsupported-sfp` returns to the default, which refuses |
| `rx-ring <n>`, `tx-ring <n>` | `system` > `hardware` | the receive and the transmit ring of each queue of the card, in descriptors (default 1024); the box refuses what the installed card does not take; `no rx-ring` and `no tx-ring` return to the default |
| `host <address> [...]` | `system` > `logging` | sends the box's event log to a syslog; takes effect **at commit** (see below) |
| `vrf <name>` | `system` > `management` | the box's own services move into the management VRF; takes effect **at commit** (see below) |

All of them, except `logging` and `management`, take effect from the next boot or the next dataplane start: `commit` saves the choice and **restarts nothing**. `cpu` and `memory` are explained in [Sizing and requirements](/s/wiki-en/doc/sizing-and-requirements-IHPnUSMSom), and the choice of card in [Interface configuration](/s/wiki-en/doc/interface-configuration-1Pq7NRieCn).

## Unqualified SFP+ module on an ixgbe card

The `ixgbe` driver (Intel X520, X540, X550 and family) refuses the whole card when the SFP+ module is not on its list. The card disappears from Linux and does not reach the dataplane, and the boot journal says:

```
ixgbe 0000:01:00.0: failed to load because an unsupported SFP+ or QSFP module type was detected.
```

With a third-party module, which is common, or with a module that is sometimes misread, turn on acceptance:

```
configure
 system
  hardware
   unsupported-sfp allow
   exit
  exit
 commit
```

It takes effect from the next boot: the box puts `ixgbe.allow_unsupported_sfp=1` on the kernel command line, which the driver reads when it loads. `show system hardware` shows what is configured and what the current boot has. Intel warns that a module it has not tested may be unstable; that is why it ships off.

## The card's ring: `rx-ring` and `tx-ring`

Every queue of every card has a receive and a transmit ring, measured in descriptors: how many packets the card holds while the dataplane has not yet fetched them (RX) or while it cannot yet send them (TX). The driver's default is 1024. A larger ring absorbs short bursts at the cost of a little memory, and it is what to try first when the `rx-miss` or `tx-error` of `show interface` keeps growing while the link is not saturated.

```
configure
 system
  hardware
   tx-ring 2048
   exit
  exit
 commit
```

What a ring takes depends on the card, and the box knows which one it has. A number the installed card does not take is refused at once, saying what it does take:

```
error: hardware: tx-ring must be 64 to 8192, a multiple of 8 on ixgbe
```

| Card | What the ring takes |
|------|---------------------|
| Intel X520, X540, X550 and family (`ixgbe`) | 64 to 8192, a multiple of 8 |
| Intel X710, XL710 and family (`i40e`) | 64 to 8160, a multiple of 32 |
| Mellanox ConnectX (`mlx5`) | a power of 2, from 64 up to the maximum the card's firmware reports |

With more than one card handed to the dataplane, the number goes to all of them, and the box applies the limit of the strictest. A card the table does not know is held to what every family takes, a power of 2 from 64 to 4096, and the screen says it does not know it.

The ring is read when the dataplane starts, so it applies from the next boot: `commit` writes the number and **restarts nothing**. It holds only if the file is saved: the boot replays the saved file, and a file that does not hold the ring undoes it. Run `save` before rebooting; the `commit` warns when it is missing. Restarting the dataplane stops forwarding and discards the port block and the sessions of **all** subscribers; do it in a window. `show system hardware` says which cards the dataplane took, what each takes and what is configured:

```
cards the dataplane claims:
  0000:3b:00.0
    driver family ixgbe
    PCI ID 8086:154d
  a ring takes 64 to 8192, a multiple of 8
configured, in effect from the next reboot:
  unsupported SFP+     refused, ixgbe's default
  RX ring              set to 4104
  TX ring              set to 2048
this boot:
  unsupported SFP+     refused, ixgbe's default
```

To know whether the larger ring helped, compare the **rate** of `tx-error` (how much it rose, divided by the packets sent in the same interval) before and after, at the same time of day. The counter alone only grows and says nothing.

## Where the event log goes: `system` > `logging`

The complete task, with how to verify it, is in [Sending the box's event log to the NOC's syslog](/s/wiki-en/doc/sending-the-boxs-event-log-to-the-nocs-syslog-ZSBceClGhA).

What `show log` shows — commits, restarts with their cause, links, modules, BGP and BFD sessions, pools without blocks, logins — also goes to up to four syslog collectors:

```
configure
 system
  logging
   host 192.0.2.10
   host 192.0.2.11 protocol tcp severity warning
   exit
  exit
 commit
```

| Option | Default | What it does |
|--------|---------|--------------|
| `port <n>` | 514 on UDP, 601 on TCP | the collector port |
| `protocol udp\|tcp` | `udp`   | UDP: one datagram per event. TCP: a stream, with octet-counting framing (RFC 6587) |
| `severity error\|warning\|notice\|info` | `info` (everything) | the minimum level sent: that one and the more severe ones |
| `source-address <address>` | the route's | the source address |
| `vrf <name>` | the default table | the VRF it goes out through; it must be a `vrf <name> table <n>` in the configuration |

`no host <address>` stops sending to it; a second `host` with the same address replaces the first. The collector is an **address**, never a name: a box whose DNS went down is precisely the one that most needs to send its events. It takes effect at `commit`, restarting nothing.

Each event goes out in RFC 5424, facility `daemon`, with the event type (`LINK`, `BGP`, `COMMIT`...) in the MSGID and the fields as structured data:

```
<28>1 2026-10-07T00:01:01.250Z edge-1 prisma-routing - LINK [event@67033
source="dataplane" kind="link" subject="memif1/0" reason="link"] interface
memif1/0: link down, administratively up: the wire or the far end
```

**Nothing is lost if the TCP collector goes down.** The sender is the box's event watcher, working from its own `events.log`, which serves as the queue: each destination keeps track of how far it has sent, and what waited goes out when the collector comes back — without repeating —, even after restarting the watcher or the box. `show system logging` gives each destination and whether it is getting through:

```
192.0.2.10:514 udp  info and above
  sending
  sent 3 event(s) since the watcher started, the last at 2026-10-07 00:01:01
192.0.2.11:601 tcp  warning and above
  not reached: connection refused; tried again every 30 s
  sent 0 event(s) since the watcher started
```

**Do not confuse it with the CGNAT export.** `nat` > `cgnat` > `logging syslog` sends the records of who used which public port, for court orders, and stays the same. They are two configurations and two separate streams — neither carries the other's lines — and they should go to different collectors.

## Management in a VRF of its own: `system` > `management`

Since 0.152.4, management can live in a VRF of its own, so that the main table is free for the subscribers' default while SSH, the API and SNMP stay reachable through the management gateway. The management card goes into a VRF like any interface, with its routes in the `vrf <name>` block, and `system` > `management` > `vrf <name>` makes the box's own services follow it: without it, the card is in the VRF and the box does **not** answer on it. With it, SSH, the API and SNMP answer on the VRF's addresses, and what the box itself originates - DNS, NTP, `system upgrade`'s downloads, SNMP notifications, `system` > `logging` - leaves by management's routes, unless the main table has a specific route to the destination. IPFIX over UDP, which the dataplane sends, still leaves through the main table.

It takes effect at `commit` and again at every boot. `commit check` refuses a VRF the configuration does not create with `vrf <name> table <n>` and, in the commit that turns it on, a VRF with no interface in it. `show system management` shows the configured VRF and what the system has in effect. The full example, and the case of a management card only Linux has (a virtual machine's virtio card), are in [Interface configuration](/s/wiki-en/doc/interface-configuration-1Pq7NRieCn).


:::warning
**Use** `**commit confirmed**`**.** If the session that committed loses access, nobody confirms, and the rollback takes the card out of the VRF and gives management back to the main table. Taking management out of the VRF ends the SSH sessions opened through it; the box answers new ones on the main table.

:::

# SSH

```
configure
 ssh port <1-65535>
 ssh listen-address <address> [<address> ...]
 no ssh listen-address
 ssh permit-root-login yes|no|prohibit-password|forced-commands-only
 ssh password-authentication yes|no
```

| `permit-root-login` value | Meaning |
|-------------------------|---------|
| `yes`                   | password or key |
| `no`                    | not at all |
| `prohibit-password`     | key only |
| `forced-commands-only`  | forced commands only |

| Setting | Default |
|---------|---------|
| `ssh port` | `22`    |
| `ssh listen-address` | `0.0.0.0 [::]` (all addresses, IPv4 and IPv6) |
| `ssh permit-root-login` | `prohibit-password` |
| `ssh password-authentication` | `yes`   |

`listen-address` must be an address: anything else is refused at the prompt, because SSH would refuse its own file and not come up — on a box whose other path is a serial cable.

**Since version 0.152.5,** `**ssh listen-address**` **accepts a list**, IPv4 and IPv6 together, like `snmp listen-address` and `api listen-address` since 0.151.8:

```
configure
 ssh listen-address 192.0.2.166 2001:db8:1000:6::166
 commit
```

SSH then answers on each address in the list, and only on them. `show running-config` shows the IPv6 one in brackets, as sshd itself writes it: `ssh listen-address 192.0.2.166 [2001:db8:1000:6::166]`.

* **Without** `**listen-address**` — or after `no ssh listen-address` — SSH answers on all of the box's addresses, **IPv4 and IPv6** (`0.0.0.0 [::]`), which is sshd's own default. Up to 0.152.4, any `commit` that touched `ssh` wrote `ListenAddress 0.0.0.0` and SSH over IPv6 stopped answering.
* **An address the box does not have is refused at** `**commit**`, before sshd is notified: `error: ssh listen-address 192.0.2.99: not an address of this box`. An address of an interface that is in a VRF is only accepted when management is in that VRF (`system` > `management` > `vrf`), which is what allows sshd to listen on it.
* A `0.0.0.0` (or `::`) together with an address of the same family is refused: the wildcard already listens on all.
* **A configuration saved before 0.152.5 loads the same.** A single address remains a single address. A box that never had an `ssh` `commit` saved `ssh listen-address [::]` — the first address of sshd's default, read on its own; loaded on a box where sshd is at the default, that line still means IPv4 and IPv6, instead of removing SSH over IPv4 at boot.

`**commit**` **refuses a configuration in which no one can log in over SSH anymore**, or in which no one who logs in can change anything — removing the role of the last administrator, for example. The console does not count: it may not be within reach of whoever is configuring.

# Box name (hostname)

```
configure
 hostname cgnat-sp1
 commit
```

The box's name, in a single place: the Linux one (what `hostname` answers, `/etc/hostname` and the `127.0.1.1` line of `/etc/hosts`) and the `sysName` SNMP answers. Before version 0.145.0, changing the name meant editing those files by hand.

The name follows hostname rules: letters, digits and hyphens, with dots separating the parts, up to 64 characters, and **starting with a letter** — FRR refuses anything else. `no hostname` returns to the installation's default name, `prisma-routing`.

`show running-config` shows the name the box has now. A configuration saved before 0.145.0 does not have this line and does not change the box's name when loading; the first `save` after the upgrade starts writing it.

From version 0.148.0 **the prompt shows the box's name**: `cgnat-sp1>` in operational mode and `cgnat-sp1# [edit]` in configuration mode. It changes right after the `commit` that renames the box, in the same session. A box with the installation's default name (`prisma-routing`) keeps showing `prisma>`, as in this guide's screens. A name longer than 20 characters appears cut, with a `~` at the end.

The FRR daemons receive the name at `commit`, but keep showing the name they were started with.

# DNS

```
configure
 dns server 1.1.1.1
 dns server 2606:4700::1111
 commit
```

The DNS servers the box queries, without editing `/etc/resolv.conf` by hand. Up to three, queried in the order they were typed. A fourth is refused, because the system only queries the first three and a fourth would appear in the configuration without ever being used. `no dns server <address>` removes one.

**On a box with DHCP management, DHCP stops touching DNS while there is a** `**dns server**` **configured.** Without that, the next lease renewal would put back the DHCP servers, without warning. Once the last `dns server` is removed, the box goes back to using what DHCP (or the installation) had defined.

`show running-config` shows the `dns server` entries configured through the VTY. The servers received from DHCP do not appear there, because they are not your configuration.

**A command over ssh lands in the VTY.** `ssh <account>@<box> "show cgnat pool"` is executed by the VTY, with the account's role. Only root and administrators (`prisma-admin`) get a system shell, whether by direct command, by `scp`/`rsync` or when the VTY fails. A CGNAT or read-only account that tries a system command gets an explanation and the session ends.

# User accounts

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

| Command | What it does |
|---------|--------------|
| `role administrator\|cgnat-operator` | what the account can change; without a role, read-only |
| `operator` | the account may upgrade, reboot and shut down the box and restart the dataplane; `no operator` takes it away |
| `ssh-key <type> <key> [comment]` | an authorized public key, as it appears in `authorized_keys`; can repeat |
| `password <hash>` | a crypt hash; clear text is refused |
| `no ssh-key <key>` | removes a key; its beginning is enough |
| `no user <name>` | removes the account; `root` cannot be removed — restrict it with `ssh permit-root-login` |

The hash appears as `password <set, not shown>` in `show this` and `show configuration`.

`**password**` **takes a crypt hash, never a clear-text password.** Generate it with:

```sh
openssl passwd -6
```

## `role` — what the account can change

| Value | What the account can change |
|-------|-----------------------------|
| `role administrator` | routing, CGNAT, accounts and the machine itself |
| `role cgnat-operator` | only CGNAT configuration    |
| no `role` | read-only                   |

**The configuration is what decides.** The role is written in the user block, appears in `show running-config` and survives `save` — and `commit` materializes it in the system groups, adding the ones the role requires and **removing** the ones it no longer requires. A promotion made from outside, directly in the group, is undone at the next commit: this is where it is written.

Besides the role's group, every account created here joins the groups that give **reach** — the dataplane sockets and the routing ones. Without them the account has rank and cannot exercise it: every command fails on permissions, including read ones. That is why reapplying the role through the VTY fixes an account whose memberships drifted.

**Upgrading, rebooting, shutting down the box and restarting the dataplane come from no role.** Since 0.149.26 it is `operator`, beside the role: it grants exactly `system upgrade <version>`, `system reboot`, `system shutdown` and `system dataplane restart`, at the VTY and through the API, and nothing else of root's. It goes with any role, or none: a NOC account that only reads the configuration can be the one that reboots the box. And an administrator without `operator` is refused those four commands, by name. `root` can already do all of this and is not given `operator`.

`no role` returns the account to read-only. A role that does not exist is refused with the list of what exists:

```
error: role 'supervisor': expected one of administrator, cgnat-operator
```

And `root` does not get a role — its rights come from being root, not from a group:

```
error: root's rights come from being root, not from a group
    this VTY does not manage root's memberships
```

The verdict is on the first line and the reason on the second, within the console width. As a single sentence it went past a hundred columns and the terminal broke it wherever it happened to.

The refusal applies to any role given to `root`, including the correct name of a role that exists: it is not the role that is wrong, it is the account.

# See also

* [Routing, SSH, users and SNMP](/s/wiki/doc/routing-ssh-users-and-snmp-jjxcPssV72) — the page that brings this subject together
