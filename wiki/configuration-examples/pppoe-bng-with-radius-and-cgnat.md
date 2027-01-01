# PPPoE BNG with RADIUS and CGNAT

This example puts Prisma Routing in place of the PPPoE concentrator. The subscriber dials in on VLAN 100, is authenticated against your RADIUS, receives the bandwidth plan and goes out to the internet translated by the CGNAT.


:::info
**In short:** the box becomes a **BNG** (the equipment that terminates subscriber connections). It asks RADIUS whether each user is valid, hands out an inside address and applies the plan; the CGNAT translates that address on the way out.

:::

# The scenario

* **PPPoE** is the CPE's "dial-up": it opens a session with a username and password.
* **RADIUS** is the server that keeps users, passwords and plans; it also receives the **Accounting** (the record of the start and end of each session).

Notice that the access port has no IP address: each PPPoE session becomes an interface of its own and enters the CGNAT on its own.

```mermaid
%%{init: {"theme": "base", "themeVariables": {"fontSize": "15px", "primaryColor": "#FFFFFF", "primaryBorderColor": "#B9C8BE", "primaryTextColor": "#14211A", "lineColor": "#6F8277", "edgeLabelBackground": "#FFFFFF", "clusterBkg": "#F5F8F6", "clusterBorder": "#D5E0D8", "actorBkg": "#FFFFFF", "actorBorder": "#B9C8BE", "noteBkgColor": "#FFF6DF", "noteBorderColor": "#E5B84A", "signalColor": "#4F6157", "signalTextColor": "#14211A", "sequenceNumberColor": "#FFFFFF"}, "flowchart": {"curve": "basis", "padding": 14, "nodeSpacing": 36, "rankSpacing": 70}}}%%
flowchart LR
    subgraph rede["Your access network"]
        C["Subscriber CPE<br/><small>dials PPPoE on VLAN 100</small>"]
    end
    P(["<b>Prisma</b><br/><small>BNG + CGNAT<br/>pool 203.0.113.0/28</small>"])
    R[("RADIUS<br/><small>192.0.2.10 and .11</small>")]
    subgraph inet["Internet"]
        U["Upstream<br/><small>198.51.100.1</small>"]
    end
    C -- "PPPoE session (enp1s0.100)" --> P
    P -. "Access-Request and Accounting" .-> R
    P -- "translated traffic (enp2s0)" --> U
    classDef prisma fill:#2FB52F,stroke:#1E8F1E,color:#FFFFFF
    classDef ext fill:#FFF6DF,stroke:#E5B84A,color:#3A2A05
    class P prisma
    class R ext
```

And this is the conversation of one dial-in, from the request to browsing:

```mermaid
%%{init: {"theme": "base", "themeVariables": {"fontSize": "15px", "primaryColor": "#FFFFFF", "primaryBorderColor": "#B9C8BE", "primaryTextColor": "#14211A", "lineColor": "#6F8277", "edgeLabelBackground": "#FFFFFF", "clusterBkg": "#F5F8F6", "clusterBorder": "#D5E0D8", "actorBkg": "#FFFFFF", "actorBorder": "#B9C8BE", "noteBkgColor": "#FFF6DF", "noteBorderColor": "#E5B84A", "signalColor": "#4F6157", "signalTextColor": "#14211A", "sequenceNumberColor": "#FFFFFF"}, "flowchart": {"curve": "basis", "padding": 14, "nodeSpacing": 36, "rankSpacing": 70}}}%%
sequenceDiagram
    autonumber
    participant A as Subscriber CPE
    participant P as Prisma
    participant R as RADIUS
    A->>P: I want to connect (PPPoE)
    P->>R: Are this username and password valid?
    R-->>P: Yes, and use this plan (and maybe this address)
    P-->>A: Connected, this is your inside address
    P->>R: Accounting-Start: the session has begun
    A->>P: Browses the internet
    Note over P: The CGNAT translates through the pool that contains the session's address
```

The session is tied to the pool whose `prefix-inside` contains the address it received.

# The complete configuration

```
interface enp1s0
 description acesso-olt
 no shutdown
 exit
interface enp1s0.100
 vlan 100
 exit
interface enp2s0
 description upstream
 ipv4 address 198.51.100.2/30
 cgnat outside
 no shutdown
 exit
nat
 cgnat
  pool assinantes-pppoe
   prefix-inside 100.64.0.0/22
   prefix-outside 203.0.113.0/28
   block-size 512
   ports 1024 65535
   mode deterministic
   tcp-mss auto
   exit
  exit
 exit
aaa
 radius
  server 192.0.2.10 secret troque-este-segredo priority 1
  server 192.0.2.11 secret troque-este-segredo priority 2
  mode failover
  nas-identifier bng-centro
  exit
 exit
pppoe
 interface enp1s0.100
 gateway 100.64.0.1
 address-pool 100.64.0.10-100.64.3.250
 dns 192.0.2.53
 dns 192.0.2.54
 tcp-mss 1452
 rate-limit default 20M/10M
 exit
! routing
router static
 0.0.0.0/0 next-hop 198.51.100.1 description upstream
 203.0.113.0/28 next-hop blackhole description pool assinantes-pppoe
 exit
```

The public pool still needs to reach the internet: announce `203.0.113.0/28` in BGP as in the [deterministic example](/s/wiki-en/doc/deterministic-cgnat-with-one-bgp-upstream-6w5FXZmvpH), or ask the upstream for a static route to it.

# What each block does

| Block | What it does |
|-------|--------------|
| `interface enp1s0` and `enp1s0.100` | The card facing the OLT and the VLAN 100 subinterface. No IP address and no `cgnat inside` |
| `interface enp2s0` | The outside, toward the upstream (`cgnat outside`) |
| `nat` > `cgnat` > `pool assinantes-pppoe` | The deterministic pool that translates the addresses handed to the sessions |
| `aaa` > `radius` | The two RADIUS servers with the secret and the order (`priority`); `mode failover` uses the second only if the first fails; `nas-identifier` is the name the box presents itself with |
| `pppoe` | Where to listen (`interface enp1s0.100`), the sessions' gateway, the address range, the DNS servers, the MSS and the default plan (`rate-limit default 20M/10M`) |
| `router static` | The exit via the upstream and the pool's `blackhole` route, which gives something to announce |

# What to change for your case

| In the example | Replace with | Watch out |
|----------------|--------------|-----------|
| `enp1s0`, `vlan 100` | The card facing the OLT and the tag the CPEs send | All access interfaces stay on the **same** card; without a tag, use `enp1s0` itself in `pppoe` |
| `100.64.0.1` and the `address-pool` range | An address of the box and the range for those whose RADIUS reply has no `Framed-IP-Address` | All of this must be inside a `prefix-inside`, or `commit` refuses it |
| `192.0.2.10`, `.11` and the secret | Your RADIUS servers and the real secret | The box must be registered in RADIUS as a client (NAS) with the same secret |
| `20M/10M`      | The plan for those whose RADIUS reply has no plan | Each user's plan comes from RADIUS, in `Prisma-Rate-Limit-Down` and `-Up`, in kbit/s |
| `dns`          | Your resolvers | Up to two |


:::warning
**Every change in the** `**pppoe**` **block drops all sessions**: the control plane restarts and the CPEs dial in again. In production, change it in a window. Changing only `aaa` drops no one, except for the first configured server.

:::


:::warning
**Without a syslog collector, the session history, which tells who had each inside address, stays only inside the box.** Configure the collector before putting real subscribers on.

:::

# How to apply


1. Enter `configure` and paste the whole block. Only a `prisma-admin` account (or `root`) can change `pppoe` and `aaa`.
2. Run `commit check`: it tells you what `commit` would refuse, before applying anything. Then run `commit`.
3. Run `save` to write it to disk.

# How to know it worked

```
prisma> show pppoe summary
prisma> show pppoe sessions
prisma> show cgnat subscriber 100.64.0.10
```

* `show pppoe summary` shows `control plane` `running`, the access interface and each RADIUS server, none `failed`.
* `show pppoe sessions` lists one session per line, with user, address and plan. One that is still authenticating shows `start`.
* `show cgnat subscriber` with the session's address shows the port block after the subscriber browses.


:::success
A test CPE dials in, shows up in `show pppoe sessions` with an address and a plan, browses through the pool's public address, and RADIUS receives the Accounting-Start.

:::

# See also

* [Put PPPoE subscribers on the air, step by step](/s/wiki-en/doc/bring-pppoe-subscribers-online-step-by-step-c0J39qphvJ) — this scenario in steps, with IPv6, CoA and the session history
* [PPPoE configuration](/s/wiki-en/doc/pppoe-configuration-XpY0C0K81I) — each line of the `pppoe` block
* [IPFIX logging and audit trail](/s/wiki-en/doc/ipfix-logging-and-audit-trail-mrQPyuvc8g) — who had the address, and how to prove it
