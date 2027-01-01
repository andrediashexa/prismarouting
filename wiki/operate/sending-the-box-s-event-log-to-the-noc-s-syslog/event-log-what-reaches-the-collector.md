# Event log: what reaches the collector

This page shows the exact format of each event in syslog, so you can build the collector's filters. It also shows where else the same events leave.

# The message format

Each event becomes an RFC 5424 message:

| Part of the message | What goes in it |
|---------------------|-----------------|
| facility            | `daemon`        |
| syslog severity     | the event's severity: `error` 3, `warning` 4, `notice` 5, `info` 6 |
| HOSTNAME            | the box's name  |
| APP-NAME            | `prisma-routing` |
| MSGID               | the event's kind in upper case (`LINK`, `BGP`, `LOGIN`, `COMMIT`...) |
| structured data     | the event's fields, under the product's enterprise number, `event@67033` |
| time                | in UTC          |

A commit made from the VTY and a login with a wrong password, on a box named `edge-1`, arrive like this (one message per line):

```
<29>1 2026-10-07T14:02:11.250Z edge-1 prisma-routing - COMMIT [event@67033 source="vty" kind="commit" account="ana" origin="ssh 192.0.2.50"] configuration committed: NOC syslog (by ana, from ssh 192.0.2.50)
<28>1 2026-10-07T14:02:51.250Z edge-1 prisma-routing - LOGIN [event@67033 source="host" kind="login" subject="noc" reason="authentication failed" origin="ssh 203.0.113.9"] failed login as noc (from ssh 203.0.113.9)
```

The possible parameters are `source`, `kind`, `subject` (the interface, the neighbour, the pool, the account), `reason`, `account`, `origin`, `cause` and `component`. An empty parameter is left out.

Filtering on the collector by MSGID or by the `kind` parameter gives the same as `show log kind` on the box.

# Other outputs for the same events

| Output | What leaves through it |
|--------|------------------------|
| Management API (`ListEvents` and the `WatchEvents` stream) | every event            |
| SNMP notifications | only those with an object in the MIB: link, BGP and BFD session, pool out of blocks, module |
| Syslog (this page) | all of them; logins, commits and restarts leave **only** through here or the API, never through SNMP |

See [Monitoring and SNMP](/s/wiki-en/doc/monitoring-and-snmp-GxrrkTSEJT).

# See also

* [Sending the box's event log to the NOC's syslog](/s/wiki-en/doc/sending-the-boxs-event-log-to-the-nocs-syslog-ZSBceClGhA)
