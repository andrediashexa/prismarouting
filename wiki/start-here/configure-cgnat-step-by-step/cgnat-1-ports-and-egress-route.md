# CGNAT 1: ports and egress route

First step of the CGNAT guide: see the cards the dataplane has, give both ports an address and create the egress route. CGNAT only works on top of a link that already works.

# 1. See the cards the dataplane has

The **dataplane** is the part of the box that forwards packets.

```
prisma> show interface terse
```

```
  Interface                  Admin  Link   Proto  Local
  enp1s0                     down   up     -      -
  enp2s0                     down   up     -      -

  2 interface(s) on the dataplane can forward
```

`Link up` means the cable is connected. `Admin down` is only because nobody has configured the port yet. The next step fixes that.

# 2. Address both ports and the egress route

```
prisma> configure
prisma# [edit] interface enp1s0
prisma# [edit interface enp1s0] description assinantes
prisma# [edit interface enp1s0] ipv4 address 100.64.0.1/22
prisma# [edit interface enp1s0] no shutdown
prisma# [edit interface enp1s0] exit
prisma# [edit] interface enp2s0
prisma# [edit interface enp2s0] description upstream
prisma# [edit interface enp2s0] ipv4 address 198.51.100.2/30
prisma# [edit interface enp2s0] no shutdown
prisma# [edit interface enp2s0] exit
prisma# [edit] router static
prisma# [edit router static] 0.0.0.0/0 next-hop 198.51.100.1 description upstream
prisma# [edit router static] exit
prisma# [edit] commit
```

| Line | What for |
|------|----------|
| `ipv4 address 100.64.0.1/22` on `enp1s0` | It is the gateway the subscribers use |
| `ipv4 address 198.51.100.2/30` on `enp2s0` | The link to the upstream |
| `0.0.0.0/0 next-hop 198.51.100.1` | The default route: where the translated traffic goes out |


:::info
If the subscribers are **not** on a directly connected network, but behind a BNG that talks to the box over a link, also add the route back to them, in the same block: `100.64.0.0/10 next-hop <BNG-address>`.

:::

# How to know it worked

```
prisma# [edit] exit
prisma> show interface terse
```

```
  Interface                  Admin  Link   Proto  Local
  enp1s0                     up     up     inet   100.64.0.1/22
  enp2s0                     up     up     inet   198.51.100.2/30

  2 interface(s) on the dataplane can forward
```

And the upstream answers:

```
prisma> ping 198.51.100.1 count 2
```

```
2 packets transmitted, 2 received, 0% packet loss, time 1001ms
```


:::warning
If the ping does not come back, stop here. CGNAT cannot work on top of a link that does not work.

:::

# Next step

[CGNAT 2: the pool and the sides](/s/wiki-en/doc/cgnat-2-the-pool-and-the-sides-s28BSinOqW)
