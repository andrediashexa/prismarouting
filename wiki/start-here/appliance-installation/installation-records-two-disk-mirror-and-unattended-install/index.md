# Installation: records, two-disk mirror and unattended install

This page covers three installation choices: the volume where the records live, the mirror of that volume on two disks, and installing without questions. It is part of [Appliance installation](/s/wiki-en/doc/appliance-installation-gliHrNahhB).


:::info
**In short:** the box does not keep connection records, it exports them. The log volume holds the configuration trail and whatever the collector has not received yet. With a second disk, you can mirror this volume. To install without questions, use an answers file.

:::

# Roadmap

| Page | What it answers |
|------|-----------------|
| [The log volume](/s/wiki-en/doc/the-log-volume-E5S5mE4ZOx) | The three partitions, what lives on the log volume and how to choose its size |
| [Mirroring the log volume on two disks](/s/wiki-en/doc/mirroring-the-log-volume-on-two-disks-mrXFpucm5W) | Why only this volume is mirrored, and how the self-test shows the mirror state |
| [Unattended installation](/s/wiki-en/doc/unattended-installation-Fp8qzFWaqE) | The kernel command line parameters and the answers file |

# See also

* [Appliance installation](/s/wiki-en/doc/appliance-installation-gliHrNahhB): the page that brings this subject together
* [Log volume and the records partition](/s/wiki-en/doc/log-volume-and-the-records-partition-QQhSkoFkKs): how much log each CGNAT mode generates
