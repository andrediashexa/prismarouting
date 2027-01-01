# Zabbix y lo que el agente no sirve

Esta página muestra cómo agregar el equipo a Zabbix con la plantilla lista, y lista lo que el agente SNMP no sirve. Forma parte de [Monitoreo y SNMP](/s/wiki-es/doc/monitoreo-y-snmp-zQ9bTfrh8z).


:::info
**En pocas palabras:** `show snmp zabbix-template` genera la plantilla para Zabbix 7.0, ya con el número de la MIB de Prisma completado. Impórtela, vincúlela al host y las alarmas vienen listas. No se sirve nada por suscriptor ni por sesión.

:::

# La plantilla lista

A partir de la versión 0.146.0, el equipo entrega una **plantilla para Zabbix 7.0**. Monitorea:

* los puertos del dataplane, los totales, los pools y los workers del CGNAT, los registros de conexión;
* VRRP, LACP, BGP, OSPF, OSPFv3, IS-IS y el tamaño de la FIB;
* CPU, memoria y discos;
* el estado del propio equipo: tuning, self-test, commits y trail (a partir de la 0.147.1);
* los módulos ópticos de los puertos (a partir de la 0.151.15);
* el PPPoE y sus servidores RADIUS (a partir de la 0.155.3);
* los avisos que envía el equipo.

## Importar


1. Genere la plantilla en el propio equipo:

   ```
   show snmp zabbix-template
   ```
2. Guarde la salida como `prisma-routing-zabbix.json`. El archivo es JSON, que Zabbix importa de la misma forma que YAML.
3. En Zabbix, impórtela en *Recopilación de datos* > *Plantillas* > *Importar*.
4. En el host, cree una interfaz SNMP v2c con una `snmp community` del equipo, o v3 con un `snmp user`. El equipo rechaza SNMPv1.
5. Vincule la plantilla **Prisma Routing by SNMP**.

Las alarmas que vienen listas y las macros que ajustan los límites están en [Las alarmas de la plantilla de Zabbix](/s/wiki-es/doc/las-alarmas-de-la-plantilla-de-zabbix-udiAN0sBdB).

## Tres decisiones de la plantilla

* **Sin alarma de CPU.** Los núcleos de los workers del dataplane están al 100% todo el tiempo, por diseño. La carga de cada núcleo se recopila, pero no genera alarma.
* **Una alarma por evento.** El VRRP y los pools generan alarma por la MIB de Prisma, que da el nombre de la interfaz y del pool. La misma información en la VRRPV3-MIB y en la NATV2-MIB solo se recopila, y lo mismo vale para los sensores de la ENTITY-SENSOR-MIB: las alarmas ópticas son las de `prTransceiver`. De la ENTITY-MIB viene solo un aviso informativo, de módulo cambiado. El BGP genera alarma por la BGP4-MIB para vecinos IPv4 y por la BGP4V2-MIB solo para los IPv6.
* **Un puerto desactivado por el operador no es un puerto caído.** La alarma de puerto caído solo se dispara con el puerto activado administrativamente.

## Recibir los avisos en Zabbix

Apunte el equipo a un servidor o proxy con el receptor de traps de Zabbix:

```
snmp trap-host <endereço> community <comunidade>
```

Cada aviso de la [lista de avisos](/s/wiki-es/doc/avisos-el-equipo-informa-cuando-algo-cambia-gsUB1iDnQ4) cae en su propio ítem, y lo que no se reconoce cae en un ítem de sobra.

A partir de la 0.152.3, un `bfdSessDown` también abre una alarma, que se cierra `{$PRISMA.BFD.TRAP.HOLD}` (10 minutos) después del último `bfdSessDown`, o a mano. **No** se cierra con el `bfdSessUp`: Zabbix no sabe de qué sesión es cada aviso, y la vuelta de una sesión cerraría la caída de otra. Si la sesión volvió, lo dicen el ítem del `bfdSessUp` y el `show bfd peers` del equipo.

## Lo que se probó

La plantilla se importó en Zabbix 7.0 y se probó contra un equipo de laboratorio: los descubrimientos encontraron los puertos, los pools, los workers, el VRRP y los bundles, los ítems recibieron valores, y los avisos `linkDown`, `linkUp` y `vrrpStateChange` llegaron cada uno a su ítem.

El SNMPv3 y las tablas de enrutamiento no se probaron contra un Zabbix real. Las pruebas del producto verifican las tablas de enrutamiento contra los daemons.

# Lo que no se sirve

| Qué | Por qué | Dónde verlo en su lugar |
|-----|---------|-------------------------|
| **Nada por suscriptor ni por sesión** | significaría recorrer la tabla de sesiones en cada consulta | `show cgnat subscriber`, `show cgnat top` |
| **Ventiladores, fuentes y las temperaturas de la placa madre** | necesitan los sensores del propio chasis (IPMI o `/sys/class/hwmon`), y el único equipo de prueba con hardware es una VM, que no tiene ninguno de ellos: no se pudo leer nada. Quedan para cuando haya un equipo físico para medir | —                       |
| **Las placas de red como entidades** (modelo, firmware, número de serie) | el número de serie de la placa solo lo puede leer root, y el agente SNMP no se ejecuta como root | la descripción del puerto trae la dirección PCI |
| **Si el par de HA coincide con este equipo** sobre el mapeo, los forwards y el resultado del self-test | —       | `show cgnat ha` y `show cgnat forward` en la VTY; el self-test habla en la consola en cada arranque |


:::info
El SNMPv3 se configura y el usuario se crea con acceso de solo lectura, pero las pruebas del producto **no** verifican de punta a punta una consulta autenticada por v3. Verifique la suya con el `snmpget` de [Monitoreo y SNMP](/s/wiki-es/doc/monitoreo-y-snmp-zQ9bTfrh8z) antes de depender de ella.

:::

# Cómo saber si salió bien

En Zabbix, los descubrimientos del host encuentran los puertos, los pools y los workers, y los ítems empiezan a recibir valores. Bajar y volver a subir un puerto de prueba hace que `linkDown` y `linkUp` lleguen cada uno a su ítem.

# Ver también

* [Monitoreo y SNMP](/s/wiki-es/doc/monitoreo-y-snmp-zQ9bTfrh8z) — la página que reúne este tema
