# A regular account needs to reach the dataplane

This page shows how to create the first operator account and check that its role really works on the box.

# Why this matters

Roles are only worth something if someone who is not `root` can configure the box. If only `root` can, every operator becomes `root`. Then the roles are not loose, they are **decorative**, which is worse: the box advertises a limit it does not have.

On an appliance installed from **0.39.0** on, this is solved. The boot self-test checks it **by making the call** with an account that really exists, not by checking file permissions and not by faking group membership so it can answer yes.

# 1. Freshly installed box: no account yet

On a freshly installed box there is no operator account yet, and the self-test says so, instead of answering for accounts that do not exist:

```
[info] no operator account exists yet: only root can use this box
       create one with 'user <name>' and give it a role
```

# 2. Create the account

You create the account in the VTY itself, with the `administrator` or `cgnat-operator` role (without a role, it is read-only):

```
prisma> configure
prisma# [edit] user <name>
prisma# [edit user <name>] role administrator
prisma# [edit user <name>] commit
```

The rest (password, SSH key, removing the account) is in [Routing, SSH, users and SNMP](/s/wiki-en/doc/routing-ssh-users-and-snmp-jjxcPssV72).

# How to know it worked

After you create the account and give it a role, the same self-test starts **naming** the account that reaches the dataplane:

```
[ ok ] the binary API works for netadm, an account that really has the group
```

## If `[FAIL]` shows up

The roles are not in effect on that box: everyone who needs to configure it will need `root`. There are two forms, and they call for different actions.

**The account has a role, but does not reach the dataplane:**

```
[FAIL] netadm has role administrator and is in none of: vpp frr frrvty
      the role cannot be exercised: VPP's sockets are group vpp
      and /etc/frr is group frr. Re-apply the role from the VTY:
      configure / user netadm / role administrator / commit
```

It got the role and was left out of the groups that open the dataplane and routing sockets. So **every command it issues fails on permissions**, including read commands, and the message looks like an authorization refusal without being one. Re-applying the role from the VTY, as the line itself says, redoes the memberships.

**No account reaches the dataplane:**

```
[FAIL] no account on this box is in group vpp: only root can use the API
```

Fix this before handing out accounts by role. Otherwise the roles exist on paper and not on the machine.


:::warning
Media earlier than **0.37.0** did not install the component that serves this call, and on 0.37.0 and 0.38.x it answered only for `root`. On a box installed with media earlier than 0.39.0, check this line before handing out accounts by role.

:::

# Next step

[Using prismash in scripts](/s/wiki-en/doc/using-prismash-in-scripts-90gIhn2kq0)
