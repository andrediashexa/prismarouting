# The counters segment

This page explains the dataplane's counters segment, which brings down all forwarding when it fills up. An ordinary CGNAT box does not come close to the limit. Read it if you create **one interface per customer**.


:::info
**In short:** the box sizes the segment by itself at boot, from the configuration. The self-test says how much of it is used. Only change the size by hand if your topology creates interfaces while the box is running.

:::

# What it is and when it fills up

The dataplane publishes all its counters in a memory segment of **fixed** size. Each interface it carries takes a share of that segment: about 2.4 kB, plus 200 bytes per dataplane thread. The segment does not grow.


:::warning
When the segment fills up, the dataplane **does not refuse the next interface: it aborts**. The box loses all forwarding, at once, and writes no explanation before going down.

:::

The factory size is the dataplane's own: **32 MB**. How much fits in it depends on the number of threads, because each thread adds counters to every interface. Measured with VLAN subinterfaces:

| Dataplane threads | Aborted after |
|------------------:|--------------:|
| 1                 | 7,800 interfaces |
| 3                 | 5,100 interfaces |
| 8 (an eight-core machine) | 3,300 interfaces |

With the segment at 1 GB, a box reached 40,000 interfaces. That is where the measurement stopped, not where it hit a limit.

**A subscriber is not an interface.** 200 thousand subscribers behind a pool share a handful of ports. Who comes close to the limit is whoever creates one interface per customer: one QinQ subinterface per subscriber, for example, or a PPPoE session, which is an interface too.

# How the box sizes it by itself

At boot, the box counts:

* the interfaces the configuration file names;
* the Linux side of each pair the dataplane keeps with Linux;
* the maximum of PPPoE sessions the configuration allows.

For each one, it reserves **three times what its counters weigh** on the threads the box is going to run: about 7.9 kB on one thread, 12.1 kB on eight. Three times because growing the counters table needs the old copy and the new one at the same time, and the measured abort reached 2.5 times the weight.

* If those interfaces fit in the factory 32 MB, it **writes nothing**. Reserving less than what the dataplane already gives for free would only take counters away from your box.
* It never gives the segment more than a quarter of the memory the control plane keeps. A configuration that would ask for more gets that ceiling, and the boot tuning says how many interfaces it holds.

What no configuration file has is the interface created **while the box is running** (apart from PPPoE sessions, whose maximum the configuration declares). If your topology creates interfaces at runtime, the number is yours: see the section below.


:::warning
**The new size only takes effect on the next dataplane start.** The segment is read when the dataplane comes up and never grows afterwards. If you create thousands of subinterfaces on a box that is already running, they consume the segment that box came up with. The calculation goes into the dataplane configuration file on the next boot, and takes effect from there.

:::

# What the self-test says

The boot self-test prints how much of the segment is used, over how many interfaces, and **who chose the size**:

```
  [ ok ] statistics segment: 4.20M of 31.99M used, 3 interface(s)
        size: VPP's own default, which this product does not set
```

The last line has three possible answers:

| Line | Who chose |
|------|-----------|
| `VPP's own default, which this product does not set` | The dataplane default |
| `chosen by prisma-routing-tune from this box's configuration` | The box calculated it |
| `set in /etc/prisma-routing/vpp-base.conf` | You       |

Past half, this becomes a warning. Past three quarters, it becomes a **failure**, with what happens when it fills up and what to do about it. Three quarters, and not ninety percent, because the last piece is not usable: the counters table is a single block of memory, and growing means copying it whole.

# How to choose the size yourself


1. Edit `/etc/prisma-routing/vpp-base.conf`, the dataplane's base file:

   ```
   statseg {
     size 256M
   }
   ```
2. Reboot the box.

The automatic boot tuning **never overwrites** this section. It appends the blocks it calculates **after** what is in this file. When a `statseg` of yours exists, it writes none: the number becomes entirely yours, even if it is smaller than its own calculation would ask for.


:::warning
**This segment is RAM taken from everything else.** Do not ask for 1 GB on a 6 GB box as a precaution. Ask for what your topology's number of interfaces calls for, and check in the next boot's self-test how much of it is actually being used.

:::

# How to know it worked

On the next boot, the self-test shows `[ ok ] statistics segment`, with usage below half and `size: set in /etc/prisma-routing/vpp-base.conf`.

# See also

* Back to [Public addresses, log volume and the counters segment](/s/wiki-en/doc/public-addresses-log-volume-and-the-counters-segment-WC6kZZDwUR)
