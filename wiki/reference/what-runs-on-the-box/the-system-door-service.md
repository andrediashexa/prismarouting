# The system door service

This page explains how the VTY, from inside a container, can change things on the system (accounts, SSH, SNMP, reboot) without direct access to it.


:::info
**In short:** the VTY **asks** a system service, `prisma-routing-doors`, which executes a closed list of actions, checks each argument and checks who asked. Each request becomes a line in the journal.

:::

# Why it exists

From inside a container, the VTY cannot, and should not be able to, touch the system. What it needs done there it **asks** of `prisma-routing-doors`. Think of a front desk: the VTY hands in the request, and the front desk only carries out what is on the list.

# What the VTY asks for

| What the VTY asks for | VTY command that leads to it |
|-----------------------|------------------------------|
| Create, change and remove accounts, their roles and passwords | `user <name>`, `role`, `password` |
| An account's SSH keys; check and reload SSH | `ssh-key` inside `user`; `ssh ...` |
| Turn SNMP on and off, and its files | `snmp ...`, `snmp-user <name>` |
| DNS resolvers         | `dns server <address>`       |
| The box's name        | `hostname <name>`            |
| The Linux VRFs and the interfaces inside them, including the management one | `vrf` on an interface; `system` > `management` > `vrf` |
| The management API settings | `api ...`                    |
| Start, restart and stop the PPPoE container, reread RADIUS and end sessions | `commit` with `pppoe ...` or `aaa ...`; `clear pppoe session` |
| The Linux side of a dataplane interface: up, down, MTU, description | `interface`, `shutdown`, `mtu`, `description` |
| Give back the management default route after a card changed owner | Happens by itself            |
| Write the boot tuning after changing `cpu` or `memory` inside `system` | `commit`                     |
| Reboot and shut down the box | `system reboot`, `system shutdown` |
| Upgrade the box and restart the dataplane in the background, when the requester is the API or an account with `operator` that is not root | `system upgrade`, `system dataplane restart` |

# The service's rules

| Rule | What it guarantees |
|------|--------------------|
| Each request has a checked owner | The service reads from the kernel who is asking, which cannot be faked. A change belongs to **root**; rebooting, shutting down, `system upgrade` and `system dataplane restart` also to whoever has `operator` (group `prisma-operator`); PPPoE also to whoever has the administrator role (group `prisma-admin`). Read-only questions can come from any account |
| It is not a way to run commands | An account name is never read as an option or a path, `root` is refused where the VTY never sends it, and files go only to a fixed set of paths |
| Each request is a line in the journal | With the command, who asked and the result, **never** the password, whose hash passes through there |
| With the service down | The VTY runs the command itself, so the box keeps working while the service restarts |

# Reading what was asked

In a system shell:

```
journalctl -u prisma-routing-doors
```

# Next step

* [start shell and when management is not up](/s/wiki-en/doc/start-shell-and-when-management-is-not-up-C7qyKIFEhD)
