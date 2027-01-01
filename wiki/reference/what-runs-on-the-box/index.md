# What runs on the box

This page describes the parts of an installed box: the containers, the internal network between them, the system service that executes what the VTY asks for, and the kernel. It is for anyone who needs to know where something is before diagnosing, or wants to understand what a VTY command actually touches.


:::info
**In short:** the dataplane, routing, the VTY and record sending each run in a **container** (an isolated environment, with its own limits); PPPoE runs in a fifth one, only when configured. The VTY does not touch the system directly: it **asks** a system service, which only accepts a closed list of actions.

:::

# The drawing

Notice that login enters through the box's system, but the session runs in the management container. From there, the VTY talks directly to the dataplane and routing, and asks the system for what only the system can do.

```mermaid
%%{init: {"theme": "base", "themeVariables": {"fontSize": "15px", "primaryColor": "#FFFFFF", "primaryBorderColor": "#B9C8BE", "primaryTextColor": "#14211A", "lineColor": "#6F8277", "edgeLabelBackground": "#FFFFFF", "clusterBkg": "#F5F8F6", "clusterBorder": "#D5E0D8", "actorBkg": "#FFFFFF", "actorBorder": "#B9C8BE", "noteBkgColor": "#FFF6DF", "noteBorderColor": "#E5B84A", "signalColor": "#4F6157", "signalTextColor": "#14211A", "sequenceNumberColor": "#FFFFFF"}, "flowchart": {"curve": "basis", "padding": 14, "nodeSpacing": 36, "rankSpacing": 70}}}%%
flowchart LR
    L["You<br/><small>console or SSH</small>"]
    subgraph caixa["Prisma"]
        B["The box's system (host)"]
        M(["<b>Management plane</b><br/><small>prismash VTY</small>"])
        P["Door service<br/><small>prisma-routing-doors</small>"]
        D["Dataplane<br/><small>VPP and the CGNAT</small>"]
        R["Routing<br/><small>FRR</small>"]
    end
    L -- "logs in" --> B
    B -- "opens the VTY session<br/>as your account" --> M
    M -- "configures and reads" --> D
    M -- "configures and reads" --> R
    M -- "asks for accounts, SSH, SNMP, reboot..." --> P
    P -- "executes on the system" --> B
    classDef prisma fill:#2FB52F,stroke:#1E8F1E,color:#FFFFFF
    class M prisma
```

# Since when

* Since version 0.117, the dataplane and routing run as containers.
* Since 0.138, the VTY runs in a third one.
* Since 0.149, the records that go to the collector leave from a fourth.

The four are started together, on every boot, by the `prisma-routing-containers` service. A fifth, PPPoE's, comes up only when the configuration has PPPoE.

# Pages in this part

| Page | Answers |
|------|---------|
| [Dataplane, routing and management: the main containers](/s/wiki-en/doc/dataplane-routing-and-management-the-main-containers-UgmPBHcdkV) | What each one holds, which network it uses, what it shares with the system and what happens when it stops |
| [Records and PPPoE: the auxiliary containers](/s/wiki-en/doc/records-and-pppoe-the-auxiliary-containers-VL2cYUOa88) | The container that sends the records to the collector and PPPoE's |
| [The backplane: the internal 128.0.0.0/8 network](/s/wiki-en/doc/the-backplane-the-internal-1280008-network-64LPknxWu5) | How the containers talk to the system, and why that lives in a VRF |
| [The system door service](/s/wiki-en/doc/the-system-door-service-4ZTjpRDfrJ) | What the VTY asks the system for, who may ask and where the record is kept |
| [start shell and when management is not up](/s/wiki-en/doc/start-shell-and-when-management-is-not-up-C7qyKIFEhD) | Where the shell lands, where login goes if the container goes down, and how to go back to the systemd units |
| [The box's kernel](/s/wiki-en/doc/the-boxs-kernel-HiK57Kngxm) | Where the kernel comes from, what is left out and how it is updated |

# See also

* [Access, login and roles](/s/wiki-en/doc/access-login-and-roles-uVm2WUy5xB) — where each account lands and what each role reaches
* [Routing, SSH, users and SNMP](/s/wiki-en/doc/routing-ssh-users-and-snmp-jjxcPssV72) — the commands the door service executes
* [Appliance installation](/s/wiki-en/doc/appliance-installation-gliHrNahhB) — the media that brings the kernel
* [Taking the box to a new version](/s/wiki-en/doc/taking-the-box-to-a-new-version-spJOdnrvOD) — what the upgrade package brings and what it does not
* [Operations and troubleshooting](/s/wiki-en/doc/operations-and-troubleshooting-kql3GmIqmX) — the boot self-test
* [Management API (gRPC) — for integrators](/s/wiki-en/doc/management-api-grpc-for-integrators-I09RqhUqBn) — the API server from the integrator's side
