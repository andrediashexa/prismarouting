# Does not forward: the causes and the fix

This page lists the known causes of a box that does not forward, with the fix for each one.

# Summary

| Symptom | Cause | What to do |
|---------|-------|------------|
| first boot, or `requested and NOT in effect:` with a hugepages rule | the hugepages reservation is missing | restart; on a VM, check the memory |
| port in `error`, self-test with `its driver refused to start:` | the driver refused the port, usually because of MTU | lower the `mtu` of that interface |
| `[FAIL] the dataplane has no interface, and one is named` | the card was handed over and not taken | see the driver on the next line |
| an ixgbe card disappears from `show hardware` | the kernel refused the SFP+ module | `unsupported-sfp allow` and restart |
| the configured name received no card | wrong name | check in `show hardware` and name it again |
| configuration lines waiting | a saved card was not there at boot | `show configuration pending` |

# Hugepages

The dataplane needs memory reserved in large pages: 1 GB when the CPU offers that size, 2 MB when it does not. That is the case of many virtual machines with the hypervisor's default CPU model. The tuning picks the size on its own and writes the reservation for the next boot.

* On the first boot the reservation does not exist yet: restart.
* If the self-test says `requested and NOT in effect:` with a hugepages rule, the kernel did not make the requested reservation. The line below says what to do.
* On a virtual machine, check the memory given to the machine: 8 GB is the floor to use. A 6 GB machine did not bring the dataplane up.
* If the reason file ends in `rte_eal_init failed: Cannot allocate memory (12)` or in `Invalid argument (22)` on a box with 2 MB pages, it is the defect fixed in versions 0.119 and 0.120: move the box to a current version.

# A card the driver refused

The port shows up in `show interface` in the `error` state, and the self-test says `the dataplane holds interface(s) its driver refused to start:`. Everything else (driver, Linux pair, address) looks right, and the port passes no packets.

* The known cause is **MTU** (the maximum packet size). The box starts each port at the smallest maximum MTU among the cards it took. A port in `error` after a configured `mtu` is a value the card cannot carry. Lower the `mtu` of that interface.
* The driver's reason is in the dataplane journal; `show interface` and the self-test point to where.

# A card handed over and not taken

The self-test says `[FAIL] the dataplane has no interface, and one is named`, and the next line says the situation:

| The next line says | What it means |
|--------------------|---------------|
| that it is on a driver DPDK uses | the handover was done; the reason is in the dataplane journal |
| that it is on a kernel driver | DPDK cannot take the card through it |
| that no driver is bound to it | the card was left without an owner |
| that no driver DPDK uses is loaded | neither `vfio-pci`, nor `uio_pci_generic`, nor `igb_uio` |

On a box that takes several cards, a card that could not be handed over is left out, and the dataplane comes up with the others.

# An ixgbe card the kernel refused because of the SFP+ module

The card does not appear in `show hardware`, and the boot journal (`journalctl -b | grep ixgbe`) says `unsupported SFP+ or QSFP module type was detected`. The driver refused the module, not the card.

Turn on `unsupported-sfp allow` under `system` > `hardware` and restart the box. See [Routing, SSH, users and SNMP](/s/wiki-en/doc/routing-ssh-users-and-snmp-jjxcPssV72).

# The named card does not exist

If `show interface` says the configured name received no card, check the name in `show hardware` and [name it again](/s/wiki-en/doc/does-not-forward-naming-the-card-and-restarting-the-dataplane-5zrU0liQvq).

# A card the saved configuration uses was not there at boot

The box does not refuse the whole configuration for it. It applies everything else, leaves out what depends on that card (its block, its sub-interfaces, what names it in routing) and says so on the console.

* `show configuration pending` shows what is waiting.
* While anything is pending, `save` is refused, so the file does not lose those lines.
* When the card appears, the box applies what was missing by itself.
* `clear configuration pending` is you giving it up.

# Next step

[Does not forward: naming the card and restarting the dataplane](/s/wiki-en/doc/does-not-forward-naming-the-card-and-restarting-the-dataplane-5zrU0liQvq)
