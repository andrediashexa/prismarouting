# IOMMU: with or without, and what changes

This page explains which driver the card gets with and without an IOMMU, and how to read the message when handing the card over to the dataplane fails.

The **IOMMU** is the part of the processor that limits the memory each card can access, like a doorman between the card and the RAM.


:::info
**In short:** with an IOMMU the card goes to `vfio-pci`, which is protected. Without an IOMMU it goes to `uio_pci_generic`, which forwards just the same but without that protection. Enable the IOMMU in the firmware if the machine has one.

:::

# With or without an IOMMU

|     | With an IOMMU in the firmware | Without an IOMMU |
|-----|-------------------------------|------------------|
| Driver | `vfio-pci`                    | `uio_pci_generic` |
| Protection | A defect in the dataplane cannot write to memory the device was never given | **None** of that |
| Why | `vfio-pci` passes the device through the IOMMU | Without an IOMMU, `vfio-pci` loads and refuses every device |

Without an IOMMU, the box **says on screen** which driver it is using:

```
bind: no IOMMU groups on this box, so vfio-pci cannot take a device.
      Using uio_pci_generic, which has no IOMMU protection.
```

The choice is made where it can be explained, rather than discovered as a bind (attaching the card to the driver) that fails for no apparent reason.

Enable the IOMMU in the firmware (`VT-d` on Intel, `AMD-Vi` on AMD) if the machine has one. It is a firmware option, not a product setting.

# When handing over the card fails

If the card does not accept the driver, the box says what state it was left in. The worst state of all, a card with no driver at all, is spelled out:

```
bind: 0000:5e:00.0 did NOT bind to vfio-pci; it is on no driver at all now.
      The dataplane will start without it. 'dmesg' says why vfio-pci
      refused the device.
```

Then comes the advice, and it is **for your box**.

**On a box with an IOMMU:**

```
      This box has IOMMU groups, so the kernel command line is not the
      cause: vfio-pci is being offered a device it will not take.
      Read this, on the box:
        /sys/bus/pci/devices/0000:5e:00.0/iommu_group
      A device with no group of its own cannot go, and a group whose
      other members are still held by host drivers cannot either.
```

**On a box without an IOMMU:**

```
      This box has no IOMMU groups, which is why vfio-pci was not
      tried. uio_pci_generic needs a legacy INTx interrupt, and a
      device that has only MSI-X is refused. Enabling an IOMMU in the
      firmware and on the kernel command line is what makes vfio-pci
      available instead.
```


:::info
For a while both boxes got the same sentence, telling you to check `intel_iommu=on` on the kernel command line. It was wrong on both. If you saw that sentence on an old version, ignore it and follow the advice above that matches your box.

:::

# See also

* [VM: virtual network cards](/s/wiki-en/doc/vm-virtual-network-cards-ha5XTzeqRR): IOMMU on a virtual machine
* Back to [Sizing and requirements](/s/wiki-en/doc/sizing-and-requirements-IHPnUSMSom)
