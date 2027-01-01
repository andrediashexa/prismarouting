# Monitoring and SNMP

This page shows what your NMS sees of this CGNAT and how to turn on the SNMP agent so the most useful part shows up. It is for whoever looks after Zabbix, LibreNMS or equivalent.


:::info
**In short:** turn the agent on with `snmp enabled yes`, tell it which address to answer on (`snmp listen-address`) and create a v2c community or a v3 user. The agent is **read-only**, answers only on v2c and v3, and goes silent if the dataplane stops, instead of showing stale numbers.

:::

Every ISP already has an **NMS** (the network monitoring system, such as Zabbix or LibreNMS), and that is where someone actually looks. A CGNAT whose only observability is someone logged into the box itself is a CGNAT nobody follows until the customer calls.

# Enabling the agent


1. Configure the agent:

   ```
   configure
    snmp enabled yes
    snmp listen-address 10.0.0.1
    snmp port 161
    snmp enterprise-number 65535
    snmp community <read-only-community>
    snmp-user nms
     auth sha <passphrase>
     priv aes <passphrase>
     exit
    commit
    exit
   save
   ```
2. Check what each line does:

| Line | What it does for you | If left out |
|------|----------------------|-------------|
| `snmp enabled yes` | turns the agent on   | the agent stays off, which is the default |
| `snmp listen-address` | the addresses the agent answers on, one or more, IPv4 and IPv6, separated by spaces | the agent listens only on `127.0.0.1`, and no outside NMS reaches it |
| `snmp port` | the UDP port         | `161`       |
| `snmp enterprise-number` | the number under which the Prisma MIB is served | the product's number applies |
| `snmp community` | an SNMPv2c community, read-only | only v3 queries |
| `snmp-user` | an SNMPv3 user, with `auth <sha\|md5>` and `priv <aes\|des>` | only v2c queries |

Any of these lines goes back to the default with `no` in front. `no snmp enterprise-number` goes back to the product's number; `no snmp listen-address` goes back to `127.0.0.1` (from version 0.143.2 on).

The v3 user is created with read-only access and requires authentication **and** privacy: configure both lines, `auth` and `priv`. `commit` also works inside the `snmp-user` block, without needing to leave it.


:::info
`commit` refuses an agent turned on with no community and no v3 user: it would be an agent nobody can query. If the agent does not come up with the new configuration, the box puts back the previous one and says so at `commit`. Details in [The SNMP agent: versions, access and security](/s/wiki-en/doc/the-snmp-agent-versions-access-and-security-3ZH3JhIN2j).

:::

# The pages on this topic

| Page | What it covers |
|------|----------------|
| [The SNMP agent: versions, access and security](/s/wiki-en/doc/the-snmp-agent-versions-access-and-security-3ZH3JhIN2j) | v1 refused, who reads the configuration, read-only, and the silence when the dataplane stops |
| [Notifications: the box tells you when something changes](/s/wiki-en/doc/notifications-the-box-tells-you-when-something-changes-jmcsSOLlhc) | traps and informs, the list of notifications, and BFD |
| [What is worth graphing](/s/wiki-en/doc/what-is-worth-graphing-P1qV2asunR) | the metrics that warn of problems early, and the same through the VTY |
| [The Prisma MIB: CGNAT, records and the box](/s/wiki-en/doc/the-prisma-mib-cgnat-records-and-the-box-LNyhuhtcwu) | the CGNAT, connection-record and box objects |
| [The standard MIBs the box serves](/s/wiki-en/doc/the-standard-mibs-the-box-serves-FRNUMYpLH2) | the box, ports, BGP, OSPF and IS-IS, NAT, VRRP, LACP, IP-MIB and sensors |
| [Zabbix and what the agent does not serve](/s/wiki-en/doc/zabbix-and-what-the-agent-does-not-serve-WXFRmKvZj6) | the Zabbix template and the list of what is not served |

# How to know it worked

From the NMS itself, or from any machine that reaches the `listen-address`:

```sh
snmpget -v2c -c <community> <address> .1.3.6.1.2.1.123.1.1.1.0
snmpget -v3 -l authPriv -u nms -a SHA -A <passphrase> -x AES -X <passphrase> <address> .1.3.6.1.2.1.123.1.1.1.0
```


:::success
The agent answering the RFC 4008 timeouts confirms it is up. The Prisma MIB counters, under `.1.3.6.1.4.1.67033.1`, show the CGNAT where someone is looking.

:::

## If the agent does not answer

| Symptom | Likely cause | What to do |
|---------|--------------|------------|
| No answer from outside | `listen-address` missing (only `127.0.0.1`) or unreachable from the NMS | check that `listen-address` is an address the NMS reaches |
| No answer, right address | dataplane stopped: the silence is deliberate | check the dataplane with `show version` |
| No answer with the right community | query over SNMPv1 | use v2c or v3 |

# See also

* [Operations and troubleshooting](/s/wiki-en/doc/operations-and-troubleshooting-kql3GmIqmX) — the same numbers through the VTY
* [When a subscriber's block fills up](/s/wiki-en/doc/when-a-subscribers-block-fills-up-NvSSgpWda1) — what to do when `.4.0` and `.5.0` go up
* [Routing, SSH, users and SNMP](/s/wiki-en/doc/routing-ssh-users-and-snmp-jjxcPssV72) — the reference for the `snmp` commands
* [Timeouts and the RFC floors](/s/wiki-en/doc/timeouts-and-the-rfc-floors-HmiUW10Fkh) — the values RFC 4008 exposes
* [Management API (gRPC) — for integrators](/s/wiki-en/doc/management-api-grpc-for-integrators-I09RqhUqBn) — typed reads, telemetry and health check for an NMS
