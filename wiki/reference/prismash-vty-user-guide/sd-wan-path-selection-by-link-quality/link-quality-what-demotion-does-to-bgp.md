# Link quality: what demotion does to BGP

This page explains what changes in the routing when a path is demoted, and why a router of another vendor at the far end may need one line of policy.


:::info
**In short:** the routes learned over the demoted path get a `local-preference` under 100; the routes announced over it get the AS prepended and the `65535:0` community. This way both sides prefer another path, if there is one.

:::

`**local-preference**` is the number BGP uses to choose the exit: higher wins, and the default is 100. **Prepend** means repeating your own AS in the announcement so the path looks longer.

# Demoted paths are kept in order

From the least bad to the worst:

|     | Routes learned over the path | Routes announced over the path |
|-----|------------------------------|--------------------------------|
| the least bad | `local-preference 99`        | the box's AS prepended once, community `65535:0` |
| the next | 98                           | twice, `65535:0`               |

* All of it stays under the default 100: a good path wins over a demoted one, and between two demoted ones the least bad wins.
* **With every path bad, the traffic stays on the best of them.**
* Two demoted paths swap places only when the second has been better than the first by more than the hysteresis, for the hold time.

# The `65535:0` community and the far end

`65535:0` is the GRACEFUL_SHUTDOWN community (RFC 8326), the one that asks "prefer another route to this one".

| At the far end | What happens |
|----------------|--------------|
| a Prisma box, or any FRR | lowers the route to `local-preference 0` by itself |
| another vendor | does the same with one line of policy |
| a router that ignores the community | still sees the longer AS path |


:::warning
**A router of another vendor that ignores both may send the traffic back over the bad path**: each end chooses the path it sends on.

:::

# Two limits you need to know

* **On a hub that accepts its branches from a listen range**, the demotion applies only to what the hub learns: BGP has no way to change what is announced to one neighbor of a range alone. The branch measures the same path itself and corrects what the hub sends back. The screen says so under the path.
* **The demotion is not configuration.** It is made with route-maps the box creates and that you can read in the routing (`show bgp`), but `show running-config` and `save` never show them, and a `commit` in the middle of a demotion does not undo it.

# Next step

[Link quality: looking, timing and checking](/s/wiki-en/doc/link-quality-looking-timing-and-checking-xmxJBM6ao1)
