# start shell and when management is not up

This page says where `start shell` lands, where login goes when the management container is not up, and how to go back to the old systemd units.


:::info
**In short:** `start shell` opens a shell **on the system**, only for `root` and `prisma-admin`. If the management container goes down, login lands on the system's VTY and the box stays accessible.

:::

# `start shell`

|     |     |
|-----|-----|
| Where it lands | **On the system**, never inside a container. The one that opens the shell is the process holding your terminal, not the VTY |
| Who may | `root` and accounts in the `prisma-admin` group. The VTY checks the role, and the system checks again by its own groups before opening; any other account is refused by role name |
| How you go back | `exit` in the shell goes back to the VTY, with the candidate configuration intact |

# When the management plane is not up

A box whose management container went down **stays accessible**: login lands on the system's own VTY, as before version 0.138. The same happens when the door service is not running.

| Situation | Where login lands |
|-----------|-------------------|
| Normal    | On the management container's VTY, as its own account |
| Management container stopped, or door service down | On the system VTY |
| The file `/etc/prisma-routing/vty-on-host` exists | On the system VTY, always |

To put a box's logins back on the system VTY, in a system shell:

```
touch /etc/prisma-routing/vty-on-host
```

Deleting the file sends logins back to the management container at the next login.

# Going back to the systemd units

The containers replace the `vpp.service` and `frr.service` units, which stay installed. The three cannot run together, because they use the same cards, the same hugepages and the same sockets.


:::warning
The two commands below stop the dataplane: forwarding stops and the port block and sessions of every subscriber are dropped. Do it in a window.

:::

The way back is two commands, in a system shell:

```
systemctl disable --now prisma-routing-containers.service
systemctl enable --now vpp.service frr.service
```

A box back on the units keeps answering through the card the dataplane holds, the saved configuration keeps being applied at boot, and the self-test stops talking about containers.

# Next step

* [The box's kernel](/s/wiki-en/doc/the-boxs-kernel-HiK57Kngxm)
