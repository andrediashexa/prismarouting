# La MIB de Prisma: el CGNAT, los registros y el equipo

Esta página presenta la MIB propia del producto, la **PRISMA-ROUTING-MIB**, y cómo cargarla en la NMS. Los objetos se detallan en las páginas hijas. Forma parte de [Monitoreo y SNMP](/s/wiki-es/doc/monitoreo-y-snmp-zQ9bTfrh8z).


:::info
**En pocas palabras:** lo que **no tiene OID estándar** (pools del CGNAT, descartes, transporte de los registros de conexión, versión del dataplane, estado del equipo, PPPoE) está en la PRISMA-ROUTING-MIB, bajo `.1.3.6.1.4.1.67033.1`. `show snmp mib` entrega el archivo listo para la NMS.

:::

# Cargar la MIB en la NMS

A partir de la versión 0.143.4, la MIB se sirve sin ninguna configuración más allá de activar el SNMP.


1. Genere el archivo en el propio equipo, con el número ya completado:

   ```
   show snmp mib
   ```
2. Guarde la salida como `PRISMA-ROUTING-MIB.txt`.
3. Cárguela en la NMS. A partir de ahí, en lugar de números, la NMS muestra los nombres: `prPoolUtilisation`, `prLogTransportConnected`, etc.


:::info
**El número es el de Prisma en la IANA: 67033.** Hasta la 0.149.12, la MIB estaba bajo el 32473, que la IANA reserva para documentación y ejemplos (RFC 5612), porque el producto todavía no tenía número propio. Desde la 0.149.13 está bajo el 67033, sin nada que configurar, y nada debajo de él cambió de lugar: quien consulta `.1.3.6.1.4.1.32473` pasa a consultar `.1.3.6.1.4.1.67033`, con los mismos números debajo. Basta con volver a cargar en la NMS el archivo que imprima `show snmp mib`. Quien lo prefiera puede usar el número de su propia organización con `snmp enterprise-number <número>`; `no snmp enterprise-number` vuelve al del producto.

:::

# Los totales del equipo

Están en los mismos OID de siempre, así que una NMS ya configurada sigue funcionando:

| OID bajo `.1.3.6.1.4.1.<PEN>.1` | Objeto | Significado |
|-------------------------------|--------|-------------|
| `.1.0`                        | `prSubscribers` | suscriptores que tienen un bloque ahora |
| `.2.0`                        | `prPortsInUse` | puertos asignados sumando todos ellos |
| `.3.0`                        | `prPortsHeld` | puertos contenidos en los bloques retenidos actualmente |
| `.4.0`                        | `prSubscribersNearFull` | suscriptores en el 90% o más del bloque |
| `.5.0`                        | `prPortRefusals` | puertos rechazados desde que se levantó el dataplane |
| `.6.0`                        | `prPacketsDropped` | paquetes que el CGNAT no dejó pasar desde que se levantó |

`<PEN>` es el número de la organización: 67033, o el que usted definió en `snmp enterprise-number`.


:::warning
**A partir de la versión 0.143.0,** `**.1.0**` **a** `**.4.0**` **llegan como Gauge, y** `**.5.0**` **y** `**.6.0**` **como Counter.** Antes, los seis llegaban como Counter, y una NMS que calcula tasas dibujaba cada bajada como un pico falso de "desborde de contador". Si su NMS guardó esos ítems como contador, cámbielos a medidor (gauge). Y `.5.0` ahora es un contador de verdad: suma todos los rechazos desde que se levantó el dataplane, y no solo los de los suscriptores que todavía tienen bloque.

:::

Los números del CGNAT los mantiene el propio dataplane en el momento en que cambian, y el agente lo lee todo de una vez: consultar el equipo no cuesta un recorrido de los suscriptores, por grande que sea.

# Las páginas de este tema

| Página | Qué trae |
|--------|----------|
| [Pools y descartes](/s/wiki-es/doc/pools-y-descartes-cpBQCMdOrs) | `prPoolTable`, `prDropTable` y `prSessions` |
| [Registros de conexión, capacidad y HA](/s/wiki-es/doc/registros-de-conexion-capacidad-y-ha-elvs8nti37) | el transporte de los registros, la versión del dataplane, la memoria, los workers, VRRP, LACP, identidad y RADIUS |
| [El estado del equipo: tuning, self-test, commits y trail](/s/wiki-es/doc/el-estado-del-equipo-tuning-self-test-commits-y-trail-tO74ecM6ib) | si el equipo arrancó como estaba planeado y si la configuración está guardada e íntegra |
| [Los módulos ópticos: prTransceiver](/s/wiki-es/doc/los-modulos-opticos-prtransceiver-hJDsa87ad6) | potencia, temperatura e identidad de cada módulo, en dBm |
| [PPPoE y el shaper: prBng](/s/wiki-es/doc/pppoe-y-el-shaper-prbng-htTadMocru) | sesiones, servidores RADIUS, CoA y las colas por sesión |

# Ver también

* [Monitoreo y SNMP](/s/wiki-es/doc/monitoreo-y-snmp-zQ9bTfrh8z) — la página que reúne este tema
* [Lo que conviene graficar](/s/wiki-es/doc/lo-que-conviene-graficar-vqMk5DOktz) — cuáles de estos objetos merecen una alarma
