# VM: MTU and queues of the virtual card

This page explains two things the virtual card imposes on the box: the maximum frame size (MTU) and how many receive queues it has.

# The MTU the virtual card carries

The **MTU** is the largest packet an interface accepts. Every virtual card the hypervisor configures advertises a maximum, usually 1500.

Since 0.152.1 the box starts every interface with no `mtu` at **1500**, its default. So an ordinary virtual card already accepts the port. A card that cannot take even that value refuses the port: it stays in error and forwards nothing.

| What the box does | Consequence |
|-------------------|-------------|
| Reads, at boot, the maximum of each card it is going to take | The number comes from the hypervisor, not from a guess |
| When a card it takes has a maximum **below 1500**, makes **all** interfaces start at the **smallest** maximum among the cards taken | On a VM with a 1400 card next to a 9000 one, the 9000 card also starts at 1400 |
| Accepts `mtu <n>` in the interface block afterwards | That is how you raise the port that carries more |

To carry frames larger than 1500 in a VM:


1. Raise the MTU of the virtual card, in the hypervisor.
2. Configure `mtu <n>` on the interface. The box reads the card's new maximum on the next boot.


:::info
A box installed before 0.152.1 stays at 9000: the upgrade wrote `mtu 9000` on its interfaces.

:::

# Multiple queues on the virtual card (multiqueue)

The **workers** are the cores the dataplane uses to process packets. Each queue of the card delivers packets to one worker. The box asks the card how many queues it has, and only that number of workers receive packets from it.

A virtual card with **one** queue on an eight-core VM makes one worker receive everything. The boot report says so on one line per card, with the limit, instead of leaving the box slow without explanation.

| Queues on the virtual card | Workers that receive packets |
|----------------------------|------------------------------|
| 1                          | 1, whatever the number of cores |
| Equal to or greater than the number of workers | All                          |

To make use of the VM's cores, enable multiple queues on the virtual card in the hypervisor (the option is usually called *multiqueue*), with a number equal to the number of workers. The box rereads the queues on every boot.

# Next step

[VM: shutting down and the QEMU agent](/s/wiki-en/doc/vm-shutting-down-and-the-qemu-agent-GwQxY4NLmY)
