# Configuring the export

This page shows how to turn on the export of a BPA pool's connection records, over UDP, TCP or syslog.


:::info
**In short:** for UDP, first say **where** (`logging udp <collector> src <source>`) and then turn it on (`logging enable`). For TCP, `logging tcp <collector>` is enough. The two transports are independent.

:::

# Turning on UDP export

UDP export needs to know **where** to go before it is turned on. It is two commands, in this order:

```
configure
 nat
  cgnat
   logging udp <collector> src <source> [port <n>]   UDP destination
   logging enable                                  turns on UDP export
   exit
  exit
 commit
```

* `src` is the source address of the IPFIX packets and **is not optional**: without it the box refuses. Use an address the collector recognizes as being this box, normally the management one.
* Without `port`, 4739 applies, the port registered by RFC 7011.

The UDP destination comes back in `show running-config`, survives `save`, `rollback` and boot, and is reapplied in the right order: the destination before the state.

# The other commands

All of them sit under `nat` > `cgnat`:

| Command | What it does |
|---------|--------------|
| `logging tcp <collector> [port <n>]` | export over TCP |
| `logging tcp disable` | turns off the TCP transport |
| `logging syslog <collector> enterprise <n> [port <n>] [facility <0-23>] [severity <0-7>]` | exports the same events as syslog lines (RFC 5424) |
| `logging syslog disable` | turns off the syslog transport |
| `logging udp disable` | clears the UDP destination |
| `logging disable` | turns off UDP export |

Syslog has its own details in [When your collector only speaks syslog](/s/wiki-en/doc/when-your-collector-only-speaks-syslog-hRGK92VAqy).

# If you turn on export without saying where

`commit check` refuses before applying anything:

```
error: cgnat logging enable: UDP export has no collector
    nothing would leave this box; add 'logging udp <collector> src <source>'
    beside it under 'nat' / 'cgnat', or export over TCP with 'logging tcp
    <collector>'
    the dataplane refuses the statement, and it would refuse it half way
    through this commit
```

`logging tcp` does **not** satisfy this requirement: the two transports are independent paths, and `logging enable` turns on the UDP one.

The refusal applies when it is **this change** that creates the problem. On a box that is already in that state (export on and the destination cleared underneath it), the same sentence comes out as `warning:` and the commit goes through. Otherwise, the only configuration the box could not apply would be precisely the one that fixes it.


:::warning
**In versions up to 0.63.0, UDP export did not work on any installed appliance.** There was no VTY command to say which collector to send to, so the dataplane refused `logging enable`, and `commit` answered `commit complete` over that refusal. An operation that believed it was keeping legal retention records was keeping nothing.

If you run BPA mode (called `dynamic` until 0.151.0) and turned on UDP export on an earlier version, treat it as a retention gap for that period: the records from that interval do not exist. TCP export was never affected.

:::

# How to know it worked

```
show cgnat logging
```

An `exporter` line with an address proves a UDP destination exists, and the TCP transport shows as `connected`. Details in [Checking the export and watching records live](/s/wiki-en/doc/checking-the-export-and-watching-records-live-Uck5RwnIt8).

# Next step

[Checking the export and watching records live](/s/wiki-en/doc/checking-the-export-and-watching-records-live-Uck5RwnIt8)
