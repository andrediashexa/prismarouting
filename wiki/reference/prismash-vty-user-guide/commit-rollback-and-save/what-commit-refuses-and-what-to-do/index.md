# What commit refuses, and what to do

This page helps you find the `commit` refusal that is on your screen and know what to do. It is part of [commit, rollback and save](/s/wiki-en/doc/commit-rollback-and-save-HVsz5GElE1).


:::info
**In short:** almost every refusal is decided **before** the box touches anything: nothing is applied and the candidate stays as it is. Two messages are the exception — the routing ones found **after** applying. In those, the rest of the commit **is** in effect.

:::

# Why `commit` refuses

Refusing is the strongest thing this equipment does. It knows the state of the box and the change at the same time, and there are cases where applying means losing the box.

In the usual refusals **nothing is applied**: the candidate stays as it is and you stay in the session.


:::warning
**Two messages do not work this way:** `FRR accepted <n> statement(s) of this commit and did not keep them` and `the routing half of this commit reached FRR and changed nothing`. Both are found after routing has already received the configuration, and in both the rest of the commit is applied. Before leaving an error believing the box is untouched, read the message: it says which case is on your screen.

:::

The messages appear in English, because that is what the box prints. They are listed here so you can find yours.

# Find your message

| Message | Where it is explained |
|---------|-----------------------|
| `this change locks everybody out` | [Access refusals: SSH and accounts](/s/wiki-en/doc/access-refusals-ssh-and-accounts-zDdKadoCsz) |
| `this change leaves nobody able to configure the box` | [Access refusals: SSH and accounts](/s/wiki-en/doc/access-refusals-ssh-and-accounts-zDdKadoCsz) |
| `cgnat logging enable: UDP export has no collector` | [CGNAT and pool refusals](/s/wiki-en/doc/cgnat-and-pool-refusals-VNEuBay80d) |
| `pool '<name>': no prefix-inside` / `no prefix-outside` | [CGNAT and pool refusals](/s/wiki-en/doc/cgnat-and-pool-refusals-VNEuBay80d) |
| `pool '<name>' would be refused` | [CGNAT and pool refusals](/s/wiki-en/doc/cgnat-and-pool-refusals-VNEuBay80d) |
| `block-stride applies to bpa pools only, not to pool <name>` | [CGNAT and pool refusals](/s/wiki-en/doc/cgnat-and-pool-refusals-VNEuBay80d) |
| `this box has no interface <name>` and `interface <name>: this box has no such interface` | [Interface, bundle, route and dataplane refusals](/s/wiki-en/doc/interface-bundle-route-and-dataplane-refusals-JwIRVFiX8F) |
| `a bundle member this box does not have`, `a port in two bundles`, `a bundle member with config of its own` | [Interface, bundle, route and dataplane refusals](/s/wiki-en/doc/interface-bundle-route-and-dataplane-refusals-JwIRVFiX8F) |
| `this next hop is on no connected network: <next hop>` | [Interface, bundle, route and dataplane refusals](/s/wiki-en/doc/interface-bundle-route-and-dataplane-refusals-JwIRVFiX8F) |
| `cannot reach the dataplane: <reason>` | [Interface, bundle, route and dataplane refusals](/s/wiki-en/doc/interface-bundle-route-and-dataplane-refusals-JwIRVFiX8F) |
| `routing is configured and FRR is not answering` | [Routing (FRR) refusals](/s/wiki-en/doc/routing-frr-refusals-PLszGPJUXV) |
| `FRR accepted <n> statement(s) of this commit and did not keep them` | [Routing (FRR) refusals](/s/wiki-en/doc/routing-frr-refusals-PLszGPJUXV) — **partly applied** |
| `the routing half of this commit reached FRR and changed nothing` | [Routing (FRR) refusals](/s/wiki-en/doc/routing-frr-refusals-PLszGPJUXV) — **partly applied** |

# And the two that are not refusals, but explicit requests

`commit remap` and `commit cutoff` exist because they are the two worst things you can do here by accident:

* `**commit remap**`: re-mapping subscribers (changing the public address and block of those already connected).
* `**commit cutoff**`: withdrawing the advertisement of the prefix that carries your own session.

These changes **can** be made; they just cannot be made by accident. Both are described in [commit and its variants](/s/wiki-en/doc/commit-and-its-variants-pq4NdufAng).

They are different words on purpose: one moves the subscribers, the other costs the session you are typing in, and someone who acknowledged one has not been warned about the other.

# See also

* [commit, rollback and save](/s/wiki-en/doc/commit-rollback-and-save-HVsz5GElE1) — the page that groups this topic
