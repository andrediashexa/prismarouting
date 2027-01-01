# Filtering and paging the output of a show

This page shows how to filter the output of any `show` with the vertical bar, and how to move through output larger than the screen. Use it to find a line in a large configuration or to read a single block.


:::info
**In short:** after `|` come filters such as `include`, `exclude`, `section`, `count`, `first`, `last` and `no-more`, and they can be chained. Output larger than the screen stops at `--More--`. The filter runs over the already-masked text: passwords stay hidden.

:::

# Examples

```
show running-config | section interface
show running-config | include timeout | count
show log | exclude vty | last 20
```

* The first shows only the interface blocks.
* The second counts how many lines have `timeout`.
* The third removes the lines with `vty` and shows the last 20 that remain.

# The filters

| Filter | What it does |
|--------|--------------|
| `include <text>` | Keeps the lines that contain the text |
| `match <text>` | The same as `include`, for those who type it that way |
| `exclude <text>` | Discards the lines that contain the text |
| `section <text>` | Keeps the block the matched line opens, up to the next line that starts at column 0 |
| `count` | How many lines, instead of the lines |
| `first <n>` | The first n lines |
| `last <n>` | The last n lines |
| `no-more` | Everything at once, without stopping at `--More--` |

## How the argument is read

* The argument may have spaces: `include mode deterministic` searches for those two words together.
* A pair of quotes **around the whole argument** is removed before the search: `section "interface Gi"` searches for `interface Gi`. That is how a pipe is written in any shell, and no one would type it differently.
* A quote in the middle of the text remains a character to search for.

## `section` and the shape of the configuration

`section` serves the shape of this configuration: a block is a line at column 0 plus everything indented under it. It is how you ask for the configuration of one interface, or one pool, without reading the whole box.

## What is refused

* A filter the box does not know is **refused**, with the list of what exists, and not ignored. Ignoring it would answer the question no one asked, with nothing on screen saying that is what happened.
* `first` and `last` without a number, or with something that is not a number, are also refused (`needs a number, not 'x'`).


:::info
**The filter runs over the text the command has already produced, after the redactions.** That is what makes `show running-config | include password` safe: what the filter sees is `<set, not shown>`, the same line you would see with no filter at all. No filter reaches the value behind it.

The vertical bar is only a filter after a `show`. In a configuration statement, it is a regular expression or description character (an AS-path list is full of them), and treating it as a filter would silently cut a policy short.

:::

# Output larger than the screen: `--More--`

In an interactive session, a `show` whose output exceeds the screen height stops at `--More--`, with the line `--More-- (space: next page, enter: next line, q: stop)`.

| Key | What it does |
|-----|--------------|
| space (or any other key) | The next screen |
| Enter | The next line |
| `q` or Ctrl-C | Stops here; the rest is not shown and the session continues |

* Paging is automatic. There is no `| more` filter to request it, and typing it is refused like any filter the box does not know.
* `| no-more` turns paging off for one command: `show running-config | no-more`.
* Filters still apply, and paging applies to what is left of them. So `show running-config | include interface` only stops if the filtered result does not fit.

**Does not page:** `prismash -c`, `ssh <account>@<box> "<command>"` and any output that does not go to a terminal. A script never sits waiting for a key.

**Why a pager of its own.** The pager is the VTY's own, and not the system's `more` or `less`. Both have a shortcut to open a shell (`!command`), and handing the output to one of them would give a shell to a read-only account, which is precisely what the box does not give.

# See also

* [show commands](/s/wiki-en/doc/show-commands-3WvebaLZkm) — the overview and the roadmap
