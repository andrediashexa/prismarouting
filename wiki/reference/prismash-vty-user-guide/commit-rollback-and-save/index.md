# commit, rollback and save

This page explains how a change takes effect on the box: you edit a draft, check it, apply it and write it to disk. It is for everyone who configures through the VTY.


:::info
**In short:** nothing you type reaches the equipment before `commit`. `commit` makes it take effect now; `save` makes it keep taking effect after a reboot. These are two steps, and forgetting the second is the most common mistake.

:::

# The model: candidate, in effect and saved

The model is Juniper's. You edit a **candidate configuration** (a draft), review it, and only then apply it.

Notice in the drawing that `commit` and `save` are different arrows: one changes what is in effect now, the other what is on disk.

```mermaid
%%{init: {"theme": "base", "themeVariables": {"fontSize": "15px", "primaryColor": "#FFFFFF", "primaryBorderColor": "#B9C8BE", "primaryTextColor": "#14211A", "lineColor": "#6F8277", "edgeLabelBackground": "#FFFFFF", "clusterBkg": "#F5F8F6", "clusterBorder": "#D5E0D8", "actorBkg": "#FFFFFF", "actorBorder": "#B9C8BE", "noteBkgColor": "#FFF6DF", "noteBorderColor": "#E5B84A", "signalColor": "#4F6157", "signalTextColor": "#14211A", "sequenceNumberColor": "#FFFFFF"}, "flowchart": {"curve": "basis", "padding": 14, "nodeSpacing": 36, "rankSpacing": 70}}}%%
flowchart LR
    E["You type<br/><small>in configure mode</small>"]
    C["Candidate<br/><small>draft, not in effect yet</small>"]
    R(["<b>In effect</b><br/><small>what the box does now</small>"])
    D[("Saved file<br/><small>prisma-routing.conf</small>")]
    V["Previous configuration<br/><small>takes effect again</small>"]
    E -- "each line goes<br/>into the draft" --> C
    C -- "commit:<br/>takes effect" --> R
    R -- "save:<br/>writes to disk" --> D
    R -- "rollback N: a revision<br/>becomes the draft again" --> C
    R -. "commit confirmed<br/>not confirmed" .-> V
    classDef prisma fill:#2FB52F,stroke:#1E8F1E,color:#FFFFFF
    class R prisma
```

# Complete example

The end of the example in [Pool: removing a setting and the complete example](/s/wiki-en/doc/pool-removing-a-setting-and-the-complete-example-EhhdJGhwav), after typing the pool lines inside `configure`:

```
 show configuration compare
 commit check
 commit comment "pool residencial inicial"
 exit
save
```


1. Up to here, the typed lines changed only the candidate. Nothing has changed on the box yet.
2. `show configuration compare` shows only what will change compared to what is in effect.
3. `commit check` validates without touching the equipment.
4. `commit comment` applies — the change takes effect — and leaves a note on the revision.
5. `exit` returns to operational mode.
6. `save` writes to disk, so it survives a reboot.

# Checking before applying

| Command | What it shows |
|---------|---------------|
| `show configuration` | the whole candidate |
| `show configuration compare` | only what changes compared to what is in effect |
| `commit check` | validates without touching the equipment |

* `show configuration compare` answers `no differences` when the candidate is the same as what is in effect. It is the way to know, before leaving, whether there is anything left to apply.
* Who would be re-mapped comes out of `commit check` and, with the same numbers, out of the refusal of the plain `commit` that asks for `commit remap`.
* A change across many lines can be seen before it enters the candidate: `replace pattern <regex> with <replacement> | compare` shows the difference and says whether the result would pass, without storing anything.
* `replace pattern` and `rename` change only the candidate. So everything on this page — `show configuration compare`, `commit check`, `commit confirmed`, `rollback 0` — applies to the result just as it does to typed lines. Both are in [prismash VTY — user guide](/s/wiki-en/doc/prismash-vty-user-guide-9xi8OdzKV3).

# Leaving without applying

`exit` at the top of configuration mode returns to operational mode and **discards** the candidate. If it had anything that was not applied, the box warns you on the way out — and what was discarded does not come back:

```
warning: uncommitted changes were discarded (use 'commit' to apply them)
```

After a `commit` that applied everything, this warning does not appear.

# Pages on this topic

| Page | What it answers |
|------|-----------------|
| [commit and its variants](/s/wiki-en/doc/commit-and-its-variants-pq4NdufAng) | The forms of `commit` (`check`, `confirmed`, `remap`, `at`...) and what each one does |
| [What commit refuses, and what to do](/s/wiki-en/doc/what-commit-refuses-and-what-to-do-2MvPweAfAP) | Each `commit` refusal and the way out of it |
| [rollback: going back to a previous configuration](/s/wiki-en/doc/rollback-going-back-to-a-previous-configuration-Rk4kpUIhkr) | How to load an old revision and apply it |
| [save: writing so it survives a reboot](/s/wiki-en/doc/save-writing-so-it-survives-a-reboot-YyaLSkU29j) | What `save` writes, where, and the care needed with `commit confirmed` |
| [What happens at boot](/s/wiki-en/doc/what-happens-at-boot-oafwyRi1X7) | How the box loads the saved file and what it refuses or tolerates |

# See also

* [Pool configuration](/s/wiki-en/doc/pool-configuration-wkJ1DcmG2Y) — which changes require `commit remap`
* [Operations and troubleshooting](/s/wiki-en/doc/operations-and-troubleshooting-kql3GmIqmX) — the boot order that applies what was saved
