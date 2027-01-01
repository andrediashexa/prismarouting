# NAT behavior and compatibility

This page tells you whether your subscribers' applications will work behind this CGNAT, and what changes when you tighten filtering. It is for those who get tickets about gaming, cameras, VoIP or peer-to-peer.


:::info
**In short:** Prisma is **full cone**: a subscriber's external port is the same for any destination, any host can answer it, and one subscriber reaches another through the public address. All of a subscriber's traffic leaves, whenever possible, through the same public address.

:::

# This equipment is full cone

**Full cone** is the NAT behavior friendliest to applications: once opened, the subscriber's external port works like a fixed port of theirs, with any destination. There are three properties, and all three are present:

| Property | RFC 4787 | What it means in practice |
|----------|----------|---------------------------|
| Endpoint-independent mapping | REQ-1    | an internal socket keeps the same external port whoever it talks to |
| Endpoint-independent filtering | REQ-8    | any host can reach an open mapping |
| Hairpinning | REQ-9    | one subscriber reaches another through the public address |

This is not a promise: each one is verified **on the packet**. The third is verified by delivering a packet coming from a host the subscriber never talked to.

# One subscriber, one public address

A fourth property is **address pairing** (RFC 4787 REQ-2, which RFC 6888 makes the required default for a CGN): all of a subscriber's traffic leaves through the **same** public address.

Why it matters: a subscriber that sends from one address and receives on another breaks applications that check where the answer came from. They see two different peers where there is only one.

| Where | How it works |
|-------|--------------|
| deterministic pool without `reserve` | always paired: the subscriber has a single block, and the formula puts it on a single address |
| dynamic pool, or deterministic with `reserve` | **preference**, not a rule (see below) |

In the second case, when the subscriber fills the block and gets another (up to `max-blocks`), or receives several at once with `initial-allocation`, the box first looks for a free block on the public address the subscriber already uses. If there is none, it takes one on another address instead of refusing, because refusing would cost the customer traffic.

Because it is a preference, the box shows the rate of **your** pool instead of promising one. In `show cgnat blocks`, every pool in which a subscriber can get more than one block has a line starting with `RFC 4787 REQ-2 paired:`, with how many extensions landed on the subscriber's own address against the total. A rate far from "all of them" points to a pool short on public addresses, not a defect: it is the number to bring to the capacity conversation.

# The honest limit

The session remembers **one** remote address, updated with every outbound packet. A source port reused for two remotes only accepts answers from the most recent one.

It is an approximation, and it is stated because whoever operates the box needs to know where it stops. Tracking the set of remotes would mean per-remote state in a data path whose purpose is precisely to have none.

# The pages on this topic

| Page | What it answers |
|------|-----------------|
| [Hairpinning: one subscriber reaching another](/s/wiki-en/doc/hairpinning-one-subscriber-reaching-another-PrPpWnZPSs) | Why something works from the street but not from a neighbor on the same provider |
| [Filtering: who can answer](/s/wiki-en/doc/filtering-who-can-answer-hpP9wgffeb) | `endpoint-independent` or `address-dependent`, and the cost of each |
| [Fragments and ICMP errors](/s/wiki-en/doc/fragments-and-icmp-errors-XuMcSKCOre) | Intermittent failures, "some sites do not load" and `traceroute` that does not work |

# Symptom, cause and what to do

| Symptom | Likely cause | What to do |
|---------|--------------|------------|
| A camera or home server works for everyone except customers on the same provider | hairpinning  | see [Hairpinning](/s/wiki-en/doc/hairpinning-one-subscriber-reaching-another-PrPpWnZPSs) and `show cgnat drops` |
| An inbound application (gaming, peer-to-peer) stopped after the filter was changed | `filter address-dependent` | see [Filtering](/s/wiki-en/doc/filtering-who-can-answer-hpP9wgffeb) |
| An application is puzzled by the source address | subscriber going out through two public addresses | check the `RFC 4787 REQ-2 paired:` line in `show cgnat blocks` |
| Large DNS, VPN or games fail now and then | fragments    | see [Fragments and ICMP errors](/s/wiki-en/doc/fragments-and-icmp-errors-XuMcSKCOre) |
| A connection opens and hangs on the first large packet | PMTUD (ICMP size notice) | see [Fragments and ICMP errors](/s/wiki-en/doc/fragments-and-icmp-errors-XuMcSKCOre) |

# How to check

```
show cgnat subscriber <inside-ip>
show cgnat drops
show cgnat blocks
```

* If an inbound application does not work, `show cgnat drops` separates the reason: a packet with no session on the port is counted separately from a hairpin that worked.
* If the complaint is about an application that is puzzled by the source address, the `RFC 4787 REQ-2 paired:` line of `show cgnat blocks` says how much of the pool is paired.

# See also

* [Protocols and ALGs](/s/wiki-en/doc/protocols-and-algs-z0NTWXgdda) — when the problem is not filtering, it is the protocol carrying an address in the payload
* [When a subscriber's block fills up](/s/wiki-en/doc/when-a-subscribers-block-fills-up-NvSSgpWda1) — the extended blocks, where the pairing rate comes from
* [Pool configuration](/s/wiki-en/doc/pool-configuration-wkJ1DcmG2Y) — `filter` and the other fields applied in place
* [Timeouts and the RFC floors](/s/wiki-en/doc/timeouts-and-the-rfc-floors-HmiUW10Fkh) — the other common cause of "it disconnects on its own"
