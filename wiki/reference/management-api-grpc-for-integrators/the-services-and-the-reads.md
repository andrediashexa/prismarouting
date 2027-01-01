# The services and the reads

This page lists the API services and what each read delivers: box state, `Show` as text, telemetry and the routing table.


:::info
**In short:** each typed read uses the same reader as the matching `show`, and most also carry the screen as text. For an NMS, prefer the typed call: a screen's text may change from one release to the next, the fields do not.

:::

# The services

| Service | What it reaches |
|---------|-----------------|
| `ConfigService` | The configuration: candidate, editing, comparison, validation, commit, confirmation, rollback, save; the configuration read and written as fields; the VTY's whole grammar |
| `OperationalService` | The typed reads behind the `show`s, any `show` as text, the `clear`s, the box's event record, `ping`, `traceroute` and `mtr` as a stream |
| `TelemetryService` | The stream of counters and events, 24 hours of history, and the CGNAT records live |
| `RouteService` | The routing table, as fields and paged, and the summary per VRF and protocol |
| `SessionService` | Who the client is to the box |
| `SystemService` | Reboot, shut down, restart the dataplane, upgrade |
| `grpc.health.v1.Health` | gRPC's standard health check |

The configuration (`ConfigService`) has its own page: [Configuring through the API: candidate and commit](/s/wiki-en/doc/configuring-through-the-api-candidate-and-commit-VXFFwCBcpY).

# Operational reads

Each typed read uses the same reader as the matching `show`. Most also carry, in a `text` field, the screen exactly as the terminal shows it. It is the same reading, so the fields and the screen do not disagree.

| What is read | Example calls |
|--------------|---------------|
| The box      | `GetVersion`, `GetSystem` (memory, each worker's load, CPUs, why the dataplane and the routing last started), `GetHardware`, `GetTuningAdvice` |
| Interfaces   | `ListInterfaces`, `ListBundles`, `ListTransceivers` (temperature, optical power and the module's thresholds) |
| CGNAT        | `ListPools`, `GetSubscriber`, `LookupTranslation` (who was behind a public address and port), `ListTop`, `GetDrops`, `ListBlocks`, `GetCgnatMemory`, `GetLogging` |
| Routing      | `ListBgpNeighbors`, `ListOspfNeighbors`, `ListIsisAdjacencies`, `ListBfdSessions`, `ListVrrp`, `ListPolicies`, `TestPolicy` |
| PPPoE        | `ListPppoeSessions`, `GetPppoeSession`, `GetPppoeSummary`, `ListPppoeHistory` |
| The event record | `ListEvents` (`show log`, with the same filters) and `WatchEvents`, live |
| Actions      | `Clear` (counters, a subscriber's sessions, BGP, OSPF, IS-IS, PPPoE); `Ping`, `Traceroute`, `Mtr`, line by line while they run |

## `Show`, the passthrough

Any `show`, `ping`, `traceroute` or `mtr`, with the `| include`, `| exclude` and `| count` filters, comes back as text.

* It is read only: a command that does not start with one of those words is refused with `INVALID_ARGUMENT`.
* `monitor` does not pass: it redraws a terminal, and a call has no terminal. The API's live view is the telemetry.
* For an NMS, prefer the typed call where there is one: a screen's text may change from one release to the next, the fields do not.

# Telemetry

| Call | What it delivers |
|------|------------------|
| `Subscribe` | A stream, until the client cancels: the interfaces' counters at the interval asked, the CGNAT totals and an event at each commit, with the revision it left and the comment (so the client knows which commits were its own) |
| `GetHistory` | The counters the server sampled, one a minute, over the last 24 hours: interfaces (up to 256), CGNAT totals, worker load, memory and, when asked, each CPU |
| `WatchLogging` | `monitor cgnat logging`: each block allocation and release the box exports, as it exports it, and every 10 seconds what each destination delivered |

The counters are the dataplane's totals, as `show` shows them. The client takes the differences, and a total smaller than the one before is a dataplane that restarted.

# The routing table

`RouteService.ListRoutes` is built for a full table. It reads FRR's **RIB** (the routing table of the routing daemons) in pages, filtered by VRF, family, prefix and protocol.

* Pages of 1000 routes by default, up to 5000.
* Everything comes from **a single snapshot**: the table changing in the middle of the paging produces no repeated or missing route.
* The first page arrives while the rest is still being read.
* A snapshot nobody pages for 10 minutes is dropped, and the client starts again.
* If routing stops answering part-way, the routes read are handed out and the next call says `UNAVAILABLE`: an incomplete table is never passed off as the whole one.

# Next step

* [Configuring through the API: candidate and commit](/s/wiki-en/doc/configuring-through-the-api-candidate-and-commit-VXFFwCBcpY)
