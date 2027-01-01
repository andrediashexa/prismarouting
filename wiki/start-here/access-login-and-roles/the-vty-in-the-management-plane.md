# The VTY in the management plane

This page explains where the VTY runs on an installed box and what that changes for whoever administers it. In short: nothing changes in what you type.

# The box's containers

The installed box runs in containers (isolated environments inside the same system):

* the dataplane;
* routing;
* the CGNAT records exporter;
* the **management plane**, where the VTY runs;
* on a box with PPPoE configured, one more: PPPoE's own.

# How a login reaches the VTY

A login lands in the management plane **as itself**, with the same user and the same groups it has on the system. So the role the VTY reads is the account's, and a read-only account inside the container can do exactly what it could outside it.

See who asks for what when the VTY needs to change something on the system:

```mermaid
%%{init: {"theme": "base", "themeVariables": {"fontSize": "15px", "primaryColor": "#FFFFFF", "primaryBorderColor": "#B9C8BE", "primaryTextColor": "#14211A", "lineColor": "#6F8277", "edgeLabelBackground": "#FFFFFF", "clusterBkg": "#F5F8F6", "clusterBorder": "#D5E0D8", "actorBkg": "#FFFFFF", "actorBorder": "#B9C8BE", "noteBkgColor": "#FFF6DF", "noteBorderColor": "#E5B84A", "signalColor": "#4F6157", "signalTextColor": "#14211A", "sequenceNumberColor": "#FFFFFF"}, "flowchart": {"curve": "basis", "padding": 14, "nodeSpacing": 36, "rankSpacing": 70}}}%%
sequenceDiagram
    autonumber
    participant O as You (your account)
    participant V as VTY (management plane)
    participant S as The box's system
    O->>V: Login over console or SSH, with your groups
    O->>V: Create the netadm account
    V->>S: This request is from this account, can you run it?
    S->>S: Checks who is asking, through the kernel
    S-->>V: Done (or refused)
    V-->>O: Shows the result
```

What the VTY does on the system (creating accounts, touching SSH, SNMP and the DNS resolvers, adjusting the Linux side of an interface, rebooting the box), it asks the system to do. The system checks who is asking through the kernel itself and only executes for `root`. It is the same rule as when the VTY ran those commands itself: what changed is where the command runs, not who can run it.

# What this changes in practice

* **If the management container is not running, the VTY runs directly on the system**, as before. A box with that container stopped remains reachable.
* `install`, `system upgrade` and `system dataplane restart` are executed by the system, with its own VTY, in the same terminal. You do not need to do anything differently.
* A `system upgrade` recreates the management container at the end. A login that arrives in those seconds **waits** up to 20 seconds, saying once that the VTY is restarting because of an upgrade. If the time runs out, the table in [Access, login and roles](/s/wiki-en/doc/access-login-and-roles-uVm2WUy5xB) applies: `root` and `prisma-admin` land in a shell with the reason printed, and other accounts see the reason and the session ends.


:::info
To make logins go back to using the system's VTY instead of the container's, create the file `/etc/prisma-routing/vty-on-host`. It is a way out for diagnostics, not an everyday configuration.

:::


:::info
`install.sh` does **not** change anyone's login shell, unless `PRISMA_VTY_LOGIN=1` is set. On an existing Debian the machine may have other roles, and silently changing root's shell is the kind of surprise the operator discovers at the worst moment.

:::

# See also

* Go back to [Access, login and roles](/s/wiki-en/doc/access-login-and-roles-uVm2WUy5xB)
