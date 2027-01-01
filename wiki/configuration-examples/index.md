# Configuration examples

Here are complete configurations, one per scenario, to copy and adjust. Each page brings the scenario, the whole block, what to change for your case and how to check that it worked.


:::info
**In short:** each example is a situation an ISP runs into, from start to finish. The explanation of each command, step by step, is in the pages under *Start here* and *Reference*; here is the end result.

:::

# Choose your scenario

| Scenario | What you build | When it is your case |
|----------|----------------|----------------------|
| [Deterministic CGNAT with one BGP upstream](/s/wiki-en/doc/deterministic-cgnat-with-one-bgp-upstream-6w5FXZmvpH) | Two sides, formula pool, the default route and the pool announcement | You have a public address for all subscribers at the same time, and you want zero allocation logs |
| [BPA CGNAT with an IPFIX collector](/s/wiki-en/doc/bpa-cgnat-with-an-ipfix-collector-WxEKsso0jV) | The same design with a dynamic pool, on-demand blocks and record export | You have more subscribers than addresses, and you accept keeping one record per block |
| [Two BGP upstreams, a primary and a backup](/s/wiki-en/doc/two-bgp-upstreams-a-primary-and-a-backup-l0ESiTa7sf) | Two transit links, outbound via the primary, return path preferred via the primary | You have two links and you want one going down not to take the network down |
| [PPPoE BNG with RADIUS and CGNAT](/s/wiki-en/doc/pppoe-bng-with-radius-and-cgnat-5mMZFvvwZH) | The box as a PPPoE concentrator, authenticating against your RADIUS, with a bandwidth plan and CGNAT | Subscribers dial in, and the box replaces the concentrator |
| [Active/standby pair with VRRP](/s/wiki-en/doc/activestandby-pair-with-vrrp-OfhQ1dzlN6) | Two boxes with the same service address, one active and one on standby | One box going down must not stop the subscribers |
| [NAT64: IPv6-only subscribers going out through public IPv4](/s/wiki-en/doc/nat64-ipv6-only-subscribers-going-out-through-public-ipv4-WTlqEPKUGT) | A NAT64 pool in the CGNAT public space, with PREF64 for the CLATs | Subscribers receive only IPv6 and need to reach IPv4 destinations |
| [Management in its own VRF](/s/wiki-en/doc/management-in-its-own-vrf-cCMVTOAKGf) | The management card and its routes in a VRF, the subscribers' default alone in the main table | The box is going to production and management must not compete for the default route |
| [SD-WAN: headquarters and branch over GRE tunnels with BGP and BFD](/s/wiki-en/doc/sd-wan-headquarters-and-branch-over-gre-tunnels-with-bgp-and-bfd-thTrZwaSth) | Two hubs and a branch, eBGP and BFD on each tunnel, with the policy that separates inside from outside | You connect a headquarters and branches over tunnels |

# How each page is organized


1. **The scenario**: who connects to whom, in a drawing.
2. **The whole configuration**, in one block that the box loads.
3. **What each block does**, in plain language.
4. **What to change** for your case.
5. **How to apply** and **how to check**.

Each block was read by the VTY itself before the page was published.


:::info
To paste a block: enter `configure`, paste, run `commit check` (it points out what is missing before applying) and only then `commit`. With remote access, prefer `commit confirmed`, which undoes itself if you lose the box.

:::

# See also

* [Configure CGNAT step by step](/s/wiki-en/doc/configure-cgnat-step-by-step-jU9hEJYMch) — the first example, with the screen the box shows at each step
* [Pool configuration](/s/wiki-en/doc/pool-configuration-wkJ1DcmG2Y) — every field of the pool
* [Day-to-day recipes](/s/wiki-en/doc/day-to-day-recipes-KCc5cOuBip) — tasks once the box is up
