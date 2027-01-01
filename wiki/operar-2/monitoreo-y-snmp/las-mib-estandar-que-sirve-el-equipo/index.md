# Las MIB estándar que sirve el equipo

Esta página muestra lo que sirve el agente SNMP en las **MIB estándar**, las que cualquier NMS ya conoce sin plantilla: procesador, memoria, puertos, enrutamiento, NAT, VRRP, LACP y sensores. Forma parte de [Monitoreo y SNMP](/s/wiki-es/doc/monitoreo-y-snmp-zQ9bTfrh8z).


:::info
**En pocas palabras:** una **MIB** es el "diccionario" que dice qué número (OID) corresponde a qué información. El equipo sirve las MIB estándar de los puertos del dataplane, del enrutamiento, del NAT, del VRRP, del LACP y de los módulos ópticos. No hay que configurar nada más que `snmp enabled yes`.

:::

# Lo que se sirve

| Tema | MIB | Desde | Página |
|------|-----|-------|--------|
| el equipo, procesador, memoria y discos | SNMPv2-MIB, HOST-RESOURCES-MIB, UCD-SNMP-MIB | 0\.141.3 | [El equipo, los puertos y las direcciones](/s/wiki-es/doc/el-equipo-los-puertos-y-las-direcciones-JLDoFQZKdC) |
| los puertos del dataplane | IF-MIB | 0\.141.5 | [El equipo, los puertos y las direcciones](/s/wiki-es/doc/el-equipo-los-puertos-y-las-direcciones-JLDoFQZKdC) |
| las direcciones de las interfaces | IP-MIB | 0\.145.1 | [El equipo, los puertos y las direcciones](/s/wiki-es/doc/el-equipo-los-puertos-y-las-direcciones-JLDoFQZKdC) |
| BGP, OSPF, OSPFv3, IS-IS y tamaño de la tabla de rutas | BGP4-MIB, OSPF-MIB, OSPFV3-MIB, ISIS-MIB, BGP4V2-MIB | 0\.142.0 | [Enrutamiento: BGP, OSPF e IS-IS](/s/wiki-es/doc/enrutamiento-bgp-ospf-e-is-is-QyH4caCzLS) |
| timeouts y pools del CGNAT | RFC 4008, NATV2-MIB | NATV2: 0.144.2 | [NAT, VRRP y LACP](/s/wiki-es/doc/nat-vrrp-y-lacp-h1UUiAcTq8) |
| VRRP y LACP | VRRPV3-MIB, IEEE8023-LAG-MIB | 0\.144.3 y 0.144.4 | [NAT, VRRP y LACP](/s/wiki-es/doc/nat-vrrp-y-lacp-h1UUiAcTq8) |
| chasis, puertos con jaula, módulos y sensores | ENTITY-MIB, ENTITY-SENSOR-MIB | —     | [Inventario y sensores](/s/wiki-es/doc/inventario-y-sensores-nsyecUoiXQ) |

Lo que no tiene OID estándar (pools en detalle, descartes, registros de conexión, estado del equipo) está en [La MIB de Prisma: el CGNAT, los registros y el equipo](/s/wiki-es/doc/la-mib-de-prisma-el-cgnat-los-registros-y-el-equipo-vYnrFWZFMB).

# Lo que conviene alertar, en las MIB estándar

| Condición | Objeto | Por qué |
|-----------|--------|---------|
| disco del log de retención llenándose | `dskErrorFlag` (`.1.3.6.1.4.1.2021.9.1.100`) igual a 1 | un disco lleno en `/var/log/prisma-routing` es el log de un año de registros de conexión dejando de grabar |
| vecino BGP IPv4 caído | `bgpPeerState` (`.1.3.6.1.2.1.15.3.1.2.<dirección del vecino>`) distinto de 6 (*established*) | sesión caída |
| vecino BGP IPv6 caído | `bgp4V2PeerState` (`.1.3.6.1.3.5.1.1.2.1.13.1.<tipo>.<dirección>`, tipo 1 = IPv4, 2 = IPv6) distinto de 6 | la BGP4-MIB solo conoce vecinos IPv4 |
| vecino OSPF caído | `ospfNbrState` distinto de 8 (*full*) | adyacencia incompleta |
| vecino OSPFv3 caído | `ospfv3NbrState` (`.1.3.6.1.2.1.191.1.9.1.8`) distinto de 8 | ídem, OSPFv3 |
| adyacencia IS-IS caída | `isisISAdjState` distinto de 3 (*up*) | adyacencia caída |
| rutas que desaparecen | caída brusca en `inetCidrRouteNumber` (`.1.3.6.1.2.1.4.24.6.0`) | una sesión que cayó llevándose las rutas |
| cambio de master en VRRP | `vrrpv3OperationsStatus` | cambio de rol en el HA |
| miembro que sale del bundle | `dot3adAggPortAttachedAggID` pasa a 0, o `dot3adAggPortDebugMuxState` deja de ser `collectingDistributing` | el bundle perdió una pata |


:::info
Un núcleo de **worker** (el núcleo dedicado a reenviar paquetes) aparece siempre con una carga del 100%: no duerme, se queda consultando la placa. No alerte sobre eso. La carga real del dataplane no es esa, y entra en una próxima etapa del SNMP.

:::

# Ver también

* [Monitoreo y SNMP](/s/wiki-es/doc/monitoreo-y-snmp-zQ9bTfrh8z) — la página que reúne este tema
