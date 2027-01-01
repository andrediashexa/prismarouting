# CGNAT 2: the pool and the sides

Second step of the CGNAT guide: create the pool (who is translated and with which public addresses) and say which port is inside and which is outside.

# 3. Create the pool

All the CGNAT configuration lives inside `nat` and, within it, inside `cgnat`. Enter both levels and create the pool:

```
prisma> configure
prisma# [edit] nat
prisma# [edit nat] cgnat
prisma# [edit nat / cgnat] pool residencial
prisma# [edit nat / cgnat / pool residencial] prefix-inside 100.64.0.0/22
prisma# [edit nat / cgnat / pool residencial] prefix-outside 203.0.113.0/28
prisma# [edit nat / cgnat / pool residencial] block-size 512
prisma# [edit nat / cgnat / pool residencial] ports 1024 65535
prisma# [edit nat / cgnat / pool residencial] policy interleaved
prisma# [edit nat / cgnat / pool residencial] mode deterministic
prisma# [edit nat / cgnat / pool residencial] tcp-mss auto
prisma# [edit nat / cgnat / pool residencial] exit
```

The pool's `exit` goes back to `cgnat`, which is where the next step continues. The prompt always shows which level you are at. `top` goes straight back to `[edit]`, and `commit` also works from inside the pool, if you want to apply before leaving it.

| Line | What it decides |
|------|-----------------|
| `prefix-inside` | Who is translated: the subscribers' addresses |
| `prefix-outside` | Which public addresses they go out with |
| `block-size 512` | How many ports each subscriber gets |
| `ports 1024 65535` | The usable range of each public address. The service ports sit below 1024 |
| `policy interleaved` | Neighboring subscribers go out through **different** public addresses, which dilutes a reputation block on a single IP |
| `mode deterministic` | Each subscriber's block comes from a formula, with no allocation record |
| `tcp-mss auto` | Avoids connections that open and then hang without any error when there is a tunnel or PPPoE on the path |


:::info
Don't remember what comes next? **TAB** completes, and `?` lists what is valid at that point, with a description.

:::

# 4. Say which port is inside and which is outside

The CGNAT side is a property of the interface, and you type it in the interface block:

```
prisma# [edit nat / cgnat] top
prisma# [edit] interface enp1s0
prisma# [edit interface enp1s0] cgnat inside
prisma# [edit interface enp1s0] exit
prisma# [edit] interface enp2s0
prisma# [edit interface enp2s0] cgnat outside
prisma# [edit interface enp2s0] exit
```

* `inside` is the port the subscribers arrive on.
* `outside` is the port the translated traffic leaves through.

# Next step

[CGNAT 3: check and apply](/s/wiki-en/doc/cgnat-3-check-and-apply-EU39gKbfkn)
