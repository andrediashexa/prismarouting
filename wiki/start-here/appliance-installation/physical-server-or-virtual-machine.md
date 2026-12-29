# Physical server or virtual machine?

Prisma Routing runs both straight on a server (*bare metal*) and inside a virtual machine. This page helps you choose before you start.


:::info
**In short:** for production with heavy traffic, prefer a physical server. To test, evaluate or make use of a server that already runs Proxmox, a well-configured VM will do.

:::

# The difference, plainly

A router spends its day receiving packets from the network card and sending them back out. The less there is between the CPU and the card, the faster it works.

* **On a physical server**, Prisma talks to the card directly. Nobody sits in between.
* **In a VM**, the hypervisor sits in between: it shares the CPU with other VMs and, depending on how the card reaches the VM, packets go through a virtual switch first.

A well-configured VM gets very close to a physical server. A VM on default settings falls well behind.

# Which one to choose

| Situation | Recommendation |
|-----------|----------------|
| Production, many subscribers, heavy traffic | **Physical server** |
| Production on a server that already runs Proxmox, with a dedicated card or SR-IOV | **VM**, following every step of the guide |
| Lab, evaluation, learning the product | **VM**, a plain virtual card is fine |

# Next step

* Going with a physical server? Follow [Installing on a physical server](/s/wiki-en/doc/installing-on-a-physical-server-UbNQDIex5u).
* Going with a VM? Follow [Installing in a Proxmox VM](/s/wiki-en/doc/installing-in-a-proxmox-vm-4eY32LD4YN).
