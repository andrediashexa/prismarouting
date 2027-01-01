# Does not forward: show interface and show hardware

Two screens show what the box has: `show interface` says what the dataplane has, and `show hardware` says what Linux has. This page explains how to read them when the box does not forward.

# 2. What the dataplane has: `show interface`

```
show interface
```

If the dataplane has no port besides its own internal one, the screen starts with `the dataplane has no interface to forward on:`, followed by the reason. The reason is read from the same files the self-test reads:

| Reason | What to do |
|--------|------------|
| `DPDK is off until hugepages exist, so no NIC can be claimed yet.` | first boot: restart |
| `the dataplane is off on the installation medium, and a reboot does not change that: nothing here survives one.` | you are on the installation medium: `install` puts Prisma Routing on a disk |
| `no interface was named, so VPP was given no NIC.` | [name the card](/s/wiki-en/doc/does-not-forward-naming-the-card-and-restarting-the-dataplane-5zrU0liQvq) |
| `'<name>' was named and VPP was given no NIC.` | the named card does not exist, has no PCI address, or carries the default route and its return path could not be read. Check the name in `show hardware` |
| `'<PCI address>' is named in the startup configuration and the dataplane does not have it.` | the card was handed over and the dataplane does not have it; the lines below say the driver. See [the causes](/s/wiki-en/doc/does-not-forward-the-causes-and-the-fix-cXfdbDpcFa) |

If the port shows up, look at its state:

* `error` is a port the card's driver refused to start. See [the causes](/s/wiki-en/doc/does-not-forward-the-causes-and-the-fix-cXfdbDpcFa).
* A card installed while the box was running shows up with the note that it forwards via AF_XDP until the dataplane restarts. **AF_XDP** is a slower path, through the Linux kernel.

# 3. What Linux has: `show hardware`

```
show hardware
```

The screen lists the cards **as Linux has them**: name, PCI address, driver, link state and speed, with the MAC and what happens to each card when it is handed to the dataplane. The card carrying the default route is marked with `*** carries the DEFAULT ROUTE ***`.

* **Before the list**, the screen says what the dataplane already has. A card the dataplane took no longer appears to Linux and, therefore, is not in the list. If the dataplane has nothing, it repeats the reason from `show interface`.
* **At the end**, it says which cards the box took on its own, which one it spared for Linux, and which one is waiting for the next boot.

This is where you check whether the card exists for Linux. A card that appears neither here nor in the dataplane does not exist for this box: check the virtual machine or the slot.

# Next step

[Does not forward: the dataplane gave up](/s/wiki-en/doc/does-not-forward-the-dataplane-gave-up-JpjYwsJWIa)
