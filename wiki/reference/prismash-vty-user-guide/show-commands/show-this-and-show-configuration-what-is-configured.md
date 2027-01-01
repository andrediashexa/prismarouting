# show this and show configuration: what is configured

This page shows how to see the configuration of the block you are in, and how to know which lines the box checked and which it only passed on to routing. Use it while you edit, before `commit`.


:::info
**In short:** `show this` shows the **candidate** (what you are building) for the level you are in only. The `<- not checked` mark says the box has no grammar for that line and handed it to routing as typed.

:::

# `show this`: what is in the hierarchy I am in

Inside a configuration block, `show this` shows what that block has, and nothing above it:

```
prisma# [edit nat / cgnat / pool residential] show this
pool residential
 prefix-inside 100.64.0.0/22
 prefix-outside 200.150.0.16/30
 block-size 512
 policy interleaved
 mode deterministic
 tcp-mss 1400
 exit
```

It shows the **candidate**, not the configuration in effect: whoever is in the middle of an edit is asking about what they are building.

**Why** `**policy**` **and** `**mode**` **appear without you typing them.** It is not the screen adding anything. They are the three fields every pool has by construction (`block-size`, `policy` and `mode`), and a pool without them does not exist. If the screen omitted them when they are at their default value, it would stop saying what the pool is doing while the pool keeps doing it. It is the same reason `no policy` is refused.

## What each level shows

| Where you are | What `show this` shows |
|---------------|----------------------|
| Inside a pool | The block the way it is typed there: `pool residential` and the fields |
| In `cgnat`    | What the level has   |
| In `nat`      | The whole block      |
| In `system` and the levels below it | What that level has  |

`show configuration` and `show running-config` show the whole box:

* CGNAT as the `nat` > `cgnat` block (pools and global settings, in the order they are typed);
* the CGNAT side of each interface (`cgnat inside` or `cgnat outside`) inside the interface's own block;
* static routes in a `router static` block.

This is also how `save` writes it. That is why copying the screen to a file and loading it back works.

The prompt names where you are, including which pool or which interface (`[edit interface enp2s0]`), so that the next statement does not land in the wrong block.

# What the box checked, and what it only passed on

`prismash` knows part of the routing statements and passes the rest to routing without reading it. The screen marks the difference:

```
prisma# [edit] show configuration
...
! routing
router bgp 65000
neighbor 10.0.0.2 remote-as 65001
coalesce-time 1000  <- not checked
neighbor 10.0.0.2 soft-reconfiguration inbound  <- not checked
exit
! prismash: 2 statement(s) above are marked '<- not checked': this VTY has no
! prismash: grammar for them and handed them to FRR word for word
```

**What the** `**<- not checked**` **mark means:** this box has no grammar for this line and handed it to routing exactly as typed.

* It does **not** mean the line is wrong. A lot of correct FRR configuration goes through here.
* It means that what checked it was routing, at `commit`, and not `prismash`, at the prompt.

**What decides the mark** is the same list that `?` offers in that block. That is why the **same** statement can come out marked in one place and not in another: `soft-reconfiguration inbound` is known inside `address-family` and is not known directly inside `router bgp`.

**Where it appears:** in `show configuration`, `show running-config` and `show this`. The most useful is the one in `show this`, because it appears **while you are still typing**, and not afterwards.

**In a block the box does not model at all**, the mark comes right in the header. The news there is that nothing in that block was read:

```
prisma# [edit vrf red] show this
vrf red  <- not checked
 ip route 10.9.0.0/16 10.0.0.9  <- not checked
```

## The mark is screen only

* It does not go into the file `save` writes, does not go to routing at `commit` and does not appear in the rollback revisions: the file the box reads at boot needs to be a file routing accepts.
* Copying the marked screen to a file and loading it back works: the box strips the mark and the final line when reading.
* The final line (`! prismash: ...`) only appears when something is marked. A warning that always appears is a warning no one reads.

# See also

* [The other show commands](/s/wiki-en/doc/the-other-show-commands-YB5CK9t6oP) — `show configuration compare`, `show rollback` and the other configuration commands
* [Show commands](/s/wiki-en/doc/show-commands-3WvebaLZkm) — the overview and the map of pages
