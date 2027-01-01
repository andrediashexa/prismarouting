# NAT, VRRP y LACP

Esta página muestra cómo aparecen los timeouts y los pools del CGNAT, los routers VRRP y los bundles LACP en las MIB estándar del IETF y del IEEE.


:::info
**En pocas palabras:** los timeouts salen por la RFC 4008, los pools por la NATV2-MIB (solo números agregados), el VRRP por la VRRPV3-MIB y el LACP por la IEEE8023-LAG-MIB. Una NMS que ya conoce esas MIB lo lee todo sin plantilla.

:::

# Timeouts, por la RFC 4008

`natDefTimeouts`, en `.1.3.6.1.2.1.123.1.1`, son seis objetos que corresponden exactamente a los timeouts de este equipo. Una NMS existente los lee sin plantilla personalizada.

| OID bajo `.1.3.6.1.2.1.123.1.1` | Objeto de la RFC 4008 | Timeout de este equipo |
|-------------------------------|-----------------------|------------------------|
| `.1.0`                        | `natBindDefIdleTimeout` | `port-holddown`        |
| `.2.0`                        | `natUdpDefIdleTimeout` | `udp`                  |
| `.3.0`                        | `natIcmpDefIdleTimeout` | `icmp`                 |
| `.4.0`                        | `natOtherDefIdleTimeout` | `gre`                  |
| `.5.0`                        | `natTcpDefIdleTimeout` | `tcp-established`      |
| `.6.0`                        | `natTcpDefNegTimeout` | `tcp-transitory`       |

El resto de la RFC 4008 es por interfaz o por *binding* (cada mapeo individual). Este equipo no rastrea ninguna de esas formas, y por *binding* significaría recorrer la tabla de sesiones, algo que ningún `show` de aquí tiene permiso de hacer.

# El CGNAT en la NATV2-MIB

A partir de la versión 0.144.2, el equipo también sirve la **NATV2-MIB** (RFC 7659, `.1.3.6.1.2.1.234`), la MIB que el IETF definió para NAT y CGNAT. Una NMS que ya la conoce lee los pools sin plantilla nuestra.

Cada pool aparece como una instancia de NAT, con:

* el nombre y el tipo de filtrado;
* el rango de puertos;
* los suscriptores y los puertos en uso ahora;
* los puertos rechazados;
* los rangos de direcciones públicas.

Son solo los números agregados: no hay tabla con una fila por suscriptor ni por sesión, que en un equipo en producción serían millones de filas. Para lo que la RFC no cubre (capacidad garantizada, ocupación, carga por worker), está la [MIB de Prisma](/s/wiki-es/doc/la-mib-de-prisma-el-cgnat-los-registros-y-el-equipo-vYnrFWZFMB).

# El VRRP en la VRRPV3-MIB

El **VRRP** es el protocolo que hace que dos equipos compartan una dirección de servicio, con uno activo y otro de respaldo. A partir de la versión 0.144.3, el equipo sirve la **VRRPV3-MIB** (RFC 6527, `.1.3.6.1.2.1.207`) para los routers virtuales VRRP del dataplane.

Cada router es una fila indexada por el ifIndex de la interfaz (el mismo de la IF-MIB), por el VRID y por la familia de direcciones (1 = IPv4, 2 = IPv6). La fila trae el estado (inicializando, backup, master), la prioridad, la MAC virtual, el intervalo de anuncio, los modos preempt y accept y las direcciones virtuales.

Para alertar sobre un cambio de master, siga `vrrpv3OperationsStatus`. El dataplane no guarda contadores por router, así que la tabla de estadísticas y las notificaciones de la RFC no se sirven.

# El LACP en la IEEE8023-LAG-MIB

El **LACP** junta varios puertos físicos en un **bundle**, un solo puerto lógico. A partir de la versión 0.144.4, el equipo sirve la **IEEE8023-LAG-MIB** (IEEE 802.1AX, `.1.2.840.10006.300.43`) para los bundles LACP del dataplane.

Cada bundle y cada miembro aparecen por el ifIndex de la interfaz (el mismo de la IF-MIB): el sistema y la prioridad del socio, las claves, a qué bundle está unido cada miembro, el estado LACP de los dos lados, los LACPDU recibidos, enviados e inválidos, y el estado de las máquinas de recepción y de mux.

Para alertar cuando un miembro sale del bundle, siga `dot3adAggPortAttachedAggID` (pasa a 0) o `dot3adAggPortDebugMuxState` (deja de ser `collectingDistributing`).

Los valores administrativos del socio, las tablas de conversación y el DRNI no se sirven: el dataplane no los tiene.

# Próximo paso

[Inventario y sensores](/s/wiki-es/doc/inventario-y-sensores-nsyecUoiXQ)
