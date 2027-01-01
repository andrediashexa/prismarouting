# show system load: how far from the limit

This page shows how to measure how loaded forwarding is and how much more the box can take. Use it before putting more subscribers on a box, or when you suspect it is at its limit.


:::info
**In short:** CPU usage tells you nothing, because a VPP worker reads 100% even when idle. `show system load` measures what each worker does on each loop (`vectors/call` and `busy`). The box's limit is that of the **busiest** worker, not the sum. The command clears no counter.

:::

# Why not look at the CPU

A **worker** is a dataplane thread that forwards packets. It stays in *polling* (asking the card all the time whether a packet has arrived) and reads 100% CPU even when idle.

What tells you how far you are from the limit is what it does on each loop:

* how many packets it takes per call (`vectors/call`): close to 1 when idle, and up to 256 at the limit;
* what fraction of its time goes to the forwarding graph (`busy`).

The box's limit is that of the **busiest** worker, not the sum: the CGNAT ties each subscriber to the worker that owns its block.

# Example

```
prisma> show system load seconds 10
forwarding load, measured over 10.0 s (no counter cleared)
  worker      pps in  vectors/call     loops/s    busy
  0               29          1.62     2223474    0.1%
  1              290          1.36     2252894    0.4%
  busiest: worker 1, 0.4% busy, 290 pps in
  headroom: not estimated, the busiest worker is under 5% busy
    at this load a packet costs far more than it does under load, so
    pps over busy would mean nothing; the ceiling is measured on the bench
  bench reference: one worker flat out, graph only (lab/ceiling.sh), does
    808 at 1500 B, 1100 at 512 B, 1513 at 64 B, in kpps. The same run in the
    first production VM (hyperthreads, a busy host) gave 130 to 190 at
    1500 B: plan with that figure, not the bench's
buffers  20667 of 430184 in use (4.8%)
```

# How to read it

| Line or column | What it means |
|----------------|---------------|
| `seconds <1-60>` | The measurement window; 5 by default |
| `pps in`       | Packets per second coming into that worker |
| `vectors/call` | Packets per call: close to 1 when idle, up to 256 at the limit |
| `loops/s`      | The worker's loops per second |
| `busy`         | The busy fraction: the time that goes to the forwarding graph |
| `busiest`      | The busiest worker, which is the box's limit |
| `headroom`     | The **floor** of what the busiest worker can still carry (pps over busy). Below 5% busy, it is not estimated |
| `bench reference` | How much one worker forwards flat out, measured in the lab |
| `buffers`      | The buffer pool usage |

The screen also shows the cards' losses over the window (`rx-miss`, `rx-no-buf`, `tx-error`).

**Normal:** low `busy`, `vectors/call` close to 1, zero losses.

**Signs that the box is reaching its limit:** high `busy` on the busiest worker, `vectors/call` climbing toward 256, and losses on the cards.

## Why `headroom` is sometimes not estimated

With little traffic the box **does not estimate**. With one packet per call, each packet costs 10 to 50 times what it costs under load, and the ratio would mean nothing.

Above 5%, the number shown is a **floor**: the cost per packet drops with load, so the worker carries more than that. The real ceiling is measured in the lab, and cannot be read from live traffic.

## The bench reference

Below the block, the **bench reference** says how much one worker forwards flat out, through the CGNAT graph only, by frame size. It is the measurement of a lab CPU.


:::warning
Measured inside the first production VM, the same test gave 130 to 190 thousand packets per second per worker at 1500 bytes: four to six times less. **The number to plan with is the VM's, not the bench's.**

:::

# See also

* [The other show commands: system and versions](/s/wiki-en/doc/the-other-show-commands-system-and-versions-tTNUpcGLYp) — `show system cpu cores` and `show system tuning advice`
* [The other show commands](/s/wiki-en/doc/the-other-show-commands-YB5CK9t6oP) — the guide to these pages
