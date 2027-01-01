# Interface: how to check

This page shows how to check an interface after you configure it, and how to read the report the box returns. It is the first place to look when a port does not pass traffic.


:::info
**In short:** `show interface` lists all interfaces in a table. `show interface <name>` gives the report of just one, with the counters, which is where a port that is up but dropping packets shows up.

:::

# The report of an interface

`show interface` lists all of them. When you name one, the answer changes from a table to a report:

```
prisma> show interface enp3s0
  enp3s0
    state       up
    mtu         9000
    addresses   200.150.0.1/24
    linux       vppwan0
    vrf         0 (default)
    mac         02:fe:c1:ed:07:aa
    urpf        off
    cgnat       not attached
    counters
      rx bytes                     120
      punt                           2
```

| Line | What it means |
|------|---------------|
| `state` | Whether the interface is up (`up`) or not |
| `mtu` | The maximum packet size in effect |
| `addresses` | The interface addresses |
| `linux` | The name of the pair through which routing sees the port |
| `vrf` | The routing table; `0 (default)` is the main one |
| `mac` | The interface MAC |
| `urpf` | The source filter in effect |
| `cgnat` | The CGNAT side; `not attached` means the port is not in the CGNAT |
| `counters` | The port's traffic counters |

**The counters are the reason the report exists.** "Up" and "up and dropping four percent of what arrives" look identical in a table, and it is the second case that generates the ticket.

The exact name takes precedence: asking for `enp3s0` on a box that also has `enp3s0.100` gives the report of that interface, not the list of both.

## On a box that is part of a pair

**On a box that is part of a pair, the report tells you the port's role**, right below the CGNAT line:

```
    cgnat       in2out
    vrrp 1      master, holding the address
                100.64.3.254 on 00:00:5e:00:01:01
```

This is the first thing that matters about a port when there is a partner: whether the subscribers are on this box or on the other one. `show cgnat ha` answers that for the whole box; here the answer is for the port you are already looking at.

* What appears is the **role in effect**, read from the dataplane. What was *configured* is in `show this` and in the saved file.
* A port without a virtual router shows no line at all. Most ports have none, and a warning that always appears is a warning nobody reads.

# The commands to check

| Command | What it shows |
|---------|---------------|
| `show interface <name>` | The report, with state, addresses, VRF, MAC and counters |
| `show dhcp client` | The lease of each DHCP interface: address, router, server, DNS, when it expires, and the default route distance |
| `show interface terse` | One line per interface, with **two** state columns: `Admin`, which is what someone configured, and `Link`, which is what the cable is doing |
| `show interface description` | The description of all interfaces, next to those two columns |
| `show interface utilization <name>` | Samples the counters and shows how much is passing right now, in bit/s |
| `monitor interface <name>` | The same, live, in one graph per direction, redrawn every second until `q` |
| `show running-config` | The interface block as the box reads it back: what is there is what is in effect, not what was typed |

**How to read** `**Admin**` **and** `**Link**` **in** `**show interface terse**`**:**

| Admin / Link | What it indicates |
|--------------|-------------------|
| up/up        | Normal: configured up and with link |
| up/down      | Link problem: cable, optics, or the other side |
| down/down    | The interface is in `shutdown` |

# See also

* [Interface configuration](/s/wiki-en/doc/interface-configuration-1Pq7NRieCn) — the overview and the page guide
* [show interface: the dataplane interfaces](/s/wiki-en/doc/show-interface-the-dataplanes-interfaces-bv2Q4byh0N) — the full reference for `show interface`
