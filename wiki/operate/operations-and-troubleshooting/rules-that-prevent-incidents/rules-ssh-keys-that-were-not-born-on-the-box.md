# Rules: SSH keys that were not born on the box

This page explains the self-test `[FAIL]` about the SSH host keys, why it is a security failure and how to generate new keys.

# What the self-test checks

The **host key** is the box's identity in SSH: your client stores its fingerprint and complains if it changes.

At every boot, the self-test compares the SSH host keys with the filesystem they are stored on. A file cannot have content older than itself. If the keys are older than the filesystem, they were not born on this box: they came ready-made, inside the system image. In that case, the self-test warns as a failure:

```
  [FAIL] the ssh host keys were not generated on this box
```

# Why it matters

A host key that came ready-made from outside is the same on every box installed from that medium, and its private half is wherever the medium is. Whoever has that half can impersonate this box in an SSH session, **and the administrator's client does not complain**: the fingerprint it stored is exactly the one it received.

# The same warning when logging in to the box

A racked box is reached over SSH, and nobody is looking at the console at boot. So the box repeats the warning in the banner, every time someone logs in to the VTY, exactly on the boxes where it is true:

```
This box's ssh host keys were not generated on it:
    ssh_host_ecdsa_key ssh_host_ed25519_key ssh_host_rsa_key
    they came in with the system image, so every box installed from that
    medium answers with this same key and the private half of it is in the
    published download. This ssh session can be impersonated and your client
    will not object, because the fingerprint it pinned is the fingerprint it
    was handed.
regenerate them, in a shell on this box ('start shell'):
    rm /etc/ssh/ssh_host_*_key /etc/ssh/ssh_host_*_key.pub
    ssh-keygen -A
    systemctl restart ssh

    every client that pinned the old fingerprint will then refuse to connect
    and report that the host key changed. That is this being fixed, not an
    attack, and it is the cost of fixing it.
```

The answer is measured at each login, not remembered from the last boot.

# The fix


1. Generate the box's own keys. At the console:

   ```
   rm /etc/ssh/ssh_host_*_key /etc/ssh/ssh_host_*_key.pub
   ssh-keygen -A
   systemctl restart ssh
   ```
2. On each machine that manages the box, delete the old entry with `ssh-keygen -R <box address>`.
3. On the first connection, check the new fingerprint by reading it from the box's console: it is the only place where it cannot have been swapped along the way.


:::warning
**After that, every machine that already had this box in** `**known_hosts**` **will refuse the next connection** and say the host key changed. That is the fix happening, not an attack, and it is its price.

:::

# How to know it worked

The warning disappears from the banner at the next login, without having to restart the box. At the next boot, the self-test says:

```
  [ ok ] the ssh host keys were generated on this box, not handed to it
```

# Neighboring lines, with another meaning

| Line | What it means | What to do |
|------|---------------|------------|
| `[FAIL] no ssh host keys in /etc/ssh: sshd cannot start` | there is no key at all. SSH does not come up, and the box is only reachable from the console | `ssh-keygen -A` followed by `systemctl restart ssh` |
| `[warn] cannot tell where these ssh host keys were made` | the filesystem does not record when each file was created, so there is nothing to compare against | nothing: it is not a defect, and it is not an endorsement either |

# Next step

[Rules: files that are not from the reported version](/s/wiki-en/doc/rules-files-that-are-not-from-the-reported-version-oKQ87MTtcG)
