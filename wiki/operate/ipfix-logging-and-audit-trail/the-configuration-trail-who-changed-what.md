# The configuration trail: who changed what

This page explains the **configuration trail**: the record, inside the box, of every pool definition and every change, with who made it. It is what backs up the answer of a deterministic pool.


:::info
**In short:** the trail only grows, writes to disk on every entry, keeps the whole definition (not a diff) and names the operator. Read it with `show cgnat history`. Whoever could not be identified shows up as `unattributed`.

:::

# What the trail guarantees

Properties that are not accidental:

* **Append-only:** nothing is rewritten.
* `**fsync**` **on every entry:** each entry is forced to disk right away, so it survives a power loss.
* **Carries the whole definition, not a diff.** Rebuilding the state on a date by adding up diffs from the beginning is fragile; keeping the complete state is not.
* **Records the operator who made the change**, captured at the instant the change is applied.
* **Not only the pool definition:** every forward added or removed, and every interface attached to or detached from the CGNAT, with the side (`inside` or `outside`) on the line. Pools say *how* to translate and interfaces say *where*; a trail that omitted the second would describe a mapping that might not even have been in effect.
* **Each entry ends with a sequence number and a SHA-256 digest**, which is what makes it possible to prove it was not edited (see [Verifying that the trail was not tampered with](/s/wiki-en/doc/verifying-that-the-trail-was-not-tampered-with-O2ujPURWTw)).

# How the trail names the operator

Each entry names who made the change in one of these formats:

| On the line | What it means |
|-------------|---------------|
| `by marina uid 1001 via api` | the VTY knew the account name and the uid it was acting with |
| `by marina uid 0 via api` | marina, **acting as root**, which neither field says on its own |
| `by uid 1001 via api` | the system could not name the account; the number is what is known |
| `by unattributed via cli` | typed directly into the dataplane, where there is no session to ask |
| `by unattributed via api` | an API client that sent no identity at all |

An entry that cannot be attributed to someone **says so**, with the word `unattributed`. Omitting the field would be indistinguishable from an entry for which no one was responsible. A request with no name and no uid is recorded as unattributed, never credited to root.


:::info
**What attribution is, and what it is not.** It is the record of which operator did what among the people who already have access to the box, which is what an audit trail is. It is not evidence against those who have access: the client declares its own identity, and whoever reaches the API can already reconfigure the box.

:::

# Reading the trail

```
show cgnat history
```

In the trail, a BPA pool appears as `mode dynamic`, the word from before 0.151.0. An entry is never reworded, and new ones use the same word as the old ones.

# See also

* [IPFIX logging and audit trail](/s/wiki-en/doc/ipfix-logging-and-audit-trail-mrQPyuvc8g) — the overview
* [Verifying that the trail was not tampered with](/s/wiki-en/doc/verifying-that-the-trail-was-not-tampered-with-O2ujPURWTw)
