# Bring PPPoE subscribers online, step by step

This guide takes you from the access port to the first subscriber dialling PPPoE, authenticated against your RADIUS, held to a bandwidth plan and going out through the CGNAT. It is for you if you are putting Prisma Routing in place of the PPPoE concentrator and want an order to follow at the console.

In this role the box is a **BNG** (the concentrator where subscribers connect and are authenticated). **RADIUS** is the server that checks username and password and says each subscriber's plan. Every statement has its own row in [PPPoE configuration](/s/wiki-en/doc/pppoe-configuration-XpY0C0K81I). This page is only the path, in the order it is done.


:::info
**In short:** prepare the ports and the CGNAT pool, register the RADIUS servers, write the `pppoe` block, apply and check the first session. There are six short pages, in order.

:::

# The example topology

Notice where the subscriber comes in, where it goes out and who the box talks to in order to authenticate it:

```mermaid
%%{init: {"theme": "base", "themeVariables": {"fontSize": "15px", "primaryColor": "#FFFFFF", "primaryBorderColor": "#B9C8BE", "primaryTextColor": "#14211A", "lineColor": "#6F8277", "edgeLabelBackground": "#FFFFFF", "clusterBkg": "#F5F8F6", "clusterBorder": "#D5E0D8", "actorBkg": "#FFFFFF", "actorBorder": "#B9C8BE", "noteBkgColor": "#FFF6DF", "noteBorderColor": "#E5B84A", "signalColor": "#4F6157", "signalTextColor": "#14211A", "sequenceNumberColor": "#FFFFFF"}, "flowchart": {"curve": "basis", "padding": 14, "nodeSpacing": 36, "rankSpacing": 70}}}%%
flowchart LR
    subgraph rede["Your network"]
        C["Subscriber CPE"]
        R[("RADIUS<br/><small>192.0.2.10 and .11</small>")]
    end
    P(["<b>Prisma</b><br/><small>BNG + CGNAT<br/>pool 203.0.113.0/28</small>"])
    subgraph inet["Internet"]
        U["Upstream<br/><small>198.51.100.1</small>"]
    end
    C -- "dials PPPoE<br/>enp1s0.100, VLAN 100" --> P
    P -. "checks username and password,<br/>sends accounting" .-> R
    P -- "goes out translated<br/>enp2s0, 198.51.100.2/30" --> U
    classDef prisma fill:#2FB52F,stroke:#1E8F1E,color:#FFFFFF
    classDef ext fill:#FFF6DF,stroke:#E5B84A,color:#3A2A05
    class P prisma
    class R ext
```

Replace the example's numbers with your own:

| What | In the example | In your case |
|------|----------------|--------------|
| Access port | `enp1s0`, VLAN 100 (`enp1s0.100`) | the card facing the OLT or the access switch |
| Egress port | `enp2s0`, with `198.51.100.2/30` | the card facing the upstream |
| The box's address on every session | `100.64.0.1`   | an address in the subscribers' range |
| Session addresses | `100.64.0.10` to `100.64.3.250` | whatever RADIUS does not hand out comes from here |
| CGNAT pool | `100.64.0.0/22` to `203.0.113.0/28` | a `prefix-inside` that covers the session addresses |
| RADIUS servers | `192.0.2.10` and `192.0.2.11` | yours        |
| IPv6 (optional) | WAN from `2001:db8:100::/40`, delegated from `2001:db8:200::/36` | your own prefixes |

# Before you start

* **Who can do it.** The `pppoe` and `aaa` blocks are configuration of the whole box, not only of CGNAT. Only a `prisma-admin` account (or `root`) changes them. See [Access, login and roles](/s/wiki-en/doc/access-login-and-roles-uVm2WUy5xB).
* **What RADIUS needs to have.** The box registered as a client (NAS), with the shared secret you will type when you register the servers, and the users with their passwords. Each subscriber's address can come from RADIUS (`Framed-IP-Address`) or from the box's pool. The two coexist.
* **A design limit.** All access interfaces are on the same physical card: as many of its VLANs as you like, one tag each. QinQ (two tags) and high availability of sessions do not exist in this release.


:::warning
**Every change to the** `**pppoe**` **block drops every PPPoE session.** The control plane (the part that negotiates the sessions) restarts and the CPEs dial again. On a box already in production, make `pppoe` block changes in a maintenance window.

Changes only under `aaa` > `radius` (one more server, another mode, another timer) drop nobody. The exceptions are the first server configured and `dynamic-authorization`, which also restart it.

:::

# Roadmap

| Step | Page | What you do |
|------|------|-------------|
| 1    | [PPPoE 1: ports and the CGNAT pool](/s/wiki-en/doc/pppoe-1-ports-and-the-cgnat-pool-HIFbiCUx8B) | Bring up the access port and the VLAN, configure the egress and the pool that translates the sessions |
| 2    | [PPPoE 2: the RADIUS servers](/s/wiki-en/doc/pppoe-2-the-radius-servers-Wfhq1h8rXF) | Register the servers and choose failover or round-robin |
| 3    | [PPPoE 3: the pppoe block and IPv6](/s/wiki-en/doc/pppoe-3-the-pppoe-block-and-ipv6-0yTxbpvaEb) | Say where to answer, which addresses to give and, if you want, turn on IPv6 |
| 4    | [PPPoE 4: bandwidth plan, Disconnect and CoA](/s/wiki-en/doc/pppoe-4-bandwidth-plan-disconnect-and-coa-iCgRRhnwNr) | Apply the plan that comes from RADIUS and let RADIUS drop or change sessions |
| 5    | [PPPoE 5: apply and see the first session](/s/wiki-en/doc/pppoe-5-apply-and-see-the-first-session-lJIiS7YQ6J) | Run `commit` and `save`, and check the first session |
| 6    | [PPPoE 6: who had the address](/s/wiki-en/doc/pppoe-6-who-had-the-address-XA9ZogHCle) | Query the session history to trace a subscriber |

# How to know it worked

Before considering the BNG ready:

- [ ] `show pppoe summary` says `control plane` `running` and lists the right access interface
- [ ] every RADIUS server appears in the summary, none `failed`
- [ ] a test CPE appears in `show pppoe sessions` with an address and a plan, and does not stay at `start`
- [ ] `show pppoe session <id>` shows traffic in both directions
- [ ] `show cgnat subscriber <session-address>` shows a block and sessions once the CPE browses
- [ ] RADIUS received the test session's Accounting-Start
- [ ] with IPv6: the session has the `ipv6` and `delegated` lines, and the CPE browses over IPv6
- [ ] `show pppoe history verify` says `chain intact`
- [ ] `save` was run


:::success
With every item ticked, the subscriber dials, is authenticated against your RADIUS, gets the plan, goes out to the internet with the pool's public address, and any port they used can be traced back to the PPPoE user.

:::
