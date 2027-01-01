# NAT64: creating the pool

This page puts a NAT64 pool into service, from scratch to `save`. The examples use documentation addresses: replace them with yours.


:::warning
**Before upgrading a box that has a NAT64 pool inside** `**cgnat**`**.** The old form (a NAT64 pool written inside `nat` > `cgnat`) is refused at `commit check` and when the saved file is loaded. The refusal names the new form, and nothing moves the pool on its own. Rewrite the pool under `nat` > `nat64` **before** the upgrade, or the box comes up without accepting that file.

:::

# Before you start

Have three things decided:

| What | Example on this page | Why |
|------|----------------------|-----|
| The subscribers' IPv6 prefixes and the size each one gets | `2001:db8:1200::/48`, each subscriber a /56 | they are the pool's inside |
| The public IPv4 prefix | `203.0.113.0/29`     | it is the outside, as in an IPv4 pool |
| The NAT64 prefix (RFC 6052) | `64:ff9b:1::/48`     | it is where the subscriber sends traffic meant for IPv4 |

The **NAT64 prefix** is an IPv6 range that "stands for" the IPv4 internet: the destination IPv4 address is written inside it. Its length is 32, 40, 48, 56, 64 or 96.

Without `nat64-prefix`, the pool uses the well-known prefix `64:ff9b::/96`. Under it, IPv4 addresses that are not global (private, shared, loopback, documentation and the like) are never reached, as RFC 6052 requires.

# Step by step


1. **Mark the subscribers' interface as the inside.** It is the same marking as for an IPv4 pool. The NAT64 translation runs on the `cgnat inside` interfaces, and only while a NAT64 pool exists.

   ```
   configure
    interface enp2s0
     ipv6 address 2001:db8:ffff::1/64
     cgnat inside
     exit
   ```

   The public interface keeps `cgnat outside`, as for any pool.
2. **Create the pool under** `**nat**` **>** `**nat64**`**.** What makes it a NAT64 pool is an IPv6 prefix in `prefix-inside`.

   ```
    nat
     nat64
      pool v6
       prefix-inside 2001:db8:1200::/48
       subscriber-length 56
       nat64-prefix 64:ff9b:1::/48
       prefix-outside 203.0.113.0/29
       block-size 1024
       exit
      exit
     exit
   ```

   The capacity sum is an IPv4 pool's:
   * a /48 cut into /56s gives 256 subscribers;
   * 8 public addresses, each with 63 blocks of 1024 ports (ports 1024 to 65535), give 504 places.

   A pool takes up to 2^28 subscribers. With IPv6 that refusal really happens: `2001:db8::/32` in /56s fits; in /64s it does not.
3. **Give the network the two routes the pool needs.** The NAT64 prefix has to reach this box on the IPv6 side. The subscribers' prefixes need a route back, as IPv4 subscribers behind a BNG do.

   ```
    router static
     64:ff9b:1::/48 next-hop blackhole
     2001:db8:1200::/48 next-hop 2001:db8:ffff::2
     exit
   ```

   The `blackhole` route catches no subscriber traffic: the translation happens before the route lookup. It only gives BGP something to announce.

   If the box runs BGP, announce the NAT64 prefix in the IPv6 family (`network 64:ff9b:1::/48` under `address-family ipv6 unicast`). When nothing announces it, `commit check` warns, and the warning already carries the two lines that fix it. The public IPv4 prefix is announced as any pool's is.
4. **Check and apply.**

   ```
    commit check
    commit
    exit
   save
   ```

   `commit check` refuses by name what a NAT64 pool does not take (see [NAT64: limits](/s/wiki-en/doc/nat64-limits-YsmvhgdTS7)). It also refuses a pool written in the old place, inside `cgnat`.

# How to know it worked

```
show nat64 pool
```

The pool should appear with its `inside6` row. If the answer is `no NAT64 pools configured`, the pool did not reach the dataplane: go back to `commit check`.

# Next step

[NAT64: PREF64 and DNS64 for the subscribers](/s/wiki-en/doc/nat64-pref64-and-dns64-for-the-subscribers-uWCMvNpes2)
