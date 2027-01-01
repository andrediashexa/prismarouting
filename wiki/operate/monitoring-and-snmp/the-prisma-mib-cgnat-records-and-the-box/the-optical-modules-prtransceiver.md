# The optical modules: prTransceiver

This page describes `prTransceiver`, the part of the Prisma MIB with each port's optical module, in dBm, the same unit the switch on the other side shows.


:::info
**In short:** since 0.151.15. One table per module and one per optical lane, indexed by the port's ifIndex. No light shows as `-4000` (-40.00 dBm). Up to 0.155.2, a GET on these tables did not answer; upgrade to 0.155.3 or newer.

:::

# What is served

`prTransceiver` carries each port's module, what `show interface transceiver` shows, decoded by the same code. There are two tables, under the **port's ifIndex in the IF-MIB**:

* one per module;
* one per optical lane (one on an SFP, four on a QSFP).

| Object | What it returns |
|--------|-----------------|
| `prXcvrStatus` | `ddm` (module with diagnostics), `noDdm`, `copper`, `absent` (empty cage) or `unreadable` (the driver does not read modules) |
| `prXcvrVendor`, `prXcvrPartNumber`, `prXcvrSerialNumber`, `prXcvrWavelength` | the identity. A new serial number is a replaced module |
| `prXcvrTemperature`, `prXcvrVoltage` | in hundredths of a degree and in millivolts, with the module's four thresholds alongside |
| `prXcvrState` | the worst level of any of the module's readings: `normal`, `warning`, `alarm`, or `unknown` when it does not store thresholds |
| `prXcvrLaneRxPower`, `prXcvrLaneTxPower` | in hundredths of a dBm, with the thresholds alongside and the level of each (`prXcvrLaneRxLevel`). **No light (0 mW) is -4000**, or -40.00 dBm |
| `prXcvrLaneBias` | the laser current, in microamperes |

A value the module does not provide, and the thresholds of a module that has none, **do not appear**. They do not appear as zero.

The same modules are also in the ENTITY-MIB and the ENTITY-SENSOR-MIB (see [Inventory and sensors](/s/wiki-en/doc/inventory-and-sensors-oMv9RQ5GHU)). This table stays in dBm, and it is where the Zabbix template's optical alarms are.

# Older versions: GET did not answer


:::warning
Up to version 0.155.2, an `snmpget` of this table and of `prSensorThresholdTable` answered *No Such Instance*, although `snmpwalk` worked. Zabbix queries with GET, so the template's optical items had no value. From 0.155.3 on, both answer GET; the upgrade adjusts `snmpd.conf` and restarts snmpd on its own.

:::

# Next step

[PPPoE and the shaper: prBng](/s/wiki-en/doc/pppoe-and-the-shaper-prbng-Qhn2jstkfm)
