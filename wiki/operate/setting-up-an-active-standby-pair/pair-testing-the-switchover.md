# Pair: testing the switchover

Run this test in a maintenance window, before you need the pair. It proves that the backup box takes over and that the subscriber gets back online.


:::warning
**Each switchover drops the connections in progress**, and the return (through `preempt`) drops them again. Do it in a window.

:::

# Step by step


1. **Check the starting point.** On both boxes, `show cgnat ha`: A in `master, holding the address`, B in `backup`, the pair matched and the pools identical.
2. **Write down a test subscriber's public address and block** on box A:

   ```
   show cgnat subscriber <subscriber ip>
   ```
3. **Cause the failure on box A.** One at a time, with time to recover in between:
   * **pull the upstream cable** (`enp2s0`): proves `track`. Box A should advertise 50 and lose to B;
   * **lower the priority** from the VTY (`vrrp 1 priority 50` and `vrrp 2 priority 50`, `commit`): proves the election;
   * **power off box A**: proves the loss of the whole box.
4. **Check box B.** `show cgnat ha` should show `master, holding the address`, and the subscriber should get back online within a few seconds. Check `show cgnat subscriber` on B:
   * in a deterministic pool, the same public address and the same block;
   * in a BPA pool, a new block.
5. **Undo the failure.** With `preempt`, box A takes the service back. Check both again.


:::info
**Detecting the pulled cable depends on the card reporting the link loss to the dataplane.** Check it on your card: with the cable out, `show cgnat ha` on box A should show an advertised priority lower than the configured one.

:::

# How to know it worked

| What you see | What it means | What to do |
|--------------|---------------|------------|
| B moves to `master, holding the address` and the subscriber comes back within a few seconds | the switchover works | move on to the next failure |
| with the cable out, A's advertised priority stays equal to the configured one | the card does not report the link loss to the dataplane | `track` will not work by cable on that card |
| in a deterministic pool, the subscriber comes back with another address or block | the pools diverge between the boxes | make the pools identical and copy `peer.conf` again |

# See also

* [Setting up an active/standby pair](/s/wiki-en/doc/setting-up-an-activestandby-pair-YclNlmh15V)
* [High availability](/s/wiki-en/doc/high-availability-cMUVBBTFgL)
