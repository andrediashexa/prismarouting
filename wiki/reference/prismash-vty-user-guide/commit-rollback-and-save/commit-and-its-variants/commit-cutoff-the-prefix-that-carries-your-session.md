# commit cutoff: the prefix that carries your session

This page explains the lock that stops you from accidentally ceasing to advertise the prefix your own session arrived at the box over.


:::info
**In short:** if the change stops advertising your session's prefix, `commit` asks for the word `cutoff`. Even with it, the change goes in as `commit confirmed 10`: if you lose access, the box goes back on its own.

:::

# When the lock appears

Withdrawing a prefix on purpose is routine — a maintenance drain, a customer who left —, and the box cannot tell that apart from a policy mistake. So it does not refuse forever: it asks you to say the name. There are two forms, depending on what the change does.

**The box stops originating the prefix:**

```
error: 200.150.0.0/24: this change stops originating it, and it covers 200.150.0.7 - the address this session arrived on
    nothing here would advertise a route back to this box's end of your own session
    if that is what you mean, type: commit cutoff
```

**The outbound policy denies the prefix to every neighbor:**

```
error: 200.150.0.0/24: no neighbour would be sent it after this change, and it covers 200.150.0.7 - the address this session arrived on
    the outbound policy denies it to every neighbour that has one, so nothing would advertise a route back to this box's end of your own session
    if that is what you mean, type: commit cutoff
```

If that is really what you want, type `commit cutoff`.

# When it stays quiet

The lock **stays quiet** when it cannot be sure:

* when this box does not originate a prefix covering the address today;
* when nothing would advertise it anyway;
* when some neighbor's outbound policy cannot be read to the end;
* when `redistribute` and `aggregate-address` are involved.

In a serial console session there is no address to check against, and the box says so instead of letting you believe the check ran.

# `cutoff` is not a license to lock yourself out

`commit cutoff` is applied as `commit confirmed 10`. If you lose access, nobody confirms and the box undoes it on its own. See [commit confirmed](/s/wiki-en/doc/commit-confirmed-the-safety-net-for-remote-changes-6KyqQWzlwa).

# Next step

* [commit confirmed: the safety net for remote changes](/s/wiki-en/doc/commit-confirmed-the-safety-net-for-remote-changes-6KyqQWzlwa)
