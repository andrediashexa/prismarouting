<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="docs/brand/02-horizontal/prisma-horizontal-negative-transparent.png">
    <img alt="Prisma Routing" src="docs/brand/02-horizontal/prisma-horizontal-positive-transparent.png" width="420">
  </picture>
</p>

# Prisma Routing

A software router for ISPs, with a **CGNAT that gives each subscriber a port
block** instead of logging every flow. The block is either a formula
(*deterministic*: the box needs no log to know who had which port) or allocated
on demand (**BPA**, *bulk port allocation*: blocks handed out in steps, and
logged). The dataplane is VPP/DPDK, routing is FRR, and one command line,
`prismash`, configures both. It is installed on the provider's border, between
the subscriber network (RFC 6598) and the upstream, and it ships as a Debian
appliance you install from an ISO.

Per-flow NAT logging produces terabytes a day, and the Marco Civil (Law
12.965/2014) requires a year of connection records. A port block turns that
into one record per subscriber and block, exported over IPFIX (RFC 8158). As a
sizing example, 200k subscribers in deterministic mode with 512-port blocks require a `/21` of
public IPv4; dynamic mode with oversubscription needs far less
([docs/logging.md](docs/logging.md)).

Beyond the CGNAT, the same box terminates **PPPoE** subscribers against RADIUS
([docs/bng.md](docs/bng.md)), and joins headquarters and branches over
encrypted tunnels - IPsec IKEv2, WireGuard, GRE and IPIP - with eBGP and BFD
inside them and paths chosen by measured loss, latency and jitter
([docs/sdwan.md](docs/sdwan.md)). Two boxes make an active/standby pair
([docs/ha.md](docs/ha.md)). A gRPC API over mutual TLS
([docs/api.md](docs/api.md)) is what
[prisma-web](https://github.com/andrediashexa/prisma-web), the web interface,
manages several boxes through. It targets 100 Gbps+ and 200k+ subscribers.

Verified on real hardware with real Internet traffic: subscribers translated
to the exact public addresses the reference model predicts, ICMP and HTTPS
flowing, BGP/OSPF/IS-IS routes reaching the VPP FIB.

## Where to go

| You want to | Go to |
|---|---|
| **Install it** and get a first CGNAT running | the wiki, [wiki.prismarouting.com.br](https://wiki.prismarouting.com.br): *Começar aqui* (Portuguese; English and Spanish copies alongside). [docs/appliance.md](docs/appliance.md#installing-to-disk) is the authoritative text |
| **Configure** it: interfaces, routing, CGNAT pools, PPPoE, tunnels, HA | [docs/routing.md](docs/routing.md) for the VTY and the commit model, and the wiki's *VTY guide* for every command |
| **Operate** it: monitoring, logging, upgrades, what to check when something is wrong | the wiki's *Operar* section, and [docs/logging.md](docs/logging.md) |
| **Understand** why it is built this way | [docs/context.md](docs/context.md), the eleven facts that make the rest of the repository legible and a reading order per task; then [docs/architecture.md](docs/architecture.md) |
| **Manage several boxes** from a browser | [prisma-web](#web-interface-prisma-web) |

The ISO is an installation medium, not an appliance: it boots with no
credentials, and `install` in the VTY asks for the disk, hostname, timezone and
root password before it writes anything.

Called HexaRouting until 0.76.1; the rename was a clean break, so the paths,
the units and the `prismash` command carry the new name and nothing migrates
from the old one ([#202](https://github.com/andrediashexa/hexarouting/issues/202)).
Issue links written before the repository was renamed still say `hexarouting`,
and GitHub redirects them.

## Architecture at a glance

```mermaid
flowchart LR
    SUB["Subscribers<br/>100.64.0.0/10"] -->|LAN| VPP

    subgraph BOX["Prisma Routing appliance"]
        VPP["VPP dataplane<br/>bpa plugin"]
        FRR["FRR<br/>bgpd / ospfd / ospf6d / isisd"]
        VTY["prismash<br/>single VTY"]
        VPP <-->|linux_cp TAP| FRR
        VTY -.->|config| VPP
        VTY -.->|config| FRR
    end

    VPP -->|WAN| NET["Internet"]
    VPP -->|IPFIX RFC 8158| COL["Collector"]
    VPP <-->|"IPsec / WireGuard / GRE<br/>eBGP + BFD"| BR["Branches and<br/>headquarters"]
    WEB["prisma-web"] -->|"gRPC prisma.v1, mTLS"| VTY
```

## Documentation

| Where | What it is |
|---|---|
| [docs/context.md](docs/context.md) | **Start here.** The invariants, a map of what question each part answers, and a reading order per task. |
| `docs/`, `README.md`, `TESTING.md` | **Authoritative about the product.** What it does and why. |
| <https://wiki.prismarouting.com.br> | The wiki: how somebody *uses* it. A usage layer, and currently a **draft** — see below. |

The wiki is public and still being written. It is **not** a source: where a page
disagrees with `docs/`, the page is a defect. `wiki/` here is a read-only mirror
so its pages can be read and diffed without leaving the repository;
[docs/wiki-audit.md](docs/wiki-audit.md) is the brief for correcting it.

## Web interface: prisma-web

[**prisma-web**](https://github.com/andrediashexa/prisma-web) is the web
interface for Prisma Routing, in a repository of its own. It manages several
boxes at once: dashboards and telemetry, forms for interfaces, the CGNAT,
routing and policies, a console, local accounts with roles, and a log of who
changed what. It runs in Docker, with a Rust backend that talks to each box
through this repository's gRPC contract,
[`api/prisma/v1/prisma.proto`](api/prisma/v1/prisma.proto), over mutual TLS.

It is not a second configuration system. Every change it makes is the VTY's
own candidate, `commit check` and `commit confirmed`, run as the account its
client certificate names. A refusal is therefore the VTY's refusal, and the
change appears in `show running-config` at the prompt. The API is off by
default: [docs/api.md](docs/api.md) says how a box enables it, and
[docs/clients.md](docs/clients.md) how prisma-web's account is given a role,
with the notes each release leaves for the API's clients.

## Status

The current version is in [`VERSION`](VERSION) — deliberately not repeated
here, since a number written in two places becomes two numbers. The project
stays on `0.x.x` until it is declared ready for production; see
[CONTRIBUTING.md](CONTRIBUTING.md) section 5 and [CHANGELOG.md](CHANGELOG.md).

| Component | State |
|---|---|
| BPA mapping core | Verified against the Python reference model, every mapping in the pool one by one; `make test` prints the counts |
| Dataplane (translation, handoff, dynamic mode, fragments, ICMP errors, TCP state) | Verified with injected and real traffic |
| Routing (BGP, OSPF, IS-IS) | Verified — routes reach the VPP FIB |
| IPFIX logging (UDP and TCP) | Verified with a decoding collector |
| VTY (`prismash`) | Candidate/`commit`/`rollback`, roles, `show route` against the FIB, `show this`, and completion of live values — interfaces from the dataplane, pools from the candidate. A statement is refused **where it is typed** at every level: this VTY's own grammar for what it owns, and FRR's whole grammar (`vtysh --dryrun`, no daemon needed) for everything it hands to FRR ([#431](https://github.com/andrediashexa/hexarouting/issues/431)) |
| Configuration trail | Attributable and tamper-evident: every entry says **who asked**, and one that cannot be attributed says so rather than leaving the field off; chained by SHA-256. A change typed at the dataplane's own CLI has no session to ask, and is recorded `by unattributed via cli` |
| Appliance (ISO, tuning, systemd) | ISO boots clean, self-test reports ready; **since v0.28.0** every release is built from its tag, booted, installed to a disk and booted again from that disk before publishing, by `tools/release-gate.sh`. The 26 releases before it, v0.2.0 to v0.27.0, were published without that gate |
| Connection records | On their own filesystem, so a full log cannot stop the box working |
| **HA / failover** | **Active/standby, and the acceptance test is green**: a virtual router on the dataplane interface (RFC 5798, VPP's own plugin) carries a service address and its virtual MAC to the peer, so a CPE that never flushed its ARP cache follows. Measured on a pair, in `lab/ha-failover.sh`: a pulled uplink, a stopped dataplane and a killed one are all survived, with every subscriber keeping the same public address and the same port block, and a commit that would map subscribers differently from the peer is refused. **Sessions are not synchronised** - connections drop and re-establish, which is what this design claims. **Not measured here**: whether a real NIC's driver reports a pulled cable, which needs hardware ([#28](https://github.com/andrediashexa/hexarouting/issues/28)). See [docs/ha.md](docs/ha.md) |
| **SD-WAN** | Delivered in 0.156.9 to 0.157.0: tunnel interfaces (GRE, IPIP, WireGuard, route-based IPsec IKEv2 through strongSwan), eBGP with BFD over them and hubs that accept branches from a range, a branch's WAN by DHCP with tunnels that follow its address, and paths demoted by measured loss, latency and jitter. Held by six labs run with the feature on and off. In the lab, BFD moved traffic off a cut tunnel or a dead hub in 819-960 ms. **Not measured**: real sites, and Cisco IOS-XE and FortiOS peers. See [docs/sdwan.md](docs/sdwan.md) |
| **BNG (PPPoE)** | Phase 1 shipped: PPPoE subscribers terminated on the box against RADIUS, IPv4 and IPv6, per-subscriber shaping, each session attached to a CGNAT pool. See [docs/bng.md](docs/bng.md) |
| **Management API** | gRPC `prisma.v1` over mutual TLS, off by default; every configuration call is the VTY's own commit model. Used by [prisma-web](https://github.com/andrediashexa/prisma-web). See [docs/api.md](docs/api.md) |
| **Throughput** | **Bits per second NOT measured** - that needs a NIC DPDK drives natively; see [#28](https://github.com/andrediashexa/hexarouting/issues/28). What a packet costs the translation nodes in CPU clocks IS measured, by `lab/throughput.sh` against VPP's own counters, and [docs/roadmap.md](docs/roadmap.md) section 3.5 carries the figure |

What is planned, in which release, and why in that order:
[docs/roadmap.md](docs/roadmap.md) section 5.

## License

Copyright (C) 2026 André Luiz Rodrigues Dias.

Prisma Routing is free software: you can redistribute it and modify it under
the terms of the GNU General Public License, version 3 or (at your option) any
later version. The full text is in [`LICENSE`](LICENSE). It comes with no
warranty, as that licence says.

What it runs on has licences of its own, which this one does not change: VPP
(Apache-2.0), DPDK (BSD-3-Clause, its kernel modules GPL-2.0), FRRouting, the
Linux kernel and accel-ppp (GPL). `src/plugins/bpa/bpa_seq.h` keeps its
Apache-2.0 header. A medium that ships those components has to offer their
source as their licences require.

## Supporting the project

Prisma Routing is free software and needs **no licence key**: `show license` on
the box says so. If it is useful to you and you want to give something back, you
can buy the maintainer a coffee at <https://buymeacoffee.com/andrediashexa>.
Nothing in the product depends on it or asks for it.

## Working on this repository

[CLAUDE.md](CLAUDE.md) is the entry point: the rules, where each one is written
down, the check that refuses a violation, and the conventions that are written
nowhere else. [docs/context.md](docs/context.md) is what is not obvious from any
single file, and [docs/handoff.md](docs/handoff.md) is where the last session
left off. Then **[TESTING.md](TESTING.md)** for the four testing levels and what
class of defect each one catches.

```sh
sh tools/build.sh image     # build container, VPP pinned to 26.06
sh tools/build.sh plugin    # compile the plugin
make test                   # core tests: no root, no VPP required
sh tools/lab.sh datapath    # packet-level translation
sh tools/lab.sh             # list the labs
sh tools/run-all-labs.sh    # the whole dataplane suite, several at a time
sh tools/vty.sh             # open the VTY
make iso                    # the installation medium
make upgrade-artifact       # what a box already in service takes
make release-gate           # build the installation medium from a tag and boot it
```

## Layout

```
CONTRIBUTING.md        project rules: documentation, issues, branches, releases
CHANGELOG.md           what changed in each released version
VERSION                single source of truth for the version
docs/context.md        start here: the invariants, the map, the reading order
docs/architecture.md   design decisions, sharding, mapping algorithm
docs/routing.md        FRR integration, VTY, punt pitfalls
docs/logging.md        BPA log export over IPFIX (RFC 8158)
docs/appliance.md      boot tuning, systemd, install, ISO
docs/benchmarks/       what a box carried, by profile, and how it was measured
docs/roadmap.md        what a CGNAT still needs, and why each item matters
docs/ha.md             high availability: what is built and measured, and what is still a plan
docs/bng.md            BNG: PPPoE subscribers on the box (phase 1 shipped) and the study behind it
docs/sdwan.md          SD-WAN between headquarters and branches: the design and every measurement
docs/api.md            the gRPC API (prisma.v1) a management client such as prisma-web uses
docs/clients.md        per-release notes for the API's clients
docs/wiki-audit.md     the brief for auditing the wiki against this repository
PADRAO-DOCUMENTACAO.md how a wiki page is written (not the same as CONTRIBUTING)
wiki/                  mirror of the wiki; tools/wiki-status.sh says what is unpublished
ref/                   executable reference model of BPA, in Python
src/plugins/bpa/       the VPP CGNAT plugin
src/prismash/          the VTY
src/ike/               the IKE daemon's glue: strongSwan's SAs into the dataplane
api/prisma/v1/         the gRPC contract (prisma.proto)
test/                  core tests: no VPP, no root
lab/                   executable labs, from packet injection to real traffic
appliance/             boot tuning, systemd units, installer, ISO builder
tools/                 build and lab helpers
```
