# Management in a VRF: applying and checking

This page applies management in a VRF safely and shows how to prove it worked. You are changing the path you reach the box by, so apply it with a way back.

# 1. Apply with `commit confirmed`


1. Apply with a 10-minute window:

   ```
   commit confirmed 10
   ```
2. **Open a new session** to the management address, over IPv4 and over IPv6.
3. Confirm from that new session:

   ```
   commit
   ```

The session you typed `commit confirmed` in usually stays alive across the change. But what proves it worked is a new connection arriving through the VRF.

If nothing reaches the box any more, nobody confirms, and in 10 minutes it undoes everything on its own:

* the card leaves the VRF;
* the rules and the kernel settings go;
* on a card only Linux has, the installer's default goes back into the main table.

The box answers SSH, the API and SNMP on the main table again. The revert is armed on the box, not in your session: losing the connection does not cancel it. The mechanism is in [commit, rollback and save](/s/wiki-en/doc/commit-rollback-and-save-HVsz5GElE1).


:::warning
**Taking management out of the VRF ends the SSH sessions opened through it.** That holds for a `commit confirmed` that expires and for `no vrf` under `management`. The box answers new connections on the main table.

:::

# 2. Save

`commit` puts it in effect; only `save` makes it survive a reboot. After confirming, in operational mode:

```
save
```

A `save` inside the `commit confirmed` window writes a change that is not confirmed yet, and the box warns you. Confirm first, save after.

# How to know it worked


1. **The box says where management is:**

   ```
   show system management
   ```

   With management in the VRF and all of it in effect, the screen is:

   ```
   configured:
     management VRF       mgmt, table 100
   in effect:
     the box's own        by table 100, after main without its default
     listeners            answer on a VRF, and may bind its addresses
     IPv6 addresses       kept when a card moves between VRFs
     interfaces in it     enp1s0
   ```

   `configured` is what the configuration asks for; `in effect` is what the host has now. If the two differ, the screen ends by saying so. A `commit` that changes `system` > `management`, or the next boot, brings them into line. With no management VRF, the `management VRF` line says `none: the main table`.
2. **The subscribers' default is in the dataplane:**

   ```
   show route 0.0.0.0/0
   ```

   With more than one table the screen separates the VRFs. In the main table the default must point at the upstream (`203.0.113.254` in the example), not at the management gateway, and must not be dropping. Management's routes are in the routing, in `show ip route vrf mgmt`.
3. **Management answers:** from outside, open a new SSH session to `192.0.2.10` and another to `2001:db8:6::10`. If you use SNMP, send a query to each.


:::success
`show system management` with `in effect` matching `configured`, the main table's default pointing at the upstream, and a new SSH session coming in on both management addresses: the subscribers have the main table to themselves, and management has its own path.

:::

# Next step

[Management in a VRF: what arrives, what leaves and the boot](/s/wiki-en/doc/management-in-a-vrf-what-arrives-what-leaves-and-the-boot-JMjHX46r6T)
