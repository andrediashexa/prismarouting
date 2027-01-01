# Recipes: changing things safely

Three recipes for changing the box without surprises: working remotely without locking yourself out, undoing a change and doing maintenance on a box that is part of a pair.

# Working on a remote machine without locking yourself out

```
configure
 ... the change ...
 commit confirmed 10
```

* If you still have access, confirm with `commit`.
* If you lose it, wait 10 minutes, and the machine reverts to the previous state on its own. That holds **even if you no longer have any session open**, and even if the machine is restarted in the middle of the window. The deadline is stored on the equipment, not in the session that made the change.

Anyone who enters the VTY while the window is open is warned right in the banner, with the time at which the machine will revert.


:::warning
**Do not use** `**save**` **before confirming.** The revert restores what is running and does not rewrite the boot file. Saving an unconfirmed change brings it back at the next reboot. Confirm first, save afterwards; `save` warns you if you reverse the order.

:::

# Undoing a change

```
show rollback           available revisions (the 20 most recent)
rollback 0              loads the last committed one into the candidate
show configuration compare
commit
```

`rollback` **does not apply on its own**. It loads the revision into the **candidate** (the configuration being edited, not yet applied), which you review and apply like any edit.

# Doing maintenance on a box that is part of a pair

The box you want to work on holds the service address. Move the service to the peer first, instead of taking the box down and finding out afterwards whether the pair worked.


1. **Lower the priority:**

   ```
   configure
    interface enp1s0
     vrrp 1 priority 50
     exit
    commit
   ```

   The box warns what this costs before applying:

   ```
     changing vrrp 1 on enp1s0 restarts it: this box stops advertising while it is
     rebuilt, the peer takes the address, and preempt hands it back - two
     elections, a few seconds apart
   ```
2. **Check which box ended up with the service:** `show cgnat ha` on both. Only then do the maintenance.
3. **At the end, restore the priority:**

   ```
   configure
    interface enp1s0
     vrrp 1 priority 200
     exit
    commit
   ```

With `preempt` on, which is this box's default, it **takes back** the address as soon as it advertises the higher priority again. That is why the configuration is the statement of who should hold the service: the pair ends up where the configuration says, not where the last failure left it.


:::warning
**Connections in progress drop on both switchovers.** The subscriber keeps the same public address and the same port block (that is what deterministic mode preserves), but the sessions in progress do not survive. Treat it as a window, not as a transparent operation.

**The change needs to go to both boxes.** If you change a pool on a box that is part of a pair, `commit` refuses while the peer disagrees, and `commit diverge` is the word of someone who knows what they are doing. Apply the same change on both sides, and copy `peer.conf` again afterwards.

:::

# See also

* [commit, rollback and save](/s/wiki-en/doc/commit-rollback-and-save-HVsz5GElE1)
* [Setting up an active/standby pair](/s/wiki-en/doc/setting-up-an-activestandby-pair-YclNlmh15V)
