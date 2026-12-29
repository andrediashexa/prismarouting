# Proxmox VM, step 3: creating SR-IOV VFs

Only if you chose SR-IOV in step 1. Here you split the physical card into VFs and prepare the one that goes to Prisma.

# 1. Create the VFs

See how many VFs the card takes, and create as many as you need (4 in the example):

```
cat /sys/class/net/enp94s0f0/device/sriov_totalvfs
echo 4 > /sys/class/net/enp94s0f0/device/sriov_numvfs
```

# 2. Prepare Prisma's VF

```
ip link set enp94s0f0 vf 0 mac 02:00:00:00:5e:00 trust on spoofchk off
```

What each option does:

* `mac` pins the VF's MAC address, so it does not change on every host reboot.
* `trust on` lets Prisma use features a router needs, such as extra MAC addresses.
* `spoofchk off` lets the VF send frames with a MAC other than its own.


:::warning
**The last two are mandatory in an active/standby pair.** The pair answers with a VRRP virtual MAC (`00:00:5e:00:01:<vrid>`). Without `trust on` and `spoofchk off`, the card drops that traffic and the switchover does not work.

:::

Do not set a VLAN on the VF if Prisma will handle the VLANs: leave the tag to the router.

# 3. Make the VFs come back after a reboot

VFs disappear when the host reboots. To have them recreated on their own, put the commands in `/etc/network/interfaces`, on the physical port:

```
auto enp94s0f0
iface enp94s0f0 inet manual
    mtu 9000
    post-up echo 4 > /sys/class/net/enp94s0f0/device/sriov_numvfs
    post-up ip link set enp94s0f0 vf 0 mac 02:00:00:00:5e:00 trust on spoofchk off
```

The physical port must be up and have an MTU equal to or larger than the one used in Prisma.

# How to know it worked

```
lspci -nn | grep -i "virtual function"
```

The VFs show up in the list. Note the address of Prisma's VF (something like `0000:5e:10.0`): it is used in step 5.

# Next step

[Step 4: creating the VM](/s/wiki-en/doc/proxmox-vm-step-4-creating-the-vm-HXaFtSzxiD)
