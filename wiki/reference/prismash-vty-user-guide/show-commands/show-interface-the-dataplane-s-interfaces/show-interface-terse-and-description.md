# show interface terse and description

This page shows the two short interface lists: `terse`, which separates the configured state from the cable state, and `description`, which says what each port is for. Use them when something is wrong and you need to know, at a glance, whether the port went down or someone brought it down.


:::info
**In short:** `Admin` is what someone configured; `Link` is what the cable is doing. up/down is the cable, the transceiver or the other side. down/down is `shutdown`. At the end, the box names the interfaces configured up with link down.

:::

# `show interface terse`: administrative and link, separated

```
prisma> show interface terse
  Interface                  Admin  Link   Proto  Local
  enp1s0                     up     up     inet   203.0.113.1/24
  enp2s0                     up     down   -      -

  2 interface(s) on the dataplane can forward
  enp2s0: configured up, link down - that is the wire or the far end, not this configuration
```

| Column | What it means |
|--------|---------------|
| `Admin` | The state someone configured |
| `Link` | What the link is doing |
| `Proto` | `inet` for IPv4, `inet6` for IPv6 |
| `Local` | The address   |

## How to read `Admin` and `Link`

| `Admin` | `Link` | What it is |
|-------|------|------------|
| `up`  | `up` | Normal     |
| `up`  | `down` | **It is the cable, the transceiver or the other side**: the configuration is up |
| `down` | `down` | Someone typed `shutdown` |

**Why two columns.** They are two facts, and the difference between them is the fault. A single "state" column does not tell *someone applied* `shutdown` apart from *the fiber was cut*, and this is exactly the listing you open when something is wrong. That is why the box also names, at the end, the interfaces configured up whose link is down: it is the table's conclusion, stated so you do not have to look for it.

## Sub-interfaces and several addresses

* **Sub-interface:** it is not hardware, and the dataplane reports no link for it. Its link is **the parent's**, and that is what the column shows. An ISP's subscriber ports are all sub-interfaces, and an empty column exactly on them would be useless.
* **One address per line:** an interface with IPv4 and IPv6 appears on two lines, with `inet` and `inet6` in the `Proto` column, and the name written only once.

# `show interface description`: what each port is for

```
prisma> show interface description
  Interface                  Admin  Link   Description
  enp1s0                     up     up     ASSINANTES PON-3
  enp2s0                     up     down   TRANSITO Vivo AS26599

  2 of 2 interface(s) described
```

* The last line counts how many interfaces have a description.
* You write the description with `description <text>` inside `interface <name>`.
* It is stored as the **interface's tag in the dataplane itself**, spaces and all. It survives a VTY restart and says the same thing to whoever queries the dataplane by another path.
* The column sits next to `Admin` and `Link` on purpose: the question *"what is this port?"* almost never comes alone. It comes with *"and is it working?"*.

# See also

* [show interface: the dataplane's interfaces](/s/wiki-en/doc/show-interface-the-dataplanes-interfaces-bv2Q4byh0N) — the overview
* [Interface: shutdown and no](/s/wiki-en/doc/interface-shutdown-and-no-zzE6vNGoUL) — what `shutdown` brings down
