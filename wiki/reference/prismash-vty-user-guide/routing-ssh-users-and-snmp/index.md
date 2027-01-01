# Routing, SSH, users and SNMP

This page is the map of everything in the VTY that is not CGNAT: static routes, OSPF, IS-IS, BFD, routing policy, the dataplane card, DNS, SSH, accounts and SNMP. Each topic has a short page, with each command, its argument and its effect.


:::info
**In short:** everything that routes lives under `router`. The protocols come from **FRR**, the box's set of routing programs. All of these changes require the **administrator** capability (`prisma-admin` or root).

:::

# The routing blocks

```
router static
router bgp <AS>
router ospf [vrf <name>]
router ospf6
router isis <name>
```

* `router static` holds the routes nobody learns — the static ones.
* `router bgp`, `router ospf`, `router ospf6` and `router isis` are the protocols, which run in FRR.

Inside each block, `?` and TAB offer the statements this VTY models. The rest of FRR syntax is accepted too, and FRR itself checks each line as you type it: a line it does not accept is refused at the prompt, with its answer, and nothing is stored.

# Example: the first route on a new box

```
configure
 router static
  0.0.0.0/0 next-hop 200.150.0.1
  exit
 commit
```


1. `router static` enters the static routes block.
2. `0.0.0.0/0 next-hop 200.150.0.1` creates the default route.
3. `exit` leaves the block and `commit` applies.

# Interfaces and routing

The interface statements that matter for routing are with the rest of the block in [Interface configuration](/s/wiki-en/doc/interface-configuration-1Pq7NRieCn):

* `mtu`, which changes the dataplane interface **and** its TAP together (the TAP is the copy of the port that Linux and FRR see);
* `urpf strict|loose|off` — uRPF on an inside interface is what stops a forged source from being translated;
* the OSPF and IS-IS lines on the port.


:::info
**Every interface with an** `**interface**` **block exists for routing under its own name.** There is no line to write: the pair routing sees is created on its own. `linux-name` only serves to give it **another** name. A port that "is configured and talks to nobody" is a different matter; the boot self-test says which ports were left without a pair, if any.

:::

# Pages on this topic

## Routing

| Page | What it answers |
|------|-----------------|
| [Static routes: the router static block](/s/wiki-en/doc/static-routes-the-router-static-block-ie1JkdenW1) | Static routes in the main table and in a VRF |
| [OSPF and OSPFv3: the router ospf and router ospf6 blocks](/s/wiki-en/doc/ospf-and-ospfv3-the-router-ospf-and-router-ospf6-blocks-9lRDdg9jtS) | Each command of both blocks, and how the interface joins the area |
| [IS-IS and draining for maintenance](/s/wiki-en/doc/is-is-and-draining-for-maintenance-voigAeKpql) | The `router isis` block and the overload bit |
| [BFD: neighbor loss in milliseconds](/s/wiki-en/doc/bfd-neighbor-loss-in-milliseconds-xljPCoP6gW) | BFD sessions and profiles, and how BGP and static routes use them |
| [See the route table and the daemons](/s/wiki-en/doc/see-the-route-table-and-the-daemons-UgHRP7sBZd) | `show route` vs `show ip route`, and which daemons are running |
| [Three routing traps](/s/wiki-en/doc/three-routing-traps-hIiMKtDbRK) | MTU that stalls OSPF, IS-IS outside IP, a pool with a peering address |
| [AS-path lists, community lists and route-maps](/s/wiki-en/doc/as-path-lists-community-lists-and-route-maps-MSF7NEYaqN) | The lists and the route-maps |
| [BGP configuration](/s/wiki-en/doc/bgp-configuration-ykey7SaE44) | Neighbors, `policy-options` and RPKI |

## System, access and management

| Page | What it answers |
|------|-----------------|
| [System, SSH, hostname, DNS and user accounts](/s/wiki-en/doc/system-ssh-hostname-dns-and-user-accounts-MZqvVmM9IE) | The system, SSH, the box name, DNS and user accounts |
| [SNMP and management API in prismash](/s/wiki-en/doc/snmp-and-the-management-api-in-prismash-jphAgYjEAO) | The SNMP agent, the gRPC API and client certificates |

# See also

* [Access, login and roles](/s/wiki-en/doc/access-login-and-roles-uVm2WUy5xB) — what each group can change
* [Interface configuration](/s/wiki-en/doc/interface-configuration-1Pq7NRieCn) — OSPF and IS-IS on the port, MTU, uRPF
* [BGP configuration](/s/wiki-en/doc/bgp-configuration-ykey7SaE44) — neighbors, `policy-options` and RPKI
* [Monitoring and SNMP](/s/wiki-en/doc/monitoring-and-snmp-GxrrkTSEJT) — what the SNMP agent answers
* [Management API (gRPC) — for integrators](/s/wiki-en/doc/management-api-grpc-for-integrators-I09RqhUqBn) — what the API offers integrators: roles, services, limits and health check
* [prismash VTY — user guide](/s/wiki-en/doc/prismash-vty-user-guide-9xi8OdzKV3) — the modes and the command tree
