# Reinstalling from the medium

This page shows how to take the box to a new version by reinstalling from the medium, when the upgrade package refuses. It is part of [Taking the box to a new version](/s/wiki-en/doc/taking-the-box-to-a-new-version-spJOdnrvOD).


:::info
**In short:** reinstalling **wipes the entire disk**. Before that, take the configuration off the box, check that the records are already on the collector and that the trail has a remote copy, and decide the new passwords and communities. Then install, type the configuration back in, `commit`, `save`, and recreate accounts and communities.

:::


:::warning
**Reinstalling wipes the entire disk, including the log volume.** That volume holds:

* the **configuration trail**, which lets you say which pool definition was in effect at a past instant. Without it, the answer to a court order about last month is no longer defensible;
* the **exporter spill**, records the collector has not received yet;
* on a box that is the BNG, the **PPPoE session history**, which says who held each inside address.

The block records themselves are not kept here: the box exports them. What is on the volume dies in the reinstallation and **no command in this product brings it back**. A reinstalled box is still answerable for the year of retention that was already running.

:::

# What does not survive

| What | Survives reinstallation? |
|------|--------------------------|
| The configuration in effect | **No.** You need to take it off the box and type it back in |
| Account passwords and SNMP communities | **No**, and you cannot copy them from the screen: the box masks them when printing the configuration |
| Rollback revisions | **No**                   |
| The configuration trail, the exporter spill and the PPPoE session history | **No**                   |
| What has already been exported to an IPFIX collector | **Yes**: it is off the box, and the reinstallation does not reach it |
| What has already been copied to a remote syslog | **Yes**, for the same reason |

The last two lines are the reason for the order of the steps below: what survives is exactly what was already off the box before anyone typed `yes`.


:::info
**Coming from HexaRouting?** The Prisma Routing package always refuses that box, and there are two extra precautions before the `yes`. See [Coming from HexaRouting: accounts and the records volume](/s/wiki-en/doc/coming-from-hexarouting-accounts-and-the-records-volume-mCNFTZfYQh).

:::

# Step by step

## 1. Note the running version

```
prisma> show version
```

Keep the whole output in the change ticket.

## 2. Take the configuration off the box

```
prisma> show running-config
```

It is what is in effect at this instant. Copy the whole output out of the session: it is written to be typed back at the prompt, one line at a time, and it is the only export format there is.


:::warning
**Passwords and SNMP communities come out masked.** The box does not print password hashes or SNMP communities on screen, on purpose: a hash that shows up on a shared screen during an incident is a hash that has left the company.

The consequence is that the copy you took **restores no access at all**. After reinstallation, accounts and communities are set again, by hand. Decide what they will be **before** the window.

:::

## 3. Check that the records are already off the box

**BPA mode.** Allocation events go to the IPFIX collector while the box works, and what has already reached the collector is not affected. What dies is what exists only on the box's volume. If export is stopped or lagging, the gap between the collector and the box is what you will lose. Check with `show cgnat logging` that there is no pending spill.

**Deterministic mode.** There is no allocation to export: the evidence is the algorithm plus the configuration that was in effect, and it is the trail that says which one it was. Check the trail and compare the head digest with the copy in your remote syslog:

```
show cgnat history verify
  7 entries checked, chain intact
  head  seq 7 sha256 4e98de83…81f4
```


:::warning
If there is no remote copy of the trail, **stop here**. It cannot be rebuilt afterwards.

:::

## 4. Install from the new medium

The procedure is that of [Appliance installation](/s/wiki-en/doc/appliance-installation-gliHrNahhB) and does not change. Three points are different when the machine is not new:

* **The target disk is the same as before**, with everything on it, and confirming with the word `yes` wipes the entire disk.
* **The question about how many gigabytes go to the log volume is asked again.** Answer at least the same number as before. Answering less leaves less room for the trail, for the exporter spill and, on a box that is the BNG, for the PPPoE session history, without anything warning you.
* **If the box had a records mirror on two disks**, the second disk is asked about again and wiped by the same `yes`.

## 5. Type the configuration back in

Log in with the password set during installation and type, in configuration mode, the configuration you took in step 2.

`commit` makes it take effect now; `save` makes it survive the next boot. They are different things and both are necessary: a box that received the configuration and did not save comes back empty at the first reboot.


:::warning
**Remote changes go with** `**commit confirmed**`**.** A freshly installed box is a box on which no one has yet checked which interface is which, and it is exactly where an address in the wrong place cuts off the access of whoever is typing.

:::

## 6. Set again what came out masked

Recreate the accounts and their passwords, and the SNMP communities. None of this came in the copy from step 2, and a box that routes without your NMS seeing it is a box no one will notice getting sick.

# How to know it worked

* The first boot's self-test comes out **without any** `**[FAIL]**` **line**.
* `show version` answers with the new version, and the `plugin` line matches it.
* `show running-config` brings back what you typed, comparable line by line with the copy from step 2, except for the masked values.
* A real subscriber browses, and `show cgnat subscriber` with their IP answers with the public address and the port range.
* The NMS queries the box over SNMP again.

# See also

* [Taking the box to a new version](/s/wiki-en/doc/taking-the-box-to-a-new-version-spJOdnrvOD) — the page that brings this subject together
