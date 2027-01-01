# What the self-test says about management

This page explains each line the boot self-test writes about the management network. At every boot it reads **the same file** the installer wrote, and reports what happened with it.

| Line in the self-test | Meaning |
|-----------------------|---------|
| `[ ok ] managed on enp1s0 (dhcp)` | With the address and route printed below |
| `[warn] enp1s0 is up with no default route` | It has an address, no default route, and no gateway was asked for |
| `[FAIL] ... has an address and no default route` | **The gateway you answered did not take.** The line names the gateway that did not go in |
| `[FAIL] ... has no address` | DHCP with no reply, or `ifup` failed |
| `[FAIL] management network: this box has no card called enp1s0` | The installation card is no longer in the box. Lists the ones that are |
| `[FAIL] no management network: nothing was ever written for one` | Medium up to 0.72.0. The line carries the commands that fix it from that console |
| `[info] no management network was asked for at install time` | You answered `none`, and the box really is console-only |
| `[warn] no management network was asked for, and this box is on one anyway` | You answered `none`, but Linux has a card with an address, and it is a card the dataplane claims at the next boot |


:::success
**The address is printed at every boot.** That is half the reason DHCP can be the default: a box whose address nobody chose still tells whoever is standing in front of the serial console where to `ssh`.

:::

# Next step

[Old medium with an SSH key](/s/wiki-en/doc/old-medium-with-an-ssh-key-2LHx8TV0av)
