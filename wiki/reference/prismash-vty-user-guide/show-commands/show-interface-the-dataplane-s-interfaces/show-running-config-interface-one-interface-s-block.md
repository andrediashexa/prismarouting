# show running-config interface: one interface's block

This page shows how to see only one interface's configuration, without reading the whole box. Use it to check a port before and after a change.


:::info
**In short:** `show running-config interface <name>` reads what is in effect; `show configuration interface <name>` reads the candidate (what you are editing). TAB completes the name.

:::

# The commands

```
show running-config interface <name>
show configuration interface <name>
```

# Example

```
prisma> show running-config interface ens16.3002
interface ens16.3002
 vlan 3002
 description PUBLICA
 ipv4 address 10.234.10.253/30
 mtu 1500
 cgnat outside
 exit
```

Here you see the sub-interface `ens16.3002`, on VLAN 3002, with one address, MTU 1500 and on the CGNAT `outside` side.

# How it works

* **The name is matched in full.** `ens16` does not also show the `ens16.3002` block.
* **Secrets come out masked**, exactly as in `show running-config`.
* **Two refusals, because there are two answers:**
  * an interface the dataplane has but with nothing configured says `that interface has no configuration block`;
  * a name that is no interface at all says `no such interface`.
* The `| section <name>` filter still works, and it is still the way to read any block that is not an interface.

# See also

* [show interface: the dataplane's interfaces](/s/wiki-en/doc/show-interface-the-dataplanes-interfaces-bv2Q4byh0N) — the overview
* [Filter and page the output of a show](/s/wiki-en/doc/filtering-and-paging-the-output-of-a-show-s8QaOlpMmY) — the `section` filter
