# PPPoE: what commit refuses

Before applying anything, `commit` (and `commit check`) checks PPPoE and RADIUS. This page lists each refusal and its reason, so you understand the message and know what to fix.


:::info
**In short:** the box refuses whatever would leave subscribers without service, without an address, without translation or with someone else's address. Nothing is applied while there is a refusal.

:::

# Something essential is missing

| Situation | Why it is refused |
|-----------|-------------------|
| No `interface`, no `gateway` | The control plane would have nowhere to answer and no address to use. |
| No server in `aaa` > `radius` and no `local-user` | No one to authenticate. |
| Servers in `aaa` > `radius`, none that authenticates (all `role acct`) | No one to authenticate. |
| No `address-pool` and no RADIUS | No one to hand out addresses. |
| `ipv6` without `ipv6 prefix-pool` and without RADIUS | No session would have a WAN prefix, and without it the CPE does not ask for the delegated one. |

# Access interfaces

| Situation | Why it is refused |
|-----------|-------------------|
| Access interfaces on two cards | The dataplane PPPoE answers from a single MAC. |
| A sub-interface with two tags (QinQ) | The dataplane PPPoE reads a single tag. |
| A sub-interface without `vlan <id>` in its block | There would be no tag to answer on. |
| Two access interfaces with the same VLAN | Both would be the same port. |
| An interface the dataplane does not have | Nothing to answer on it. |

# Addresses

| Situation | Why it is refused |
|-----------|-------------------|
| Two IPv6 pools that overlap | The same prefix would go to two subscribers. |
| An `address-pool` with any part outside every CGNAT pool's `prefix-inside` (and outside every `deny` of a `prefix-list-inside`), or a CGNAT change that leaves it so | Those subscribers would connect and have all their traffic dropped. |

# Disconnect, CoA and secrets

| Situation | Why it is refused |
|-----------|-------------------|
| `dynamic-authorization listen` without `client`, or `client` without `listen` | No one could sign a request, or there would be nowhere to receive it. |
| `dynamic-authorization listen` on an address the box does not have, or on an interface in a VRF other than management's | The listener would not open, and Disconnect and CoA would go unanswered with nothing on screen. |
| A secret with a space, comma, quotes or `#` (refused as soon as it is typed) | It would break the generated configuration. |

`session-limit` also has a ceiling: more than 100,000, or more than the box's RAM can hold, is refused (see [PPPoE: the pppoe block statements](/s/wiki-en/doc/pppoe-the-pppoe-block-statements-LgACn5EJNQ)).

# See also

* [PPPoE configuration](/s/wiki-en/doc/pppoe-configuration-XpY0C0K81I) — the overview
* [Pool configuration](/s/wiki-en/doc/pool-configuration-wkJ1DcmG2Y) — the `prefix-inside` that covers the session addresses
