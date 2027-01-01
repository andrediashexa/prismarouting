# Management in its own VRF

This page explains `system` > `management` > `vrf`, which puts the box's own services (SSH, API, SNMP) in a management VRF. Use it when the main table must be free for the subscribers' default route.


:::info
**In short:** since 0.152.4, management can live in a VRF of its own. The management card goes into the VRF like any interface, and `system` > `management` > `vrf <name>` makes the box's services follow it. It takes effect at `commit`: use `commit confirmed`.

:::

A **VRF** is a separate routing table inside the same box, as if it were another router.

# What changes

* The management card goes into a VRF like any interface, with its routes in the `vrf <name>` block.
* `system` > `management` > `vrf <name>` makes the box's own services follow it. **Without it**, the card is in the VRF and the box does **not** answer on it.
* **With it**, SSH, the API and SNMP answer on the VRF's addresses.
* What the box itself originates — DNS, NTP, `system upgrade` downloads, SNMP notifications, `system` > `logging` — leaves through the management routes, unless the main table has a specific route to the destination.
* IPFIX over UDP, which the dataplane sends, still leaves through the main table.

# Where the example is

The full example, with the VRF and the management card, and the case of a management card only Linux has (a virtual machine's virtio card), are in [Interface configuration](/s/wiki-en/doc/interface-configuration-1Pq7NRieCn).

# When it takes effect and what is refused

* It takes effect at `commit` and again at every boot.
* `commit check` refuses a VRF the configuration does not create with `vrf <name> table <n>`.
* In the commit that turns it on, `commit check` refuses a VRF with no interface in it.


:::warning
**Use** `**commit confirmed**`**.** If the session that made the commit loses access, nobody confirms, and the rollback takes the card out of the VRF and returns management to the main table. Taking management out of the VRF ends the SSH sessions opened through it; the box serves new ones through the main table.

:::

# How to know it worked

`show system management` shows the configured VRF and what the system has in effect.

# Next step

* [SSH: port, addresses and root login](/s/wiki-en/doc/ssh-port-addresses-and-root-login-cQbv04bcQZ)
