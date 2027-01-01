# show interface drops: why the interface dropped

This page shows what each interface's drop counter is made of. Use it when `show interface` shows drops and you need to know whether they are normal or a problem.


:::info
**In short:** `show interface drops` lists, for each interface that dropped something, the reasons that add up to the counter. Each reason is marked `expected` (normal on a box in service) or `look` (find out who causes it). What no counter explains appears on a last line, kept apart.

:::

`show interface` shows how many packets an interface dropped, and `show cgnat drops` explains what the CGNAT dropped. Neither says **what an interface's drop counter is made of**. This one does.

# Example

```
show interface drops
```

```
prisma> show interface drops
  ens16.3002
      dropped 856016 of 45753584 received (1.9%)
          689458  aimed at a block nobody holds                     expected
          161137  aimed at a port in no block                       expected
            3910  a reply with no session                           expected
            1016  GRE that is not PPTP's                            expected
             395  a protocol the CGNAT does not translate           expected
              67  malformed: cut short                              look
              33  not explained by any counter read
```

# How to read it

* The first line of each interface gives the total dropped, out of the total received, and the percentage.
* Each following line is a reason: how many packets, what they were, and the mark.
* **The last line of each interface is a number.** A reason is only assigned to an interface when the counters are enough to say which one. What no counter read explains appears in `not explained by any counter read`, and the screen never claims everything is explained when it is not.

| Mark | Meaning | Examples |
|------|---------|----------|
| `expected` | What a box in service counts | An internet scan of a block nobody holds; LLDP on a port where it is turned off |
| `look` | A counter that, when it grows, asks you to find out who causes it | MPLS frames arriving at a box that does not route MPLS |

# Details of the count

* **A physical port's counter includes its sub-interfaces' counters.** That is why the screen subtracts the sub-interfaces' counters before comparing the port with its reasons.
* The dataplane counters are summed across all workers. Reasons that do not belong to a single interface appear separately, in `not tied to one interface`.
* The screen reads counters: it does not capture packets, and it costs a few queries to the dataplane on a box that is carrying subscribers.

# See also

* [show interface: the dataplane's interfaces](/s/wiki-en/doc/show-interface-the-dataplanes-interfaces-bv2Q4byh0N) — the overview
* [show cgnat: the CGNAT questions](/s/wiki-en/doc/show-cgnat-the-cgnat-questions-VXBuBjY9W5) — `show cgnat drops`, what the CGNAT dropped
