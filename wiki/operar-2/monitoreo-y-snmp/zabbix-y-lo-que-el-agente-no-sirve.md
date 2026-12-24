# Zabbix y lo que el agente no sirve

La plantilla lista para Zabbix, y lo que el agente no sirve. Esta página forma parte de [Monitoreo y SNMP](/s/wiki/doc/monitoreo-y-snmp-zQ9bTfrh8z).

## Zabbix: la plantilla lista

A partir de la versión 0.146.0 el equipo entrega una **plantilla para Zabbix 7.0** que monitorea todo lo que está en esta página: los puertos del dataplane, los totales, los pools y los workers del CGNAT, los registros de conexión, el VRRP, el LACP, el BGP, el OSPF, el OSPFv3, el IS-IS, el tamaño de la FIB, la CPU, la memoria y los discos, el estado del propio equipo (tuning, self-test, commits y trail, a partir de la 0.147.1), los módulos ópticos de los puertos (a partir de la 0.151.15), el PPPoE y sus servidores RADIUS (a partir de la 0.155.3), y los avisos que envía el equipo. Sale del propio equipo, ya con el número de la MIB de Prisma completado:

```
show snmp zabbix-template
```

Guarde la salida como `prisma-routing-zabbix.json` e impórtela en Zabbix, en *Recopilación de datos* > *Plantillas* > *Importar*. El archivo es JSON, que Zabbix importa de la misma forma que YAML. En el host, cree una interfaz SNMP v2c con una `snmp community` del equipo, o v3 con un `snmp user`, y vincule la plantilla **Prisma Routing by SNMP**. El equipo rechaza SNMPv1.

Las alarmas ya vienen listas: puerto activado administrativamente y operativamente caído, puerto por encima del 90% de la velocidad o con errores, pool por encima del 80% y del 95% de los bloques, suscriptores cerca de agotar los puertos, puertos rechazados, memoria del CGNAT agotándose, vecino BGP fuera de *established*, vecino OSPF que no llega a *full*, adyacencia IS-IS fuera de *up*, cambio de estado del VRRP, bundle LACP con menos miembros activos que configurados, la FIB perdiendo la mitad de las rutas en una hora, registros de conexión perdidos o transporte desconectado, dataplane ejecutando la versión antigua después de una actualización, el dataplane reiniciado sin el equipo y el equipo sin responder SNMP. Y el estado del propio equipo: autotest de arranque que falló, equipo sano sin nada para reenviar, `commit confirmed` esperando confirmación o revertido, cambios sin `save` desde hace una hora, trail de configuración que no verifica, menos hugepages que las pedidas, tuning esperando reinicio, equipo reiniciado y accounting RADIUS rechazado. Los límites son macros de la plantilla, que usted ajusta en el host: `{$IF.UTIL.MAX}`, `{$PRISMA.POOL.UTIL.WARN}`, `{$PRISMA.POOL.UTIL.CRIT}`, `{$PRISMA.SESSIONS.FIT.WARN}` y las demás. Para un puerto que puede estar caído sin alarma, use `{$IFCONTROL:"<nombre del puerto>"}` = 0.

Los módulos ópticos (0.151.15) tienen las suyas: potencia de RX por debajo de la advertencia baja o por encima de la advertencia alta **del propio módulo**, temperatura alta, y cualquier lectura más allá de un límite de alarma. `{$PRISMA.XCVR.RX.MIN}` y `{$PRISMA.XCVR.RX.MAX}` (dBm) y `{$PRISMA.XCVR.TEMP.MAX}` (°C) se disparan junto a los límites del módulo —para vigilar un nivel que el módulo no vigila—, y `{$PRISMA.XCVR.CONTROL:"<puerto>"}` = 0 silencia un puerto (un carril de QSFP es `"<puerto> lane <n>"`).

El PPPoE (0.155.3) tiene las suyas: plano de control configurado y detenido, plano de control reiniciado por sí solo, las sesiones activas cayendo por debajo de `{$PRISMA.PPPOE.DROP.PCT}` (50%) del máximo de la última hora —solo por encima de `{$PRISMA.PPPOE.MIN}` (10) sesiones—, servidor RADIUS marcado como caído, servidor RADIUS sin responder Access-Request durante cinco minutos, y solicitudes de CoA o Disconnect respondidas con nada.

El shaper del PPPoE tiene las suyas: paquetes descartados por falta de buffers del equipo (`prBngShaperDroppedBoxBuffers`) por encima de `{$PRISMA.SHAPER.BOX.DROPS.MAX}` (0) por segundo durante cinco minutos, alarma alta; y las colas ocupando más de `{$PRISMA.SHAPER.BUFFERS.WARN}` (80%) de los buffers que pueden ocupar durante cinco minutos, aviso. La plantilla también recopila qué aplica cada sentido, las sesiones con shaper, las colas y los paquetes que pasaron, esperaron y fueron descartados por segundo.

Tres decisiones de la plantilla:

* **Sin alarma de CPU.** Los núcleos de los workers del dataplane están al 100% todo el tiempo, por diseño. La carga de cada núcleo se recopila, pero no genera alarma.
* **Una alarma por evento.** El VRRP y los pools generan alarma por la MIB de Prisma, que da el nombre de la interfaz y del pool. La misma información en la VRRPV3-MIB y en la NATV2-MIB solo se recopila, y lo mismo vale para los sensores de la ENTITY-SENSOR-MIB: las alarmas ópticas son las de `prTransceiver`. De la ENTITY-MIB viene solo un aviso informativo, de módulo reemplazado. El BGP genera alarma por la BGP4-MIB para vecinos IPv4 y por la BGP4V2-MIB solo para los IPv6.
* **Un puerto apagado por el operador no es un puerto caído.** La alarma de puerto caído solo se dispara con el puerto activado administrativamente.

Para recibir los **avisos** en Zabbix, apunte el equipo a un servidor o proxy con el receptor de traps de Zabbix: `snmp trap-host <dirección> community <comunidad>`. Cada aviso de la tabla de la sección siguiente cae en su propio ítem, y lo que no se reconozca cae en un ítem de reserva. A partir de la 0.152.3, un `bfdSessDown` también abre una alarma, que se cierra `{$PRISMA.BFD.TRAP.HOLD}` (10 minutos) después del último `bfdSessDown` o a mano. No se cierra con el `bfdSessUp`: Zabbix no sabe de qué sesión es cada aviso, y la vuelta de una sesión cerraría la caída de otra. Si la sesión volvió, el ítem del `bfdSessUp` y el `show bfd peers` del equipo lo dicen.

La plantilla se importó en Zabbix 7.0 y se probó contra un equipo de laboratorio: los descubrimientos encontraron los puertos, los pools, los workers, el VRRP y los bundles, los ítems recibieron valores, y los avisos `linkDown`, `linkUp` y `vrrpStateChange` llegaron cada uno a su ítem. El SNMPv3 y las tablas de enrutamiento no se probaron contra un Zabbix real. Las tablas de enrutamiento se verifican contra los daemons en las pruebas del producto.

## Lo que no se sirve

* **Nada por suscriptor ni por sesión.** Eso significaría recorrer la tabla de sesiones en cada consulta.
* **Ventiladores, fuentes y las temperaturas de la placa madre.** Necesitan los sensores del propio chasis (IPMI o `/sys/class/hwmon`), y el único equipo de prueba con hardware es una VM, que no tiene ninguno: no se pudo leer nada. Quedan para cuando haya un equipo físico para medir.
* **Las placas de red como entidades** (modelo, firmware, número de serie): el número de serie de la placa solo lo puede leer root, y el agente SNMP no se ejecuta como root. La descripción del puerto incluye la dirección PCI.
* **Si el par de HA coincide con este equipo** sobre el mapeo, los forwards y el resultado del self-test: la VTY lo muestra, en `show cgnat ha` y `show cgnat forward`, y el self-test lo informa en la consola en cada arranque.


:::info
El SNMPv3 se configura y el usuario se crea con acceso de solo lectura, pero una consulta autenticada por v3 **no** se verifica de punta a punta en las pruebas del producto. Verifique la suya con el `snmpget` del final de esta página antes de depender de ella.

:::

# Ver también

* [Monitoreo y SNMP](/s/wiki/doc/monitoreo-y-snmp-zQ9bTfrh8z) — la página que reúne este tema
