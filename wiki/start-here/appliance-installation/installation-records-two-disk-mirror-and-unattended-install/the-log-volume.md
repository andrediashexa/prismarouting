# The log volume

This page explains how the installer splits the disk, what lives on the log volume and how to choose its size.

# The three partitions

The disk is split into **three** partitions, not two:

| Partition | Content |
|-----------|---------|
| ESP       | 512 MB  |
| root      | The rest, minus the records |
| `/var/log/prisma-routing` | What the operator asked for |

# What lives on the log volume

**This box does not keep connection records.** It **exports** them, over IPFIX (the standard flow log format) on UDP or TCP, or over syslog, and keeps none. Whoever keeps them for the year the Marco Civil (Brazil's Law 12.965/2014; retention requirements differ by country) requires is the collector (the server that receives the records).

What lives on this volume:

* the **configuration trail**, which is small and is the dated proof of what the box was configured to do;
* the **spill**: what the exporter writes while the collector is unreachable.

If both lived on the root, they would share space with everything the box needs to work. A collector unreachable for a week would stop the box from writing its own configuration. With its own filesystem, a full log volume is just a full log volume.

# How to choose the size

The default is arithmetic, not a guess. The installer shows:

```
  The configuration trail and the export spill go on their own
  filesystem, so that a full log cannot stop the box working. This box
  does not keep connection records: it exports them, and whoever keeps
  them for the year the law asks for is the collector. What this size
  buys is how long the box can spill while a collector is unreachable.
  The arithmetic is in
  /usr/share/doc/prisma-routing/logging.md once this box is installed.
  This disk is 240 GB; at most 231 GB can go to this volume.
Gigabytes for the trail and the export spill [30]:
```

The size buys how long the box can hold out with the collector down:

* The *spill* ceiling is this volume, less the larger of 1 GB and a tenth, kept back for the trail.
* 30 GB give about 267 days of collector outage over IPFIX on TCP at 200 thousand subscribers in dynamic mode (about 106 MB/day on that wire), or about 53 days over syslog.
* With both enabled, half each.
* **Deterministic mode exports almost nothing** and needs almost none of this. That is why it is a question and not a constant.
* The root never gets less than 8 GB. A size that would leave it with less is refused with the arithmetic, instead of accepted and discovered later.


:::info
The volume is mounted with `nofail`. A box that does not come up because this volume went missing is a box nobody can get into to find out why: it comes up and complains. That is why the boot self-test **reports where the volume is**. Without that, a box whose volume did not mount would go back to writing on the root silently.

:::

# Next step

[Mirroring the log volume on two disks](/s/wiki-en/doc/mirroring-the-log-volume-on-two-disks-mrXFpucm5W)
