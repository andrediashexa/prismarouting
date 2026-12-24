# IPFIX logging and audit trail

Two different things with the same goal — being able to answer *"who was using this public IP, on this port, at this instant?"* — and that apply to different modes.

```mermaid
flowchart TD
    P["Question: who was using<br/>this IP:port on that date?"] --> M{"Pool mode"}
    M -->|deterministic| A["arithmetic answers<br/>+<br/>show cgnat history proves<br/>which config was in effect"]
    M -->|bpa| B["the IPFIX or syslog records<br/>on the collector answer"]
```


:::info
**The box does not keep connection records: it exports them, and whoever keeps the year of retention is your collector.** The box's log volume holds only two things: the configuration trail and the exporter spill, the records that a collector that is down has not yet received. Each transport's spill stops at a ceiling taken from the size of that volume — on the default 30 GB, about 267 days of IPFIX over TCP at 200 thousand subscribers — or at 256 MB when the spill is not on a volume of its own: that ceiling is what says how long the box can keep exporting to an unreachable collector, and nothing there is history.

:::

# Deterministic mode: the configuration **is** the log

There are no per-subscriber allocation events, so there is nothing to export. The evidence offered to an authority is:

> the algorithm, plus the configuration that was in effect at that instant

That only holds as long as it is known **which** configuration was in effect. That is what the **configuration trail** exists for.

**One exception: the** `**reserve**`**.** A deterministic pool with `reserve` keeps blocks outside the formula to hand to whoever fills their own block. These are precisely the blocks the formula does **not** produce, so each one goes out as `natEvent 16` when handed out and `natEvent 17` when it comes back, just like a block of a BPA pool — and such a pool needs export turned on like a BPA pool.

## The configuration trail

Properties that are not accidental:

* **Append-only** — nothing is rewritten.
* `**fsync**` **on every entry** — survives a power loss.
* **Carries the whole definition, not a diff** — rebuilding the state on a date by adding up diffs from the beginning is fragile; keeping the complete state is not.
* **Records the operator who made the change**, captured at the instant the change is applied.
* **Not only the pool definition**: every forward added or removed, and every interface attached to or detached from CGNAT, with the side (`inside` or `outside`) on the line. Pools say *how* to translate and interfaces say *where*; a trail that omitted the second would describe a mapping that might not even have been in effect.
* **Each entry ends with a sequence number and a SHA-256 digest**, which is what makes it possible to prove it was not edited (further below).

Each entry names who made the change in one of these formats:

| On the line | What it means |
|-------------|---------------|
| `by marina uid 1001 via api` | the VTY knew the account name and the uid it was acting with |
| `by marina uid 0 via api` | marina, **acting as root** — which neither field says on its own |
| `by uid 1001 via api` | the system could not name the account; the number is what is known |
| `by unattributed via cli` | typed directly into the dataplane, where there is no session to ask |
| `by unattributed via api` | an API client that sent no identity at all |

An entry that cannot be attributed to someone **says so**, with the word `unattributed`. Omitting the field would be indistinguishable from an entry for which no one was responsible — and a request with no name and no uid is recorded as unattributed, never credited to root.


:::info
**What attribution is, and what it is not.** It is the record of which operator did what among the people who already have access to the box — which is what an audit trail is. It is not evidence against those who have access: the client declares its own identity, and whoever reaches the API can already reconfigure the box.

:::

```
show cgnat history
```

In the trail, a BPA pool appears as `mode dynamic`, the word from before 0.151.0: an entry is never reworded, and new ones use the same word as the old ones.

The rest of logging has its own page:

| Page | What it covers |
|------|----------------|
| [BPA mode: IPFIX per block, the subscriber's name and syslog](/s/wiki/doc/bpa-mode-ipfix-per-block-the-subscribers-name-and-syslog-Qe0v44PrjI) | per-block IPFIX, the subscriber in the record, and syslog |
| [The record format, failures and verifying the trail](/s/wiki/doc/the-record-format-failures-and-verifying-the-trail-NNPUdrWscP) | the RFC 8158 format, failures and verification |

# See also

* [show commands](/s/wiki-en/doc/show-commands-3WvebaLZkm) — how to read `show cgnat translation` and what it proves
* [Day-to-day recipes](/s/wiki-en/doc/day-to-day-recipes-KCc5cOuBip) — the runbook for answering a court order
* [Port forwarding](/s/wiki-en/doc/port-forwarding-uB5xjjtTNS) — the block pinned by a forward, and why it is an allocation
* [Taking the box to a new version](/s/wiki-en/doc/taking-the-box-to-a-new-version-spJOdnrvOD) — what the log volume keeps, and what a reinstallation wipes
* [Sending the box's event log to the NOC's syslog](/s/wiki-en/doc/sending-the-boxs-event-log-to-the-nocs-syslog-ZSBceClGhA) — the box's own event log (commits, links, logins) is a different stream
