# Roles and permissions

This page explains the account roles and what each type of change requires.


:::info
**In short:** roles are system groups. `prisma-admin` changes everything, `prisma-cgnat` only CGNAT, and an account with no group is read-only.

:::

# Roles are system groups

There are two capabilities, mapped to **system groups**, not to an account database of the appliance's own. An appliance that invents its own accounts is an appliance whose accounts nobody deprovisions when someone leaves the company.

| Group | Can change |
|-------|------------|
| `prisma-admin` | Everything: routing, the machine's own configuration and CGNAT |
| `prisma-cgnat` | CGNAT configuration only |
| neither | Read-only  |

`root` has both, because root talks to the dataplane socket directly, and pretending otherwise would be theater.

One thing no role does: reboot or shut down the box, apply a new version or restart the dataplane. These four actions (`system reboot`, `system shutdown`, `system upgrade <version>` and `system dataplane restart`) belong to `root` and to whoever has `operator` (since 0.149.26). See [The operator: restart and upgrade without root](/s/wiki-en/doc/the-operator-restart-and-upgrade-without-root-WEu2zJpZLG).

# What each change requires

| Type of change | Required capability |
|----------------|---------------------|
| Pools, `cgnat inside`/`cgnat outside` on interfaces, timeouts, limits, bypass, forwards, logging | `prisma-cgnat`      |
| Everything else: routing, addresses and other interface settings, SSH, accounts, SNMP, DNS, PPPoE and RADIUS, `system` (cards, cores, memory) and CGNAT memory (`nat` > `cgnat` > `memory`), which is a machine setting | `prisma-admin`      |
| `start shell`, `install` | `prisma-admin`      |
| `system reboot`, `system shutdown`, `system upgrade <version>`, `system dataplane restart` | `root` or `operator` (`prisma-operator`), whatever the role |
| `system upgrade` without a version (the query) | Any account, including read-only |
| `show`, `ping`, `traceroute`, `mtr` | Any account, including read-only |

# How the box reads the capabilities

* The capabilities are read from group membership **at the moment the VTY starts**, and never from something the program stores. The answer needs to be the one the system would give; otherwise, deprovisioning an account here would not actually deprovision it.
* An account the system cannot describe gets **nothing**. Failing open here would mean a broken NSS (the service that describes accounts) turns into full configuration rights.

# Next step

[The operator: restart and upgrade without root](/s/wiki-en/doc/the-operator-restart-and-upgrade-without-root-WEu2zJpZLG)
