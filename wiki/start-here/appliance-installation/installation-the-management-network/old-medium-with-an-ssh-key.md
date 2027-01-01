# Old medium with an SSH key

This page explains the warning the installation gives when the medium carries SSH host keys. **Host keys** are what identify the box to whoever connects over SSH: they must be unique to each box.

# The problem with old media

Old media of this product came with the SSH host keys already made inside the image. Every box installed from one of those media answered with the same key, and its private half is on the medium itself.

# What the installation does

Those keys do not go to disk: the installation deletes what came on the medium and generates a new pair, for this box. When the medium carries keys, it says so on the console:

```
==>   this medium carries ssh host keys; they are not going on the disk:
==>     ssh_host_ecdsa_key ssh_host_ed25519_key ssh_host_rsa_key
==>   every box installed from this medium answers with them
```

A new medium carries no key at all, and in that case the installation says nothing of the kind.


:::warning
**The freshly installed box is clean; the warning is about the medium.** The other boxes installed from that same medium keep answering with that key until someone generates new keys on each one. The procedure, and what it costs those who manage them, are in [Operations and troubleshooting](/s/wiki-en/doc/operations-and-troubleshooting-kql3GmIqmX), in the section about the self-test saying the SSH keys were not generated on the box.

:::

# See also

* Go back to [Installation: the management network](/s/wiki-en/doc/installation-the-management-network-tIZsub3Og8)
