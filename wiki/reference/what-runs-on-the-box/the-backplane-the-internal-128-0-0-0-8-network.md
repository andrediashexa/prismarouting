# The backplane: the internal 128.0.0.0/8 network

This page explains the internal network the containers use to talk to the system, and why it is isolated in a VRF.


:::info
**In short:** the **backplane** is the box's internal network, in 128.0.0.0/8, in a VRF of its own (`prisma-bp`, table 128) that ends in an unreachable route. That way it neither hides real internet addresses nor lets internal packets leak out.

:::

# What it is

The containers that need a network of their own talk to the system over an internal network, the **backplane**, in 128.0.0.0/8. It is the same prefix Juniper uses between the routing engine and the line cards.

|     |     |
|-----|-----|
| Where it lives | In the `prisma-bp` VRF (table 128), **never** in the main table |
| The system | 128\.0.0.1/8 |
| The management plane | 128\.0.0.2 |
| Table 128 ends in | An unreachable default route |

# Why in a VRF

128\.0.0.0/8 is real public space. In the main table, the box itself would lose the real servers in that prefix: measured, a server at 128.66.0.10 stopped answering the box.

In a VRF (a separate routing table), the box and the subscribers keep reaching those addresses normally.

# Why the unreachable route

Without it, what the VRF cannot answer falls into the main table, and packets with a backplane source leave the box. Measured: without the route, two packets from 128.0.0.2 reached the other side; with it, none.

# How to know it is right

The boot self-test checks the backplane. When it is right, it says:

```
  [ ok ] backplane: 128.0.0.0/8 in VRF prisma-bp, out of the main table
```

When it is not, the line is a `[FAIL]` that names the leak:

* a route through the backplane bridge in the main table;
* the bridge outside the VRF;
* or the table without the unreachable route.

# Next step

* [The system door service](/s/wiki-en/doc/the-system-door-service-4ZTjpRDfrJ)
