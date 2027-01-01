# SNMP and the management API in prismash

This page groups the two ways other systems read the box: the **SNMP** agent (for your NMS, such as Zabbix) and the **gRPC management API** (for the web interface and integrations). It is part of [Routing, SSH, users and SNMP](/s/wiki-en/doc/routing-ssh-users-and-snmp-jjxcPssV72).


:::info
**In short:** SNMP is read-only and comes turned off; turn it on with a community or a v3 user and a listen address your NMS can reach. The API comes turned off; it needs certificates (mutual TLS), a box account and an address on the management network.

:::

# The terms

* **SNMP** is the protocol monitoring systems (NMS) use to query device counters. The **MIB** is the "dictionary" of what the box answers.
* **gRPC** is an API protocol. Here it is used with **mutual TLS**: the box and the client identify each other by certificate.

# Where to start

To add the box to your NMS, start with [SNMP: the agent and v3 users](/s/wiki-en/doc/snmp-the-agent-and-v3-users-sL8B3E6bvo). To turn on the API, start with [Management API: how to turn it on](/s/wiki-en/doc/management-api-how-to-turn-it-on-P51JgbImWx).

# Pages on this topic

| Page | What it answers |
|------|-----------------|
| [SNMP: the agent and v3 users](/s/wiki-en/doc/snmp-the-agent-and-v3-users-sL8B3E6bvo) | Each `snmp` command, the defaults, SNMPv3 and the files for the NMS |
| [Routing policy: what the VTY checks](/s/wiki-en/doc/routing-policy-what-the-vty-checks-TejDf9nB7j) | How the VTY checks prefix-lists and route-maps, and what `commit complete` now means |
| [Management API: how to turn it on](/s/wiki-en/doc/management-api-how-to-turn-it-on-P51JgbImWx) | The certificates, the account and the address |
| [Management API: what it offers](/s/wiki-en/doc/management-api-what-it-offers-wFRUhKxj4B) | What the API reads, writes and follows live, version by version |

# See also

* [Routing, SSH, users and SNMP](/s/wiki-en/doc/routing-ssh-users-and-snmp-jjxcPssV72) — the page that groups this topic
* [Monitoring and SNMP](/s/wiki-en/doc/monitoring-and-snmp-GxrrkTSEJT) — what the SNMP agent answers
* [Management API (gRPC) — for integrators](/s/wiki-en/doc/management-api-grpc-for-integrators-I09RqhUqBn) — roles, services, limits and health check
