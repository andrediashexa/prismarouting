# VM: shutting down and the QEMU agent

This page explains how to shut down the VM without losing records, and what the QEMU agent adds.

# The hypervisor's Shutdown button

The hypervisor's *Shutdown* sends the power button (ACPI). The box shuts down cleanly: it closes the blocks in the retention log and stops the services before powering off. Measured on Proxmox: 41 seconds, within the time the hypervisor waits before forcing it.


:::warning
**Up to version 0.139.0 the box ignored this button.** On a box at that version or earlier, the hypervisor's *Shutdown* does nothing. The forced power-off that follows is the same as pulling the power cord: the blocks the dataplane is holding are not closed in the retention log. Upgrade the box, or shut down from the VTY.

:::

# The QEMU agent

The **QEMU agent** is a small service inside the VM that talks to the hypervisor. Since 0.156.0 the installation brings `qemu-guest-agent`. With the agent's channel enabled on the VM (`agent: 1` on Proxmox), the hypervisor:

* shuts the box down through the agent;
* freezes the disk before a backup;
* shows the box's addresses in its panel.

The agent only runs when that channel exists.


:::info
A box installed from an earlier medium and upgraded with `system upgrade` does not get the agent, because the upgrade package carries no system packages. Install it from an administrator's shell with `apt-get install qemu-guest-agent`.

:::

# Shutting down from the VTY

Shut down or reboot from the VTY (the box's command line). It states the cost before acting and closes the blocks along the way:

```
system shutdown
```

```
system reboot
```

# Next step

[VM: the tuning the box suggests](/s/wiki-en/doc/vm-the-tuning-the-box-suggests-DqnFifMsNC)
