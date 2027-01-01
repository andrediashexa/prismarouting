# CGNAT 6: check with a subscriber

Last step of the CGNAT guide: check the pool, look at a real subscriber before and after browsing, and answer who was behind a public address and a port.

# 10. The pool

```
prisma> show cgnat pool
```

```
pool residencial [deterministic / interleaved]
  inside       100.64.0.0+1024 (1024 addresses, 1 range(s))
  outside      203.0.113.0+16 (16 addresses, 1 range(s))
  ports        1024-65535 (64512 per IP)
  block        512 ports -> 126 blocks per public IP
  sharing      126:1
  per sub      512 ports (one block)
  capacity     2016 subscribers (usable 1024)
```

`capacity` is how many subscribers the public addresses can hold. `usable` is how many the `prefix-inside` has. If `usable` is greater than `capacity`, you are short of public addresses.

# A subscriber, before browsing

In deterministic mode the box already knows their address and ports:

```
prisma> show cgnat subscriber 100.64.0.5
```

```
subscriber 100.64.0.5   pool residencial, index 5, worker thread 0
  the formula gives it 203.0.113.5 ports 1024-1535
  no live state: this subscriber holds no block and has no sessions on this box
```

# The same subscriber, after opening a page

```
subscriber 100.64.0.5   pool residencial, index 5, worker thread 0
  the formula gives it 203.0.113.5 ports 1024-1535
  block 0  203.0.113.5  ports 1024-1535   3 of 512 in use (0%), 509 free
           tcp 3, udp 1, other 0, of 512 ports each
  sessions 4   refusals: ports 0, session cap 0, rate cap 0
```

* `3 of 512 in use` are the ports in use at that moment by the protocol that uses the most.
* The line below tells them apart: the block has 512 TCP ports **and** 512 UDP ports, and the same public port serves both at once (up to 0.162.12, the two shared the 512).
* `refusals` at zero means nothing of theirs was refused for lack of ports.


:::info
The subscriber's traffic to the **box itself** (the `ping` to the gateway `100.64.0.1`, an `ssh` or a DNS query to it) is not translated and does not open a session. It reaches the box with the subscriber's address, and `show cgnat drops` counts it under `everything else it counted`, on the `packets to this box itself, left untranslated` line. It is not loss.

:::

# Who is close to filling their block, and what did not get through

```
prisma> show cgnat top
```

```
subscriber       pool               ports  full  blocks  refusals   tcp   udp
100.64.0.5       residencial      3/512      0%       1         0     3     1
1 subscriber(s) holding blocks
```

```
prisma> show cgnat drops
```

```
bpa-in2out
  nothing dropped
  everything else it counted
            14  packets translated
             3  sessions created
```

# Who was behind this address and this port?

It is the question from a court order or an abuse report:

```
prisma> show cgnat translation 203.0.113.5 1029
```

```
203.0.113.5:1029  ->  100.64.0.5
  pool residencial, block 5, DETERMINISTIC
  from the FORMULA. It holds for any instant, past or present, as long as this pool's addresses and block size have not changed since. No allocation record is involved.
```

In deterministic mode this answer holds for any moment, past or present, as long as the pool's addresses and `block-size` do not change. That is why changing the mapping of a pool in use is not trivial.


:::warning
**Changing** `**prefix-inside**`**,** `**prefix-outside**`**,** `**block-size**`**,** `**ports**`**,** `**policy**` **or** `**mode**` **on a pool in use changes the address and ports of almost everyone, and drops every session in the pool.** The box does not let this happen by mistake: `commit` refuses, says how many subscribers change, and asks you to confirm by name.

```
error: this change re-maps subscribers that already have mappings
    1008 of 1024 subscribers change public address or port block; 0 hold live
    state right now
```

To grow without dropping anyone, the way is a **second pool**. See [Expanding capacity without dropping subscribers](/s/wiki-en/doc/expanding-capacity-without-dropping-subscribers-R1zYvsfLCT).

:::

# How to know it worked

Check the full list in [Configure CGNAT step by step](/s/wiki-en/doc/configure-cgnat-step-by-step-jU9hEJYMch).
