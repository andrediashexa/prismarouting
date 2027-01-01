# A card with no DPDK driver

This page explains the warnings that appear when a card has no DPDK driver. **DPDK** is the set of fast drivers the dataplane uses to talk straight to the card, without going through Linux.

Not every card has a DPDK driver. The onboard ports of many servers do not: those of the HP DL360 Gen9 (Broadcom BCM5719), for example. Intel X520, X710 and i350 do.


:::info
**In short:** a card with no driver works all the same, through Linux's driver, but slower. For subscribers, use a card with a DPDK driver.

:::

# The warnings

Prisma warns at login, in `show interface` and in `show hardware`:

| Warning | What it means |
|---------|---------------|
| `NOT LOADED BY DPDK` | The port forwards, but without DPDK's switching capacity. The processor copies every packet. It suits tests, management and light traffic. |
| `NOT IN THE DATAPLANE (VPP)` | The port switches and routes nothing. Only Linux has it. |

The card the box is reached on stays with Linux.

# Two other cases

* **DPDK has a driver, but cannot start the card.** The warning says `which could not start it`. The box gives the card back to Linux's driver and goes on working. The cause may be the card's firmware or, on HP ProLiant servers, memory the server itself reserves. `system dataplane restart` tries DPDK again.
* **Linux has no driver either.** The card does not become an interface, and the warning shows it by its PCI address.

# See also

* [Check which card the dataplane took](/s/wiki-en/doc/check-which-card-the-dataplane-took-G25CKp7a02)
* Go back to [The dataplane card](/s/wiki-en/doc/the-dataplane-card-which-one-the-box-claims-and-how-to-choose-83iOHg5ZqD)
