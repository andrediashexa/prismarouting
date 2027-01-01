# Extended blocks and the reserve

This page explains how to give one more port block to a subscriber who filled theirs, and why a deterministic pool needs a reserve for that.


:::info
**In short:** with `max-blocks` above 1, whoever fills up gets another block, up to the ceiling. On a dynamic (BPA) pool this works right away. On a deterministic pool it only works with `reserve`, and turning on the reserve drops every session in the pool.

:::

# How the extension works

With `max-blocks` above 1 (the maximum is 255), a subscriber whose blocks are all full gets **another** one. Where that block comes from depends on the pool mode:

* on a **dynamic** (BPA) pool, from a list of free blocks. Handing out the second is the same operation as handing out the first;
* on a **deterministic** pool (each subscriber's block is computed by a fixed formula), only from a **reserve** set aside for this with `reserve`. Without a reserve there is no spare block, and the subscriber who fills up is dropped as before.

```
configure
 nat
  cgnat
   pool residencial
    max-blocks 2
    exit
   exit
  exit
 commit
```

The diagram shows what the box decides when all of a subscriber's blocks fill up. Note that on a deterministic pool everything depends on having a reserve.

```mermaid
%%{init: {"theme": "base", "themeVariables": {"fontSize": "15px", "primaryColor": "#FFFFFF", "primaryBorderColor": "#B9C8BE", "primaryTextColor": "#14211A", "lineColor": "#6F8277", "edgeLabelBackground": "#FFFFFF", "clusterBkg": "#F5F8F6", "clusterBorder": "#D5E0D8", "actorBkg": "#FFFFFF", "actorBorder": "#B9C8BE", "noteBkgColor": "#FFF6DF", "noteBorderColor": "#E5B84A", "signalColor": "#4F6157", "signalTextColor": "#14211A", "sequenceNumberColor": "#FFFFFF"}, "flowchart": {"curve": "basis", "padding": 14, "nodeSpacing": 36, "rankSpacing": 70}}}%%
flowchart TD
    A(["<b>Prisma</b><br/><small>subscriber's blocks<br/>all full</small>"])
    B{"Pool mode?"}
    R{"Has reserve?"}
    C{"Still below<br/>max-blocks?"}
    E{"Free block<br/>in the pool or the reserve?"}
    G["Extends<br/><small>logs natEvent 16</small>"]
    D["Drops<br/><small>natEvent 12</small>"]
    A -- "checks" --> B
    B -- "dynamic" --> C
    B -- "deterministic" --> R
    R -- "yes" --> C
    R -- "no: there is no spare block" --> D
    C -- "yes" --> E
    C -- "no: the ceiling is the ceiling" --> D
    E -- "yes" --> G
    E -- "no" --> D
    classDef prisma fill:#2FB52F,stroke:#1E8F1E,color:#FFFFFF
    classDef ext fill:#FFF6DF,stroke:#E5B84A,color:#3A2A05
    class A prisma
```

The **ceiling** matters as much as the extension. Without it, an infected host consumes the pool every other subscriber needs, and you trade a customer complaint for an outage.

## The extension record

Every extension is logged as `natEvent 16`, and its release as `natEvent 17`. An extension cannot be derived from anything, neither from the formula nor from the first block. So a block the log does not record cannot be attributed to anyone.

# The reserve of a deterministic pool

On a deterministic pool, the formula assigns **all** blocks to someone. A block handed out as an extension without a reserve would be a block the formula gives to someone else. Handing it out would break that person's mapping, with no error anywhere.

`reserve <n>` solves this: it takes `n` blocks from **each** public address of the formula and keeps them for extensions.


:::warning
**Turning on or changing the reserve is a capacity change.** The formula ends up with fewer blocks per address, the pool is rebuilt and **all its sessions drop**. That is why a plain `commit` refuses, and you must ask for it by name with `commit remap`. Do it in a maintenance window.

:::


1. Check the impact first. How many subscribers lose their block or move depends on the pool policy, and `commit check` gives you the exact count.
2. Configure the reserve and the ceiling, and confirm with `commit remap`:

   ```
   configure
    nat
     cgnat
      pool residencial
       reserve 1
       max-blocks 2
       exit
      exit
     exit
    commit remap
   ```
3. Check the math in `show cgnat pool`: how many blocks per address the formula still uses and how many were set aside.


:::info
**The reserve block does not come from the formula, so it has to go to the log.** On a deterministic pool with a reserve, each extension block is exported as `natEvent 16` and released as `natEvent 17`, exactly as on a dynamic pool. It is the only thing a deterministic pool logs per subscriber. A pool with a reserve and **no export** configured gets a warning on `commit check` and on `commit`: without the record, nobody can say whose a port from that reserve was.

:::

## Small reserve and exhausted reserve

* A reserve **smaller than the number of dataplane workers** is accepted, with a warning. The workers left without a reserved block cannot extend their subscribers.
* An **exhausted reserve** is counted separately in `show cgnat blocks`, apart from the subscriber who hit `max-blocks`. The first calls for a bigger reserve; the second, a higher ceiling.

# How to know it worked

* `show cgnat pool` shows the blocks kept in the reserve.
* `show cgnat subscriber <ip>` shows the extension block marked as such, for someone who filled the first one.
* The log collector receives `natEvent 16` on each extension.

# Next step

[Start small and grow only those who need it](/s/wiki-en/doc/start-small-and-grow-only-those-who-need-it-N3YfZ69rOe)
