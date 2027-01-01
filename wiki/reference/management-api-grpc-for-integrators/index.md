# Management API (gRPC) — for integrators

This page is for whoever is going to write an external system (an NMS, a portal, an automation) that talks to the box. It says what the API offers, how it is turned on, who may call what and how it behaves during an upgrade. The step-by-step configuration on the box's side is in [Routing, SSH, users and SNMP](/s/wiki-en/doc/routing-ssh-users-and-snmp-jjxcPssV72).


:::info
**In short:** it is a **gRPC** API (package `prisma.v1`) over **mutual TLS**, on the management network only, **off by default**. It is not a second configuration system: every call is the VTY itself at work, as the account the client certificate names.

:::

# What it is

**gRPC** is a way for one program to call functions of another over the network, with fixed-format messages. **Mutual TLS** means both sides present a certificate: the box proves who it is to the client, and the client proves who it is to the box.

The API **is not a second configuration system**. Every configuration call is the VTY at work: `configure`, the lines an operator would type, `commit check`, `commit`, `commit confirmed`, `rollback` and `save`. Everything is run by the VTY's code and as the account the client certificate names. Therefore:

* a refusal through the API is the VTY's refusal, in the same words;
* a change made through the API shows in `show running-config` at the prompt, and in the revision history under the account's name;
* what the VTY does not let an account do, the API does not let it do either.

| Typical use | What the API gives |
|-------------|--------------------|
| NMS, NOC dashboard | Typed reads (interfaces, pools, subscribers, BGP, OSPF, IS-IS, BFD, VRRP, transceivers), a stream of counters and events, 24 hours of history and the standard gRPC health check |
| Portal, web interface | The whole configuration read as fields and written as VTY lines into a candidate, with the same `commit` as the prompt |
| Automation  | Candidate, validation, `commit confirmed` and confirmation; the system actions (reboot, upgrade) for an authorized account |

# The path a call takes

Notice that the box's system only hands the connection on: TLS ends at the API server, and each call becomes the VTY running as the certificate's account.

```mermaid
%%{init: {"theme": "base", "themeVariables": {"fontSize": "15px", "primaryColor": "#FFFFFF", "primaryBorderColor": "#B9C8BE", "primaryTextColor": "#14211A", "lineColor": "#6F8277", "edgeLabelBackground": "#FFFFFF", "clusterBkg": "#F5F8F6", "clusterBorder": "#D5E0D8", "actorBkg": "#FFFFFF", "actorBorder": "#B9C8BE", "noteBkgColor": "#FFF6DF", "noteBorderColor": "#E5B84A", "signalColor": "#4F6157", "signalTextColor": "#14211A", "sequenceNumberColor": "#FFFFFF"}, "flowchart": {"curve": "basis", "padding": 14, "nodeSpacing": 36, "rankSpacing": 70}}}%%
flowchart LR
    C["Your system<br/><small>NMS, portal, automation</small>"]
    subgraph caixa["Prisma"]
        H["The box's system (host)<br/><small>listens on the management address</small>"]
        S["API server<br/><small>management container</small>"]
        V(["<b>VTY</b><br/><small>the same code as the prompt</small>"])
        D["Dataplane and routing"]
    end
    C -- "gRPC over mutual TLS<br/>port 50051" --> H
    H -- "hands the connection on unopened<br/>(over the backplane)" --> S
    S -- "one process per account,<br/>already as the account" --> V
    V -- "applies and reads" --> D
    classDef prisma fill:#2FB52F,stroke:#1E8F1E,color:#FFFFFF
    classDef ext fill:#FFF6DF,stroke:#E5B84A,color:#3A2A05
    class V prisma
    class C ext
```

The host listens on the management address and hands each connection, unopened, to the server running in the management container. TLS ends at the server; the host does not see the content.

# Pages in this part

| Page | Answers |
|------|---------|
| [Turning the API on: the api block and the certificates](/s/wiki-en/doc/turning-the-api-on-the-api-block-and-the-certificates-6fB5AgWyPE) | The commands of the `api` block and the certificate files on the box |
| [The certificate's account and root](/s/wiki-en/doc/the-certificates-account-and-root-zvme3DwHol) | How the certificate becomes an account, what is refused and why root is left out |
| [Roles: who may call what](/s/wiki-en/doc/roles-who-may-call-what-PeTG5yueJG) | What each VTY role allows through the API, and `WhoAmI` |
| [The services and the reads](/s/wiki-en/doc/the-services-and-the-reads-vI9DedUTPe) | Each service, the typed reads, `Show`, telemetry and the routing table |
| [Configuring through the API: candidate and commit](/s/wiki-en/doc/configuring-through-the-api-candidate-and-commit-VXFFwCBcpY) | The configuration calls, the candidate rules and the refusal codes |
| [Limits and compatibility of the contract](/s/wiki-en/doc/limits-and-compatibility-of-the-contract-rgLYEpCcrU) | Times, deadlines, concurrency and how the contract evolves |
| [Upgrade, restart and health check](/s/wiki-en/doc/upgrade-restart-and-health-check-pkVf53eYmJ) | What the client sees during an upgrade, the per-service health check and the trail of what the API did |

# See also

* [Routing, SSH, users and SNMP](/s/wiki-en/doc/routing-ssh-users-and-snmp-jjxcPssV72) — turning the API on step by step, with the certificates
* [Access, login and roles](/s/wiki-en/doc/access-login-and-roles-uVm2WUy5xB) — the roles and `operator`, which the API inherits
* [Commit, rollback and save](/s/wiki-en/doc/commit-rollback-and-save-HVsz5GElE1) — the configuration cycle the API goes through
* [Show commands](/s/wiki-en/doc/show-commands-3WvebaLZkm) — the screens `Show` passes through, and `show log`
* [Monitoring and SNMP](/s/wiki-en/doc/monitoring-and-snmp-GxrrkTSEJT) — an NMS's other door, read only
* [Taking the box to a new version](/s/wiki-en/doc/taking-the-box-to-a-new-version-spJOdnrvOD) — what an upgrade does to the box
* [What runs on the box](/s/wiki-en/doc/what-runs-on-the-box-8brQyqcFen) — the management container and the backplane the API goes through
