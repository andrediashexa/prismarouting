# Services: when the dataplane gives up or is slow

This page explains what the box does when the dataplane does not come up, and why the boot waits for the dataplane before applying the configuration.

# When the dataplane gave up

The containerized dataplane tries to come up five times. After that, Docker gives up. Every 5 seconds, the watcher checks. Finding the dataplane stopped, it:


1. **records why** in `/var/log/prisma-routing/why-the-dataplane-stopped`: the container state, the exit code and the last eighty lines the dataplane wrote;
2. only then gives the card back to the kernel, once per boot.

The same watcher handles two cases before that one:

* a dataplane that crashed and that Docker started again comes back with no configuration at all; the watcher puts the configuration in effect on it, a few seconds later;
* a dataplane that exited by itself with status 0, with nobody asking (Docker does not restart that one), is started again, up to five times per boot.


:::warning
**Read the reason file before restarting.** Restarting the box erases the container log, and the file exists precisely because restarting is the first thing anyone does. When it exists, the VTY and the self-test point to it instead of telling you to look at the container log, which on that box is empty.

:::

The step-by-step diagnosis is in [The box came up and does not forward](/s/wiki-en/doc/the-box-came-up-and-does-not-forward-TecpM6vyxR).

# The wait before applying the configuration

`prisma-routing.service` waits for the dataplane to **accept commands** before applying configuration. The reason:

* the container is created before the VPP inside it is serving;
* with the units, systemd considers `vpp.service` started as soon as the process comes up.

In both cases, the CLI socket and the plugins take a little longer, and applying before that fails intermittently.

That wait **explains itself on the console**, which is where the person is:

```
waiting for the dataplane to accept commands
(VPP is up; its CLI socket and plugins take a moment longer)
still waiting: 5s of at most 60s
the dataplane answered after 5s
```

| Outcome | What the console says |
|---------|-----------------------|
| a wait short enough for nobody to notice | nothing               |
| a wait that ends normally | no warning            |
| a timeout | what it cost: *the CGNAT configuration was NOT applied* |


:::info
**The 60-second limit is generous on purpose.** VPP answers in 5 to 21 seconds on a VM without hugepages and with one worker, and a box with 32 GB of hugepages and sixteen workers takes longer.

:::

# Next step

[Services: going back to the units without containers](/s/wiki-en/doc/services-going-back-to-the-units-without-containers-NN5D3V5HjF)
