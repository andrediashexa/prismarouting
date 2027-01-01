# show cgnat translation: whose IP and port it was

This page shows how to find out which subscriber was behind a public IP and port, now or at a past instant. It is the command that answers a court order, and its answer says how much it is worth as evidence.


:::info
**In short:** `show cgnat translation <ip> <port>` gives the subscriber. `FORMULA` in the answer means a deterministic pool, and it holds for the past. `BPA` or `DETERMINISTIC RESERVE` with `NOW ONLY` describes only the present: the past is in the block log that went to the collector.

:::

# Example

```
show cgnat translation <public-address> <port> [at <tempo>]
```

* Without `at`, the answer is for now.
* With `at`, the answer is for a past instant, written like `show log`'s `since`: `2026-10-05T14:00`, or `2h` back from now.
* On a box with PPPoE, the answer carries below it the PPPoE session that held that inside address, now or at the instant asked.

# How to read the answer

In the diagram, notice that the word in the answer decides where the evidence of the past is.

```mermaid
%%{init: {"theme": "base", "themeVariables": {"fontSize": "15px", "primaryColor": "#FFFFFF", "primaryBorderColor": "#B9C8BE", "primaryTextColor": "#14211A", "lineColor": "#6F8277", "edgeLabelBackground": "#FFFFFF", "clusterBkg": "#F5F8F6", "clusterBorder": "#D5E0D8", "actorBkg": "#FFFFFF", "actorBorder": "#B9C8BE", "noteBkgColor": "#FFF6DF", "noteBorderColor": "#E5B84A", "signalColor": "#4F6157", "signalTextColor": "#14211A", "sequenceNumberColor": "#FFFFFF"}, "flowchart": {"curve": "basis", "padding": 14, "nodeSpacing": 36, "rankSpacing": 70}}}%%
flowchart TD
    T(["<b>show cgnat translation</b><br/><small>public IP + port</small>"])
    Q{"What does the answer carry?"}
    A["<b>FORMULA</b> · past or present<br/><small>deterministic pool: the calculation is stable<br/>and holds for a past instant</small>"]
    B["<b>BPA</b> or <b>DETERMINISTIC RESERVE</b> · NOW ONLY<br/><small>on-demand allocation:<br/>describes only the present</small>"]
    H["show cgnat history<br/><small>which configuration was in effect on the date</small>"]
    C[("IPFIX collector<br/><small>block records</small>")]
    T --> Q
    Q -- "deterministic pool" --> A
    Q -- "BPA or reserve block" --> B
    A -- "confirm with" --> H
    B -- "the past is in" --> C
    classDef prisma fill:#2FB52F,stroke:#1E8F1E,color:#FFFFFF
    classDef ext fill:#FFF6DF,stroke:#E5B84A,color:#3A2A05
    class T prisma
    class C ext
```

| The answer carries | What it means |
|--------------------|---------------|
| `FORMULA`, `past or present` | **Deterministic** pool: the subscriber is computed by a fixed calculation over the configuration. The calculation is stable, so it holds for a past instant, together with `show cgnat history` |
| `BPA` or `DETERMINISTIC RESERVE`, `NOW ONLY` | **BPA** block (allocated on demand) or a reserve block. It describes the **present**. The past is in the IPFIX records that went to the collector |

An answer for a BPA or reserve block **never** states `FORMULA`. That refusal is deliberate: treating an on-demand allocation as if it were stable arithmetic would be presenting as evidence something that does not support the claim.

## When `at` is refused

`at` only applies where the answer is the formula: a deterministic pool, outside the reserve. The formula holds for any instant.

For a BPA or reserve block, the box refuses `at` and says where the past is:

* the block log gives the inside address;
* `show pppoe history address <a> at <tempo>` gives the session.

# The configuration trail: `show cgnat history`

In deterministic mode, `show cgnat history` is the other side of the answer: which configuration was in effect on that date, and who put it there.

`show cgnat history verify` proves that this trail was not altered afterwards. It checks the hash chain and names the first entry that does not match.


:::warning
Run `show cgnat history verify` before handing over an answer to a court order, and before wiping a box's disk.

:::

# See also

* [show cgnat: the CGNAT questions](/s/wiki-en/doc/show-cgnat-the-cgnat-questions-VXBuBjY9W5) — the other `show cgnat` commands
* [IPFIX logging and audit trail](/s/wiki-en/doc/ipfix-logging-and-audit-trail-mrQPyuvc8g) — what answers for the past
* [Show commands](/s/wiki-en/doc/show-commands-3WvebaLZkm) — the overview and the map of pages
