# El equipo, los puertos y las direcciones

Esta página muestra lo que traen las MIB estándar sobre el propio equipo (nombre, procesador, memoria, discos), los puertos del dataplane y las direcciones de las interfaces.


:::info
**En pocas palabras:** la IF-MIB muestra los puertos **del dataplane**, los que llevan a los suscriptores, y cada puerto mantiene el mismo `ifIndex` después de un reinicio. Alerte sobre el disco del log de retención con `dskErrorFlag`.

:::

# El equipo, el procesador, la memoria y los discos

A partir de la versión 0.141.3, la NMS también lee lo que el net-snmp del propio equipo ya sabe responder. Antes, esto quedaba fuera de la vista, y una consulta al equipo no traía ni siquiera su nombre.

| Grupo | OID | Qué trae |
|-------|-----|----------|
| sistema (SNMPv2-MIB) | `.1.3.6.1.2.1.1` | `sysDescr` con el producto y la versión instalada, `sysUpTime`, `sysName` |
| HOST-RESOURCES-MIB | `.1.3.6.1.2.1.25` | procesadores, memoria y almacenamiento, procesos en ejecución |
| UCD-SNMP-MIB | `.1.3.6.1.4.1.2021` | carga, memoria, y la tabla de discos (`dskTable`) |

La tabla de discos ya viene con dos límites:

* la raíz, que avisa con menos del 10% libre;
* **el sistema de archivos del log de retención** (`/var/log/prisma-routing`), que avisa con menos del 15% libre.

El segundo es el que importa: un disco lleno ahí es el log que guarda un año de registros de conexión dejando de grabar. En la NMS, alerte cuando `dskErrorFlag` (`.1.3.6.1.4.1.2021.9.1.100`) sea igual a 1.

Un núcleo de worker aparece siempre con una carga del 100%: no duerme, se queda consultando la placa. La carga real del dataplane no es esa; entra en una próxima etapa del SNMP.

# Los puertos del dataplane, por la IF-MIB

A partir de la versión 0.141.5, la `ifTable` y la `ifXTable` del equipo son los puertos **del dataplane** (los que llevan a los suscriptores), y no los que ve Linux. Antes, la NMS que recorría la IF-MIB veía solo `lo` y la placa de gestión.

| Objeto | Qué trae |
|--------|----------|
| `ifName`, `ifDescr` | el nombre del puerto, el mismo de la VTY |
| `ifAlias` | la `description` configurada en la VTY |
| `ifHighSpeed`, `ifSpeed` | la velocidad del enlace, como la informa `show hardware-interfaces` |
| `ifAdminStatus`, `ifOperStatus` | activado en la configuración, y con enlace |
| `ifHCInOctets`, `ifHCOutOctets` y los de paquetes | los contadores de 64 bits, sumando todos los threads del dataplane |

* **Entran:** todos los puertos del dataplane, incluidas las subinterfaces, y las placas físicas que siguen con Linux, como la de gestión.
* **Quedan afuera:** las internas, `local0` y las `tap` que conectan el dataplane con el enrutamiento.

El `ifIndex` de cada puerto se guarda por nombre, así que un puerto **mantiene la misma fila** cuando el dataplane se reinicia. La NMS no mezcla el historial de un puerto con el de otro.

# Las direcciones de las interfaces: IP-MIB

A partir de la versión 0.145.1, las tablas de direcciones de la **IP-MIB** (`ipAddrTable`, `ipAddressTable` e `ipAddressPrefixTable`) listan las direcciones de las interfaces del dataplane, IPv4 e IPv6, **con el mismo ifIndex de la IF-MIB**. Por ese vínculo la NMS (Zabbix, por ejemplo) descubre qué dirección está en qué interfaz. Antes, veía las direcciones de las interfaces espejo de Linux, con una numeración que no coincidía con ningún puerto de la IF-MIB.

* `ipForwarding` e `ipv6IpForwarding` responden 1 (*forwarding*): el equipo es un router.
* Las direcciones link-local IPv6 quedan afuera.

# Próximo paso

[Enrutamiento: BGP, OSPF e IS-IS](/s/wiki-es/doc/enrutamiento-bgp-ospf-e-is-is-QyH4caCzLS)
