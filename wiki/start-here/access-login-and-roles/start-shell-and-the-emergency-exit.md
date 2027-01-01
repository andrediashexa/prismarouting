# start shell and the emergency exit

This page explains who can open a shell on the box's system, and the two exits that exist for when the VTY does not start.

# `start shell`

It is in the command tree: TAB and `?` offer it. And it is **restricted to administrators**. A shell on this box is every capability at once, so whoever does not have `prisma-admin` is refused by the name of the role they have:

```
error: start shell: permission denied for a read-only account
    membership of prisma-cgnat allows CGNAT configuration, prisma-admin allows
    everything
```

```
error: start shell: permission denied for a cgnat-operator account
    this change needs prisma-admin
```

Hiding the command was never the boundary; the capability check is. A command the administrator cannot find is a command they will ask someone for. That is why it is offered instead of hidden.

## The system decides

Whoever opens the shell is the **box's system**, not the VTY:


1. the VTY checks the role and asks;
2. the system checks again, through the account's groups, and its answer is the one that counts.

If the system refuses, the VTY says `start shell: the host refused a shell for this account`. Leaving the shell goes back to the VTY, with the candidate configuration intact.

The limit applies to everything that gives a shell, not only to `start shell`. Every VTY account is a member of the groups that open the dataplane and routing. A shell for an account that is not an administrator would be everything its role denies.

# Why there is an emergency exit

Pointing the login shell at an application creates a risk of total lockout: a `prismash` that failed to start would leave no one able to reach the machine, neither over console nor SSH. That is why there are **two independent exits**, both for administrators:


1. If `prismash` fails to start, `root` and `prisma-admin` land in a shell, with the reason printed.
2. `prismash=off` at boot skips the VTY entirely. This exit does not depend on `prismash` working.

# See also

* [Roles and permissions](/s/wiki-en/doc/roles-and-permissions-USCRkDnCHT)
* Go back to [Access, login and roles](/s/wiki-en/doc/access-login-and-roles-uVm2WUy5xB)
