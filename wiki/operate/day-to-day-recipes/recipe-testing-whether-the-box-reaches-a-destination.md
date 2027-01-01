# Recipe: testing whether the box reaches a destination

This recipe tests, without leaving the VTY, whether the box reaches a destination. Any account can run it, including the read-only one, because nothing changes.

# The commands

```
ping 198.51.100.1
ping 198.51.100.1 count 20 source 203.0.113.1
traceroute 198.51.100.1
mtr 198.51.100.1 count 10
```

| Option | What it does |
|--------|--------------|
| `count` | in `ping`, how many packets it sends (5 by default, up to 100); in `traceroute`, the maximum number of hops it goes through; in `mtr`, how many cycles it runs |
| `source` | the source address. Always an address, never a name |

# What to know

* Addresses are shown without reverse resolution, so as not to depend on a DNS that may be exactly what is broken.
* `mtr` comes out as a report, readable on a serial console.
* They all stop on their own: by `count`, or at 300 seconds in the worst case. Ctrl-C returns the prompt before that.


:::info
**The test measures the box, not the subscriber.** It goes out through the box's Linux network stack, that is, through the routing routes. It answers *"does the box get there?"*, and not *"does the subscriber get there?"*.

:::

# See also

* [Recipe: a subscriber has no internet](/s/wiki-en/doc/recipe-a-subscriber-has-no-internet-YHjVqk11Ha)
