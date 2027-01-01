# BGP: origin validation (RPKI) and operating the session

This page brings together two day-to-day tasks at a BGP edge: validating the origin of routes with RPKI and diagnosing a session that is not doing what it should. It is part of [BGP configuration](/s/wiki-en/doc/bgp-configuration-ykey7SaE44).


:::info
**In short:** connect the box to your RPKI validator and deny only what comes in `invalid`. To operate, start with `show bgp summary`: it also says whether the BGP prefixes reached forwarding.

:::

# The terms on this page

* **RPKI** is the system that says which AS may advertise which prefix. A **ROA** is one of these records.
* **Validator** (or **cache**) is the server that downloads the ROAs and hands the ready list to the router, over the **RTR** protocol.
* `valid`, `invalid` and `notfound` are the three marks a route receives: it matches, it contradicts, or no ROA covers it.

# Where each subject is

| Page | What it answers |
|------|-----------------|
| [BGP: origin validation (RPKI)](/s/wiki-en/doc/bgp-origin-validation-rpki-AK9NrMa5y3) | Connecting the validator, the recommended policy and the `commit` warnings |
| [BGP: when the RPKI validator goes down](/s/wiki-en/doc/bgp-when-the-rpki-validator-goes-down-sn4O27yCda) | What changes with the cache down and how the box warns |
| [BGP: reading the session when something is wrong](/s/wiki-en/doc/bgp-reading-the-session-when-something-is-wrong-tb3Fqk2irD) | `show bgp summary`, `received-routes` and the answers when routing is not responding |
| [BGP: clear and maintenance without dropping traffic](/s/wiki-en/doc/bgp-clear-and-maintenance-without-dropping-traffic-bfJuifMlAa) | Resetting a session and draining traffic with graceful shutdown |

# See also

* [BGP configuration](/s/wiki-en/doc/bgp-configuration-ykey7SaE44) — the page that brings this subject together
