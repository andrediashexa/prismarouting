# Access refusals: SSH and accounts

These two refusals protect you from locking yourself out of the box. In both, nothing is applied.

# `this change locks everybody out`

**What it means:** after this change no account could log in over SSH. Either none has an authorized key, or password authentication would be turned off for every account that has a password.

**What to do:** give some account a key, or allow passwords again for one that has a password.

# `this change leaves nobody able to configure the box`

**What it means:** someone can still log in, but nobody who logs in has the administrator role. A CGNAT operator cannot grant roles, so the way back would be a root shell that maybe nobody has.

**What to do:** give `role administrator` to another account first, or allow root over SSH.

The console does not count as a way out: it may not be within reach of whoever is configuring. The SSH and account commands are in [System, SSH, hostname, DNS and user accounts](/s/wiki-en/doc/system-ssh-hostname-dns-and-user-accounts-MZqvVmM9IE).

# See also

* [What commit refuses, and what to do](/s/wiki-en/doc/what-commit-refuses-and-what-to-do-2MvPweAfAP) — all the messages
