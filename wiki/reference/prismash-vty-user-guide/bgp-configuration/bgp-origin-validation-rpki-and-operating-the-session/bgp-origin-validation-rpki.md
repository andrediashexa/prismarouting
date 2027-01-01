# BGP: origin validation (RPKI)

This page shows how to connect the box's routing to an RPKI validator you already run, so that each learned route is marked and your policy decides what to do with it. A provider that validates origins in the rest of the network should not have, at the edge, a box that accepts whatever it is told.


:::info
**In short:** configure the validator in `rpki` with `rpki cache tcp ...` and, in the inbound policy, deny `invalid` and let the rest through. Do not distrust `notfound`: the day the validator goes down, everything becomes `notfound`.

:::

# How the pieces connect

Notice in the diagram that the validator is not in the path of the routes: it only hands over the list the box uses to mark them.

```mermaid
%%{init: {"theme": "base", "themeVariables": {"fontSize": "15px", "primaryColor": "#FFFFFF", "primaryBorderColor": "#B9C8BE", "primaryTextColor": "#14211A", "lineColor": "#6F8277", "edgeLabelBackground": "#FFFFFF", "clusterBkg": "#F5F8F6", "clusterBorder": "#D5E0D8", "actorBkg": "#FFFFFF", "actorBorder": "#B9C8BE", "noteBkgColor": "#FFF6DF", "noteBorderColor": "#E5B84A", "signalColor": "#4F6157", "signalTextColor": "#14211A", "sequenceNumberColor": "#FFFFFF"}, "flowchart": {"curve": "basis", "padding": 14, "nodeSpacing": 36, "rankSpacing": 70}}}%%
flowchart LR
    V[("Your RPKI validator")]
    T["Transit<br/><small>AS 64500</small>"]
    P(["<b>Prisma</b><br/><small>marks each route:<br/>valid, invalid or notfound</small>"])
    M["Your policy<br/><small>deny invalid<br/>permit the rest</small>"]
    F["Routing table"]
    V -. "list of origins<br/>over RTR" .-> P
    T -- "learned routes" --> P
    P -- "marked route" --> M
    M -- "valid and notfound" --> F
    classDef prisma fill:#2FB52F,stroke:#1E8F1E,color:#FFFFFF
    classDef ext fill:#FFF6DF,stroke:#E5B84A,color:#3A2A05
    class P prisma
    class V,T ext
```

# An annotated example

```
configure
 rpki
  rpki cache tcp 10.0.0.10 8282 preference 1
  exit
 route-map RM-TRANSITO-IN deny 5
  match rpki invalid
  exit
 route-map RM-TRANSITO-IN permit 10
  exit
 router bgp 65000
  neighbor 200.150.0.2 route-map RM-TRANSITO-IN in
  exit
 commit
```


1. `rpki cache tcp 10.0.0.10 8282 preference 1`: the validator, over RTR on TCP.
2. `route-map RM-TRANSITO-IN deny 5` with `match rpki invalid`: drops what the validator rejects.
3. `route-map RM-TRANSITO-IN permit 10`: lets everything else through.
4. `neighbor ... route-map RM-TRANSITO-IN in`: applies it on the transit's inbound.


:::warning
Do not forget the second clause (`permit 10`). Without it, the route-map denies everything at the end, which is a policy's normal behavior, and here it would filter the whole session instead of filtering only the invalid routes.

:::

In `policy-options`, the equivalent condition is `from validation-state` (see [policy-options: the from conditions](/s/wiki-en/doc/policy-options-the-from-conditions-722XncOW1i)).

# What the `rpki` block understands

| Command | Argument | What it does |
|---------|----------|--------------|
| `rpki cache tcp` | `<host> <port> [source <A.B.C.D>] preference <1-255>` | A validator, over RTR on TCP. |
| `rpki cache ssh` | `<host> <port> <user> <private-key> [known-hosts] [source <A.B.C.D>] preference <1-255>` | A validator, over RTR on SSH. |
| `rpki polling_period` | `<1-86400>` | Seconds between updates. |
| `rpki expire_interval` | `<600-172800>` | Seconds until what the validator sent is discarded. |
| `rpki retry_interval` | `<1-7200>` | Seconds until a lost validator is tried again. |
| `rpki reset` |          | Discards what the validators sent and asks again. |

**The transport word is not optional.** The form is `rpki cache tcp <host> <port> [source <A.B.C.D>] preference <1-255>`, or `rpki cache ssh ...`. Leaving out `tcp` is not a shortcut: it is an unknown command, and the box refuses it as it would refuse any word that does not exist.

# The two things `commit` warns about

Writing the policy before configuring the cache is a legitimate order of work, so none of this is a refusal. But both things change what the policy does, and silently:

```
warning: no RPKI cache is configured, so every route is notfound and this
    clause matches all of them
    match rpki notfound
```

* **Without a cache, everything is** `**notfound**`**.** A clause on `notfound` matches **all** the routes in the box.
* **The other side is warned too**, with the equivalent sentence: a clause on `valid` or `invalid` matches **none**, because without a validator no route ever becomes one or the other.

The same policy, with and without a cache, does opposite things.

# When `bgpd is not running` appears

RPKI support comes in a package separate from routing, `frr-rpki-rtrlib`. The appliance already installs it. The symptom when it is missing is misleading:

```
bgpd is not running
```

Every single RPKI word answers this, because routing refuses to start when told to load a module it cannot find. It looks like routing is down; it is a missing module. That is why the boot self-test checks the module **by name**, and not by the routing version, which reports RPKI support whether the module is present or not.

# Next step

* [BGP: when the RPKI validator goes down](/s/wiki-en/doc/bgp-when-the-rpki-validator-goes-down-sn4O27yCda)
