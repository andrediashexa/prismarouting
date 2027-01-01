# Self-test: the receive queues

This page explains the boot self-test's `rx queues` line. It says how many receive queues each card **actually opened**, not just how many were asked for.


:::info
**In short:** each receive queue of a card is handed to one **worker** (a CPU core dedicated to forwarding packets). A card with fewer queues than workers leaves cores idle: the box forwards, but with a fraction of what the processor could do.

:::

# How the request is made

The boot tuning sizes the workers by the processor and asks for one queue per worker, capped at what the card reported. The self-test reads, from the running dataplane, how many queues each card opened, and compares that with the request.

# The four forms of the line

**All good:**

```
  [ ok ] rx queues: 1 of 1 on enp6s0, as requested (1)
```

`1 of 1` is what the card opened and the maximum it has. The name is the one the dataplane gives the card, which is the name it had in Linux.

**Fewer queues than requested (warning):**

```
  [warn] rx queues: 1 of 1 on enp6s0, 4 requested
         the tuner asked for one queue per worker, capped at
         what the card reported, and the dataplane opened 1:
         at most 1 worker(s) receive from this card, and the
         other workers receive nothing from it.
```

Only that number of workers receive from this card, and the others receive nothing from it. The box forwards, but with a fraction of what the processor could do.

**No queue opened (failure):** the driver refused the card and opened no queue at all, although the dataplane still lists the count it was configured with. The self-test reads the driver state along with the count and treats this as a failure:

```
  [FAIL] rx queues: none opened on enp6s0
        'show hardware-interfaces' marks the card pmd-init-fail, so the
        1 of 1 it lists were configured and never opened:
        the driver refused the port and the card carries no
        traffic. 'journalctl -u vpp' has the driver's reason.
```

That same card appears as an interface in `error` state, a few lines below.

**Nothing could be read:** the word `requested` is reserved for the box on which nothing could be read. The number is what was **asked for**, and the line below says that is all it is:

```
  [ ok ] rx queues requested: num-rx-queues 4
         what the dataplane opened could not be read: it is not
         answering, so the count in effect is unknown on this box.
```

On a box that handed no card to the dataplane, and so asked for nothing, the line says so in full instead of coming out empty:

```
  [ ok ] rx queues requested: default (1 per interface, one worker takes all)
         the dataplane holds no card that reports its queues, so
         there is no count in effect to read back.
```

# Next step

[Self-test: is the boot tuning in effect?](/s/wiki-en/doc/self-test-is-the-boot-tuning-in-effect-BekWnXOOE0)
