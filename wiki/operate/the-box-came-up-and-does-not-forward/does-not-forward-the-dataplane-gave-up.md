# Does not forward: the dataplane gave up

When the dataplane cannot come up, the box gives up on it, returns the cards to Linux and writes the reason to a file. This page explains that mechanism and how to read the reason **before** restarting.


:::warning
**Read the reason file before restarting.** The restart erases the dataplane container's log. The file lives in `/var/log` precisely so it survives that.

:::

# What happens

The dataplane runs in a **container** (an isolated environment inside the box's Linux). If it cannot come up, the container is restarted a few times and then stops trying. At that point the card had already been taken from Linux to be handed to the dataplane, and the box would be left with no interface at all.

**A card watchdog takes care of that.** Every 5 seconds, starting two minutes after boot, it checks whether the dataplane container has stopped for good. If it has, it:


1. writes the reason to `/var/log/prisma-routing/why-the-dataplane-stopped`: the container state, the exit code and the last 80 lines the dataplane wrote;
2. returns **all** taken cards to the kernel driver;
3. brings the Linux interfaces up again, so the box becomes reachable again.

It gives the cards back once per boot. Before it gets to that, it handles two cases:

* a dataplane that crashed and that Docker started again gets the configuration in effect from the watchdog, a few seconds later;
* a dataplane that exited by itself with status 0, with nobody asking, is started again, up to five times per boot.

In practice, a box whose dataplane does not come up has the card back in Linux about two minutes after boot, without a dataplane.

# Reading the reason


1. With the dataplane stopped, `show version` points to the file:

   ```
   show version
   ```

   The plugin line says the dataplane is not responding and ends with `the dataplane gave up and /var/log/prisma-routing/why-the-dataplane-stopped has what it printed before it did`.
2. An administrator account opens a shell with `start shell` and reads the file:

   ```
   start shell
   cat /var/log/prisma-routing/why-the-dataplane-stopped
   exit
   ```
3. Look at the last lines: they are the ones that give the reason. The most common ones are on the next page.

# Next step

[Does not forward: the causes and the fix](/s/wiki-en/doc/does-not-forward-the-causes-and-the-fix-cXfdbDpcFa)
