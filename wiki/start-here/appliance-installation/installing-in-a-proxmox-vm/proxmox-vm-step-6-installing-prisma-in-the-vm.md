# Proxmox VM, step 6: installing Prisma in the VM

With the VM built, it is time to install. As on a physical server, the box needs to reboot **twice**.

# 1. Install

Start the VM, open the console in Proxmox and type `install`. When it asks about the **management card**, pick the virtio card of `net0`. The questions are explained in [Appliance installation](/s/wiki-en/doc/appliance-installation-gliHrNahhB).

Then remove the ISO from the VM:

```
qm set <vmid> --ide2 none
```

# 2. Reboot once more

```
prisma> system reboot
```


:::warning
**Why two boots?** On the first one, the box studies the VM and computes the best tuning. It only takes effect on the next boot. Do not test performance before that.

:::

# How to know it worked

The boot messages on the console have no `[FAIL]` line, and you can log in with the password set during the install.

# Next step

[Step 7: pinning the cores](/s/wiki-en/doc/proxmox-vm-step-7-pinning-the-cores-7M62Vmg18H)
