# The operator: restart and upgrade without root

This page shows how to let an account restart, shut down and upgrade the box without being `root`.

# Giving `operator` to an account

`operator` is a line in the account block, **alongside** the role, and not an extra role. It puts the account in the `prisma-operator` group, which unlocks exactly the four system actions (`system reboot`, `system shutdown`, `system upgrade <version>` and `system dataplane restart`) and nothing more of what root does: no shell, no account management.

```
configure
 user prisma-web
  role administrator
  operator
  exit
 commit
```

* An `administrator` is **not** an operator just for being an administrator. A NOC read-only account **can** be the one that reboots the box.
* `no operator` removes it again. `root` does not accept the line: it can already do all of this by being root.
* It is a system group, like the roles: disabling the account on the system removes the permission with it.
* The `prisma-operator` group is created by the first commit that gives `operator` to someone. From 0.150.0 on, the installer already creates it.

Whoever does not have `operator` gets the refusal before anything happens, with the reason and the group that unlocks the action: `prisma-operator`.

# The version query is open to everyone

`system upgrade` without a version only says which version the box runs and which is the newest published. It changes nothing, so **any account** can run it.

It is read by the box's system, because the VTY's network ends at the backplane (the box's internal network) and does not reach the releases site. Up to 0.149.25 this query failed there for everyone.

# In the API

`WhoAmI` says `can_operate`, and the accounts read by `GetConfig` carry `operator`. What each role can call through the API is in [Management API (gRPC) — for integrators](/s/wiki-en/doc/management-api-grpc-for-integrators-I09RqhUqBn).

# How to know it worked

Through the API, `WhoAmI` for that account says `can_operate`, and the account shows `operator` in `GetConfig`.

# Next step

[A regular account needs to reach the dataplane](/s/wiki-en/doc/a-regular-account-needs-to-reach-the-dataplane-oK3SsVUW16)
