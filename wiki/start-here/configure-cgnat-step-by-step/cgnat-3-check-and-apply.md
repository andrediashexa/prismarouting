# CGNAT 3: check and apply

Third step of the CGNAT guide: see what is going to change, ask the box to validate without applying, and apply.

# 5. Check what is going to change, before changing it

```
prisma# [edit] show configuration compare
```

```
+nat
+ cgnat
+  pool residencial
+   prefix-inside 100.64.0.0/22
+   prefix-outside 203.0.113.0/28
+   block-size 512
+   ports 1024 65535
+   policy interleaved
+   mode deterministic
+   tcp-mss auto
+   exit
+  exit
+ exit
 interface enp1s0
  ipv4 address 100.64.0.1/22
+ cgnat inside
  exit
```

And, further down, the same `+ cgnat outside` line in the `enp2s0` block. Everything with `+` is what goes in.

Then ask the box to validate, without applying anything:

```
prisma# [edit] commit check
```

```
configuration check succeeds for CGNAT and the box's own configuration
  routing statements are checked for structure only; FRR validates them at
  commit, and can still refuse one
```

The second line shows up because the default route from step 2 is routing configuration. The VTY checks its form, and what actually validates it is routing (FRR), at `commit`.

## The most common refusal on a new pool

`commit check` refuses here what would not work, and says why. The refusal that shows up most is a public address that is also on one of the box's interfaces:

```
error: pool 'errado': public address 198.51.100.2 is configured on enp2s0
    interface enp2s0 / ipv4 address 198.51.100.2/30
    nat / cgnat / pool errado / prefix-outside 198.51.100.0/30
    cgnat would translate the box's own control-plane traffic on that address:
    bpa-out2in runs before the box decides a packet is for itself, so the BGP
    session or OSPF adjacency on it drops for no apparent reason
    take the address off the interface, or narrow the pool's public range so
    that it does not contain it
```

It exists because CGNAT looks at the packet before the box decides whether it is for the box itself. A link address inside the pool makes the BGP session on that link drop for no apparent reason. Fix `prefix-outside` to a prefix that is not on any interface.

# 6. Apply

```
prisma# [edit] commit comment "pool residencial inicial"
```

```
commit complete
```

The comment stays in the configuration trail, next to the pool definition. It is what you will read a year from now, when someone asks since when the mapping has been this one.


:::info
**Working remotely?** `commit confirmed 5` applies now and undoes itself in five minutes if you do not type `commit` again. If the change cuts off your access, the box goes back to what it was.

:::

# Next step

[CGNAT 4: announce the pool and save](/s/wiki-en/doc/cgnat-4-announce-the-pool-and-save-X9jBMKrStj)
