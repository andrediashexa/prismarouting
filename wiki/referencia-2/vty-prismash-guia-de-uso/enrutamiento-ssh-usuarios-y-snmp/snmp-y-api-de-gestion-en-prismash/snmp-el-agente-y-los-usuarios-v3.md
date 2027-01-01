# SNMP: el agente y los usuarios v3

Esta página lista los comandos del agente SNMP del equipo, los valores por defecto y cómo crear usuarios SNMPv3. Es para quien va a poner el equipo en el NMS.


:::info
**En pocas palabras:** el agente es **de solo lectura por diseño**. Por defecto está desactivado y escucha solo en `127.0.0.1`. Actívelo con `snmp enabled yes`, dele un `listen-address` que el NMS alcance y una comunidad v2c o un usuario v3.

:::

# Ejemplo

```
configure
 snmp enabled yes|no
 snmp listen-address <dirección> [<dirección> ...]
 snmp port <1-65535>
 snmp enterprise-number <1-4294967295>
 snmp community <string>
 snmp trap-host <dirección> community <string> [inform]
 no snmp enabled|listen-address|port|enterprise-number
 no snmp community <string>
 no snmp trap-host <dirección>
```

Para responder en IPv4 e IPv6 al mismo tiempo, liste las dos direcciones en la misma línea, separadas por espacio:

```
snmp listen-address 192.0.2.166 2001:db8:1000:6::166
```

El `api listen-address` acepta la lista de la misma forma.

# Los comandos y los valores por defecto

| Comando | Qué define | Por defecto |
|---------|------------|-------------|
| `snmp enabled` | si el agente corre o no | `no`        |
| `snmp listen-address` | una o más direcciones de escucha, IPv4 e IPv6 | `127.0.0.1` |
| `snmp port` | puerto UDP | `161`       |
| `snmp enterprise-number` | el número bajo el cual se sirve la MIB de Prisma; `no snmp enterprise-number` vuelve al del producto | `67033`, el número de Prisma en la IANA |
| `snmp community` | una comunidad SNMPv2c, de solo lectura; puede haber más de una | ninguna     |
| `snmp trap-host` | adónde enviar las notificaciones: la dirección, la comunidad y, con `inform`, notificación confirmada en lugar de trap; una por dirección, y escribir la misma dirección otra vez la sustituye | ninguno     |

`no snmp <ajuste>` devuelve el ajuste al valor por defecto de la tabla.

* Con el valor por defecto `127.0.0.1`, el agente solo responde desde dentro del equipo. Para que el NMS lo alcance, `listen-address` tiene que ser una dirección que él alcance.
* Escuchar en `0.0.0.0` o `::` no es el camino: abriría el servicio también en las interfaces del dataplane, incluidas las públicas.
* El agente responde **SNMPv2c y SNMPv3**, nunca v1. Una comunidad solo vale en v2c, que es la versión con los contadores de 64 bits que usan las interfaces y la MIB del producto.
* **Activar el agente sin comunidad y sin usuario v3 se rechaza**: sería un agente que nadie puede consultar.
* La comunidad y las contraseñas de los usuarios v3 aparecen como `<set, not shown>` en `show configuration`.
* No existe un camino de escritura que deshabilitar: el agente solo lee.


:::info
La MIB de Prisma se sirve bajo el número del producto en la IANA, **67033**, sin nada que configurar (desde la 0.149.13). `snmp enterprise-number <número>` la sirve bajo el número de su organización; vea [Monitoreo y SNMP](/s/wiki-es/doc/monitoreo-y-snmp-zQ9bTfrh8z).

:::

# Usuarios SNMPv3

El SNMPv3 usa usuario y contraseña, con autenticación y cifrado, en lugar de comunidad.

```
configure
 snmp-user <nombre>
  auth <sha|md5> <passphrase>
  priv <aes|des> <passphrase>
  exit
```

| Comando (en `snmp-user <nombre>`) | Qué define |
|---------------------------------|------------|
| `auth <sha\|md5> <passphrase>`  | la autenticación del usuario |
| `priv <aes\|des> <passphrase>`  | la privacidad (cifrado) del usuario |

El agente solo atiende a un usuario v3 con autenticación **y** privacidad: configure los dos, `auth` y `priv`.

# Archivos para el NMS

El equipo entrega sus propios archivos:

| Comando | Qué imprime |
|---------|-------------|
| `show snmp mib` | la PRISMA-ROUTING-MIB ya bajo el número de empresa del equipo, para cargar en el NMS |
| `show snmp zabbix-template` | un template de Zabbix 7.0 con el mismo número, para importar: los ítems, los disparadores y un ítem por cada notificación que envía el equipo |

# Cómo saber si salió bien

Desde el NMS, consulte el equipo por la dirección del `listen-address`, con la comunidad (v2c) o el usuario (v3) que usted configuró.

# Próximo paso

* [Política de enrutamiento: qué verifica la VTY](/s/wiki-es/doc/politica-de-enrutamiento-que-verifica-la-vty-fyxP9Hx1go)
