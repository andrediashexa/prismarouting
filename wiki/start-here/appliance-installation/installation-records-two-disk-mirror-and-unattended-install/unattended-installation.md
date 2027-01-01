# Unattended installation

This page shows how to install without answering questions at the console, for lab, boot testing and PXE. The answers come from the kernel command line or from a file.


:::info
**In short:** prefer the answers file. It takes the password off the kernel command line, where any process on the medium can read it.

:::

# The kernel command line parameters

| Parameter | Effect |
|-----------|--------|
| `prisma-routing.install` | Asks everything at the console |
| `prisma-routing.install=/dev/vda` | Uses that disk, still asking the rest |
| `prisma-routing.hostname=<name>` | Answers the hostname question |
| `prisma-routing.timezone=<zone>` | Answers the timezone question |
| `prisma-routing.password=<password>` | Answers the root password question |
| `prisma-routing.log-gb=<n>` | Gigabytes for the connection records |
| `prisma-routing.mirror=<disk>` | Mirrors the records onto that second disk |
| `prisma-routing.mgmt-interface=<card>` | Card through which the box is managed |
| `prisma-routing.mgmt-address=<a>` | `dhcp`, `a.b.c.d/nn`, or `none` |
| `prisma-routing.mgmt-gateway=<ip>` | Only with a static address |
| `prisma-routing.mgmt-dns=<ip>[,<ip>]` | Only with a static address |
| `prisma-routing.answers[=<file>]` | Reads the answers from a file (next section) |
| `prisma-routing.yes` | Skips the confirmations and then **powers the machine off** |


:::warning
**Careful with** `**prisma-routing.password**`**:** the kernel command line stays readable by everyone in `/proc/cmdline` for the whole life of the booted system. It does not survive into the installed machine, but anyone logged in on the medium during installation can read it. For an in-person installation, leave it out and answer at the prompt. For an unattended installation, use the answers file.

:::

## What `prisma-routing.yes` does on its own

* **Management network:** it stays `none`, and the installer says so. An unattended installation that wants a management network passes `prisma-routing.mgmt-address=`, and then the installer uses the card through which the medium is reaching the network. Or pass `prisma-routing.mgmt-interface=` to choose another one.
* **Log volume:** without `prisma-routing.log-gb`, the installer takes the default **and says that it did**. An unattended installation has no console to answer from, and a question nobody can answer is a hung installation.
* **Power-off at the end:** it is not a convenience. Without it, the machine sits at a login prompt until someone turns it off, and the completion message comes out truncated.

# Answers in a file

This is the recommended way: the same answers, the password among them, read from a file instead of published to every process on the medium.

```
disk     = /dev/sda
hostname = cgnat01
timezone = America/Sao_Paulo
log-gb   = 30
password = <this box's root password>
yes      = yes
```

* `prisma-routing.answers` without a value reads `prisma-routing.answers` at the root of the medium. With a value, it reads the given path.
* The keys are `disk`, `hostname`, `timezone`, `log-gb`, `mirror`, `password`, `mgmt-interface`, `mgmt-address`, `mgmt-gateway`, `mgmt-dns` and `yes`, with the same meaning as the parameters above.

| Rule | Why |
|------|-----|
| An unknown key is **refused**, not ignored | A mistyped `password` would be an installation stuck on a question with no console to answer it |
| A file that does not exist is refused | Falling back to the questions is the same hang by another route |
| An answer given on the command line **wins** over the file | The line is typed for this boot; the file travels with the medium to every installation |
| `#` only starts a comment at the **beginning** of the line | A password can contain `#`, and cutting it there would install a box with a piece of the password |
| The password is never printed, not even in an error | A line that was not understood is cited by number, not by content |


:::warning
**The file is a credential.** It takes the password out of `/proc/cmdline` and puts it on the medium: whoever reads the medium reads the password, and the installation says so on the console. No published ISO carries an answers file. Write yours on the medium you use and keep that medium the way you would keep the password. The file is not copied to the installed box.

:::

# How to know it worked

The machine installs without stopping at any question and powers itself off at the end. On the next boot, without the medium, check what [Checking the first boot](/s/wiki-en/doc/checking-the-first-boot-odQXVF2MKp) says.

# See also

* Go back to [Installation: records, two-disk mirror and unattended install](/s/wiki-en/doc/installation-records-two-disk-mirror-and-unattended-install-3edhsxpFB3)
