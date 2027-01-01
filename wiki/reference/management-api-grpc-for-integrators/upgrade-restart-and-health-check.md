# Upgrade, restart and health check

This page says what an API client sees when the box is upgraded or restarted, how to use the health check and where the trail of what the API did is kept.


:::info
**In short:** during an upgrade the API is away for about a minute and every candidate and stream ends: reconnect. The health check is gRPC's standard one, with one state per service.

:::

# During an upgrade and a restart

| Event | What the client sees |
|-------|----------------------|
| `system upgrade` (through the VTY or the API) | The management container is recreated: the API is away for **about a minute**, and every stream, every open candidate and every account process ends. Reconnect and open again |
| `Upgrade` through the API | A stream of phases (download with progress, verification, installation) that ends **before** the API restarts, with how many seconds it will be away. Afterwards, reconnect and read `GetVersion`; `GetUpgradeStatus` reads the last run back, whatever connection asked for it |
| The 24-hour history | Survives a restart of the API and of the container (an upgrade does both): the graphs go on. A reboot empties it, as it zeroes the dataplane's counters |
| `RestartDataplane` | The reply comes when the restart has finished. While the dataplane is down, the reads that depend on it answer `UNAVAILABLE` and the health check marks `OperationalService` and `TelemetryService` as `NOT_SERVING` |
| `Reboot`, `Shutdown` | The reply comes before the box goes down |


:::warning
`RestartDataplane` stops forwarding and drops the port block and the sessions of **every** subscriber, as `system dataplane restart` does at the prompt. An automation that calls it needs the same window an operator would ask for.

:::

# Health check

It is the standard `grpc.health.v1`, so `grpc_health_probe`, any gRPC library's health client or a load balancer work with nothing specific. It needs a client certificate signed by the CA, even one that names no account.

| Service name | `SERVING` when | `NOT_SERVING` when |
|--------------|--------------|------------------|
| `""` (the server), `prisma.v1.ConfigService`, `prisma.v1.RouteService`, `prisma.v1.SessionService`, `prisma.v1.SystemService` | The server is up | —                |
| `prisma.v1.OperationalService`, `prisma.v1.TelemetryService` | The dataplane answers the statistics reads | The dataplane does not answer (stopped, restarting) |
| `prisma.v1.LogExport` | Every configured record destination is delivering | A configured destination has delivered nothing for 60 seconds while having something to send |
| `prisma.v1.Configuration` | The saved configuration was applied whole at boot | Part of it waits for a card the box did not have at boot (`GetPendingConfiguration` says which) |

A service the box does not serve returns `NOT_FOUND`.

The stalled record destination has a name of its own on purpose. A collector that is down is not a box that does not answer, and a client that stopped calling `OperationalService` would stop reading precisely the state that says what is wrong.

Example, checking the record export:

```
grpc_health_probe -tls -tls-ca-cert ca.crt -tls-client-cert nms.crt \
  -tls-client-key nms.key -tls-server-name prisma-api \
  -addr 192.0.2.10:50051 -service prisma.v1.LogExport
```

# The trail of what the API did

* Each commit is in the revision history under the certificate's account, and in the audit trail with `via api`.
* The box's event record separates who acted: `show log source api` lists what came through the API.
* A commit made through the API shows in the prompt's `show running-config` at once, and in every connected client's `Subscribe`.

# See also

* [Management API (gRPC) — for integrators](/s/wiki-en/doc/management-api-grpc-for-integrators-I09RqhUqBn) — the overview
* [Taking the box to a new version](/s/wiki-en/doc/taking-the-box-to-a-new-version-spJOdnrvOD) — what an upgrade does to the box
