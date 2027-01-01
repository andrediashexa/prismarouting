# Same port on several addresses, and how to remove it

This page explains how many times the same public port can be forwarded on a pool, which requests are refused, and how to remove a forward without hitting the wrong customer.


:::info
**In short:** the same port can be sold **once on each public address** of the pool. The same port on the same address, twice, is refused. To remove a forward, name the subscriber when the port exists on more than one address.

:::

# The same port serves one subscriber per public address

The pool has as many public addresses as you gave it, and hands **the same port range to one subscriber on each address**. So `203.0.113.16:1100` and `203.0.113.17:1100` are not the same thing: they are two "sockets", on two addresses, that the pool has already handed to two different customers.

That is why port 1100 can be sold once **on each public address** of the pool:

```
203.0.113.16:1100 -> 10.0.0.4:8080
203.0.113.17:1100 -> 10.0.0.5:80
```

On a pool with four public addresses, this is the difference between selling that port to one customer and selling it to four. You do not choose which address the forward lands on: it lands on the subscriber's own address, as always.

# What is refused

| Request | Why it is refused |
|---------|-------------------|
| The same port, on the same public address, pointing to two places | it is the same socket twice; the refusal names who already has it |
| Two different forwards pointing to the same port of the same subscriber | a customer who answers on two public ports is no longer paired |

Example of the first refusal:

```
public port 1600 on 200.150.0.17 is already forwarded to 100.64.0.5:80
```

# How to remove it


1. Delete the forward, naming the subscriber:

   ```
   configure
    nat
     cgnat
      pool residencial
       no forward tcp 6200 to 100.64.0.5 80
       exit
      exit
     exit
    commit
    exit
   save
   ```
2. Check that it is gone with `show cgnat forward`.

`no forward tcp 6200` on its own also works, as long as that port is forwarded on **only one** public address. If it is on more than one, the box refuses and names the subscribers involved, instead of removing the first one it finds. Removing the forward of a customer you did not name is the kind of thing you find out about over the phone:

```
error: forward tcp 6200 is configured for more than one subscriber
    on different public addresses: 100.64.0.5, 100.64.0.6
    name the subscriber: no forward tcp 6200 to <private-ip> <private-port>
```

The addresses on the second line are the **subscribers**, the private addresses you would name in the command, not the public ones where the forward landed. They are what the third line asks for.

The refusal comes in three lines, within the console width, so that the command to type (at the end) is not lost in a terminal line wrap.

# How to know it worked

`show cgnat forward` no longer lists the removed forward, and the other subscribers' forwards are still there.

# See also

* [Port forwarding](/s/wiki-en/doc/port-forwarding-uB5xjjtTNS) — the overview
* [Forwarding on a dynamic pool: the pinned block](/s/wiki-en/doc/forwarding-on-a-dynamic-pool-the-pinned-block-wWrhdaiO61)
