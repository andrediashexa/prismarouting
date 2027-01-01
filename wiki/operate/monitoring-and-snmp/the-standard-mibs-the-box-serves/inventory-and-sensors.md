# Inventory and sensors

This page shows how the chassis, the caged ports and the optical modules appear in the ENTITY-MIB and the ENTITY-SENSOR-MIB, and how to read the sensors.


:::info
**In short:** each caged port, the module inside it and the module's diagnostics (DDM) appear as entities and sensors. The index comes from the port's ifIndex and does not change with a reboot. Optical power comes out in watts, as the RFC requires; for dBm, use the Prisma MIB.

:::

# What is served

The box serves the **ENTITY-MIB** (RFC 6933, `.1.3.6.1.2.1.47`) and the **ENTITY-SENSOR-MIB** (RFC 3433, `.1.3.6.1.2.1.99`), which every NMS reads without a template: the chassis, each port that has a cage, the module inside it and the module's **diagnostics (DDM)** as sensors. DDM is the module's own reading of temperature, voltage and light power.

They are the same readings as `prTransceiver` and `show interface transceiver`, decoded by the same code.

# The index of each entity

The index (`entPhysicalIndex`) comes from the **port's ifIndex in the IF-MIB**, which does not change with a reboot or a new card. So a sensor's history in the NMS is not lost either.

| What | `entPhysicalIndex` |
|------|------------------|
| the chassis | 1                |
| the port | ifIndex × 1000   |
| the module in the port | ifIndex × 1000 + 1 |
| module temperature and voltage | \+ 2 and + 3     |
| bias, TX and RX of lane *n* | \+ 10*n* + 1, + 2 and + 3 |

Example, on a port with ifIndex 1: port 1000, module 1001, temperature 1002, voltage 1003, bias 1011, TX 1012 and RX 1013.

The module carries manufacturer, model (*part number*), serial number, revision and manufacturing date (`entPhysicalMfgName`, `entPhysicalModelName`, `entPhysicalSerialNum`, `entPhysicalHardwareRev`, `entPhysicalMfgDate`). `entAliasMappingIdentifier` links each port to its ifIndex.

# The sensor units

The sensors use the RFC's units:

| Sensor | Unit |
|--------|------|
| temperature | hundredths of a degree |
| voltage | tenths of a millivolt |
| bias   | microamperes |
| **optical power** | **watts**, in tenths of a microwatt (the module's own resolution) |

RFC 3433 has no dBm (the `dBm` some NMSs know comes from a Cisco MIB). In dBm, the power remains in `prXcvrLaneRxPower` and `prXcvrLaneTxPower`.

## The module's thresholds

The **module's own thresholds** are in the Prisma MIB, in `prSensorThresholdTable` (`.1.21`), with the same index and the same unit as the sensor. `prSensorLevel` says where the reading is relative to them.

RFC 3433 has no thresholds: it tells the NMS to write its own. This box is read-only, and the thresholds are the ones written in the module.

# What appears and what does not

* **A card that does not read modules does not appear** (virtio, a TAP): there is no cage to show.
* An empty cage appears as a port without a module.
* A module without DDM, or a copper one, appears without sensors.
* When a module is inserted, removed or replaced (another serial number in the same cage), `entLastChangeTime` changes and the box sends the ENTITY-MIB's own `entConfigChange` notification.

# See also

* [The standard MIBs the box serves](/s/wiki-en/doc/the-standard-mibs-the-box-serves-FRNUMYpLH2) — the overview
* [The Prisma MIB: CGNAT, records and the box](/s/wiki-en/doc/the-prisma-mib-cgnat-records-and-the-box-LNyhuhtcwu) — `prTransceiver`, in dBm
