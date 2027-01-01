# The SNMP agent: versions, access and security

This page explains how the SNMP agent behaves: which versions it accepts, who can see and change its configuration, why it never accepts writes, and what it answers when the dataplane stops.


:::info
**In short:** only SNMPv2c and SNMPv3 (since 0.144.1). Read-only, in two layers. Passwords never show up in `show running-config`. With the dataplane stopped, the agent answers nothing, on purpose.

:::

# How the box checks the agent

The agent is checked by its **effect**: the file is written, the service restarts, and if it does not come up with the new configuration the box puts back the previous one and says so at `commit`.

At **boot** it is different. An agent that does not come up (a `listen-address` that only exists once the interfaces are up, for example) becomes a warning, the rest of the configuration is applied and SNMP is tried again with the interfaces up. A box does not fail to come up because of SNMP.

# Only v2c and v3

From version 0.144.1 on, the box answers **only on SNMPv2c and SNMPv3**. An SNMPv1 query, even with the right community, gets no answer. v1 does not carry 64-bit counters, so the dataplane ports and the Prisma MIB counters would not even show up for it.

# Who reads the SNMP configuration

The SNMP configuration carries the communities, so only **root** reads it.

From version 0.147.4 on, a session that cannot read it (an administrator who is not root, for example) warns below `show running-config` that the `snmp` lines are those of the last saved configuration, and not the box's. That session does not change SNMP and only writes a `save` with the SNMP from the saved configuration, never turned off.


:::warning
Before 0.147.4, a `save` done in the VTY turned SNMP off at the next boot and erased the community.

:::

The community and the v3 passphrases are passwords that travel over the network, and they are treated as such: `show running-config` shows `<set, not shown>` in their place.

# Read-only, twice


1. The agent configuration file the box generates contains only `rocommunity` and `rouser`, and **never** `rwcommunity`.
2. On top of that, the agent itself answers every SET with `not-writable`.

Configuration belongs to the VTY, where it is validated, committed and reversible. An SNMP SET that reconfigures a CGNAT is an outage one typo away.

# No stale numbers

If the dataplane is not responding, the agent serves **nothing**, instead of the values it last saw.


:::info
A monitoring system that keeps reporting yesterday's numbers during an outage **hides** the outage; one that reports a gap shows it. That is why the liveness check runs on **every** query, before the cache is consulted. The numbers themselves are cached for ten seconds: querying faster than that returns the same value.

:::

# Next step

[Notifications: the box tells you when something changes](/s/wiki-en/doc/notifications-the-box-tells-you-when-something-changes-jmcsSOLlhc)
