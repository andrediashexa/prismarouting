# Interface: sub-interfaces and VLAN

This page shows how to create a sub-interface with a VLAN, from start to finish, and what the box refuses. Use it to terminate subscribers or customers on VLANs on the same physical port.


:::info
**In short:** type `interface <pai>.<tag>` with a name the box does not have yet, add `vlan <tag>` and the address, and run `commit`. The number after the dot must equal the outer tag.

:::

A **sub-interface** is a logical slice of a physical port: it receives only the frames marked with a **VLAN** tag (802.1Q).

# Create one, from start to finish

Just type a name the box does not have yet, in the `<pai>.<tag>` format: that is what creates the sub-interface. `?` says so on the line below the interface list: it offers the ones that exist, and the note underneath says which names create a new one.

```
prisma> configure
prisma# [edit] interface enp3s0.100
prisma# [edit interface enp3s0.100] vlan 100
prisma# [edit interface enp3s0.100] ipv4 address 100.64.0.1/22
prisma# [edit interface enp3s0.100] exit
prisma# [edit] commit
commit complete
```


1. `interface enp3s0.100` creates the sub-interface on port `enp3s0`.
2. `vlan 100` gives it tag 100, the same as the number in the name.
3. `ipv4 address` sets the address.
4. `commit` applies it.

After that, the sub-interface exists in the dataplane and carries the tag. It gets its own Linux pair, with the same name, like every interface that has a block. So Linux and routing see it with its address:

```
prisma> show interface
  Interface                  State  MTU    Address             Linux
  enp3s0                     up     1500   192.0.2.198/24      enp3s0
  enp3s0.100                 up     1500   100.64.0.1/22       tap4096.100 enp3s0.100
```

A sub-interface is an interface: everything that applies to an interface applies inside it (see [Interface: all commands](/s/wiki-en/doc/interface-all-commands-7PnhY0CRhw)).

# Two tags (`inner`)

```
interface enp3s0.100
 vlan 100
 ipv4 address 100.64.0.1/22
 exit

interface enp3s0.200
 vlan 200 inner 10
 exit
```

`vlan 200 inner 10` creates a double-tagged sub-interface: outer tag 200 and inner tag 10.

On a double-tagged sub-interface, frames arriving with **more** than two tags and the same outer/inner pair also match. If your design depends on matching exactly two, confirm the behavior before putting it into production.

# What is refused and what only gives a warning

**If the parent is** `shutdown`**, the sub-interface waits, and the** `commit` **goes through anyway.** VPP (the dataplane engine) does not bring a sub-interface up while the parent interface is down, so the box does not try and says so:

```
warning: interface enp4s0.100: left shut down
    the dataplane will not bring a sub-interface up while its parent is down,
    and enp4s0 is shut down; 'no shutdown' on enp4s0 brings both up
```

A `no shutdown` on the parent brings both up. It is a warning and not a refusal: `commit` applies the rest normally.

**The parent must exist.** `interface ens99.100` on a box without `ens99` is refused at `commit`, naming the parent:

```
error: interface ens99.100: its parent ens99 is not on this box
error: candidate did not pass validation; nothing applied
```


:::warning
**The number after the dot must equal the outer tag.** `enp3s0.7` with `vlan 100` is refused.

The box names the sub-interface by the tag, and the running configuration is read from the box. If the two names could diverge, you would read one name and the box would have another.

:::


:::warning
**The tag goes from 1 to 4094, in both positions.** `vlan 0`, `vlan 4095` and any number above that are refused as you type. The same goes for the inner tag: `vlan 100 inner 0` and `vlan 100 inner 4095`.

```
error: vlan 4095 out of range (1-4094): 802.1Q reserves 0 and 4095
```

Zero and 4095 are reserved by 802.1Q itself. Zero is priority tagging: a frame that carries the tag header and no VLAN inside. 4095 is not assignable. No switch on the other side delivers either one, so a sub-interface built on top of them looks configured and carries nothing.

:::

# Remove

`no interface enp3s0.100` removes the sub-interface **and what was on it**: an address left behind would describe a port that does not exist. There is no `no vlan`: see [Interface: shutdown and no](/s/wiki-en/doc/interface-shutdown-and-no-zzE6vNGoUL).

# How to know it worked

`show interface` shows the sub-interface with `State` `up`, the address and the pair in the `Linux` column, as in the example above. If it stayed down, check whether the parent is in `shutdown`.

# See also

* [Interface: sub-interfaces, VRF, tunnels, bundles and loopbacks](/s/wiki-en/doc/interface-sub-interfaces-vrf-tunnels-bundles-and-loopbacks-3jCVSe2w8E) — the overview of these topics
