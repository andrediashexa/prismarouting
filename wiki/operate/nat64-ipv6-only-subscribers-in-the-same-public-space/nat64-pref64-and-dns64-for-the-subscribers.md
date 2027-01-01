# NAT64: PREF64 and DNS64 for the subscribers

With the pool in service, the subscriber still has to discover the NAT64 prefix. This page shows the two ways: the box's router advertisement (PREF64) and your DNS64 resolver.


:::info
**In short:** the box announces the prefix to the CLATs with `ipv6 nd nat64`. DNS64 lives on **your** resolver, not on the box. Both must use the same prefix the pool translates.

:::

# Step by step


1. **Announce the NAT64 prefix to the CLATs (PREF64).** In 464XLAT, the subscriber's CLAT has to know the NAT64 prefix. On a box with more than one pool, or with a prefix that is not the well-known one, it cannot guess it. The box puts the prefix in its **router advertisements** (the IPv6 messages a router uses to introduce itself to the network), through the PREF64 option (RFC 8781), on the subscribers' interface:

   ```
   configure
    interface enp2s0
     no ipv6 nd suppress-ra
     ipv6 nd nat64 64:ff9b:1::/48
     exit
    commit
   ```
   * `ipv6 nd nat64` with no prefix announces `64:ff9b::/96`.
   * The line may repeat, one prefix per line.
   * `commit check` refuses the line on an interface that does not advertise.
   * It also refuses a prefix that no NAT64 pool on the box translates. A CLAT that learned that prefix would send its IPv4 to a place where the box drops it.
2. **Configure DNS64 on your resolver, with the same prefix.** **DNS64** makes up an IPv6 answer (AAAA) for a name that has only IPv4, by writing the IPv4 inside the NAT64 prefix. The box is not the subscriber's resolver: it does not synthesize AAAA records nor answer `ipv4only.arpa` (RFC 7050).

   The DNS64 resolver you run has to synthesize with the same prefix the pool translates and the box announces.


:::warning
**Different prefixes in DNS64 and PREF64 confuse the subscriber.** The two discovery methods disagree, and some CLATs prefer the DNS answer.

:::

# How to know it worked

On the subscriber's side:

* a CLAT listening to the interface's advertisements should learn the NAT64 prefix from the PREF64 option;
* an AAAA query for an IPv4-only name to your resolver should come back inside the same prefix.

# Next step

[NAT64: records and lookups](/s/wiki-en/doc/nat64-records-and-lookups-T46ZP8Xjiz), to check a subscriber's translation.
