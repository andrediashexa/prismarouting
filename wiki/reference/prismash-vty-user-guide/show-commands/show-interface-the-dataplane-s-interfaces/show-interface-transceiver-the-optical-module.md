# show interface transceiver: the optical module

This page shows how to read each port's optical module: who made it, how much light arrives and whether any value has crossed its thresholds. Use it when an optical link has errors, drops on its own or does not come up.


:::info
**In short:** `show interface <name> transceiver` reads the module (SFP, SFP+, QSFP). With **DDM** (the diagnostics the module stores), it shows temperature, voltage, laser bias current and TX and RX power, next to the thresholds **that the module itself stores**, and says whether any was crossed. It is the same reading the switch at the other end gives.

:::

# The commands

```
show interface transceiver
show interface <name> transceiver
```

The first shows all ports; the second, just one. It is the same reading that `display transceiver ... verbose` on the switch at the other end gives, and it is the one you compare it with.

# Example

```
prisma> show interface enp1s0 transceiver
  enp1s0: SFP/SFP+/SFP28, LC connector, 1310 nm
    vendor      Rei do SFP (OUI 00:90:65)
    part        RSMPP8510GL-03D  revision 2.1
    serial      FP23H150378  date 2023-08-15
    read from   the dataplane, through DPDK (0000:01:00.0)
    ddm         internally calibrated; rx power is an average

                     value  hi alarm   hi warn   lo warn  lo alarm  state
    temp (C)         36.50     75.00     70.00      0.00     -5.00  ok
    voltage (V)      3.300     3.600     3.500     3.100     3.000  ok
    bias (mA)        7.500    15.000    12.000     2.000     1.000  ok
    tx power (mW)   0.6166    1.5849    1.2589    0.1514    0.1202  ok
    tx power (dBm)   -2.10      2.00      1.00     -8.20     -9.20  ok
    rx power (mW)   0.0126    1.0000    0.7943    0.0158    0.0100  low warn
    rx power (dBm)  -19.00      0.00     -1.00    -18.01    -20.00  low warn
```

In this example, everything is `ok` except the RX power: −19.00 dBm is below the module's low warning (−18.01 dBm). Too little light is arriving.

# How to read it

## The header

| Line | What it means |
|------|---------------|
| First line | The module type, the connector and the wavelength |
| `vendor`, `part`, `serial` | Who made it, the model, the revision, the serial number and the date |
| `read from` | **Where** the bytes came from (below) |
| `ddm` | How the diagnostics are calibrated and whether RX is an average |

`read from`: on a dataplane card, the reading goes through DPDK itself, without taking the card out of the dataplane and without stopping forwarding. On a Linux card (the management one, a *hot* card in AF_XDP, an af_packet port), it goes through the host, the way `ethtool -m` reads it.

## The value table

| Line | What it measures |
|------|------------------|
| `temp (C)` | The module temperature |
| `voltage (V)` | The supply voltage |
| `bias (mA)` | The laser current |
| `tx power` | The light the module sends, in mW and in dBm |
| `rx power` | The light arriving, in mW and in dBm |

* **Power comes in mW and in dBm**, with the thresholds in both units. A receiver that reads 0 mW has no dBm: the line says `-inf`, and the state `no light`. It means no light arriving, not a low level.
* **The state** is where the value stands against the module's thresholds: `ok`, `high warn`, `low warn`, `high alarm`, `low alarm`. Being **exactly** at the threshold is not crossing it, as the module itself marks it.
* A module that stores no thresholds (all zero) shows `-` in the columns and no state, not "everything in alarm".
* **A QSFP** shows the four lanes: `bias1` to `bias4`, `tx1` to `tx4`, `rx1` to `rx4`.
* **No DDM, copper cable, empty cage:** each says what it is, in one line, instead of a table of zeros.
* **External calibration** (SFF-8472) is applied: the module stores the converter's raw count and the constants, and the screen shows the already calibrated value.

# When the reading does not happen

| Message | Meaning |
|---------|---------|
| `the card's driver cannot read a module` | A driver without access to the module (virtio, for example) |
| `no module answered` | An empty cage, or a module that does not answer |
| `unavailable` | A dataplane that is not the build the box was made for; the box does not try |

# The cost of the reading

* The module is read over I2C, and on the 82599 (X520) each byte is a sub-millisecond transaction.
* The box reads the identity and thresholds once a minute and, the rest of the time, only the 24 bytes of the readings.
* Two requests less than 2 seconds apart (the screen and SNMP, for example) cost a single reading.
* The reading runs on the main thread **without stopping the workers**: on a box with workers, forwarding does not feel it. On a box without workers, the main thread is the one that forwards, and each reading occupies it for a few milliseconds.

# The notes in `show interface`

Two notes appear below the `show interface` list when they apply. They are notes, not errors: the port forwards, and the note says where to look.

```
  enp1s0: rx power -19.00 dBm, below its low warning (-18.01 dBm)
    'show interface enp1s0 transceiver' has the module's levels
  enp1s0: 0.58% of received frames failed their CRC (60,674 of 10,460,674)
    since the counters started: look at the fibre, the connectors and the
    modules at both ends; 'show interface enp1s0 transceiver' has this end's
```

| Note | When it appears |
|------|-----------------|
| `rx power ... below its low warning` | A module's RX power has crossed one of its warnings |
| `... failed their CRC` | A port's CRC errors exceed **0.01%** of the frames received since the counters started, and are at least ten (so that a link that picked up half a dozen when coming up does not say so forever) |

**Why 0.01% is already a problem.** Clean optics and fiber count no errors at all: the specified error rate of a 10G link is 1 bit in 10¹², a few frames a day. A rate of that size is fiber, connector or module. The port that prompted this note was counting 0.58%: 58 times above.

# See also

* [show interface: the dataplane's interfaces](/s/wiki-en/doc/show-interface-the-dataplanes-interfaces-bv2Q4byh0N) — the overview
* [show log: what happened on the box](/s/wiki-en/doc/show-log-what-happened-on-the-box-zpcJagMlJX) — the `transceiver` type logs swapped modules and RX beyond the threshold
