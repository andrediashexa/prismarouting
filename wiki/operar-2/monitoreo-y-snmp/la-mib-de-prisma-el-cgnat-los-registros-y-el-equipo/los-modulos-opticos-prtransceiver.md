# Los módulos ópticos: prTransceiver

Esta página describe `prTransceiver`, la parte de la MIB de Prisma con el módulo óptico de cada puerto, en dBm, la misma unidad que muestra el switch del otro lado.


:::info
**En pocas palabras:** desde la 0.151.15. Una tabla por módulo y una por carril óptico, indexadas por el ifIndex del puerto. Sin luz aparece como `-4000` (-40,00 dBm). Hasta la 0.155.2, el GET de estas tablas no respondía; actualice a la 0.155.3 o más nueva.

:::

# Lo que se sirve

`prTransceiver` trae el módulo de cada puerto, lo que muestra `show interface transceiver`, decodificado por el mismo código. Son dos tablas, bajo el **ifIndex del puerto en la IF-MIB**:

* una por módulo;
* una por carril óptico (uno en un SFP, cuatro en un QSFP).

| Objeto | Qué trae |
|--------|----------|
| `prXcvrStatus` | `ddm` (módulo con diagnóstico), `noDdm`, `copper`, `absent` (jaula vacía) o `unreadable` (el driver no lee el módulo) |
| `prXcvrVendor`, `prXcvrPartNumber`, `prXcvrSerialNumber`, `prXcvrWavelength` | la identidad. Un número de serie nuevo es un módulo cambiado |
| `prXcvrTemperature`, `prXcvrVoltage` | en centésimas de grado y en milivoltios, con los cuatro límites del módulo al lado |
| `prXcvrState` | el peor nivel de cualquier lectura del módulo: `normal`, `warning`, `alarm`, o `unknown` cuando no graba límites |
| `prXcvrLaneRxPower`, `prXcvrLaneTxPower` | en centésimas de dBm, con los límites al lado y el nivel de cada una (`prXcvrLaneRxLevel`). **Sin luz (0 mW) es -4000**, o -40,00 dBm |
| `prXcvrLaneBias` | la corriente del láser, en microamperios |

Un valor que el módulo no da, y los límites de quien no tiene límites, **no aparecen**. No aparecen en cero.

Los mismos módulos también están en la ENTITY-MIB y en la ENTITY-SENSOR-MIB (vea [Inventario y sensores](/s/wiki-es/doc/inventario-y-sensores-nsyecUoiXQ)). Esta tabla está en dBm, y es en ella donde están las alarmas ópticas de la plantilla de Zabbix.

# Versiones antiguas: el GET no respondía


:::warning
Hasta la versión 0.155.2, un `snmpget` de esta tabla y de `prSensorThresholdTable` respondía *No Such Instance*, aunque el `snmpwalk` funcionaba. Zabbix consulta con GET, así que los ítems ópticos de la plantilla quedaban sin valor. A partir de la 0.155.3, las dos responden al GET; la actualización ajusta el `snmpd.conf` y reinicia el snmpd sola.

:::

# Próximo paso

[PPPoE y el shaper: prBng](/s/wiki-es/doc/pppoe-y-el-shaper-prbng-htTadMocru)
