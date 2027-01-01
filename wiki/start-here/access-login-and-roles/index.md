# Access, login and roles

This page says where an account lands when it logs into the box, over console or SSH, and what each role can change. It is for whoever is going to create operator accounts and needs to know what each one reaches.


:::info
**In short:** every login lands in `prismash`, the box's VTY. What each account can change comes from the system groups: `prisma-admin` changes everything, `prisma-cgnat` only CGNAT, and an account with no group is read-only. Restarting and upgrading need `root` or `operator`.

:::

# Where you land when you log in

| Situation | What happens |
|-----------|--------------|
| Login over console or SSH | Lands in `prismash` |
| `start shell` inside the VTY | Only `root` and `prisma-admin`: opens a shell on the system. `exit` goes back to the VTY |
| `ssh <account>@<box> "<command>"`, `scp`, `rsync` | `root` and `prisma-admin` reach a real shell. **Any other account** has the command run by the VTY, like a `prismash -c`, with its role. `scp` and `rsync` do not work for it |
| `prismash` fails to start | `root` and `prisma-admin` land in a shell **with the reason printed**. Any other account sees the reason and the session ends |
| Boot with `prismash=off` | Skips the VTY entirely, for `root` and `prisma-admin`. The ISO offers this as a menu entry |

## The ISO console and the installed box console

* On the **ISO**, the console has autologin: the root account is locked, so there is nothing to authenticate.
* On the **installed** machine there is no autologin, and the password is the one set during installation.

Console autologin is done **only by the ISO**, and the installer removes it from the target. On an installed machine it would mean physical or IPMI access equals full access without a password. That is an operator decision, not a product default.

# Roadmap

| Page | What it answers |
|------|-----------------|
| [start shell and the emergency exit](/s/wiki-en/doc/start-shell-and-the-emergency-exit-IpnjwB3pr2) | Who can open a shell, and how to get in if the VTY does not start |
| [The VTY in the management plane](/s/wiki-en/doc/the-vty-in-the-management-plane-b1MMOxmyUY) | Why the VTY runs in a container, and what that changes for you |
| [Roles and permissions](/s/wiki-en/doc/roles-and-permissions-USCRkDnCHT) | The system groups and what each change requires |
| [The operator: restart and upgrade without root](/s/wiki-en/doc/the-operator-restart-and-upgrade-without-root-WEu2zJpZLG) | How to let an account restart and upgrade the box |
| [A regular account needs to reach the dataplane](/s/wiki-en/doc/a-regular-account-needs-to-reach-the-dataplane-oK3SsVUW16) | How to create the first account and check that its role really works |
| [Using prismash in scripts](/s/wiki-en/doc/using-prismash-in-scripts-90gIhn2kq0) | `prismash -c`, `--load`, the batch that goes in whole or not at all, and the paths |

# See also

* [Getting started](/s/wiki-en/doc/getting-started-WksYlCtcGd): the complete configuration sequence
* [Routing, SSH, users and SNMP](/s/wiki-en/doc/routing-ssh-users-and-snmp-jjxcPssV72): how to create accounts and adjust SSH
