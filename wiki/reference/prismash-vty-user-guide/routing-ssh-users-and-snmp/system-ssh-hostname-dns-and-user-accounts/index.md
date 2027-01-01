# System, SSH, hostname, DNS and user accounts

This page is the map of the machine's own configuration: the card handed to the dataplane, the hardware, the event log, management, SSH, the box name, DNS and the accounts. It is part of [Routing, SSH, users and SNMP](/s/wiki-en/doc/routing-ssh-users-and-snmp-jjxcPssV72).


:::info
**In short:** almost everything in `system` only takes effect from the **next boot** or the next dataplane start: `commit` records the choice and restarts nothing. The exceptions are `system` > `logging` and `system` > `management`, which take effect at `commit`.

:::

# The `system` block

The **dataplane** is the part of the box that forwards packets. It needs a network card of its own, which you name in `system` > `dataplane`.

## Example: hand a card to the dataplane

```
configure
 system
  dataplane
   interface enp2s0
   exit
  exit
 commit
```


1. `system` > `dataplane` enters the dataplane block.
2. `interface enp2s0` hands the card `enp2s0` (the name Linux gives it) to the dataplane, at its next start.
3. `commit` records the choice. Nothing is restarted now.

## All the `system` commands

| Command | Where | What it does |
|---------|-------|--------------|
| `interface <card>` | `system` > `dataplane` | hands this card, by the name **Linux** gives it, to the dataplane at its next start; a name Linux does not have is refused with the list of the ones it has |
| `no interface` | `system` > `dataplane` | the box stops claiming a card at the next dataplane start |
| `control-plane`, `main-thread`, `workers`, `cgnat-workers` | `system` > `cpu` | the processor cores per role |
| `control-plane`, `buffers` | `system` > `memory` | the memory per role |
| `unsupported-sfp allow` | `system` > `hardware` | the ixgbe card (X520 and family) accepts an SFP+ module Intel has not qualified; `no unsupported-sfp` returns to the default, which refuses |
| `rx-ring <n>`, `tx-ring <n>` | `system` > `hardware` | the receive and the transmit ring of each queue of the card, in descriptors (default 1024); the box refuses what the installed card does not take; `no rx-ring` and `no tx-ring` return to the default |
| `host <address> [...]` | `system` > `logging` | sends the box's event log to a syslog; takes effect **at commit** |
| `vrf <name>` | `system` > `management` | the box's own services move into the management VRF; takes effect **at commit** |

All of them, except `logging` and `management`, take effect from the next boot or the next dataplane start: `commit` records the choice and **restarts nothing**. `cpu` and `memory` are explained in [Sizing and requirements](/s/wiki-en/doc/sizing-and-requirements-IHPnUSMSom), and the choice of card in [Interface configuration](/s/wiki-en/doc/interface-configuration-1Pq7NRieCn).

# Pages on this topic

| Page | What it answers |
|------|-----------------|
| [Hardware: unqualified SFP+ module and card ring](/s/wiki-en/doc/hardware-unqualified-sfp-module-and-card-ring-st0VkeajRH) | `unsupported-sfp allow`, `rx-ring` and `tx-ring` |
| [Sending the event log to a syslog](/s/wiki-en/doc/sending-the-event-log-to-a-syslog-eZ7guip5pT) | `system` > `logging`: destinations, options and how to check |
| [Management in its own VRF](/s/wiki-en/doc/management-in-its-own-vrf-yMAhsq0wSi) | `system` > `management` > `vrf` |
| [SSH: port, addresses and root login](/s/wiki-en/doc/ssh-port-addresses-and-root-login-cQbv04bcQZ) | The SSH settings and the locks against locking yourself out |
| [Box name and DNS](/s/wiki-en/doc/box-name-and-dns-7visFUKWBV) | `hostname`, `dns server` and what happens to a command over ssh |
| [User accounts and roles](/s/wiki-en/doc/user-accounts-and-roles-DgKcPtPbci) | `user`, `role`, `operator`, keys and passwords |

# See also

* [Routing, SSH, users and SNMP](/s/wiki-en/doc/routing-ssh-users-and-snmp-jjxcPssV72) — the page that groups this topic
