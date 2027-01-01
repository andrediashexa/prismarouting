# The other show commands: configuration and interfaces

This page lists the configuration and interface `show` commands that have no page of their own. Use it to check what is configured, what is about to change and how the ports are doing.


:::info
**In short:** the **candidate** is the configuration you are editing; the configuration **in effect** is the one the box is using. `show configuration` shows the first, `show running-config` the second, and `show configuration compare` the difference.

:::

# Example

```
prisma> show running-config interface ens16.3002
```

It shows only the block of interface `ens16.3002`, as it is in effect. The full output is in [show interface: the dataplane interfaces](/s/wiki-en/doc/show-interface-the-dataplanes-interfaces-bv2Q4byh0N).

# Configuration

| Command | Shows |
|---------|-------|
| `show configuration` | The candidate configuration; in operational mode, where there is no candidate, the one in effect |
| `show configuration compare` | The differences between the candidate and the configuration in effect, or `no differences` |
| `show configuration pending` | What the saved file holds for a card the box did not have at boot, left waiting for it (see *Commit, rollback and save*) |
| `show running-config` (or `show run`) | The configuration in effect, CGNAT and routing |
| `show running-config interface <name>`, `show configuration interface <name>` | Only the block of one interface, as it is in effect or in the candidate |
| `show this` | The configuration of the level you are at. See [show this and show configuration](/s/wiki-en/doc/show-this-and-show-configuration-what-is-configured-aHs5Bvva8J) |
| `show rollback` | The available committed revisions, with date and comment |

# Interfaces and cards

| Command | Shows |
|---------|-------|
| `show interface [<name>]` (or `show interfaces`) | The dataplane interfaces; with the name, one interface in detail, with the counters |
| `show interface terse`, `description`, `utilization` | The three interface readings: administrative and link state, description, and how much is passing right now |
| `show interface drops` | Why each interface dropped what it dropped, including what no counter explains |
| `show interface transceiver`, `show interface <name> transceiver` | Each port's module: identity, temperature, voltage, bias, TX and RX power and the module's thresholds |
| `show hardware` | The box's physical network cards, with PCI address, driver, link and **which of them carries the default route** |
| `show lacp` | The LACP bundles: each member and whether it is in the bundle |
| `show tunnel [<tunnel>]` | The tunnels: kind, ends, tables, MTU, MSS, and whether they encrypt. GRE and IPIP show as `NOT ENCRYPTED` |

The interface commands are explained in [show interface: the dataplane interfaces](/s/wiki-en/doc/show-interface-the-dataplanes-interfaces-bv2Q4byh0N), and `show hardware` in [show hardware and show version](/s/wiki-en/doc/show-hardware-and-show-version-the-cards-and-the-versions-n70eYTDJRD).

# See also

* [The other show commands](/s/wiki-en/doc/the-other-show-commands-YB5CK9t6oP) — the guide to these pages
