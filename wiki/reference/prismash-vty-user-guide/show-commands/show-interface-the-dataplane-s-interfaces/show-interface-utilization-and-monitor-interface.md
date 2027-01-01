# show interface utilization and monitor interface

This page shows how to find out how much is passing on a port **now**, in a sample of a few seconds or live. Use it when the question is "is the link full?".


:::info
**In short:** `show interface` shows counters, which are totals since boot. `show interface utilization` takes several readings, divides by the time and shows the rate in bit/s, with a small chart. `monitor interface` does the same live, redrawn every second until `q`.

:::

# `show interface utilization`: how much is passing now

```
show interface utilization [<name>] [interval <seconds>] [count <n>]
```

To know the rate, you need two readings and a division by the time between them. That is why this command **takes time**, and it says how long before it starts:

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
| `<name>` | Only the interfaces whose name starts like this |
| `interval <seconds>` | Time between samples; default 2, between 0.1 and 60 |
| `count <n>` | How many samples; default 5, between 1 and 120 |

## How to read it

| Part | What it means |
|------|---------------|
| `rx`, `tx` | The received and sent rate, in bit/s, in the multiple an operator would say the number in |
| `rx history`, `tx history` | One bar per sample |
| `bars are each interface's share of its own line rate` | The bars are the share of the line rate, and the percentage below is real |

* **Elapsed time is measured, not assumed.** On a loaded box (the only one where the question matters), two seconds of waiting are not two seconds, and a rate calculated from the nominal interval would be wrong exactly there.
* **When the dataplane reports the link speed**, the bar is that interface's share of its own line rate, and the percentage is real.
* **When it does not** (a virtual interface, for example), the bar is scaled to the largest sample of that run, and the box **says so**, instead of showing a percentage of a capacity it does not know.
* Traffic that would round to nothing is drawn at the lowest level, not on the baseline: *a trickle of traffic* and *silence* are different answers.
* `Ctrl-C` stops before the end, and the chart comes out with what was already sampled. If you stop it before the second reading, there is no rate to show, and the box says so instead of printing zeros.
* Packets dropped during sampling, and a counter that went backwards because someone cleared the interfaces in the middle, are reported at the end.

# `monitor interface`: the same, live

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

| Argument | Effect |
|----------|--------|
| `<name>` | That interface. A word that is not the name of any interface applies to all that start like this. Without a name, all except `local0` |
| `interval <seconds>` | Time between samples; default 1, between 0.5 and 60 |

| Key | Effect |
|-----|--------|
| `q` or `Ctrl-C` | Exits, and returns the terminal exactly as it was |
| `l` | Switches the scale of all charts between their own and the line rate |
| `n`, space, right or down arrow, Page Down | Next page |
| `p`, `b`, left or up arrow, Page Up | Previous page |

## How to read the screen

* **The scale is always written.** By default each interface uses its own, rounded to 1, 2 or 5 times a power of ten. That way a 10 Mbit/s trickle on a 10G port shows up.
* With `l`, the chart becomes the share of the line rate, and the title says, for example, `line rate 10.00 Gbit/s: rx 12.4% tx 0.1%`. An interface whose speed the dataplane does not report says `no line rate known` and stays on its own scale.
* **Next to each chart:** the most recent rate in bit/s and in packets per second, and the errors and drops summed over the samples on screen. Before the second reading there is no rate, and the column says `--`, never 0.
* **The window moves:** as many samples as the terminal is wide, the newest on the right. Interfaces that do not fit in the height go to the following pages; they are never cut off.
* It fits on an 80-column serial console, and on a console that answers in ASCII the chart is drawn in ASCII.
* **Same sampling as** `show interface utilization`, so the two do not disagree on a rate.
* If the dataplane stops responding, the screen does not close: the chart holds the last sample, and the bottom line says since when.

**To go further:** when `errors` or `drops` grow, `show interface drops` says what the drops are made of (many are expected on a box in service), and `show interface <name> transceiver` shows the optics.

## Limits

* **It is not for scripts.** In `prismash -c`, in a pipe or in a file, the command refuses and points to `show interface utilization`, without writing any control sequence.
* **The cost was measured before choosing the 1-second default:** with 201 interfaces and traffic, each reading took 4 ms and occupied 2.2 ms of the VPP main thread, less than 1% of a core at one reading per second.

# See also

* [show interface: the dataplane's interfaces](/s/wiki-en/doc/show-interface-the-dataplanes-interfaces-bv2Q4byh0N) — the overview
* [show interface drops: why the interface dropped](/s/wiki-en/doc/show-interface-drops-why-the-interface-dropped-xdADd0uYrZ)
