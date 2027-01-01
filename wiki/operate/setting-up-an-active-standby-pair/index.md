# Setting up an active/standby pair

This page shows how to have two Prisma Routing boxes hold the same service address, one active and one standby, and how to prove the switchover works before you need it. It is for whoever already has both boxes installed and forwarding. The why behind each choice is in [High availability](/s/wiki-en/doc/high-availability-cMUVBBTFgL).


:::info
**The pair preserves the address, not the connection.** There is no session synchronization: connections in progress drop at the switchover, as with any NAT.

* In a **deterministic** pool, the subscriber comes back on the **same public address and the same port block**, because the block is a formula of the configuration.
* In a **BPA** pool (dynamic allocation), the box that takes over does not know which blocks the other had handed out: the subscriber gets **a new block**, allocated and logged by the box that took over.

:::

# How the pair works

The two boxes use **VRRP**, a protocol in which two routers share a "virtual" gateway address. The one with the highest priority is the **master** and answers for that address; the other stays on standby (**backup**), listening to the advertisements. If the advertisements stop, the backup takes over the address.

In the drawing, notice that the subscribers and the upstream never change gateway: what changes is the box answering for it.

```mermaid
%%{init: {"theme": "base", "themeVariables": {"fontSize": "15px", "primaryColor": "#FFFFFF", "primaryBorderColor": "#B9C8BE", "primaryTextColor": "#14211A", "lineColor": "#6F8277", "edgeLabelBackground": "#FFFFFF", "clusterBkg": "#F5F8F6", "clusterBorder": "#D5E0D8", "actorBkg": "#FFFFFF", "actorBorder": "#B9C8BE", "noteBkgColor": "#FFF6DF", "noteBorderColor": "#E5B84A", "signalColor": "#4F6157", "signalTextColor": "#14211A", "sequenceNumberColor": "#FFFFFF"}, "flowchart": {"curve": "basis", "padding": 14, "nodeSpacing": 36, "rankSpacing": 70}}}%%
flowchart LR
    S["Subscribers<br/><small>gateway 100.64.3.254</small>"]
    subgraph par["Active/standby pair"]
        A(["<b>Box A</b><br/><small>priority 200, master</small>"])
        B(["<b>Box B</b><br/><small>priority 100, backup</small>"])
    end
    U["Upstream<br/><small>points at 198.51.100.1</small>"]
    S -- "uses the virtual address" --> A
    S -. "if A fails, the same<br/>address moves to B" .-> B
    A -- "translated traffic" --> U
    B -. "takes over in about<br/>3.5 s" .-> U
    A <-. "VRRP advertisements<br/>every second" .-> B
    classDef prisma fill:#2FB52F,stroke:#1E8F1E,color:#FFFFFF
    classDef ext fill:#FFF6DF,stroke:#E5B84A,color:#3A2A05
    class A,B prisma
```

# The names in the examples

* Box **A** is the one that should hold the service; box **B** is the backup.
* `enp1s0` is the inside port (subscribers) and `enp2s0` the outside port (upstream). Replace them with your boxes' names.

The port names do not need to be the same on both: the pair is matched by the virtual router number and the address, never by the interface name.

# Roadmap

| Steps | Page | What it answers |
|-------|------|-----------------|
| 1 and 2 | [Pair: identical pools and VRRP on both ports](/s/wiki-en/doc/pair-identical-pools-and-vrrp-on-both-ports-GtSTMjuF2B) | What has to be the same on both boxes, and each one's `vrrp` lines |
| 3 and 4 | [Pair: commit, save and the peer.conf copy](/s/wiki-en/doc/pair-commit-save-and-the-peerconf-copy-Y6y4jcBgH9) | What `commit check` refuses, and how one box gets to know the other |
| 5 to 7 | [Pair: checking the pair](/s/wiki-en/doc/pair-checking-the-pair-PELMqj2zk5) | `show cgnat ha`, `show interface` and the boot self-test |
| 8 and 9 | [Pair: changing pools and going back to the master](/s/wiki-en/doc/pair-changing-pools-and-going-back-to-the-master-hU0dls29y8) | `commit diverge` when expanding, and `preempt` |
| 10    | [Pair: testing the switchover](/s/wiki-en/doc/pair-testing-the-switchover-TLVaGJQSMl) | The maintenance-window test that proves the pair before you need it |

# How to know it worked

On both boxes:

```
show cgnat ha
```


:::success
One box with `master, holding the address` and the other with `backup` on each virtual router; in the pair section, `every virtual router this box carries has one on the peer with the same id, the same address and a different priority`; at the end, `the two boxes map every subscriber to the same public address and the same port block`; and the date in `copied` later than the other box's last change. On the boot console, the line `[ ok ] every virtual router the saved configuration names is on the dataplane`.

:::
