# Interface: shutdown and no

This page explains what happens when you bring an interface down, and when you remove a setting with `no`. Use it before maintenance, or to undo something you typed.


:::info
**In short:** `shutdown` brings down the port and the pair that routing sees, together. `no <setting>` does not write the default value: it makes the configuration stop saying that, and the interface returns to what the box already had.

:::

# Down and up: `shutdown` and `no shutdown`

```
interface enp3s0
 shutdown
 exit
```

`shutdown` brings down both sides: the interface that forwards packets and the pair that routing sees.

**Why both.** Bringing down only one would leave the routing protocol holding the adjacency over a port that stopped forwarding. The neighbor would believe the link is fine until its own timer expires, and traffic would vanish in the meantime.

**The order within one commit:**

* what goes down is applied **before** the other changes: the interface stops carrying traffic before the configuration changes underneath it;
* what comes up is applied **after**: the interface comes up already configured.

# Remove a setting: `no`

`no ?` inside the interface lists what can be removed. After the keyword, the argument is still offered: `no urpf ?` shows `strict`, `loose` and `off`.

**Removing a setting is not the same as setting it to the default.** The configuration stops saying that, and the interface keeps what the box already had. Example: `mac-address aa:bb:cc:dd:ee:ff` followed by `no mac-address` gives the interface back its own MAC, which is what you want when you typed it and changed your mind.

## Who owns each line

The interface carries two kinds of line, and `no` works on both. In each case, the request goes to whoever owns the setting.

| Kind | Lines |
|------|-------|
| This box's own | `description`, `shutdown`, `mtu`, `urpf`, `vlan`, `vrf`, `mac-address`, `linux-name`, addresses, `ipv6 nd suppress-ra`, `ipv6 nd nat64`, `cgnat`, `vrrp`, `member`, `lacp`, `load-balance` |
| The routing protocols' | `ip ospf ...`, `ipv6 ospf6 ...`, `ip router isis`, `isis ...` |

# `no vlan` does not exist

A sub-interface **is** its tag: the name `enp3s0.700` and VLAN 700 are the same information, and the box refuses to create one where the two disagree. So a sub-interface without a tag does not exist. What you want, in this case, is to remove the sub-interface.

Typing `no vlan 700` inside the sub-interface is refused, and the refusal says what to do instead:

```
error: vlan cannot be removed
    a sub-interface is named after its tag, so one without a tag is not
    something the dataplane can hold
    remove the sub-interface itself: no interface <name>
```

How to read the refusal: the verdict comes on the first line, the reason in the middle, and **what to type instead on the last one**. The lines fit the console width. In older versions the refusal came out as a single sentence, wider than the screen, and the terminal wrapped it wherever it happened to fall.

* `no vlan`, without a number, gets the same refusal: there is no tag to remove either way.
* `no interface enp3s0.700`, at the level above, removes the sub-interface and everything that was on it.

# How to know it worked

* `show interface terse` shows the `Admin` and `Link` columns: down/down is `shutdown`.
* `show running-config` shows the interface block without the line you removed.

# Next step

* [Interface: how to check](/s/wiki-en/doc/interface-how-to-check-CWeiufJNil) — read an interface report
