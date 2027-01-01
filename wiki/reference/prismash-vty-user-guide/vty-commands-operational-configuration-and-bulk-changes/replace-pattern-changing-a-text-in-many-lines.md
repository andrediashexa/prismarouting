# replace pattern: changing a text in many lines

This page shows how to change a value that appears in many lines (a /30 that changes, a renumbered VLAN) with a single command, instead of deleting and retyping each line. It is the Junos word for this.


:::info
**In short:** `replace pattern` replaces a regular expression across the whole candidate, or only inside the level you are at. With `| compare` at the end, it only shows the result, without storing it. Nothing reaches the equipment before `commit`.

:::

# Commented example

First, the dry run: `| compare` shows the difference and the verdict and **stores nothing**:

```
prisma# [edit] replace pattern "200\.150\.0\.16/30" with 200.150.0.20/30 | compare
--- candidate
+++ after replace
@@ -31,3 +31,3 @@
 ip prefix-list CGN-IN seq 10 permit 100.64.0.0/22 le 32
-ip prefix-list CGN-OUT seq 10 permit 200.150.0.16/30
+ip prefix-list CGN-OUT seq 10 permit 200.150.0.20/30
 !
1 substitution(s) in 1 statement(s)
it passes the checks; nothing staged ('| compare' is a dry run)
```

Without `| compare`, the result goes to the candidate. Here, inside a pool, the change applies only to the pool's lines:

```
prisma# [edit nat / cgnat / pool lab] replace pattern 4096 with 2048
1 substitution(s) in 1 statement(s)
staged in the candidate; 'show configuration compare' reviews it
```

Because the change touches **only the candidate**, `show configuration compare`, `commit check`, `commit confirmed` and `rollback` work on the result as on typed lines.

# The syntax

```
replace pattern <regex> with <replacement> [upto <n>] [| compare]
```

| Part | What it does |
|------|--------------|
| `<regex>` | the expression to look for, in Python format. A pattern with a space, or with a `\|` that is not the pipe, goes in quotes |
| `with <replacement>` | the new text; accepts `\1` to reuse a group from the pattern |
| `upto <n>` | replaces only the first `n` occurrences, in the order `show configuration` shows them |
| `\| compare` | dry run: shows the difference and the verdict, without storing anything |

The box says how many replacements it made.

# Where it applies

| Where you are | What is replaced |
|---------------|------------------|
| at the top    | the whole candidate |
| inside a level (`nat` > `cgnat`, a pool, `router bgp 65000`, an interface) | only the statements **inside** it, never the header of the level itself |

# Three rules, on the conservative side

* **A pattern never crosses a statement.** Each statement is compared on its own, without the indentation that positions it; `^` is the start of the statement. A pattern that matches the empty string (`a*`) and a replacement that breaks the statement in two are refused.
* `**!**` **does not go into the pattern:** in this VTY it starts a comment.
* **The level does not rename itself.** Inside `pool lab`, `replace` does not change the name `lab`. Renaming is done by `rename`, which follows the references.

# What is refused, and how

The result goes through the same checks as a typed line: each changed statement is checked at its level by the prompt itself (FRR included, for the routing lines), and then comes `commit check`. If something is refused, **nothing** stays in the candidate, and the refusal gives the first line that fails and why:

```
error: line 34 of the result is refused; nothing staged
    route-map UPSTREAM-OUT allow 10
    not a statement FRR accepts here; nothing staged
    FRR answered: % Unknown command: route-map UPSTREAM-OUT allow 10
    '?' lists what this level takes
```

A change that leaves a dangling reference (a pool's list renamed by hand with `replace`, for example) is refused by `commit check`, which says what was left dangling:

```
error: the result fails the commit check; nothing staged
error: pool 'lab-a': prefix-list-outside CGN-OUT does not exist
    the pool's addresses come from an 'ip prefix-list' with at least one
    permit; write it, or name another
```

`commit check` only refuses for what **this** change caused. If the candidate already failed before (a stopped daemon, a half-done pool), it is `commit` that says so.

Through the API nothing changes: `ConfigService.Edit` accepts the line as the prompt does, and `SetConfig` already receives the whole candidate.

# Next step

[rename: renaming and following the references](/s/wiki-en/doc/rename-renaming-and-following-the-references-FgoUwPJVBn)
