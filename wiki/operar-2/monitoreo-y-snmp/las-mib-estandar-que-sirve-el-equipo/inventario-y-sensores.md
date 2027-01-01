# Inventario y sensores

Esta página muestra cómo aparecen el chasis, los puertos con jaula y los módulos ópticos en la ENTITY-MIB y en la ENTITY-SENSOR-MIB, y cómo leer los sensores.


:::info
**En pocas palabras:** cada puerto con jaula, el módulo dentro de ella y el diagnóstico del módulo (DDM) aparecen como entidades y sensores. El índice viene del ifIndex del puerto y no cambia con un reboot. La potencia óptica sale en vatios, como manda la RFC; en dBm, use la MIB de Prisma.

:::

# Lo que se sirve

El equipo sirve la **ENTITY-MIB** (RFC 6933, `.1.3.6.1.2.1.47`) y la **ENTITY-SENSOR-MIB** (RFC 3433, `.1.3.6.1.2.1.99`), que toda NMS lee sin plantilla: el chasis, cada puerto que tiene jaula, el módulo dentro de ella y el **diagnóstico (DDM)** del módulo como sensores. El DDM es la lectura que hace el propio módulo de temperatura, tensión y potencia de luz.

Son las mismas lecturas de `prTransceiver` y de `show interface transceiver`, decodificadas por el mismo código.

# El índice de cada entidad

El índice (`entPhysicalIndex`) sale del **ifIndex del puerto en la IF-MIB**, que no cambia con un reboot ni con una placa nueva. Así, el historial de un sensor en la NMS tampoco se pierde.

| Qué | `entPhysicalIndex` |
|-----|------------------|
| el chasis | 1                |
| el puerto | ifIndex × 1000   |
| el módulo en el puerto | ifIndex × 1000 + 1 |
| temperatura y tensión del módulo | \+ 2 y + 3       |
| bias, TX y RX del carril *n* | \+ 10*n* + 1, + 2 y + 3 |

Ejemplo, en un puerto de ifIndex 1: puerto 1000, módulo 1001, temperatura 1002, tensión 1003, bias 1011, TX 1012 y RX 1013.

El módulo trae fabricante, modelo (*part number*), número de serie, revisión y fecha de fabricación (`entPhysicalMfgName`, `entPhysicalModelName`, `entPhysicalSerialNum`, `entPhysicalHardwareRev`, `entPhysicalMfgDate`). `entAliasMappingIdentifier` une cada puerto a su ifIndex.

# Las unidades de los sensores

Los sensores usan las unidades de la RFC:

| Sensor | Unidad |
|--------|--------|
| temperatura | centésimas de grado |
| tensión | décimas de milivoltio |
| bias   | microamperios |
| **potencia óptica** | **vatios**, en décimas de microvatio (la resolución del propio módulo) |

La RFC 3433 no tiene dBm (el `dBm` que conocen algunas NMS es de una MIB de Cisco). En dBm, la potencia sigue en `prXcvrLaneRxPower` y `prXcvrLaneTxPower`.

## Los límites del módulo

Los **límites del propio módulo** están en la MIB de Prisma, en `prSensorThresholdTable` (`.1.21`), con el mismo índice y la misma unidad del sensor. `prSensorLevel` dice dónde está la lectura en relación con ellos.

La RFC 3433 no tiene límites: le pide a la NMS que grabe los suyos. Este equipo es de solo lectura, y los límites son los grabados en el módulo.

# Lo que aparece y lo que no aparece

* **Una placa que no lee módulos no aparece** (virtio, una TAP): no hay jaula que mostrar.
* Una jaula vacía aparece como un puerto sin módulo.
* Un módulo sin DDM, o de cobre, aparece sin sensores.
* Cuando un módulo entra, sale o se cambia (otro número de serie en la misma jaula), `entLastChangeTime` cambia y el equipo envía el aviso `entConfigChange` de la propia ENTITY-MIB.

# Ver también

* [Las MIB estándar que sirve el equipo](/s/wiki-es/doc/las-mib-estandar-que-sirve-el-equipo-pZQcWemY1f) — la visión general
* [La MIB de Prisma: el CGNAT, los registros y el equipo](/s/wiki-es/doc/la-mib-de-prisma-el-cgnat-los-registros-y-el-equipo-vYnrFWZFMB) — `prTransceiver`, en dBm
