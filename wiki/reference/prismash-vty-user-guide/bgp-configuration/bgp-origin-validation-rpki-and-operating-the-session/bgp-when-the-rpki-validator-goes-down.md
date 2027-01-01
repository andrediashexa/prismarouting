# BGP: when the RPKI validator goes down

This page explains what happens to the routes when the RPKI validator is down, and how the box warns you. This is why the recommended policy denies `invalid` and does not distrust `notfound`.


:::info
**In short:** validation does not stop right away. The box keeps using what the cache already sent until the `expire_interval` (7200 seconds by default); after that, every route becomes `notfound`. `show bgp summary` says both things.

:::

# Why deny only `invalid`


:::warning
A validator that went down ends up marking **everything** as `notfound`. A policy that denies `invalid` keeps working in that state. A policy that treats `notfound` as suspicious starts degrading every route in the box the day the cache is down, and a cache being down is an ordinary thing, not a catastrophe.

:::

The first fails closed for what the validator rejects; the second fails closed for the whole internet.

# What the box says

With the cache up, the BGP summary says:

```
  RPKI: 1 of 1 cache(s) connected
```

And when it goes away:

```
  RPKI: 1 cache(s) configured, NONE connected
        validation is running on data the caches already sent, which expires;
        after that every route is notfound
```

Both halves of the second sentence matter:

* **Validation does not stop right away.** The prefix table the cache already sent stays valid, and only expires after routing's own `expire_interval`: 7200 seconds by default.
* **But it will expire.** Saying "nothing is validated" would send you looking for an incident that has not started yet; saying only "cache down" would hide that it is going to start.

# Checking by hand


:::info
In `show rpki cache-connection`, the header line **Connected to group 1** stays there as long as the cache is configured. Measured seventy seconds after the validator was killed, it still said *Connected*. What tells the truth is the **(connected)** marker of each cache, which disappears in less than a second. Everything in this product reads the marker; when checking by hand, read the marker too.

:::

# See also

* [BGP: origin validation (RPKI) and operating the session](/s/wiki-en/doc/bgp-origin-validation-rpki-and-operating-the-session-R3KYxoDOER) — the page that brings this subject together
* [BGP: origin validation (RPKI)](/s/wiki-en/doc/bgp-origin-validation-rpki-AK9NrMa5y3) — the `rpki` block and `expire_interval`
