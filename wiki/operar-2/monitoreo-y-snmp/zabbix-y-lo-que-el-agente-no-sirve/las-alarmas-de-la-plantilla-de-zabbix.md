# Las alarmas de la plantilla de Zabbix

Esta página lista las alarmas que ya vienen listas en la plantilla de Zabbix del equipo y las macros con las que usted ajusta los límites en el host.


:::info
**En pocas palabras:** los límites son **macros de la plantilla**, ajustables por host: `{$IF.UTIL.MAX}`, `{$PRISMA.POOL.UTIL.WARN}`, `{$PRISMA.POOL.UTIL.CRIT}`, `{$PRISMA.SESSIONS.FIT.WARN}` y las demás. Para silenciar un puerto que puede estar caído, use `{$IFCONTROL:"<nombre del puerto>"}` = 0.

:::

# Red, CGNAT y registros

* puerto activado administrativamente y caído operativamente;
* puerto por encima del 90% de la velocidad o con errores;
* pool por encima del 80% y del 95% de los bloques;
* suscriptores cerca de agotar los puertos, y puertos rechazados;
* memoria del CGNAT agotándose;
* vecino BGP fuera de *established*, vecino OSPF que no llega a *full*, adyacencia IS-IS fuera de *up*;
* cambio de estado del VRRP;
* bundle LACP con menos miembros activos que configurados;
* la FIB perdiendo la mitad de las rutas en una hora;
* registros de conexión perdidos o transporte desconectado.

# El propio equipo

* dataplane ejecutando la versión antigua después de una actualización;
* el dataplane reiniciado sin el equipo, y el equipo sin responder SNMP;
* self-test del arranque que falló;
* equipo sano sin nada para reenviar;
* `commit confirmed` esperando confirmación o revertido;
* cambios sin `save` desde hace una hora;
* trail de configuración que no verifica;
* menos hugepages que las pedidas;
* tuning esperando reinicio;
* equipo reiniciado;
* accounting RADIUS rechazado.

# Módulos ópticos (desde la 0.151.15)

* potencia de RX por debajo del aviso bajo o por encima del aviso alto **del propio módulo**;
* temperatura alta;
* cualquier lectura más allá de un límite de alarma.

Macros:

| Macro | Para qué |
|-------|----------|
| `{$PRISMA.XCVR.RX.MIN}` y `{$PRISMA.XCVR.RX.MAX}` (dBm) | se disparan junto a los límites del módulo, para vigilar un nivel que el módulo no vigila |
| `{$PRISMA.XCVR.TEMP.MAX}` (°C) | lo mismo, para la temperatura |
| `{$PRISMA.XCVR.CONTROL:"<porta>"}` = 0 | silencia un puerto (un carril de QSFP es `"<porta> lane <n>"`) |

# PPPoE (desde la 0.155.3)

* plano de control configurado y detenido;
* plano de control reiniciado solo;
* las sesiones activas cayendo por debajo de `{$PRISMA.PPPOE.DROP.PCT}` (50%) del máximo de la última hora, solo por encima de `{$PRISMA.PPPOE.MIN}` (10) sesiones;
* servidor RADIUS marcado como caído;
* servidor RADIUS sin responder Access-Request durante cinco minutos;
* solicitudes de CoA o Disconnect sin ninguna respuesta.

# El shaper del PPPoE

El **shaper** es la parte que limita la velocidad de cada suscriptor al plan contratado.

| Alarma | Nivel |
|--------|-------|
| paquetes descartados por falta de buffers del equipo (`prBngShaperDroppedBoxBuffers`) por encima de `{$PRISMA.SHAPER.BOX.DROPS.MAX}` (0) por segundo durante cinco minutos | alto  |
| las colas ocupando más de `{$PRISMA.SHAPER.BUFFERS.WARN}` (80%) de los buffers que pueden ocupar durante cinco minutos | aviso |

La plantilla también recopila lo que aplica cada sentido, las sesiones con shaper, las colas y los paquetes que pasaron, esperaron y se descartaron por segundo.

# Ver también

* [Zabbix y lo que el agente no sirve](/s/wiki-es/doc/zabbix-y-lo-que-el-agente-no-sirve-081gUFoyGJ) — importar la plantilla
* [Lo que conviene graficar](/s/wiki-es/doc/lo-que-conviene-graficar-vqMk5DOktz)
