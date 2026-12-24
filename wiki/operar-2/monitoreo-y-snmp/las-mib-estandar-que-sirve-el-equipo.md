# Las MIB estándar que sirve el equipo

Lo que sirve el agente en las MIB estándar: procesador, memoria, puertos, enrutamiento, VRRP, LACP y más. Esta página forma parte de [Monitoreo y SNMP](/s/wiki/doc/monitoreo-y-snmp-zQ9bTfrh8z).

## El equipo, el procesador, la memoria y los discos

A partir de la versión 0.141.3, la NMS también lee lo que el net-snmp del propio equipo ya sabe responder; antes esto quedaba fuera de la vista, y una consulta al equipo no traía ni siquiera su nombre:

| Grupo | OID | Qué trae |
|-------|-----|----------|
| sistema (SNMPv2-MIB) | `.1.3.6.1.2.1.1` | `sysDescr` con el producto y la versión instalada, `sysUpTime`, `sysName` |
| HOST-RESOURCES-MIB | `.1.3.6.1.2.1.25` | procesadores, memoria y almacenamiento, procesos en ejecución |
| UCD-SNMP-MIB | `.1.3.6.1.4.1.2021` | carga, memoria, y la tabla de discos (`dskTable`) |

La tabla de discos ya viene con dos límites: la raíz, que avisa con menos del 10% libre, y **el sistema de archivos del log de retención** (`/var/log/prisma-routing`), que avisa con menos del 15% libre. Ese es el que importa: un disco lleno ahí es el log que guarda un año de registros de conexión dejando de grabar. En la NMS, alerte cuando `dskErrorFlag` (`.1.3.6.1.4.1.2021.9.1.100`) sea igual a 1.

Un núcleo de worker aparece siempre con una carga del 100%: no duerme, se queda consultando la placa. La carga real del dataplane no es esa; entra en una próxima etapa del SNMP.

## Los puertos del dataplane, por la IF-MIB

A partir de la versión 0.141.5, la `ifTable` y la `ifXTable` del equipo son los puertos **del dataplane** —los que transportan a los suscriptores—, y no los que ve Linux. Antes, la NMS que recorría la IF-MIB veía solo `lo` y la placa de gestión.

| Objeto | Qué trae |
|--------|----------|
| `ifName`, `ifDescr` | el nombre del puerto, el mismo de la VTY |
| `ifAlias` | la `description` configurada en la VTY |
| `ifHighSpeed`, `ifSpeed` | la velocidad del enlace, tal como la informa `show hardware-interfaces` |
| `ifAdminStatus`, `ifOperStatus` | activado en la configuración, y con enlace |
| `ifHCInOctets`, `ifHCOutOctets` y los de paquetes | los contadores de 64 bits, sumando todos los hilos del dataplane |

Entran todos los puertos del dataplane, incluidas las subinterfaces, y las placas físicas que siguen con Linux, como la de gestión. Quedan fuera las internas: `local0` y las `tap` que conectan el dataplane con el enrutamiento.

El `ifIndex` de cada puerto se guarda por nombre, así que un puerto **mantiene la misma fila** cuando el dataplane se reinicia: la NMS no mezcla el historial de un puerto con el de otro.

## El enrutamiento: BGP, OSPF e IS-IS

A partir de la versión 0.142.0, las sesiones de enrutamiento aparecen en las MIB estándar, servidas por los propios daemons que las ejecutan: lo que lee la NMS es el estado del daemon, no una copia de él:

| MIB | OID | Qué trae |
|-----|-----|----------|
| BGP4-MIB | `.1.3.6.1.2.1.15` | cada vecino: estado de la sesión, AS remoto, updates, último error |
| OSPF-MIB | `.1.3.6.1.2.1.14` | vecinos y sus estados, interfaces, tamaño de la LSDB |
| OSPFV3-MIB | `.1.3.6.1.2.1.191` | lo mismo, para OSPFv3 |
| ISIS-MIB | `.1.3.6.1.2.1.138` | adyacencias y circuitos |
| BGP4V2-MIB | `.1.3.6.1.3.5.1` | cada vecino BGP, **IPv4 e IPv6** (incluidos los *unnumbered*, por link-local): estado, AS remoto, errores y contadores de prefijos por familia; a partir de la 0.144.5 |

Lo que conviene alertar: `bgpPeerState` (`.1.3.6.1.2.1.15.3.1.2.<dirección del vecino>`) distinto de 6 (*established*), `ospfNbrState` distinto de 8 (*full*) e `isisISAdjState` distinto de 3 (*up*). Lo mismo vale para OSPFv3: `ospfv3NbrState` (`.1.3.6.1.2.1.191.1.9.1.8`) distinto de 8. Los cuatro fueron verificados por las pruebas del producto en una sesión real (el de OSPFv3 a partir de la versión 0.142.1). La BGP4-MIB solo conoce vecinos IPv4; para un vecino IPv6 use `bgp4V2PeerState` (`.1.3.6.1.3.5.1.1.2.1.13.1.<tipo>.<dirección>`, tipo 1 = IPv4, 2 = IPv6), que también debe ser 6.

A partir de la versión 0.142.1, también responde el tamaño de la tabla de rutas: `inetCidrRouteNumber` (`.1.3.6.1.2.1.4.24.6.0`) cuenta las rutas IPv4 e IPv6. (`ipCidrRouteNumber`, la versión antigua solo IPv4, no la responde el net-snmp del equipo.) La tabla en sí queda fuera a propósito: con la tabla completa de internet son cerca de un millón de filas, y una NMS que la recorriera sobrecargaría el equipo en cada consulta. Una caída brusca en ese número es una sesión que se cayó llevándose las rutas consigo.

No hace falta configurar nada además de `snmp enabled yes`: el commit activa el vínculo de los daemons de enrutamiento con el agente.


:::info
**Al desactivar el SNMP**, los daemons de enrutamiento siguen buscando el agente hasta la próxima vez que FRR se reinicie —FRR no permite deshacer ese vínculo mientras está en ejecución— y el `commit` lo advierte. En ese intervalo el log de FRR registra un intento de conexión cada 15 segundos por daemon. En el siguiente inicio de FRR (un reinicio, por ejemplo) el vínculo desaparece.

:::

## Timeouts, según la RFC 4008

`natDefTimeouts` en `.1.3.6.1.2.1.123.1.1`: seis objetos que se corresponden exactamente con los timeouts de este equipo, así que una NMS existente los lee sin plantilla personalizada.

| OID bajo `.1.3.6.1.2.1.123.1.1` | Objeto de la RFC 4008 | Timeout de este equipo |
|-------------------------------|-----------------------|------------------------|
| `.1.0`                        | `natBindDefIdleTimeout` | `port-holddown`        |
| `.2.0`                        | `natUdpDefIdleTimeout` | `udp`                  |
| `.3.0`                        | `natIcmpDefIdleTimeout` | `icmp`                 |
| `.4.0`                        | `natOtherDefIdleTimeout` | `gre`                  |
| `.5.0`                        | `natTcpDefIdleTimeout` | `tcp-established`      |
| `.6.0`                        | `natTcpDefNegTimeout` | `tcp-transitory`       |

El resto de la RFC 4008 es por interfaz o por *binding*: este equipo no rastrea ninguna de esas formas, y por *binding* significaría recorrer la tabla de sesiones, algo que ningún `show` de aquí tiene permiso de hacer.

## El CGNAT en la MIB estándar del IETF: NATV2-MIB

A partir de la versión 0.144.2 el equipo también sirve la **NATV2-MIB** (RFC 7659, `.1.3.6.1.2.1.234`), la MIB que el IETF definió para NAT y CGNAT: una NMS que ya la conoce lee los pools sin una plantilla nuestra. Cada pool aparece como una instancia de NAT, con su nombre, el tipo de filtrado, el rango de puertos, los suscriptores y puertos en uso ahora, los puertos rechazados y los rangos de direcciones públicas.

Solo los números agregados: no hay una tabla con una fila por suscriptor ni por sesión, que en un equipo en producción serían millones de filas. Para los detalles que la RFC no cubre —capacidad garantizada, ocupación, carga por worker— está la MIB de Prisma, más abajo.

## El VRRP en la MIB estándar del IETF: VRRPV3-MIB

A partir de la versión 0.144.3 el equipo también sirve la **VRRPV3-MIB** (RFC 6527, `.1.3.6.1.2.1.207`) para los routers virtuales VRRP del dataplane. Cada router es una fila indexada por el ifIndex de la interfaz (el mismo de la IF-MIB), por el VRID y por la familia de direcciones (1 = IPv4, 2 = IPv6), con el estado (inicializando, backup, master), la prioridad, la MAC virtual, el intervalo de anuncio, los modos preempt y accept y las direcciones virtuales.

Para alertar ante un cambio de master, siga `vrrpv3OperationsStatus`: el dataplane no guarda contadores por router, así que la tabla de estadísticas y las notificaciones de la RFC no se sirven.

## El LACP en la MIB estándar del IEEE: IEEE8023-LAG-MIB

A partir de la versión 0.144.4 el equipo también sirve la **IEEE8023-LAG-MIB** (IEEE 802.1AX, `.1.2.840.10006.300.43`) para los bundles LACP del dataplane. Cada bundle y cada miembro aparecen por el ifIndex de la interfaz (el mismo de la IF-MIB): el sistema y la prioridad del partner, las claves, a qué bundle está conectado cada miembro, el estado LACP de ambos lados, los LACPDU recibidos, enviados e inválidos, y el estado de las máquinas de recepción y de mux.

Para alertar cuando un miembro sale del bundle, siga `dot3adAggPortAttachedAggID` (pasa a 0) o `dot3adAggPortDebugMuxState` (deja de ser `collectingDistributing`). Los valores administrativos del partner, las tablas de conversación y el DRNI no se sirven: el dataplane no los tiene.

## Las direcciones de las interfaces: IP-MIB

A partir de la versión 0.145.1 las tablas de direcciones de la **IP-MIB** (`ipAddrTable`, `ipAddressTable` e `ipAddressPrefixTable`) listan las direcciones de las interfaces del dataplane, IPv4 e IPv6, **con el mismo ifIndex de la IF-MIB**. Es por esa relación que la NMS (Zabbix, por ejemplo) descubre qué dirección está en qué interfaz. Antes, veía las direcciones de las interfaces espejo de Linux, con una numeración que no coincidía con ningún puerto de la IF-MIB.

`ipForwarding` e `ipv6IpForwarding` responden 1 (*forwarding*): el equipo es un router. Las direcciones link-local IPv6 quedan fuera.

## El inventario y los sensores: ENTITY-MIB y ENTITY-SENSOR-MIB

El equipo también sirve la **ENTITY-MIB** (RFC 6933, `.1.3.6.1.2.1.47`) y la **ENTITY-SENSOR-MIB** (RFC 3433, `.1.3.6.1.2.1.99`), que toda NMS lee sin plantilla: el chasis, cada puerto que tiene caja (cage), el módulo dentro de ella y el diagnóstico (DDM) del módulo como sensores. Son las mismas lecturas de `prTransceiver` y de `show interface transceiver`, decodificadas por el mismo código.

El índice (`entPhysicalIndex`) sale del **ifIndex del puerto en la IF-MIB**, que no cambia con un reinicio ni con una placa nueva, así que el historial de un sensor en la NMS tampoco se pierde:

| Qué | `entPhysicalIndex` |
|-----|------------------|
| el chasis | 1                |
| el puerto | ifIndex × 1000   |
| el módulo en el puerto | ifIndex × 1000 + 1 |
| temperatura y tensión del módulo | \+ 2 y + 3       |
| bias, TX y RX del carril *n* | \+ 10*n* + 1, + 2 y + 3 |

En un puerto de ifIndex 1, por ejemplo: puerto 1000, módulo 1001, temperatura 1002, tensión 1003, bias 1011, TX 1012 y RX 1013. El módulo trae fabricante, modelo (*part number*), número de serie, revisión y fecha de fabricación (`entPhysicalMfgName`, `entPhysicalModelName`, `entPhysicalSerialNum`, `entPhysicalHardwareRev`, `entPhysicalMfgDate`), y `entAliasMappingIdentifier` relaciona cada puerto con su ifIndex.

Los sensores usan las unidades de la RFC: temperatura en centésimas de grado, tensión en décimas de milivoltio, bias en microamperios, y **potencia óptica en vatios**: décimas de microvatio, la resolución del propio módulo. La RFC 3433 no tiene dBm (el `dBm` que conocen algunas NMS es de una MIB de Cisco); en dBm, la potencia sigue en `prXcvrLaneRxPower` y `prXcvrLaneTxPower`. Los **límites del propio módulo** están en la MIB de Prisma, en `prSensorThresholdTable` (`.1.21`), con el mismo índice y la misma unidad del sensor, y `prSensorLevel` indica dónde está la lectura respecto de ellos. La RFC 3433 no tiene límites: le pide a la NMS que grabe los suyos, y este equipo es de solo lectura; además, los límites son los grabados en el módulo.

**Una placa que no lee módulos no aparece** —virtio, una TAP—: no hay caja que mostrar. Una caja vacía aparece como puerto sin módulo, y un módulo sin DDM o de cobre aparece sin sensores. Cuando un módulo entra, sale o se reemplaza (otro número de serie en la misma caja), `entLastChangeTime` cambia y el equipo envía el aviso `entConfigChange` de la propia ENTITY-MIB.

# Ver también

* [Monitoreo y SNMP](/s/wiki/doc/monitoreo-y-snmp-zQ9bTfrh8z) — la página que reúne este tema
