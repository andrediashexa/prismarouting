# Services: the containers and the VTY

This page explains where the VTY runs, what it can do on the host and what the box prepares before bringing up the containers.

# The VTY runs in the management container

The VTY runs in `prisma-routing_mgmt_1`. Login lands in it with the user's own user and groups, so each account's role is the same as before.

The container has only its own internal network, which reaches the host and nothing beyond it. It reads from the host, read-only, what the VTY needs to know about the box: the cards, the routes, the cores, whether the box is on the installation medium.

# What acts on the host goes through the host

| Command | Where it runs |
|---------|---------------|
| `ping`, `traceroute`, `mtr` | they go out through the host's network |
| `install`, `system upgrade`, `system dataplane restart` | they run in the host's VTY, in the same terminal. For an account with `operator` that is not root, the upgrade and the dataplane restart run on the host as a unit of their own, and the VTY shows what it writes |
| `start shell` | opens a shell on the host, only for `root` and for accounts with the `administrator` role. Any other account gets the refusal, and a command it passes through `ssh` is executed by the VTY, with its role, and not by a shell |


:::info
**Nobody gets locked out.** If the container is not up, the VTY runs on the host. To move the VTY back to the host on a box: `touch /etc/prisma-routing/vty-on-host`.

:::

# What the unit does before bringing up the containers

Each of these steps exists because a box that skipped it came up wrong:


1. **Loads the images** the medium brought (`/usr/lib/prisma-routing/images.tar.gz`) and writes the tag it found where compose reads it. Without this, the box would ask a registry for an image, and an appliance has no route to any.
2. **Writes the device node of the card** this boot bound, because which node it is depends on the driver the box managed to use.
3. After coming up, **hands the binary API segment to the** `**vpp**` **group**. That is what lets an operator account configure the box.

# Two decisions worth understanding

* **No unit "pulls in" a dataplane.** `Requires=` and `Wants=` *start* what they name: on a containerized box, that would bring up a second dataplane beside the one running. What exists is `After=`, which only orders.
* **There is no** `**ExecStop**` **that erases configuration.** The configuration lives in VPP. Stopping the service does **not** erase production pools: removing a pool is an operator action, through the VTY.

# Next step

[Services: when the dataplane gives up or is slow](/s/wiki-en/doc/services-when-the-dataplane-gives-up-or-is-slow-hDyuSUmakr)
