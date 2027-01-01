# Rules: files that are not from the reported version

This page explains the self-test `[FAIL]` that says files on the box are not from the version it reports, and what to do.

# What the self-test checks

The first line of the self-test, and the answer of `show version`, is the box's version. That line is a single statement about some thirty files: the command interpreter, the dataplane plugin, the utilities, the service units and the installed documents.

When installation finishes, it leaves next to the version the list of what it put on the box, with a **checksum** (a "fingerprint" of the content) for each file. At every boot, the self-test recomputes those checksums and compares.

With everything in order, it is a single line:

```
  [ ok ] all 31 files of that build are the ones it shipped
```

When some file does not match, the self-test says which:

```
  [FAIL] 1 file(s) on this box are not from 0.72.0 (beefcaf):
          usr/bin/prisma-routing-tune
```

# Why it happens, and why it matters

It happens in three ways, all of them common:

* someone copied a file from another version onto the box (usually to test a fix, and then it stayed);
* an installation stopped halfway;
* an upgrade went through part of the box and not the rest.

In any of the three cases, the box keeps working and forwarding. That is why the line matters: without it, the reported version keeps being read as the truth, and every diagnosis from then on is made against the notes of another version.

# The fix

Install again, in full, the version the box reports. [Taking the box to a new version](/s/wiki-en/doc/taking-the-box-to-a-new-version-spJOdnrvOD) describes the procedure and what it costs.

If you were the one who put the file there on purpose, this line is the box reminding you it is still there.


:::info
**The three configuration files never appear in this list.** `tune.env`, `vpp-base.conf` and `prisma-routing.conf` are written only once, at the first installation, and from then on they are yours: the upgrade does not replace them, and the self-test has no opinion on their content. Editing `tune.env` is the file doing its job, not a defect.

:::

# Neighboring lines, which do not accuse the box

| Line | What it means |
|------|---------------|
| `[warn] no /usr/share/prisma-routing/MANIFEST, so nothing checked that line` | the list is not there. Every installation leaves one, so either it was deleted, or the installation did not finish. Nothing was measured, which is different from nothing being wrong |
| `[warn] /usr/share/prisma-routing/MANIFEST names no files, so it checked nothing` | the list is there and it is empty. Same reading: nothing was compared |

# How to know it worked

At the boot after the reinstall, the self-test shows `[ ok ] all 31 files of that build are the ones it shipped` (the number of files is your version's).

# See also

* [Rules that prevent incidents](/s/wiki-en/doc/rules-that-prevent-incidents-FVMfWHIPYy)
* [Operations and troubleshooting](/s/wiki-en/doc/operations-and-troubleshooting-kql3GmIqmX)
