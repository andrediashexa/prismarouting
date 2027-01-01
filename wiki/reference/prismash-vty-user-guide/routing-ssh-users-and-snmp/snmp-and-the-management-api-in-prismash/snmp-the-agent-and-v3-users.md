# SNMP: the agent and v3 users

This page lists the commands of the box's SNMP agent, the defaults and how to create SNMPv3 users. It is for whoever is adding the box to the NMS.


:::info
**In short:** the agent is **read-only by design**. By default it is off and listens only on `127.0.0.1`. Turn it on with `snmp enabled yes`, give it a `listen-address` your NMS can reach, and a v2c community or a v3 user.

:::

# Example

```
configure
 snmp enabled yes|no
 snmp listen-address <address> [<address> ...]
 snmp port <1-65535>
 snmp enterprise-number <1-4294967295>
 snmp community <string>
 snmp trap-host <address> community <string> [inform]
 no snmp enabled|listen-address|port|enterprise-number
 no snmp community <string>
 no snmp trap-host <address>
```

To answer on IPv4 and IPv6 at the same time, list both addresses on the same line, separated by a space:

```
snmp listen-address 192.0.2.166 2001:db8:1000:6::166
```

`api listen-address` takes the list the same way.

# The commands and the defaults

| Command | What it sets | Default |
|---------|--------------|---------|
| `snmp enabled` | whether the agent runs | `no`    |
| `snmp listen-address` | one or more listen addresses, IPv4 and IPv6 | `127.0.0.1` |
| `snmp port` | UDP port     | `161`   |
| `snmp enterprise-number` | the number the Prisma MIB is served under; `no snmp enterprise-number` returns to the product's | `67033`, Prisma's IANA number |
| `snmp community` | an SNMPv2c community, read-only; there can be more than one | none    |
| `snmp trap-host` | where to send notifications: the address, the community and, with `inform`, a confirmed notification instead of a trap; one per address, and typing the same address again replaces it | none    |

`no snmp <setting>` puts the setting back to the table's default.

* With the default `127.0.0.1`, the agent only answers from inside the box. For the NMS to reach it, `listen-address` must be an address the NMS can reach.
* Listening on `0.0.0.0` or `::` is not the way: it would also open the service on the dataplane interfaces, including the public ones.
* The agent answers **SNMPv2c and SNMPv3**, never v1. A community only works in v2c, which is the version with the 64-bit counters the interfaces and the product MIB use.
* **Turning on the agent with no community and no v3 user is refused**: it would be an agent nobody can query.
* The community and the v3 users' passwords appear as `<set, not shown>` in `show configuration`.
* There is no write path to turn off: the agent only reads.


:::info
The Prisma MIB is served under the product's IANA number, **67033**, with nothing to configure (since 0.149.13). `snmp enterprise-number <number>` serves it under your organization's number; see [Monitoring and SNMP](/s/wiki-en/doc/monitoring-and-snmp-GxrrkTSEJT).

:::

# SNMPv3 users

SNMPv3 uses a user and a password, with authentication and encryption, instead of a community.

```
configure
 snmp-user <name>
  auth <sha|md5> <passphrase>
  priv <aes|des> <passphrase>
  exit
```

| Command (in `snmp-user <name>`) | What it sets |
|-------------------------------|--------------|
| `auth <sha\|md5> <passphrase>` | the user's authentication |
| `priv <aes\|des> <passphrase>` | the user's privacy (encryption) |

The agent only serves a v3 user with authentication **and** privacy: configure both, `auth` and `priv`.

# Files for the NMS

The box hands out its own files:

| Command | What it prints |
|---------|----------------|
| `show snmp mib` | the PRISMA-ROUTING-MIB already under the box's enterprise number, to load into the NMS |
| `show snmp zabbix-template` | a Zabbix 7.0 template with the same number, to import: the items, the triggers and one item for each notification the box sends |

# How to know it worked

From the NMS, query the box at the `listen-address` address, with the community (v2c) or the user (v3) you configured.

# Next step

* [Routing policy: what the VTY checks](/s/wiki-en/doc/routing-policy-what-the-vty-checks-TejDf9nB7j)
