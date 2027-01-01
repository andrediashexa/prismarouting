# Enrutamiento: BGP, OSPF e IS-IS

Esta página muestra cómo aparecen las sesiones de enrutamiento en las MIB estándar y qué objetos conviene alertar.


:::info
**En pocas palabras:** desde la 0.142.0, BGP, OSPF, OSPFv3 e IS-IS los sirven los propios daemons de enrutamiento. Alerte cuando `bgpPeerState` sea distinto de 6, `ospfNbrState` distinto de 8 e `isisISAdjState` distinto de 3. Para BGP IPv6, use la BGP4V2-MIB.

:::

# Las MIB de enrutamiento

A partir de la versión 0.142.0, las sesiones de enrutamiento aparecen en las MIB estándar, servidas por los propios daemons que las ejecutan. Lo que lee la NMS es el estado del daemon, no una copia de él.

| MIB | OID | Qué trae |
|-----|-----|----------|
| BGP4-MIB | `.1.3.6.1.2.1.15` | cada vecino: estado de la sesión, AS remoto, updates, último error |
| OSPF-MIB | `.1.3.6.1.2.1.14` | vecinos y sus estados, interfaces, tamaño de la LSDB |
| OSPFV3-MIB | `.1.3.6.1.2.1.191` | lo mismo, para OSPFv3 |
| ISIS-MIB | `.1.3.6.1.2.1.138` | adyacencias y circuitos |
| BGP4V2-MIB | `.1.3.6.1.3.5.1` | cada vecino BGP, **IPv4 e IPv6** (incluidos los *unnumbered*, por link-local): estado, AS remoto, errores y contadores de prefijos por familia. A partir de la 0.144.5 |

No hay que configurar nada más que `snmp enabled yes`: el commit activa el vínculo de los daemons de enrutamiento con el agente.

# Qué alertar

| Objeto | Alerte cuando | Significa |
|--------|---------------|-----------|
| `bgpPeerState` (`.1.3.6.1.2.1.15.3.1.2.<dirección del vecino>`) | distinto de 6 | sesión BGP fuera de *established* |
| `ospfNbrState` | distinto de 8 | vecino OSPF fuera de *full* |
| `ospfv3NbrState` (`.1.3.6.1.2.1.191.1.9.1.8`) | distinto de 8 | vecino OSPFv3 fuera de *full* |
| `isisISAdjState` | distinto de 3 | adyacencia IS-IS fuera de *up* |
| `bgp4V2PeerState` (`.1.3.6.1.3.5.1.1.2.1.13.1.<tipo>.<dirección>`, tipo 1 = IPv4, 2 = IPv6) | distinto de 6 | sesión BGP IPv6 (o IPv4) fuera de *established* |

Los cuatro primeros los verificaron las pruebas del producto en una sesión real (el de OSPFv3 a partir de la versión 0.142.1). La BGP4-MIB solo conoce vecinos IPv4; para un vecino IPv6, use `bgp4V2PeerState`.

# El tamaño de la tabla de rutas

A partir de la versión 0.142.1, también responde el tamaño de la tabla de rutas: `inetCidrRouteNumber` (`.1.3.6.1.2.1.4.24.6.0`) cuenta las rutas IPv4 e IPv6. (`ipCidrRouteNumber`, la versión antigua solo IPv4, no la responde el net-snmp del equipo.)

Una caída brusca en ese número es una sesión que cayó llevándose las rutas.

La tabla en sí queda afuera a propósito: con la tabla completa de internet son cerca de un millón de filas, y una NMS que la recorriera cargaría el equipo en cada consulta.

# Al desactivar el SNMP


:::info
**Al desactivar el SNMP**, los daemons de enrutamiento siguen buscando al agente hasta la próxima vez que se reinicie FRR (el software de enrutamiento). FRR no permite deshacer ese vínculo mientras está en ejecución, y el `commit` lo avisa. En ese intervalo, el log de FRR registra un intento de conexión cada 15 segundos por daemon. En el próximo arranque de FRR (un reboot, por ejemplo), el vínculo desaparece.

:::

# Próximo paso

[NAT, VRRP y LACP](/s/wiki-es/doc/nat-vrrp-y-lacp-h1UUiAcTq8)
