# Hardware: unqualified SFP+ module and card ring

This page shows two hardware settings in `system` > `hardware`: accepting a third-party SFP+ module on an Intel ixgbe card, and increasing the card's receive or transmit ring. Both only take effect from the next boot.


:::info
**In short:** `unsupported-sfp allow` makes the ixgbe card accept a module Intel has not qualified. `rx-ring` and `tx-ring` increase the card's ring when `rx-miss` or `tx-error` grow without the link being saturated. Run `save` before rebooting.

:::

# Unqualified SFP+ module on an ixgbe card

The `ixgbe` driver (Intel X520, X540, X550 and family) refuses the whole card when the SFP+ module is not on its list. The card disappears from Linux and never reaches the dataplane, and the boot journal says:

```
ixgbe 0000:01:00.0: failed to load because an unsupported SFP+ or QSFP module type was detected.
```

With a third-party module, which is common, or with a module that is sometimes misread, turn on acceptance:

```
configure
 system
  hardware
   unsupported-sfp allow
   exit
  exit
 commit
```

* It takes effect from the next boot: the box puts `ixgbe.allow_unsupported_sfp=1` on the kernel command line, which the driver reads when it loads.
* `show system hardware` shows what is configured and what the current boot has.
* Intel warns that a module it has not tested may be unstable; that is why it comes turned off. `no unsupported-sfp` returns to the default, which refuses.

# The card ring: `rx-ring` and `tx-ring`

Each queue of each card has a receive ring and a transmit ring, measured in **descriptors**: how many packets the card holds while the dataplane has not fetched them (RX) or while it cannot send them yet (TX). Think of a waiting line: a bigger ring can take more people arriving at once.

The driver default is 1024. A bigger ring absorbs short bursts at the cost of a little memory. It is the first thing to try when `rx-miss` or `tx-error` in `show interface` grow without the link being saturated.

## Example

```
configure
 system
  hardware
   tx-ring 2048
   exit
  exit
 commit
```

## What each card accepts

A number the installed card does not accept is refused right away, saying what it accepts:

```
error: hardware: tx-ring must be 64 to 8192, a multiple of 8 on ixgbe
```

| Card | What the ring accepts |
|------|-----------------------|
| Intel X520, X540, X550 and family (`ixgbe`) | 64 to 8192, a multiple of 8 |
| Intel X710, XL710 and family (`i40e`) | 64 to 8160, a multiple of 32 |
| Mellanox ConnectX (`mlx5`) | a power of 2, from 64 up to the maximum the card firmware reports |

* With more than one card handed to the dataplane, the number applies to all of them, and the box applies the limit of the most restrictive one.
* A card the table does not know is treated with what all families accept, a power of 2 from 64 to 4096, and the screen says it does not know it.

## When it takes effect

The ring is read when the dataplane starts, so it takes effect from the next boot: `commit` records the number and **restarts nothing**.


:::warning
**It only takes effect if the file is saved.** The boot reapplies the saved file, and a file without the ring undoes it. Run `save` before rebooting; `commit` warns when it is missing.

Restarting the dataplane stops forwarding and discards the port blocks and sessions of **all** subscribers. Do it in a maintenance window.

:::

# How to know it worked

`show system hardware` says which cards the dataplane claimed, what each one accepts and what is configured:

```
cards the dataplane claims:
  0000:3b:00.0
    driver family ixgbe
    PCI ID 8086:154d
  a ring takes 64 to 8192, a multiple of 8
configured, in effect from the next reboot:
  unsupported SFP+     refused, ixgbe's default
  RX ring              set to 4104
  TX ring              set to 2048
this boot:
  unsupported SFP+     refused, ixgbe's default
```

To know whether the bigger ring helped, compare the **rate** of `tx-error` (how much it went up, divided by the packets sent in the same interval) before and after, at the same traffic hour. The counter alone only grows and tells you nothing.

# Next step

* [Sending the event log to a syslog](/s/wiki-en/doc/sending-the-event-log-to-a-syslog-eZ7guip5pT)
