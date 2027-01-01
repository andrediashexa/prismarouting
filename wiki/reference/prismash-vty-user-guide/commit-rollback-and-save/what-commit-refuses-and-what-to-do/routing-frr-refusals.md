# Routing (FRR) refusals

These refusals come from routing, which runs in **FRR** (the box's set of routing programs: BGP, OSPF, IS-IS, static routes). Careful: two of them are found **after** applying, and in those the rest of the commit is already in effect.

| Message | Was anything applied? |
|---------|-----------------------|
| `routing is configured and FRR is not answering` | no                    |
| `FRR accepted <n> statement(s) of this commit and did not keep them` | **yes, the rest of the commit** |
| `the routing half of this commit reached FRR and changed nothing` | **yes, CGNAT and the box's own configuration** |

# `routing is configured and FRR is not answering`

**What it means:** there is routing configuration in the candidate and routing is not answering. Applying now would mean silently losing everything that is routing. The refusal comes in three lines, and the second and third say where **not** to look:

```
error: routing is configured and FRR is not answering
    'systemctl status frr' and its journal say why; blaming the configuration
    for a daemon that is not running sends somebody to debug the wrong thing
```

**What to do:** check `systemctl status frr` and its journal. The configuration is not the problem. A daemon that is not up refuses nothing, answers nothing and leaves no log in the candidate; whoever looks for the error in the configuration will look for a long time.

# `FRR accepted <n> statement(s) of this commit and did not keep them`

**This is the different refusal.** It is not decided before applying. The box handed the configuration to routing, read back what it kept, and found that part of it is not there. This can only be found after applying.

```
error: FRR accepted 1 statement(s) of this commit and did not keep them
    router static / 203.0.113.0/24 next-hop blackhole
    this commit is NOT in effect as written, and nothing was rolled back: the
    rest of it is applied. 'rollback 1' puts the box back
    the configuration this box holds and the one FRR is running are not the
    same; 'show configuration' is this box's, 'start shell' then 'vtysh -c
    "show running-config"' is FRR's
```


:::warning
**Nothing was undone, and the rest of the commit is in effect.** This contradicts what holds for every other refusal. CGNAT and the box's own configuration are applied. Whoever leaves here thinking the box is as it was will troubleshoot the wrong box.

:::

* The refused statements appear one per line, with the block they belong to.
* Those marked `<- not checked` are the ones this box passed on without reading: they have no grammar here, went to routing word for word, and are the ones routing is most likely to have dropped.

**What to do:**


1. `rollback 1` loads the previous revision into the candidate; you apply it with `commit`, like any other.
2. To compare the two configurations that diverged: `show configuration` shows this box's; `start shell` and then `vtysh -c "show running-config"` shows FRR's.

# `the routing half of this commit reached FRR and changed nothing`

The sibling of the previous one, also found **after** applying. CGNAT and the box's own configuration are in effect, and none of the new routing statements took hold. The box lists up to five of them and gives the two likely causes:

```
error: the routing half of this commit reached FRR and changed nothing
    all 2 new statement(s) are still outstanding
```

**The causes:**

* The common one is a stopped routing daemon — `show version` says which ones are up.
* The other is harmless: statements that repeat routing's own default value, which it does not store.

In both cases the box does not write `commit complete`, because that is the phrase every later diagnosis is built on.

# See also

* [What commit refuses, and what to do](/s/wiki-en/doc/what-commit-refuses-and-what-to-do-2MvPweAfAP) — all the messages
* [Routing policy: what the VTY checks](/s/wiki-en/doc/routing-policy-what-the-vty-checks-TejDf9nB7j) — what `commit complete` has come to mean
