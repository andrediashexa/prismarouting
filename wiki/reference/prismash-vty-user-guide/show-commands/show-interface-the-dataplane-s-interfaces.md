# show interface: the dataplane's interfaces

Everything `show interface` shows for each dataplane port, and how to read it. This page is part of [show commands](/s/wiki/doc/show-commands-3WvebaLZkm).

## `show interface` — those of the dataplane

```
prisma> show interface
  Interface                  State  MTU    Address             Linux
  enp1s0                     up     9000   203.0.113.1/24      tap0 enp1s0
  enp2s0                     up     1500   -                   -

  2 interface(s) on the dataplane can forward
```

It answers from the **dataplane**, with state, MTU, addresses and the `linux_cp` pair. The latter because it is the name FRR and `ip` use, and whoever moves between the two tools needs both side by side.

**The card shows up with the name Linux gave it.** The box claims the cards on its own and names each one, in the dataplane, with the name it had in Linux: `enp1s0` remains `enp1s0`, and that is how it shows up here, at the prompt and in routing. A card with an `interface` block enters Linux with that same name, and that is what the **Linux** column shows, next to the internal `tap` the pair uses - `linux-name` is only needed to choose a different one. A port whose name has slashes is a card no one named; routing refuses names longer than 16 characters, and `commit` says so before trying.


:::warning
This command used to be passed to `vtysh`, which sees only what `linux_cp` mirrored. On a box with a `GigabitEthernet0/12/0` configured, the answer was `lo` — the list without the interfaces that carry the traffic.

It is the same trap as `show ip route`: the question answered from the wrong side.

:::

**The list is of what you configured**: cards, VLAN sub-interfaces and loopbacks. `local0` does not appear — it is VPP's null interface and configures nothing — and neither does the `linux_cp` pair's `tap`: it is created and destroyed by this product, and its name is already in the **Linux** column of the interface it belongs to.

Both appeared up to 0.103.0, on the argument that hiding what the dataplane reports would be the command deciding what you can see. The argument holds for interfaces the box has; it does not hold for a VPP artifact or for half of a pair — and the price of keeping them was a wrong count of the number of cards, each counted twice, once as itself and once as its `tap`. The half of the argument that was about diagnosis still stands: a `tap` **named explicitly** still answers, so `show interface tap4096` shows what exists on a box with a broken pair.

**The number at the end of the list** is that of interfaces that forward, which is the number to compare with the cards you installed.

FRR's view remains in `show ip interface`.

### `show interface terse` — administrative and link, separated

One line per interface, with **two** state columns:

```
prisma> show interface terse
  Interface                  Admin  Link   Proto  Local
  enp1s0                     up     up     inet   203.0.113.1/24
  enp2s0                     up     down   -      -

  2 interface(s) on the dataplane can forward
  enp2s0: configured up, link down - that is the wire or the far end, not this configuration
```

| `Admin` | `Link` | What it is |
|-------|------|------------|
| `up`  | `up` | normal     |
| `up`  | `down` | **it is the cable, the transceiver or the other side** — the configuration is up |
| `down` | `down` | someone typed `shutdown` |

There are two columns because there are two facts, and the difference between them is the fault. A single "state" column does not distinguish *someone applied* `shutdown` from *the fiber was cut* — and this is precisely the listing that gets opened when something is wrong. That is why the box also names, at the end, the interfaces configured up whose link is down: it is the table's conclusion, stated without needing to be looked for.

A sub-interface is not hardware and the dataplane reports no link for it. Its link is **the parent's**, and that is what the column shows — an ISP's subscriber ports are all sub-interfaces, and an empty column precisely on them would be useless.

One address per line: an interface with IPv4 and IPv6 appears on two lines, with `inet` and `inet6` in the `Proto` column and the name written only once.

### `show interface description` — what each port is for

```
prisma> show interface description
  Interface                  Admin  Link   Description
  enp1s0                     up     up     ASSINANTES PON-3
  enp2s0                     up     down   TRANSITO Vivo AS26599

  2 of 2 interface(s) described
```

The description is stored as the **interface's tag in the dataplane itself**, spaces and all: it survives a VTY restart and says the same thing to whoever queries the dataplane by another path. It is written with `description <text>` inside `interface <name>`.

The column comes next to `Admin` and `Link` on purpose: the question *"what is this port?"* almost never comes alone — it comes together with *"and is it working?"*.

### `show interface utilization` — how much is passing now

```
show interface utilization [<name>] [interval <seconds>] [count <n>]
```

`show interface` shows a **counter**, which is a total since boot. Nobody wants the total: they want to know whether the link is full **now**. That takes two readings and dividing by the time between them — so this command **takes time**, and says how long before starting:

```
prisma> show interface utilization
  sampling every 2s, 5 time(s) - 10s in total; Ctrl-C stops early

  Interface                             rx            tx  rx history tx history
  enp1s0                       8.40 Mbit/s   3.10 Mbit/s  ▁▁▁▂▁      ▁▁▁▁▁
  enp2s0                     675.56 Mbit/s   1.24 Gbit/s  ▃▄▄▅▄      ▆▇▇█▇

  bars are each interface's share of its own line rate
    enp1s0                     0.8% of 1.00 Gbit/s
    enp2s0                    12.4% of 10.00 Gbit/s
```

| Argument | Effect |
|----------|--------|
| `<name>` | only the interfaces whose name starts like this |
| `interval <seconds>` | time between samples; default 2, between 0.1 and 60 |
| `count <n>` | how many samples; default 5, between 1 and 120 |

What is worth knowing to read the chart:

* **The rate is in bit/s**, in the multiple an operator would say the number in.
* **Elapsed time is measured, not assumed.** On a loaded box — the only one where the question matters — two seconds of waiting are not two seconds, and a rate calculated from the nominal interval would be wrong exactly there.
* **When the dataplane reports the link speed**, the bar is that interface's share of its own line rate, and the percentage is real.
* **When it does not** — a virtual interface, for example — the bar is scaled to the largest sample of that run, and the box **says so** instead of presenting a percentage of a capacity it does not know.
* Traffic that would round to nothing is drawn at the lowest level, not on the baseline: *a trickle of traffic* and *silence* are different answers.
* `Ctrl-C` ends before the end and the chart comes out with what has already been sampled. Interrupted before the second reading, there is no rate to show, and the box says so instead of printing zeros.
* Packets dropped during sampling, and a counter that went backwards because someone cleared the interfaces in the middle, are reported at the end.

### `monitor interface` — the same, live

```
monitor interface [<name>...] [interval <seconds>]
```

`show interface utilization` answers for a few seconds and ends. `monitor interface` is the screen that **stays**: redrawn in place at each sample until `q` or `Ctrl-C`, with one chart per interface for each direction. This is the screen of a port receiving an 800 kbit/s flow:

```
monitor interface   every 1s   page 1/1   q quit  l scale  n/p page    07:17:26
pg0   scale 1.00 Mbit/s, auto
  1.00 Mbit/s┤                                      ▂ ▂▂ rx 822.98 kbit/s
             │                                      █▄██    1029 pps
             │                                      ████
            0┤                                      ████ errors 0
  1.00 Mbit/s┤                                           tx 0 bit/s
             │                                              0 pps
             │
            0┤                                      ···· drops 0
```

| Key | Effect |
|-----|--------|
| `q` or `Ctrl-C` | exits, and returns the terminal exactly as it was |
| `l` | switches the scale of all charts between their own and the line rate |
| `n`, space, right or down arrow, Page Down | next page |
| `p`, `b`, left or up arrow, Page Up | previous page |

| Argument | Effect |
|----------|--------|
| `<name>` | that interface; a word that is not the name of any interface applies to all that start like this. Without a name, all except `local0` |
| `interval <seconds>` | time between samples; default 1, between 0.5 and 60 |

What is worth knowing to read the screen:

* **The scale is always written.** By default each interface uses its own, rounded to 1, 2 or 5 times a power of ten — so a 10 Mbit/s trickle on a 10G port shows up. With `l` the chart becomes the share of the line rate, and the title says, for example, `line rate 10.00 Gbit/s: rx 12.4% tx 0.1%`. An interface whose speed the dataplane does not report says `no line rate known` and stays on its own scale.
* **Next to each chart**: the most recent rate in bit/s and in packets per second, and the errors and drops summed over the samples on screen. Before the second reading there is no rate, and the column says `--` — never 0.
* **The window moves**: as many samples as the terminal is wide, the newest on the right. Interfaces that do not fit in the height go to the following pages, they are never cut off. It fits on an 80-column serial console, and on a console that answers in ASCII the chart is drawn in ASCII.
* **Same sampling as** `**show interface utilization**`, so the two do not disagree on a rate. If the dataplane stops responding the screen does not close: the chart holds the last sample and the bottom line says since when.
* **It is not for scripts.** In `prismash -c`, in a pipe or in a file the command refuses and points to `show interface utilization`, without writing any control sequence.
* **The cost was measured before the 1-second default**: with 201 interfaces and traffic, each reading took 4 ms and occupied 2.2 ms of the VPP main thread — less than 1% of a core at one reading per second.

### `show interface transceiver` — each port's optical module

```
show interface transceiver
show interface <name> transceiver
```

The module that is in the port's cage (SFP, SFP+, QSFP): who made it, what it is, and — when it has diagnostics (DDM) — the temperature, voltage, laser bias current and TX and RX power, each next to the alarm and warning thresholds **that the module itself stores** and saying whether it has crossed any. It is the same reading that `display transceiver ... verbose` on the switch at the other end gives, and it is the one you compare it with:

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

* **Power comes in mW and in dBm**, with the thresholds in both units. A receiver that reads 0 mW has no dBm: the line says `-inf` and the state `no light` — no light arriving, not a low level.
* **The state** is where the value stands against the module's thresholds: `ok`, `high warn`, `low warn`, `high alarm`, `low alarm`. Being **exactly** at the threshold is not crossing it, as the module itself marks it. A module that stores no thresholds (all zero) shows `-` in the columns and no state — not "everything in alarm".
* **A QSFP** shows the four lanes: `bias1` to `bias4`, `tx1` to `tx4`, `rx1` to `rx4`.
* **No DDM, copper cable, empty cage**: each says what it is, in one line, instead of a table of zeros.
* **External calibration** (SFF-8472) is applied: the module stores the converter's raw count and the constants, and the screen shows the already calibrated value.
* `read from` says **where** the bytes came from. On a dataplane card, through DPDK itself, without taking the card out of the dataplane and without stopping forwarding; on a Linux card — the management one, a *hot* card in AF_XDP, an af_packet port —, through the host, the way `ethtool -m` reads it.

**The cost of the reading.** The module is read over I2C, and on the 82599 (X520) each byte is a sub-millisecond transaction. The box reads the identity and thresholds once a minute and, the rest of the time, only the 24 bytes of the readings; two requests less than 2 seconds apart (the screen and SNMP, for example) cost a single reading. The reading runs on the main thread **without stopping the workers**: on a box with workers, forwarding does not feel it. On a box without workers, the main thread is the one that forwards, and each reading occupies it for a few milliseconds.

**When the reading does not happen.** `the card's driver cannot read a module` is a driver without access to the module (virtio, for example). `no module answered` is an empty cage — or a module that does not answer. A dataplane that is not the build the box was made for says `unavailable` and does not try.

**In** `**show interface**`, two notes appear below the list when they apply — notes, not errors: the port forwards, and the note says where to look.

```
  enp1s0: rx power -19.00 dBm, below its low warning (-18.01 dBm)
    'show interface enp1s0 transceiver' has the module's levels
  enp1s0: 0.58% of received frames failed their CRC (60,674 of 10,460,674)
    since the counters started: look at the fibre, the connectors and the
    modules at both ends; 'show interface enp1s0 transceiver' has this end's
```

The first, when a module's RX power has crossed one of its warnings. The second, when a port's CRC errors exceed **0.01%** of the frames received since the counters started (and are at least ten, so that a link that picked up half a dozen when coming up does not say so forever). Clean optics and fiber count no errors at all — the specified error rate of a 10G link is 1 bit in 10¹², a few frames a day —, so a rate of that size is fiber, connector or module. The port that prompted this was counting 0.58%: 58 times above.

# See also

* [show commands](/s/wiki/doc/show-commands-3WvebaLZkm) — the page that brings this subject together
