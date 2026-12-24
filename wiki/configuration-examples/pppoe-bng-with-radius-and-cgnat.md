# PPPoE BNG with RADIUS and CGNAT

Prisma Routing in place of the PPPoE concentrator: the subscriber dials in on VLAN 100, is authenticated against your RADIUS, gets the bandwidth plan and goes out to the internet translated by the CGNAT.

## What you will build

```mermaid
flowchart LR
    C["Subscriber CPE<br/>dials PPPoE"] -->|"enp1s0.100 · access<br/>VLAN 100"| B["Prisma Routing<br/>BNG + CGNAT<br/>pool 203.0.113.0/28"]
    B -->|"enp2s0 · outside<br/>198.51.100.2/30"| U["Upstream<br/>198.51.100.1"]
    B -.->|"Access-Request<br/>Accounting"| R[("RADIUS<br/>192.0.2.10 and .11")]
    U --> I["Internet"]
```

The access port carries no IP address and no `cgnat inside`: each PPPoE session becomes an interface and is attached to the CGNAT on its own, through the pool whose `prefix-inside` contains the address it received.

## The complete configuration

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

The public pool still needs to reach the internet: announce `203.0.113.0/28` in BGP as in the [deterministic example](/s/wiki/doc/deterministic-cgnat-with-one-bgp-upstream-6w5FXZmvpH), or ask the upstream for a static route to it.

## What to change for your case

| In the example | Change it to | Watch out |
|----------------|--------------|-----------|
| `enp1s0`, `vlan 100` | the card facing the OLT and the tag the CPEs send | all access interfaces stay on the **same** card; with no tag, use `enp1s0` itself in `pppoe` |
| `100.64.0.1` and the `address-pool` range | an address of the box and the range for those whose RADIUS does not send `Framed-IP-Address` | all of this must be inside a `prefix-inside`, or `commit` refuses |
| `192.0.2.10`, `.11` and the secret | your RADIUS servers and the real secret | the box must be registered in the RADIUS as a client (NAS) with the same secret |
| `20M/10M`      | the plan for those whose RADIUS does not send a plan | each subscriber's plan comes from the RADIUS, in `Prisma-Rate-Limit-Down` and `-Up`, in kbit/s |
| `dns`          | your resolvers | up to two |


:::warning
**Every change to the** `**pppoe**` **block drops all sessions**: the control plane restarts and the CPEs dial in again. In production, change it in a maintenance window. Changing only `aaa` drops nobody, except the first configured server.

:::


:::warning
**Without a syslog collector, the session history, which says who had each inside address, stays only inside the box.** Configure the collector before putting real subscribers on.

:::

## How to apply


1. `configure` and paste the whole block. Only a `prisma-admin` (or `root`) account changes `pppoe` and `aaa`.
2. `commit check` says what `commit` would refuse, before applying anything; then `commit`.
3. `save` writes to disk.

# How to check

```
prisma> show pppoe summary
prisma> show pppoe sessions
prisma> show cgnat subscriber 100.64.0.10
```

* `show pppoe summary` shows `control plane` `running`, the access interface and each RADIUS server, none `failed`.
* `show pppoe sessions` lists one session per line, with user, address and plan. The one that is still authenticating shows `start`.
* `show cgnat subscriber` with the session's address shows the port block after the subscriber browses.


:::success
A test CPE dials in, shows up in `show pppoe sessions` with an address and a plan, browses through the pool's public address, and the RADIUS receives the Accounting-Start.

:::

# See also

* [Bring PPPoE subscribers online, step by step](/s/wiki/doc/bring-pppoe-subscribers-online-step-by-step-c0J39qphvJ) — this scenario in steps, with IPv6, CoA and the session history
* [PPPoE configuration](/s/wiki/doc/pppoe-configuration-XpY0C0K81I) — every line of the `pppoe` block
* [IPFIX logging and audit trail](/s/wiki/doc/ipfix-logging-and-audit-trail-mrQPyuvc8g) — who had the address, and how to prove it
