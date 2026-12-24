# Rules that prevent incidents

The operating rules that exist because something once took a box down. This page is part of [Operations and troubleshooting](/s/wiki/doc/operations-and-troubleshooting-kql3GmIqmX).

# Rules that prevent incidents

## Which card the dataplane takes, and which stays with Linux

DPDK takes the NIC away from Linux: the card the dataplane takes stops existing for the system, and whatever reached the box through it now arrives through the pair the dataplane keeps on the Linux side.

Without anyone configuring anything, the box takes **all** the network cards it has, except **one reserved for Linux** — the management network given at installation; whoever answered `none` there, which is the installer default, reserved none. The reserve never keeps the last card: on a single-card box, that card goes to the dataplane, and the management address goes with it to the pair on the Linux side, with the same MAC and the same gateway. `show hardware` says which cards the box took, which one carries the default route, and why.

The way back — address, MAC and gateway — is read **from the card itself, at the boot that takes it**, before it leaves Linux. A card whose way back cannot be read **is not taken**. And if the dataplane cannot come up, the box gives the cards back to the kernel driver on its own.

To choose the card by hand — on a machine with several cards, where only one carries subscribers —, say which one under `system` > `dataplane`:

```
configure
system
dataplane
interface enp2s0
commit
```

The named card is taken **whatever route it carries**, and becomes the only one. There is no longer a refusal at the prompt for being the card you are connected through: a new box is configured at the console, and that is where this decision is made. `no interface`, in the same place, hands the choice back to the box — the automatic rule above.


:::warning
`**commit**` **stores the choice and does not restart the dataplane.** The card changes owner at the next boot, or with `system dataplane restart` — both bring forwarding down for a few seconds and throw away every subscriber's port block. The `commit` itself says whether the chosen card is the one carrying your session. Choose the window.

:::

## A remote change goes with a safety net

```
commit confirmed 5
```

It applies now and undoes itself in 5 minutes if you do not confirm. If the change cuts your own access, the machine recovers.

The deadline belongs to the **equipment**, not the session: leaving the VTY, losing SSH, closing the console or restarting the machine does not cancel the undo. Only `commit` cancels it. And three changes become `commit confirmed 10` even without you asking — anything in `ssh`, anything in `user`, and a `commit cutoff` —, because those are the ones that can cut the session you are typing in.

Handing the card the box is reached through to the dataplane is **not** among them: the box reads the way back from the card at the boot that takes it, and there is no window at all to confirm that handover. **A procedure that says to restart, log back in and type** `**commit**` **to keep the card no longer applies**, and the extra `commit` does nothing.

## `commit` is not `save`

`commit` makes it take effect now. `save` writes it to disk. A configuration that was committed and not saved **disappears at the next boot**.

## Before touching a pool prefix

```
show configuration compare    what changes
commit check                  validates without touching the equipment
commit                        applies, or refuses if there is re-mapping
```

`commit check` reports the re-mapping: the exact count and two example subscribers, without touching the equipment. If it appears, you will drop every subscriber of that pool when applying. That is expected — but it has to be a decision, with a window. The plain `commit` refuses the change until it is asked for by name, with `commit remap`.

## Recovering a box that became unreachable

If the dataplane took the card the box was managed through and the way back did not work, the box left the network the instant the dataplane came up. From the console, point the dataplane at the subscriber card, and only at it:

```
prisma> configure
prisma# [edit] system
prisma# [edit system] dataplane
prisma# [edit system / dataplane] interface enp2s0
prisma# [edit] commit
prisma# [edit] exit
prisma> save
```

With one card named, all the others stay with Linux. **Then restart** — or use `system dataplane restart`, which gives all the cards back to the kernel, redoes the choice and brings the dataplane up again.


:::warning
Restarting is not overcaution: `commit` only stores the choice, because changing the card's owner brings down forwarding and every subscriber's port block. You choose the window — and until then the card stays with whoever had it.

:::

A box with no dataplane interface looks like a working box — it answers, logs and accepts configuration, it just does not forward. That is why the self-test says it has no dataplane interface and says what to type to give it one.

## The self-test says the card was handed over and nothing carries the address

When the dataplane takes the card the box is reached through - on a single-card box, that is what happens without anyone asking -, the box reads from that card, in the same boot and before taking it from Linux, the management path it will need back: the address with the mask, the MAC and the gateway. That address goes back to the interface's `linux_cp` pair, and the default route to Linux behind it. That pair is how the box is reached from then on.

If the pair does not exist, there is nowhere for the address to go back to. The box comes up forwarding and **with nobody able to reach it** - only from the console, where it physically is. The self-test says so on the console, at every boot, and says it as a failure, not as a warning:

```
  [FAIL] this box handed its only card over and NO pair carries the address
        The card this box is reached on was given to the dataplane, and the
        linux_cp pair is where the address the box answers on goes back.
        Without one it comes up forwarding and unreachable from anywhere but
        its console.
        the way back it computed on this boot: enp1s0 192.0.2.10/24
        52:54:00:00:00:01
        without a pair: enp1s0
        give each one an 'interface' block in prismash, and commit:
        the block pairs it under its own name.
```

The management path line is the one that matters first: it is the address the box had, and whoever is at the console has nowhere else to get it from. The fix is to give the port an `interface` block: the card carries in the dataplane the name it had in Linux, and any block for it creates the pair with that same name. `linux-name` is only needed to choose another:

```
configure
interface enp1s0
 no shutdown
 exit
commit
```

Then `exit` and `save`. The `save` is not optional here: without it the pair vanishes at the next boot and the box ends up in the same place.


:::info
A box that handed over **no** card and runs **no** routing protocol still gets only a warning for not having a pair - `[warn] no linux_cp pair on:`. It is not broken: forwarding CGNAT without a routing protocol is a legitimate configuration of this product, and a check that turned red on it would be a check everyone learns to ignore.

:::

## A disk died under the records mirror

On a box installed with the records on two disks, the death of one of them **brings nothing down**: the volume stays mounted, writing continues, the box keeps forwarding. Only the self-test warns, and it warns at every boot:

```
  [FAIL] the records mirror is DEGRADED: 1 of 2 disks (vda3)
```

That calls for a site visit, even with the box working: what is left is a single copy, and the next failure loses the whole year. To check without waiting for the next boot:

```
cat /proc/mdstat
```

`[2/2] [UU]` is both disks; `[2/1] [U_]` is only one.

After replacing the disk, partition it and give the partition back to the array:

```
printf 'label: gpt\n,,R\n' | sfdisk --wipe=always /dev/<new disk>
mdadm --add /dev/md0 /dev/<new disk>1
```

The copy restarts on its own and the self-test starts saying `REBUILDING` with the percentage - that is the fix happening, not a defect. When it finishes, it goes back to `[ ok ] records mirrored on 2 disks`.


:::info
**Was it the system disk that died, and not the mirror one?** The box does not come up on its own - it is a reinstall. The records on the surviving disk remain readable on another machine: mount its partition on any Linux with `mdadm --assemble --run /dev/md0 /dev/<partition>` and then `mount /dev/md0 /mnt`. Nothing is lost by not having the other disk.

:::

## The self-test says the SSH keys were not generated on this box

At every boot the self-test compares the SSH host keys with the filesystem they are stored on. A file cannot have content older than itself: if the keys are older than the filesystem, they were not born on this box — they came ready-made, inside the system image. In that case the self-test warns, and warns as a failure:

```
  [FAIL] the ssh host keys were not generated on this box
```

This matters because a host key that came ready-made from outside is the same on every box installed from that medium, and its private half is wherever the medium is. Whoever has that half can impersonate this box in an SSH session, **and the administrator's client does not complain**: the fingerprint it stored is exactly the one it received.

The fix is for the box to generate its own. At the console:

```
rm /etc/ssh/ssh_host_*_key /etc/ssh/ssh_host_*_key.pub
ssh-keygen -A
systemctl restart ssh
```


:::warning
**After that, every machine that already had this box in** `**known_hosts**` **will refuse the next connection** and say the host key changed. That is the fix happening, not an attack — and it is its price. On each machine that manages the box, delete the old entry with `ssh-keygen -R <box address>` and check the new fingerprint on the first connection, reading it from the box's console: it is the only place where it cannot have been swapped along the way.

:::

When the keys belong to the box itself, the line is different and asks for nothing:

```
  [ ok ] the ssh host keys were generated on this box, not handed to it
```

### The same thing shows up when logging in to the box

The self-test report is written to the console, at boot. A racked box is reached over SSH, and nobody is looking at that console - so the box repeats the warning in the banner, every time someone logs in to the VTY, exactly on the boxes where it is true:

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

On a box that generated its own keys the banner says nothing about this. And the answer is measured at each login, not remembered from the last boot: after regenerating, the warning disappears at the next login, without having to restart the box.

There are two more neighboring lines, which do not mean the same thing:

* `[FAIL] no ssh host keys in /etc/ssh: sshd cannot start` — there is no key at all. SSH does not come up and the box is only reachable from the console; `ssh-keygen -A` followed by `systemctl restart ssh` fixes it.
* `[warn] cannot tell where these ssh host keys were made` — the filesystem does not record when each file was created, so there is nothing to compare against. It is not a defect, and it is not an endorsement either.

## The self-test says files on this box are not from the version it reports

The first line of the self-test, and the answer of `show version`, is the box's version. That line is a single statement about some thirty files: the command interpreter, the dataplane plugin, the utilities, the service units and the installed documents. When installation finishes, it leaves next to the version the list of what it put on the box, with a checksum for each file. At every boot the self-test recomputes those checksums and compares.

With everything in order, it is a single line:

```
  [ ok ] all 31 files of that build are the ones it shipped
```

When some file does not match, the self-test says which:

```
  [FAIL] 1 file(s) on this box are not from 0.72.0 (beefcaf):
          usr/bin/prisma-routing-tune
```

This happens in three ways, and all of them are common: someone copied a file from another version onto the box (usually to test a fix, and then it stayed), an installation stopped halfway, or an upgrade went through part of the box and not the rest. In any of the three cases the box keeps working and keeps forwarding, and that is why the line matters: without it, the reported version keeps being read as the truth, and every diagnosis from then on is made against the notes of another version.

The fix is to install again, in full, the version the box reports. The page **Moving the box to a new version** describes the procedure and what it costs. If you were the one who put the file there on purpose, this line is the box reminding you it is still there.


:::info
**The three configuration files never appear in this list.** `tune.env`, `vpp-base.conf` and `prisma-routing.conf` are written only once, at the first installation, and from then on they are yours: the upgrade does not replace them, and the self-test has no opinion on their content. Editing `tune.env` is the file doing its job, not a defect, and a check that complained about it would be a check nobody would leave turned on.

:::

There are two more neighboring lines, and neither of them accuses the box of anything:

* `[warn] no /usr/share/prisma-routing/MANIFEST, so nothing checked that line`: the list is not there. Every installation leaves one, so either it was deleted, or the installation did not finish. Nothing was measured, which is different from nothing being wrong.
* `[warn] /usr/share/prisma-routing/MANIFEST names no files, so it checked nothing`: the list is there and it is empty. Same reading: nothing was compared.

# See also

* [Operations and troubleshooting](/s/wiki/doc/operations-and-troubleshooting-kql3GmIqmX) — the page that brings this subject together
