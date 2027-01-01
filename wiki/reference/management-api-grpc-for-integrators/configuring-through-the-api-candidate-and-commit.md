# Configuring through the API: candidate and commit

This page shows how a client changes the box's configuration through the API, with the same rules as the prompt's `commit`.


:::info
**In short:** the configuration **travels as the VTY's text**. The client opens a **candidate** (a working copy, like `configure`), edits it with the lines an operator would type, validates and commits. The operations and the reads are what is typed.

:::

# How the configuration travels

A candidate is edited with the lines an operator types, at a path in the hierarchy (for example `nat` > `cgnat` > `pool P` and the line `block-size 256`). It is read back as the text `show running-config` prints.

| Call | What the VTY does |
|------|-------------------|
| `OpenCandidate` | `configure` (or from a revision) |
| `Edit` | The lines, typed at the given path |
| `ShowCandidate`, `Compare` | The candidate's text; `show configuration compare` |
| `Check` | `commit check`. Finding a problem is not an error: answering that is its job |
| `Commit` | `commit`, with optional `confirmed <minutes>` and `comment <text>`, and the acknowledgement of the warnings the VTY requires confirming |
| `Confirm` | The `commit` inside the `commit confirmed` window |
| `GetPendingConfirm` | The confirmation window the box holds: deadline, who and why |
| `Rollback`, `ListRevisions`, `GetRunning` | `rollback <n>` into the candidate; the revisions; the configuration in effect |
| `Save` | `save`: what the box loads at the next boot |
| `GetConfig`, `SetConfig`, `DeleteConfig` | The configuration as fields (interfaces, pools, record export, static routes, BGP, OSPF, IS-IS, BFD, system, accounts, PPPoE...). A write becomes the VTY's lines in the candidate and returns which they were |
| `GetSchema` | The whole grammar, as the prompt's `?` knows it, versioned by the box's release and a digest |
| `ValidateLines` | Lines checked by the VTY in a throwaway candidate: each accepted or refused with the reason. Nothing is applied |
| `ListCandidates`, `CloseCandidate` | The account's open candidates, with their expiry; closing one |

# The rules the client must respect

* **A candidate is a session.** It lives in a process of the account, like a `configure` in the VTY, until it is closed or goes **30 minutes** unused. After that the call returns `NOT_FOUND` with the reason "expired", and the client opens another. The deadline comes in the replies (`idle_seconds`, `expires_at`): read it, do not assume it.
* **The commit overrides nobody.** If the running configuration changed after the candidate was opened (another client, an operator at the prompt), the commit is refused with the difference and the current revision. The client opens a new candidate and applies its lines again.
* `**commit**` **applies;** `**save**` **writes for the boot**, as at the prompt. `Reboot` and `Shutdown` are refused while something is unsaved or inside a `commit confirmed` window, unless the client forces them.
* **A partial write names its fields.** In a `SetConfig`, `fields` says what to change. Empty means **all**, so an object sent half-filled erases what was not sent. Name the fields.
* **Secrets are never read.** Passwords, keys, SNMP communities and RADIUS secrets come back only as "set or not". The lines returned mask the value, as `show running-config` does.


:::warning
In a `SetConfig` with empty `fields`, everything you did not send is erased. Always name the fields you want to change.

:::

# When the box refuses

A refusal is a gRPC status:

| Status | When |
|--------|------|
| `INVALID_ARGUMENT` | A line the VTY refuses |
| `FAILED_PRECONDITION` | A refused commit or a base that moved |
| `PERMISSION_DENIED` | An account without the role |
| `NOT_FOUND` | A candidate that does not exist |
| `UNAVAILABLE` | The box cannot answer |
| `UNAUTHENTICATED` | A certificate whose CN is no account on the box, or is root without `api permit-root yes` |

The refusal carries, in the trailing metadata `prisma-diagnostics-bin`, the VTY's explanation and a **reason code** the client can act on: stale base, permission, candidate expired, size limit, one of the warnings that need acknowledging, grammar, validation, apply failed. The VTY's sentence stays the message for the person.

# Next step

* [Limits and compatibility of the contract](/s/wiki-en/doc/limits-and-compatibility-of-the-contract-rgLYEpCcrU)
