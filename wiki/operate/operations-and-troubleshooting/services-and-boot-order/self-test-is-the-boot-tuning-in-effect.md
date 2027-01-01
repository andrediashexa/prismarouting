# Self-test: is the boot tuning in effect?

This page explains the self-test lines that check the boot tuning: what the box **asked** the kernel for (core isolation, hugepages and others) against what it **got**.


:::info
**In short:** what is read back is what the **kernel** is doing, not what the generated file asked for. An appliance that calls itself tuned when the kernel did not accept the parameter is worse than one that says nothing.

:::

A parameter can get lost in three places:

* `update-grub` did not run;
* the box has not rebooted since;
* the kernel saw it and refused it.

# The four answers per rule

None of them can be mistaken for another:

| Line in the self-test | What it means |
|-----------------------|---------------|
| `[ ok ] every tuning rule this box can read back is in effect (2)` | everything that could be checked is in effect, and it says how many rules there were |
| `[warn] requested and NOT in effect: isolcpus` | it was asked for and the kernel is not doing it. The line below says what it is doing instead |
| `[info] cannot be read on this box: nohz_full` | this box exposes no way to read whether it took. It is neither "took" nor "did not take" |
| `[info] not requested on this box: 99-prisma-routing.conf` | nobody asked for this tuning here. A deliberate box cannot look like a broken box |

Measured on a box whose kernel refused the isolation:

```
  [warn] requested and NOT in effect: isolcpus
         cpu(s) 1-3 were asked for and the kernel is not isolating them
```

* The green line **does not appear** beside a refused rule: a box with half its tuning on the floor is not a tuned box.
* Two rules fall into `cannot be read` on real hardware: `rcu_nocbs`, which has no reading outside a root-only debugfs, and the `irqbalance` CPU list, which lives in the daemon's environment.

# Other lines worth recognizing

| What appears | What it means | What to do |
|--------------|---------------|------------|
| `deep C-states left enabled on purpose` | you set `PRISMA_LOW_LATENCY=0`, and the box is doing what it was told | nothing: it is not a warning |
| `booted a command line older than that file` | `tune.env` was edited and the box has not rebooted since | reboot for it to take effect |
| `the kernel exposes no idle-state driver` | on a virtual machine there is no power state to turn off | nothing: this tuning changes nothing there |

A value the box does not accept in `tune.env` also shows up there, with the values it accepts in its place. What each variable accepts is in [Sizing and requirements](/s/wiki-en/doc/sizing-and-requirements-IHPnUSMSom).

# When the whole boot line was lost, it is one line

If the generated file asks for eleven parameters and the boot brought none of them, that is a single fact about the box (`update-grub` did not run, or it has not rebooted since), and not eleven facts. The self-test says it once:

```
  [warn] requested and NOT in effect: the kernel command line
         the generated file asks this boot for 11 parameter(s) and it carries
         none of them: update-grub has not run since that file was written, or
         the box has not rebooted since. Run update-grub and reboot
```

Eleven copies of the same sentence on an eighty-column console would push everything else off the screen.

# When the checker itself is not there

Two lines separate *"the tuning did not take"* from *"nobody managed to check"*:

| Line in the self-test | What it means |
|-----------------------|---------------|
| `[warn] prisma-routing-tune is not on this box, so what the kernel did with the tuning cannot be read here at all` | there is no checker on this box. Nothing was measured |
| `[warn] prisma-routing-tune could not say what tuning is in effect, so this box is unmeasured rather than confirmed` | the checker is there and did not answer. It was not measured either |

Neither of the two says the tuning is in effect, and neither says it is not. An **unmeasured** box and a **checked and good** box cannot look the same on screen.

There is also an answer that a delivered box should not see:

```
  [warn] no way to read back a parameter this box sets: <parameter>
```

It means the box writes a parameter for which there is no read-back: something it asks for and will never be able to check. If it appears, the box gained a new tuning without gaining its checker.

# How to know it worked

On the boot console, the line `[ ok ] every tuning rule this box can read back is in effect`, with no `requested and NOT in effect`.

# See also

* [Services and boot order](/s/wiki-en/doc/services-and-boot-order-6o3LBNZrIP)
* [The box came up and does not forward](/s/wiki-en/doc/the-box-came-up-and-does-not-forward-TecpM6vyxR)
