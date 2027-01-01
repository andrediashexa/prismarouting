# Rules: a disk died under the records mirror

This page is for boxes installed with the records mirrored on two disks. It says what happens when a disk dies and how to give the new disk back to the **mirror** (the array that writes the same thing to both disks).

# The symptom

The death of a disk **brings nothing down**: the volume stays mounted, writing continues, the box keeps forwarding. Only the self-test warns, and it warns at every boot:

```
  [FAIL] the records mirror is DEGRADED: 1 of 2 disks (vda3)
```


:::warning
**This calls for a site visit, even with the box working.** What is left is a single copy, and the next failure loses the whole year of records.

:::

To check without waiting for the next boot:

```
cat /proc/mdstat
```

| What appears | What it means |
|--------------|---------------|
| `[2/2] [UU]` | both disks    |
| `[2/1] [U_]` | only one      |

# The fix


1. Replace the disk.
2. Partition the new disk and give the partition back to the array:

   ```
   printf 'label: gpt\n,,R\n' | sfdisk --wipe=always /dev/<new disk>
   mdadm --add /dev/md0 /dev/<new disk>1
   ```
3. The copy restarts on its own, and the self-test starts saying `REBUILDING` with the percentage. That is the fix happening, not a defect.

# How to know it worked

When the copy finishes, the self-test goes back to `[ ok ] records mirrored on 2 disks`, and `cat /proc/mdstat` shows `[2/2] [UU]`.


:::info
**Was it the system disk that died, and not the mirror one?** The box does not come up on its own: it is a reinstall. The records on the surviving disk remain readable on another machine. Mount its partition on any Linux with `mdadm --assemble --run /dev/md0 /dev/<partition>` and then `mount /dev/md0 /mnt`. Nothing is lost by not having the other disk.

:::

# Next step

[Rules: SSH keys that were not born on the box](/s/wiki-en/doc/rules-ssh-keys-that-were-not-born-on-the-box-GxTFuwot41)
