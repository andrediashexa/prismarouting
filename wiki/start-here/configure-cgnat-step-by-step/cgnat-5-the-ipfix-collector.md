# CGNAT 5: the IPFIX collector

Fifth step of the CGNAT guide, mandatory in dynamic mode: send the port allocation records to a collector. The **IPFIX collector** is the server that receives and stores those records.

# Why it is mandatory in dynamic mode

In dynamic mode the box decides on the spot which block each subscriber gets. The only proof of who had which port is the exported record.


:::warning
**Without a collector, a court order goes unanswered.** Configure it before putting subscribers in the pool.

:::

# 9. Configure the export

```
prisma> configure
prisma# [edit] nat
prisma# [edit nat] cgnat
prisma# [edit nat / cgnat] logging udp <collector-ip> src 198.51.100.2
prisma# [edit nat / cgnat] logging enable
prisma# [edit nat / cgnat] commit
```

* `src` is mandatory, and `enable` without a destination is refused.
* To avoid losing records when the collector goes down, there is also the TCP transport (`logging tcp <collector-ip>`, also inside `cgnat`).
* For a collector that only understands syslog, use `logging syslog <collector-ip> enterprise <n>`.

[IPFIX logging and audit trail](/s/wiki-en/doc/ipfix-logging-and-audit-trail-mrQPyuvc8g) explains the difference between the three.


:::info
If you forget, `commit` does **not** warn you. A `bpa` pool with no export is accepted silently, because a pool built before the collector exists is a valid configuration. What tells you whether the box is exporting is `show cgnat logging` and the boot self-test, which warns when a pool runs in `bpa` mode and nothing is being exported.

:::

# And in deterministic mode?

This step is optional: the formula answers on its own, as the next step shows. The exception is a deterministic pool with `reserve`. The reserve blocks are outside the formula and also need the collector.

# How to know it worked

`show cgnat logging` says `state enabled`, and your collector is receiving records.

# Next step

[CGNAT 6: check with a subscriber](/s/wiki-en/doc/cgnat-6-check-with-a-subscriber-UdIRPRFtlo)
