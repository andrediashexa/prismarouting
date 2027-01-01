# Recipe: filtering the output of a show

On a box with twenty pools and BGP policy, `show running-config` takes several screens. This recipe shows how to find the line you care about: any `show` accepts a filter after a vertical bar.

# Examples

```
show running-config | section interface         the block of each interface
show running-config | include mode bpa      only the lines with this text
show running-config | exclude description       everything except the lines with this text
show running-config | include timeout | count   how many lines match
show cgnat top | first 10                       the first ten lines
show log | last 40                              the 40 newest events
```

# The filters

| Filter | What it does |
|--------|--------------|
| `include <text>` (or `match`) | keeps the lines that contain the text |
| `exclude <text>` | removes the lines that contain the text |
| `section <text>` | keeps the matching line and everything indented under it |
| `count` | the number of lines, instead of the lines |
| `first <n>`, `last <n>` | the first or the last `n` lines |
| `no-more` | everything at once, without stopping at `--More--` |

* Filters chain, from left to right.
* The text searched for may have spaces. A pair of quotes around the whole of it is removed before the search (`section "interface Gi"` searches for `interface Gi`).
* A filter that does not exist is refused with the list of those that do, never ignored.


:::info
**The filter does not reveal secrets.** It runs over what the command has already printed, **after** the redactions: `show running-config | include password` shows `<set, not shown>`, the same line that would appear without a filter. No filter reaches the value behind it.

:::

# The `--More--` pager

In an interactive session, every `show` longer than the screen stops at `--More--`.

| Key | What it does |
|-----|--------------|
| Space | shows the next screen |
| Enter | shows the next line |
| `q` or Ctrl-C | ends the output, not the session |

* `| no-more` turns paging off for one command.
* `prismash -c`, a command passed through `ssh` and output that does not go to a terminal never stop.
* The pager is the VTY's own, not `more` or `less`, which would let you open a shell from it.

# See also

* [show commands](/s/wiki-en/doc/show-commands-3WvebaLZkm)
