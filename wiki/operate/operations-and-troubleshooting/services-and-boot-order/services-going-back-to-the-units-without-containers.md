# Services: going back to the units without containers

This page shows how to take the containers out and go back to the `vpp.service` and `frr.service` units. It takes two commands, and the box keeps answering through the card after them.

# The commands

```sh
systemctl disable --now prisma-routing-containers.service
systemctl enable --now vpp.service frr.service
```

The first turns the containers off; the second turns the units on. The three cannot run together, because they compete for the same sockets, the same hugepages and the same card.

# Why you can trust this path

These two commands are walked through at every release, on a really installed box, which is then checked: it answers through the card again and applies the saved configuration at boot again. A way back nobody has walked is not a way back.

# How to know it worked

The box answers through the card and, at the next boot, applies the saved configuration. With the units, `prisma-routing.service` also waits for the dataplane to accept commands before applying (see [when the dataplane gives up or is slow](/s/wiki-en/doc/services-when-the-dataplane-gives-up-or-is-slow-hDyuSUmakr)).

# Next step

[Self-test: the receive queues](/s/wiki-en/doc/self-test-the-receive-queues-w9FUg5N3Aa)
