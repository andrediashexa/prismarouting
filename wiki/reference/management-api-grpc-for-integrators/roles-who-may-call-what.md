# Roles: who may call what

This page says what each account role allows you to do through the API.


:::info
**In short:** the roles are the VTY's, untranslated. The API never gives an account anything its VTY session would not have. Rebooting and upgrading require `operator`, even for an administrator.

:::

# The roles

| Account | System group | What it may do through the API |
|---------|--------------|--------------------------------|
| `role administrator` | `prisma-admin` | Everything that is configured: routing, CGNAT, interfaces, accounts, system, PPPoE; the interface and routing `clear`s; ending PPPoE sessions |
| `role cgnat-operator` | `prisma-cgnat` | CGNAT configuration only; ending a CGNAT subscriber's sessions |
| No role | —            | **Read-only**: every read, `Show`, telemetry, the routing table, the history, `WhoAmI`. Opens no candidate: `configure` is refused, as at the prompt |
| `operator` (beside any role) | `prisma-operator` | On top of the role: `Reboot`, `Shutdown`, `RestartDataplane` and `Upgrade`. Nothing else of root's |

# Details that catch people

* An `administrator` does **not** reboot or upgrade the box just for being an administrator: it needs `operator`.
* A NOC's read-only account **may** have `operator`.
* Asking which is the newest published version (`Upgrade` with an empty version) changes nothing, and any account may do it.
* A call without the role returns `PERMISSION_DENIED`, with the same reason the VTY would give.

# A new client's first call

`SessionService.WhoAmI` answers, without opening anything:

* which account the certificate is;
* the role (`administrator`, `cgnat-operator` or `read-only`);
* whether it configures, configures the CGNAT and operates (`can_operate`).

# Next step

* [The services and the reads](/s/wiki-en/doc/the-services-and-the-reads-vI9DedUTPe)
