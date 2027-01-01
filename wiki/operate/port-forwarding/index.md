# Port forwarding

This page shows how to open an inbound port for a subscriber (camera, small server, game console) without selling them a public address, and why the box refuses some requests.


:::info
**In short:** a **port forward** links a public port to the subscriber's private address. You choose only the **port**, and it must be **inside the block** of that subscriber. The public address is always the subscriber's own. The change drops no one.

:::

A subscriber behind CGNAT is not reachable from outside, and some need to be. The ISP's old answer was "buy a public address", a lost sale precisely when there are no addresses, which is why the CGNAT is there.

# How to do it


1. Find out the subscriber's block. The public port comes from it:

   ```
   show cgnat subscriber 100.64.0.5
   ```
2. Choose a port **inside** that block and configure the forward (here, public TCP port 6200 to the subscriber's port 80):

   ```
   configure
    nat
     cgnat
      pool residencial
       forward tcp 6200 to 100.64.0.5 80
       exit
      exit
     exit
    commit
    exit
   save
   ```
3. Check the list of forwards:

   ```
   show cgnat forward
   ```

It is a setting **applied in place**: it does not drop anyone's sessions.


:::info
The public port is not a number you make up: it is a number you take from the subscriber's block.

:::

## On pools with filtering and on NAT64

* **Pool with** `**filter address-dependent**`**:** the forward works the same. The forwarded port stays outside that filtering, because whoever arrives through it was never contacted by the subscriber before, and that is the purpose of the forward.
* [**NAT64 pool**](/s/wiki-en/doc/nat64-ipv6-only-subscribers-in-the-same-public-space-ryyEIrqWdV) (it lives under `nat` > `nat64`): the forward is the same and names an IPv6 address of the subscriber's prefix (`forward tcp 6200 to 2001:db8:1200:ab00::5 80`). Whoever arrives from outside over IPv4 reaches that IPv6 host.

# The public address is not your choice

You give the public **port**, never the **address**. The address is the subscriber's own, the one the mapping already assigns them. There are two reasons, and both are properties the rest of the box already guarantees:

* **Address pairing** (RFC 4787 REQ-2). A subscriber who receives traffic on one address and sends from another is not paired, and applications that check where the reply came from would see two different peers.
* **The reverse arithmetic.** It is what recovers the subscriber from (public address, port) without a table lookup. A forward on another address would be a mapping the formula does not produce, and every reader of the trail would compute the wrong answer precisely for those ports.

How far the box guarantees pairing: **always**, on a deterministic pool without `reserve`, where each subscriber has a single block. On a dynamic pool, and in the extra block that comes out of a `reserve`, when the subscriber fills their block and gets another, the box **looks for a free block on their public address** before taking any other. It is a preference, not a rule, because refusing the extension would cost the customer traffic. The `RFC 4787 REQ-2 paired:` line of `show cgnat blocks` shows the figure for your pool. Forwarding is still refused on any address other than the subscriber's first, which is the conservative side of this.

## The refusal of a port outside the block

That is why the public port **must fall inside the block** the pool assigns to that subscriber. A forward outside the block is refused, naming the subscriber whose block it would have taken:

```
public port 2048 belongs to 100.64.0.9's block, not to 100.64.0.5's.
100.64.0.5 holds 200.150.0.17:1536-2047
```

# The pages on this topic

| Page | What it answers |
|------|-----------------|
| [Same port on several addresses, and how to remove it](/s/wiki-en/doc/same-port-on-several-addresses-and-how-to-remove-it-BydXjXL14J) | How many times the same port can be sold, what is refused and how to delete a forward |
| [Forwarding on a dynamic pool: the pinned block](/s/wiki-en/doc/forwarding-on-a-dynamic-pool-the-pinned-block-wWrhdaiO61) | Why the forward pins the subscriber's block, the typical refusals and what goes to the log |

# How to know it worked

```
show cgnat forward
show cgnat subscriber 100.64.0.5
```

Then, from outside, reach the subscriber's public address on the configured port.


:::success
The forward listed on the pool, the port inside the subscriber's block and the connection coming in from outside: done, without spending a public address.

:::

# See also

* [Pool configuration](/s/wiki-en/doc/pool-configuration-wkJ1DcmG2Y) — the `forward` field and the other ones applied in place
* [When a subscriber's block fills up](/s/wiki-en/doc/when-a-subscribers-block-fills-up-NvSSgpWda1) — the block the port has to come from
* [Day-to-day recipes](/s/wiki-en/doc/day-to-day-recipes-KCc5cOuBip) — the short version of this task
