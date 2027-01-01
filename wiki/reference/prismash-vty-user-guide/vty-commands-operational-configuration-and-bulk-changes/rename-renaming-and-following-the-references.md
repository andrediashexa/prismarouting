# rename: renaming and following the references

This page shows how to change the name of a pool, a list, a route-map, a peer-group or an interface created by the configuration, without leaving any line pointing to the old name.


:::info
**In short:** `rename` changes the name where it is declared **and everywhere that points to it**. It changes only the candidate; `commit` applies it. Renaming a pool recreates it in the dataplane, and the sessions in progress on it drop.

:::

# Commented example

```
prisma# [edit] rename ip prefix-list CGN-IN to CGN-INSIDE
renamed in 4 place(s)
staged in the candidate; 'show configuration compare' reviews it
```

The box says in how many places it changed the name. Review with `show configuration compare` and apply with `commit`.

# The syntax

```
rename <path> <name> to <new-name>
```

The path is relative to the level you are at, as in Junos:

| Where you are | How to rename the pool `lab` |
|---------------|----------------------------|
| at the top    | `rename nat cgnat pool lab to lab-a` |
| inside `nat` > `cgnat` | `rename pool lab to lab-a` |

# What can be renamed, and what follows along

| At the top | What follows |
|------------|--------------|
| `rename nat cgnat pool <name> to <new>` / `rename nat nat64 pool ...` | the pool; one name shared between `cgnat` and `nat64`, as in the dataplane |
| `rename ip prefix-list <name> to <new>` / `rename ipv6 prefix-list ...` | the entries (with each one's description), a pool's `prefix-list-inside`/`-outside`, a route-map's `match ip address prefix-list`, BGP's `neighbor ... prefix-list`, OSPF's `area ... filter-list prefix` |
| `rename route-map <name> to <new>` | the entries and each `route-map <name>` that uses it: BGP, `redistribute`, `ip protocol`, `call` |
| `rename router bgp <AS> peer-group <name> to <new>` | the declaration and each `neighbor` of that instance that names it; from inside `router bgp`, `rename peer-group <name> to <new>` |
| `rename interface <name> to <new>` | a sub-interface (the parent stays the same), a loopback or a bundle: the block, the FRR stanza, the static route, the `passive-interface`, the VRRP `track` |


:::warning
**Renaming a pool recreates it in the dataplane** with the new name. The mapping is the same, but the sessions in progress on it drop, as with any change that recreates a pool.

:::

**What is left out, for now:** `policy-options` names (the compiler derives the `PO-` route-maps from them), VRFs and accounts. A physical port too: its name is the card's, not the configuration's.

# What is refused

The result goes through the same checks as `replace pattern` (the line checked at its level, then `commit check`), and nothing stays in the candidate if something fails. On top of that, `rename` refuses:

* a name that already exists;
* a routing line that mentions the old name in a place the VTY cannot read. Instead of renaming the rest and leaving that line pointing to nothing, it renames nothing.

```
error: rename: that name is taken; nothing renamed
    'CGN-OUT' is already a prefix-list here, or a name it would collide with
error: rename: a reference this VTY cannot follow; nothing renamed
    distribute-list prefix CGN-INSIDE out
    change that statement by hand first, or take the reference out
```

Through the API nothing changes: `ConfigService.Edit` accepts the line as the prompt does, and `SetConfig` already receives the whole candidate.

# See also

* [replace pattern: changing a text in many lines](/s/wiki-en/doc/replace-pattern-changing-a-text-in-many-lines-RW2I6VokKr)
* [VTY commands: operational, configuration and bulk changes](/s/wiki-en/doc/vty-commands-operational-configuration-and-bulk-changes-XpNOHi8Yhz): the overview
