# Testing reachability: ping, traceroute and mtr

This page shows how to test, from inside the VTY, whether the box reaches a destination. It works for any account, including a read-only one.


:::info
**In short:** `ping`, `traceroute` and `mtr` work in both modes and at any level. Every probe ends on its own: 5 packets by default, 100 at most, and a 300-second deadline.

:::

# Example

```
prisma> ping 8.8.8.8
PING 8.8.8.8 (8.8.8.8) 56(84) bytes of data.
64 bytes from 8.8.8.8: icmp_seq=1 ttl=117 time=8.44 ms
...
--- 8.8.8.8 ping statistics ---
5 packets transmitted, 5 received, 0% packet loss, time 4006ms

prisma> traceroute 8.8.8.8 source 200.0.113.10
prisma> mtr 8.8.8.8 count 10
```

# The three probes

| Command | What it does | `count <n>` means |
|---------|--------------|-----------------|
| `ping <host>` | sends echo requests and shows what came back | how many packets |
| `traceroute <host>` | the path to a host, one line per hop | hop ceiling     |
| `mtr <host>` | pings every hop of the path and prints a report | how many cycles |

All three also accept `source <address>`, the source address.

**Any account can run them.** They change nothing on the box, and whoever is called to say whether the box reaches a destination is not always someone who can configure it. Before, the only path was `start shell`, which is administrator-only and hands over all the capability at once.

# Every probe ends on its own

* The default is 5 packets; the maximum `count` accepts is 100.
* A 300-second deadline interrupts a tool that hangs.
* Ctrl-C also returns to the prompt, without ending the session.

This is deliberate. A probe that only stops when someone interrupts it, typed on the serial console of a box in the rack by someone who then left, would leave that console unusable until someone came back.

`mtr` runs in **report mode**, not full screen: a curses screen on a serial console at 115200 is unreadable.

# What is refused at the prompt

| You typed | The box says |
|-----------|--------------|
| `ping`    | `ping: no host`, with the usage form |
| `ping 1.1.1.1 count` | `not an option of this statement`: the option came without a value |
| `ping x;rm` | `not a host`: a name is letters, digits and hyphens in labels separated by dots |
| `ping 1.1.1.1 count 0` | `count out of range`: it is an integer from 1 to 100 |
| `traceroute 1.1.1.1 source nome` | `not a source address`: the source is an address, not a name |
| `mtr ...` on a box without `mtr` | `this box has no mtr`, naming the package that provides it |

Nothing you type reaches a shell: the box builds the argument list and executes the program directly.

# See also

* [Operational mode commands](/s/wiki-en/doc/operational-mode-commands-p0NRnJZu4o)
* [VTY commands: operational, configuration and bulk changes](/s/wiki-en/doc/vty-commands-operational-configuration-and-bulk-changes-XpNOHi8Yhz): the overview
