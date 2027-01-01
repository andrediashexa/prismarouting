# policy-options: refusals at commit

Some refusals only show up at `commit`, when the box looks at the whole configuration together. This page lists each one and its message. In all of them, nothing is applied.


:::info
**In short:** `commit` checks that everything the terms refer to exists, that the policies do not call each other in a loop and that routing accepted the translation. If routing refuses any line, the commit is undone and the box goes back to the previous state.

:::

# An example

A term that refers to a list not yet created is accepted at the prompt (you can write the term before the list). At `commit`, the box answers:

`policy-statement <policy> term <term>: no prefix-list <list>`

Create the list in `policy-options` and run `commit` again.

# The refusals

| At `commit`, when there is | The box says |
|--------------------------|--------------|
| A term that refers to a `prefix-list`, `community`, `large-community`, `extended-community`, `as-path` or policy that does not exist | `policy-statement <policy> term <term>: no prefix-list <list>` (or whatever the type is); nothing is applied |
| `set next-hop discard` in the `import` of a directly connected eBGP neighbor without `disable-connected-check` | `set next-hop discard is not resolved on a single-hop eBGP neighbor: add 'neighbor <neighbor> disable-connected-check', or the route is never installed and its traffic is forwarded` |
| Policies that call each other in a loop with `from policy` | `policy-statement <policy>: from policy reaches itself again` |
| A `then reject` term with `from policy X`, when X has a term with `from policy` that is not `then accept` | `policy-statement <policy> term <term>: then reject with from policy X, and ...` |
| A term with more than 10 combinations | `more than 10 combinations of neighbor, origin, local-preference, next-hop, validation-state and source-vrf; split it into terms` |
| Two things the translator would give the same name in FRR (see below) | `policy-statement <policy>: <one> and <other> compile to the same FRR route-map <name>; FRR keeps one object per name, so rename one of them` (or whatever the list is) |
| A line the policy was translated into that the daemon applying it refused, even though the syntax passed | `FRR refused <n> line(s) the routing policy compiled to`, with the policy, the term and the line; the commit is undone and the box goes back to the previous state |

**Names that collide in FRR.** FRR is the routing software inside the box, and it keeps one object per name. Examples of collisions:

* a policy named `X-SUB` or `X-NOT` next to the map that `from policy X` calls;
* a term `1-Ta` of policy `X` next to term `a` of policy `X-T1`;
* a deleted community with the same name as a term's list.

The way out is to rename one of the two.

# See also

* [policy-options: what is refused](/s/wiki-en/doc/policy-options-what-is-refused-IWzudrUL28) — the page that brings this subject together
* [commit, rollback and save](/s/wiki-en/doc/commit-rollback-and-save-HVsz5GElE1) — how commit applies and undoes
