# Records: which transport to choose

This page compares the three ways the CGNAT records can leave the box and helps you choose. All three can be on at the same time, and all are configured under `nat` > `cgnat`.


:::info
**In short:** for legal retention, use **IPFIX over TCP** if the collector reads IPFIX, or **syslog RFC 5424 over TCP** if it only reads syslog. UDP can run alongside, as telemetry.

:::

**IPFIX** is a standard binary format for exporting network records. **Syslog** is the text format most collectors read.

# Summary

| Transport | Good for | Default port |
|-----------|----------|--------------|
| IPFIX over UDP | telemetry: under congestion it loses records without warning, and it does not carry the subscriber identity | 4739         |
| IPFIX over TCP | **legal retention**: spill to disk, in-order resend, subscriber identity in the record | 4739         |
| syslog RFC 5424 over TCP | the collector that only reads syslog, which is most of them; same guarantee as IPFIX over TCP | 601          |

# IPFIX over UDP

* **Command:** `logging udp <collector> src <source> [port <n>]` and `logging enable`.
* **Where it goes out:** through the log container, from a socket bound to the `src` address. It goes out through the dataplane itself when the exporter is in a VRF, when the container cannot use the `src` or when it is not running.
* **What needs to be right:** the collector reachable from the `src`. `src` is mandatory: an address the collector recognizes as this box.

# IPFIX over TCP

* **Command:** `logging tcp <collector> [port <n>]`.
* **Where it goes out:** through the box's Linux, from the log container (from the dataplane itself, if the container is not running).
* **What needs to be right:** the collector reachable via the Linux routes.

`logging tcp` does not count as a destination for `logging enable`. The two are separate paths, and `enable` turns on the UDP one.

# Syslog RFC 5424 over TCP

* **Command:** `logging syslog <collector> enterprise <n> [port <n>] [facility <0-23>] [severity <0-7>]`.
* **Where it goes out:** through the box's Linux, along the same path as IPFIX over TCP.
* **What needs to be right:** the collector reachable via the Linux routes, and an IANA enterprise number (PEN), which is mandatory.

# Firewall on the TCP transports

Both TCP transports open the connection **from the box**. What needs to be open is the collector's port, on its firewall and on any firewall along the path. A failed attempt is retried every 5 seconds.


:::warning
**Legal retention over UDP alone is retention with holes.** A lost datagram is a lost record, with nothing on the box or the collector to give it away. Losing a `natEvent 17` (the release) makes the natural query point to the wrong subscriber. Use TCP or syslog for retention; UDP, if you want, alongside.

:::

# Next step

[Records: what the collector needs to keep](/s/wiki-en/doc/records-what-the-collector-needs-to-keep-sArmUQ6nzn)
