# Limits and compatibility of the contract

This page gathers the limits an API client meets and explains how the contract evolves between releases.


:::info
**In short:** calls with no answer give up after 300 seconds, idle candidates after 30 minutes, and each of the account's processes handles one call at a time. The `prisma.v1` contract only grows: an old client keeps working against a new box.

:::

# Limits

| Limit | Value | What to do |
|-------|-------|------------|
| A call with no answer | 300 seconds | Returns `UNAVAILABLE`; the next call is served |
| An idle candidate | 30 minutes | Open another |
| One call at a time in each of the account's processes | Each candidate, the reads, `Show` and the routes have separate processes | A long `ping` does not delay a status read; two `Show`s of one account run one after the other |
| `commit confirmed` | 1 to 60 minutes | Outside that, the call is refused |
| The revision in an event | Read as the account subscribed to the stream | An account that sees less of the configuration (a read-only one does not see the pools) reads a different identifier for the same configuration |

# How the contract evolves

The contract only grows within `prisma.v1`:

* fields, calls and values are **only added**, with numbers never used before;
* nothing is renumbered or reused;
* a client built for an older release keeps working against a newer box and simply does not see what it does not know;
* an incompatible change would be a `prisma.v2` package, served beside `v1`.


:::info
The contract (the `.proto` file of the `prisma.v1` package, plus the standard `grpc.health.v1`) is not published on this wiki: ask for it together with the release your boxes run. The server offers no gRPC reflection, so tools such as `grpcurl` need the file. The configuration's grammar, on the other hand, the box itself answers through `GetSchema`.

:::

# Next step

* [Upgrade, restart and health check](/s/wiki-en/doc/upgrade-restart-and-health-check-pkVf53eYmJ)
