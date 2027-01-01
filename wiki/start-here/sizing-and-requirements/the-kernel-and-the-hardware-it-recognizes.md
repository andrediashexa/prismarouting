# The kernel and the hardware it recognizes

This page tells you which hardware the box's kernel recognizes and how the kernel is updated.


:::info
**In short:** if Debian 12 recognizes your machine's network and disk, the box does too. A new kernel arrives on the installation medium, not through the upgrade package.

:::

# What stays in and what is left out

The box's kernel is Prisma Routing's: the same code and the same configuration as the Debian kernel, recompiled. `uname -r` ends in `-prisma`.

**Left out** are the module classes a router does not use: sound, Wi-Fi, Bluetooth, NFC, video capture, joystick, touchscreen, amateur radio, CAN, 802.15.4, cellular modem, FireWire, industrial sensors, dedicated AMD and NVIDIA graphics cards and the experimental drivers (*staging*).

**Every network card, every disk controller and every virtualization driver remain**, including `vfio` and `uio`. A machine whose network and disk hardware Debian 12 recognizes is recognized here.

# How the kernel is updated

A new kernel, including a security fix for it, arrives **on the installation medium** of a new version. It does not come through `apt` or through the upgrade package: the package replaces the product's files and does not bring a kernel.


:::warning
On a box already in service, changing the kernel means reinstalling from the medium. First read what [Taking the box to a new version](/s/wiki-en/doc/taking-the-box-to-a-new-version-spJOdnrvOD) says about what the reinstall erases.

:::

# How to know it worked

`uname -r`, in a shell on the box, ends in `-prisma`.

# See also

* Back to [Sizing and requirements](/s/wiki-en/doc/sizing-and-requirements-IHPnUSMSom)
