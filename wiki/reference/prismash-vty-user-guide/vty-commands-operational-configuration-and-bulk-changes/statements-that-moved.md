# Statements that moved

Some statements moved within the hierarchy, so that they sit where the operator looks for them. This page says where each one went and what happens to the old form, typed or in a saved file.


:::warning
**The single-line CGNAT form (**`**nat cgnat pool ...**`**,** `**cgnat ...**`**) is refused, typed or read from a saved file.** After upgrading, run `save` before restarting.

:::

# Where each one went

| Before | Now |
|--------|-----|
| CGNAT on a single line | the `nat` > `cgnat` levels, which you enter (`nat`, `cgnat`, `pool residencial`) |
| static routes | a block under `router`: `router static`, with `<prefix> next-hop <next-hop>` inside |
| the dataplane card | `system` > `dataplane` |
| an interface's CGNAT side | in its block: `cgnat inside` or `cgnat outside` |
| NAT64 pool | `nat` > `nat64`, beside `cgnat` |
| `mode dynamic` | `mode bpa` |
| `radius` inside `pppoe` | `aaa` > `radius` |

# What happens to the old form

| Old form | Typed | In a saved file |
|----------|-------|-----------------|
| `nat cgnat pool ...`, `cgnat ...` on one line | refused | refused         |
| `dataplane interface` at the top | refused, saying where it went | still read; the next `save` rewrites it |
| `route ...` inside `router static` | removed: the only form is `<prefix> next-hop ...` | the file is refused **in full** |
| NAT64 pool inside `cgnat` | refused, with no automatic move | refused, with no automatic move |
| `mode dynamic` | refused, with the new word | read and written back with `mode bpa` |
| `radius` inside `pppoe` | refused, saying where it went | read and written back in the new form |

Two old forms still work:

* `interface <name> inside` inside `cgnat` is still accepted, with a note saying it will appear in the interface block.
* `ip route ...` at the top still goes to routing.

# See also

* [Configuration mode commands](/s/wiki-en/doc/configuration-mode-commands-9jkxHOzrYa)
* [Commit, rollback and save](/s/wiki-en/doc/commit-rollback-and-save-HVsz5GElE1)
