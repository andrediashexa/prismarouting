# Pool: the port range (ports)

This page shows how the box checks a pool's `ports <min> <max>`, and what each refusal means. The range says which ports of each public address the pool can use.


:::info
**In short:** each end is checked the moment you type it. A range too small to fit one block only shows up at `commit`, because it depends on `block-size`.

:::

# Example

```
prisma# [edit nat / cgnat / pool residencial] ports 1024 65535
```

The pool uses ports 1024 to 65535 of each public address. Without `ports`, the equipment's own range applies.

# Both ends are checked as you type

A port is a 16-bit number. If `ports 70000 80000` were accepted, what would reach the dataplane would be `4464-14464`, and from there on no refusal could name the 70000 — the number would no longer exist. So each end is refused where you type it, and the refusal says **which of the two**:

```
error: invalid argument: ports min 70000: expected 1-65535
```

```
error: invalid argument: ports max 70000: expected 1-65535
```

Something that is not a number gets a fuller answer, because the fix is different — it is not choosing another value, it is writing a number:

```
error: invalid argument: ports min 'x': expected a number 1-65535
```

Two legitimate ports in the wrong order are a different refusal, on purpose: the range is not what is wrong there.

```
error: invalid argument: ports 9000 100: the max is below the min
```

# The range must fit one block: checked at `commit`

The third thing that can be wrong only shows up at `commit`: a range too narrow to fit **one block**. It depends on `block-size`, which you may type after `ports`; checking it on the line would refuse a legitimate editing order. So the question is asked once, of the finished pool:

```
error: pool 'residencial': block-size 512 exceeds the 177 usable ports
    ports 1024 1200
    block-size 512
    a pool whose port range is smaller than its block has no block to give
    anyone: widen the range, or make the block smaller
```

Both configuration lines come out whole, each on its own line: you will edit one of them, and both carry the numbers you will compare.

| Refusal | What to do |
|---------|------------|
| `ports min ...: expected 1-65535` or `ports max ...` | type a port from 1 to 65535 at that end |
| `expected a number 1-65535` | write a number |
| `the max is below the min` | swap the order of the ports |
| `block-size ... exceeds the ... usable ports` | widen the range or make the block smaller |

# Next step

* [Pool: how many ports a subscriber can have](/s/wiki-en/doc/pool-how-many-ports-a-subscriber-can-have-VRAmArR8UK)
