# What the acceptance test measures

This page shows what was tested on the active/standby pair, how long the switchover took and what was left out of the test. It is useful for whoever needs to justify the design.


:::info
**In short:** all three ways of losing the active box were tested, and service comes back in about 3 to 4 seconds, on the same public address and the same block. **Connections in progress drop.**

:::

# How the test was done

The acceptance check was written **before** the implementation, so that the implementation would be judged against the requirement, and not the other way around. All 22 of its checks pass.

| What was measured | Result |
|-------------------|--------|
| The subscriber's translated traffic through the service address, before any failure | Works, and the outside sees the address and block the formula gives |
| **Uplink pulled**, with the box alive and holding the subscriber's address | Survives: `track` brings the priority down and the peer takes over, on the same public address and a port from the same block |
| **Dataplane stopped** the way the service itself stops | Survives, in about four seconds |
| **Dataplane killed** with SIGKILL | Survives, in about three seconds |
| A TCP connection in progress during the switchover | **Drops**, and a new one from the same subscriber gets the same address and the same block |

With a NAT64 pool and an IPv6-only subscriber, the same three failures were measured. Service comes back in about 3 to 4 seconds, on the same public address and the same block, and connections in progress drop the same way.


:::warning
The last row of the table is the pair's promise stated in reverse: nobody should read a green run as "the connections survived".

:::

# What was not measured

Whether the real network card reports that the cable came out. The lab interface does not, so the lab brings the port down in the dataplane too. That is the state a card with its cable out reports on hardware.

# Next step

* [Checking that the two boxes agree](/s/wiki-en/doc/checking-that-the-two-boxes-agree-SAzHh1mxrh)
