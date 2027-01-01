# First contact with the VTY

This page explains what applies in the VTY (the box's command line) from the first command, and why the console takes a while to offer the login on the first boot.

# Three things that apply from the first command

| What | How it works |
|------|--------------|
| Long output | Every `show` larger than the screen stops at `--More--`. Space shows the next screen, Enter the next line, `q` or Ctrl-C stop the output and not the session. `\| no-more` at the end of the command shows everything at once |
| Ctrl-C | Erases the line being typed, or interrupts the running command, and returns to the prompt. It does not end the session. During `commit`, `rollback` and loading a configuration it is ignored |
| Shell | `start shell` opens a shell on the system, and `exit` returns to the VTY. Only for `root` and `prisma-admin` accounts. See [Access, login and roles](/s/wiki-en/doc/access-login-and-roles-uVm2WUy5xB) |

The VTY runs in a container of its own, the management plane, with your account and your role. This changes nothing about what you type. The access page explains it.

# Why the console stays quiet on the first boot

The box only offers the login prompt after the dataplane has come up. If VPP (the dataplane engine) is slow, the prompt is slow with it. The box has not hung: it is waiting.

The reason is practical. A VTY opened before the dataplane answers cannot read the box's configuration, and a `configure` typed there would build an incomplete candidate. Meanwhile, the self-test (the boot self-check) writes its report on the same console. The prompt appears after it, whole.


:::info
If you still get in at a moment when the dataplane has not answered yet, `configure` refuses and says so, instead of letting you work on top of an empty reading.

:::

# See also

* Back to [Getting started](/s/wiki-en/doc/getting-started-WksYlCtcGd)
* [Access, login and roles](/s/wiki-en/doc/access-login-and-roles-uVm2WUy5xB): where you land when you log in, and who can change what
