# Filtering: who can answer

This page explains a pool's two **filtering** modes: who, on the internet, can send packets to a port the subscriber opened.


:::info
**In short:** the default, `endpoint-independent`, lets anyone answer and keeps games and peer-to-peer working. `address-dependent` only accepts whoever the subscriber contacted: it reduces unsolicited traffic, but breaks some of those applications. Switching does not drop sessions.

:::

# The two modes

| Mode | Who reaches an open mapping | Cost |
|------|-----------------------------|------|
| `filter endpoint-independent` (default) | anyone                      | unsolicited traffic reaches the subscriber |
| `filter address-dependent` | only the remote the subscriber contacted | some peer-to-peer applications stop working |


:::info
The choice is yours, not the product's. `address-dependent` reduces scanning and unsolicited traffic reaching the subscriber; in exchange, it breaks part of peer-to-peer and games that depend on a connection coming from a third party. `endpoint-independent` is the default because it is what keeps those applications working.

:::

# Changing the mode


1. Enter the pool and choose the mode:

   ```
   configure
    nat
     cgnat
      pool residencial
       filter address-dependent
       exit
      exit
     exit
    commit
   ```
2. Done: it is a setting **applied in place** and does not drop sessions.

# Port forwarding stays outside

A [port forward](/s/wiki-en/doc/port-forwarding-uB5xjjtTNS) stays **outside** this filtering. `address-dependent` asks "did the subscriber talk to you before?", and on a forward the answer is no, by definition. If it went through the filter, the open port would work only for whoever the subscriber last answered.

# Filtering does not change the mapping

The check is **not** part of the session lookup key, on purpose. Putting the remote address in the key would give the subscriber a different external port per destination (destination-*dependent* mapping). That would break exactly the peer-to-peer applications this product exists to keep working.

Filtering and mapping are separate decisions, and only the first one changes here.

# How to know it worked

After switching to `address-dependent`, a packet coming from a host the subscriber never contacted is dropped and shows up in `show cgnat drops`. If an inbound application stopped working right after the change, go back to `filter endpoint-independent`.

# See also

* [NAT behavior and compatibility](/s/wiki-en/doc/nat-behavior-and-compatibility-GcSwkjjgUa) — the overview
* [Fragments and ICMP errors](/s/wiki-en/doc/fragments-and-icmp-errors-XuMcSKCOre)
