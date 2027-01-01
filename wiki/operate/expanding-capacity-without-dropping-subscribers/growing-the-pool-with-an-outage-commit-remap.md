# Growing the pool with an outage: commit remap

This page gives the procedure to grow an existing pool, accepting that all its sessions drop.


:::info
**In short:** measure with `commit check`, schedule a window, apply with `commit remap` and confirm on a real subscriber. CPEs reconnect on their own in seconds, but long-lived connections are lost.

:::

Accept this path when the pool is small, the window is agreed, or the [second pool](/s/wiki-en/doc/growing-without-an-outage-a-second-pool-Sk0Hj5sxjR) cannot be arranged.


:::warning
Every session in the pool ends, not gracefully, not after a timeout, but **at the instant of the commit**.

:::

# Step by step


1. Run `commit check` (or `commit`) and read the count. Record it in the ticket (see [Measure first: commit check](/s/wiki-en/doc/measure-first-commit-check-MusirhVyhh)).
2. Choose a window and give notice.
3. Apply:

   ```
   commit remap
   ```
4. Confirm on the packet, not on the configuration:

   ```
   show cgnat subscriber <address-you-know>
   ```

   Verify that it holds the block the new definition predicts.

Subscribers reconnect on their own (a CPE reopens sessions in seconds), but whatever was long-lived, such as a VPN, an SSH session or a download, is gone.

# On a box that forms a pair with another


:::info
**On a box that forms a pair with another** (a service address in `vrrp`), any mapping change made on only one of them leaves the two mapping subscribers differently, and `commit` refuses for that reason too until it hears `commit diverge`. That is expected: the two boxes do not get the `commit` at the same instant. Make the same change on the other one right after and check with `show cgnat ha`; the procedure is in [High availability](/s/wiki-en/doc/high-availability-cMUVBBTFgL).

:::

# How to know it worked

* `show cgnat subscriber <address-you-know>` shows the block the new definition predicts.
* `show cgnat pool` shows the new definition.
* `show cgnat history` records the change with the operator who made it.

# Next step

[Growing without an outage: a second pool](/s/wiki-en/doc/growing-without-an-outage-a-second-pool-Sk0Hj5sxjR)
