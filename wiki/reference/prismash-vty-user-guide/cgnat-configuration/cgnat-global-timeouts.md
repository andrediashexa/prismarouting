# CGNAT: global timeouts

This page shows the global CGNAT timeouts, which apply to every pool that has no timeout of its own.

# Example

```
prisma# [edit nat / cgnat] timeout udp 300
prisma# [edit nat / cgnat] commit
```

A UDP session idle for 300 seconds leaves the table, in every pool that does not override this value.

# The types

A **timeout** is how long an idle session stays in the table before it is deleted. `timeout <type> <seconds>`, inside `cgnat`:

| Type | What expires |
|------|--------------|
| `udp` | UDP sessions |
| `icmp` | ICMP sessions |
| `tcp-transitory` | transitory TCP |
| `tcp-established` | established TCP |

* A pool can override these values ([Pool configuration](/s/wiki-en/doc/pool-configuration-wkJ1DcmG2Y)). A pool without its own timeout inherits the global one.
* A timeout name that is not one of the four is refused at the prompt, with the list of those that exist.
* A value below the floor that the RFC for that protocol sets is **applied** and warned about at `commit`. The decision is yours; the warning exists so that you decide knowingly. The floors, and what breaks below each one, are in [Timeouts and the RFC floors](/s/wiki-en/doc/timeouts-and-the-rfc-floors-HmiUW10Fkh).

# Next step

* [CGNAT: lending blocks between workers (rebalance)](/s/wiki-en/doc/cgnat-lending-blocks-between-workers-rebalance-wGqWUISA0v)
