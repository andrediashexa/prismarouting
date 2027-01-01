# Routing policy (policy-options)

This is the reference for `policy-options` in `prismash`: how to write the rules that decide which routes come in, go out and with which attributes. It is for those who write BGP filters or decide what goes into OSPF and IS-IS.


:::info
**In short:** you write the policy once, with a name, in Junos format, and apply it in as many places as you need. A policy is a list of **terms**; each term says what the route must match (`from`), what changes in it (`set`) and how evaluation ends (`then`). At `commit`, the box translates it into what routing understands.

:::

# The terms on this page

* **Policy** (`policy-statement`): a named set of rules.
* **Term**: a rule inside the policy. Terms are read in order, like the items of a checklist.
* **Prefix-list, community, as-path**: named lists that the terms refer to. A **community** is a numeric tag that a BGP route carries; the **AS-path** is the list of networks (ASes) the route went through.
* **Chain**: several policies applied in the same place, one after the other.

# A complete example

The `SAIDA` policy, in the form the box saves it and in which you can type or paste it:

```
policy-options
 prefix-list CLIENTES
  203.0.113.0/24
  exit
 community MARCA members 65000:100
 policy-statement SAIDA
  term 10
   from prefix-list CLIENTES
   set as-path-prepend 65000 65000
   then accept
   exit
  term 20
   from community MARCA
   then reject
   exit
  exit
 exit
```

What it does:


1. `prefix-list CLIENTES` holds the network `203.0.113.0/24`.
2. `community MARCA` holds the community `65000:100`.
3. `term 10`: the route `203.0.113.0/24` is accepted with AS 65000 repeated twice in the path (the **prepend**, which makes the path longer and less preferred out there).
4. `term 20`: a route with the `MARCA` community is rejected.
5. Any other route is decided by no term and gets the **default of the place** where the policy is applied (below).

To apply it to what is advertised to a BGP neighbor: `neighbor 10.0.0.2 export SAIDA` in the address family (see [policy-options: where a policy is applied and how to check it](/s/wiki-en/doc/policy-options-where-a-policy-is-applied-and-how-to-check-it-0uhXAecMzw)).

# A route's path through the policy

Notice in the diagram that the first term that accepts or rejects ends everything, and that a route no one decided moves on to the next policy and, at the end, to the default of the place.

```mermaid
%%{init: {"theme": "base", "themeVariables": {"fontSize": "15px", "primaryColor": "#FFFFFF", "primaryBorderColor": "#B9C8BE", "primaryTextColor": "#14211A", "lineColor": "#6F8277", "edgeLabelBackground": "#FFFFFF", "clusterBkg": "#F5F8F6", "clusterBorder": "#D5E0D8", "actorBkg": "#FFFFFF", "actorBorder": "#B9C8BE", "noteBkgColor": "#FFF6DF", "noteBorderColor": "#E5B84A", "signalColor": "#4F6157", "signalTextColor": "#14211A", "sequenceNumberColor": "#FFFFFF"}, "flowchart": {"curve": "basis", "padding": 14, "nodeSpacing": 36, "rankSpacing": 70}}}%%
flowchart LR
    R["Route arrives<br/><small>203.0.113.0/24</small>"]
    subgraph A["Policy BOGONS"]
        A1["term 10"]
        A2["term 20"]
    end
    subgraph B["Policy CLIENTES"]
        B1["term 10"]
    end
    D["Default of the place<br/><small>BGP: accepts<br/>OSPF/IS-IS: does not export</small>"]
    OK(["Accepted, with the set actions"])
    NO(["Rejected"])
    R --> A1
    A1 -- "no match" --> A2
    A1 -- "match: then reject" --> NO
    A2 -- "match: then next policy" --> B1
    A2 -- "no one decided" --> B1
    B1 -- "match: then accept" --> OK
    B1 -- "no one decided<br/>and no default-action" --> D
    classDef prisma fill:#2FB52F,stroke:#1E8F1E,color:#FFFFFF
    classDef ext fill:#FFF6DF,stroke:#E5B84A,color:#3A2A05
    class OK prisma
    class D ext
```

# The route no term decided

The default depends on where the policy is used, as in Junos:

| Where the policy is applied | Route no term accepted or rejected |
|-----------------------------|------------------------------------|
| `import` or `export` on a BGP neighbor | **accepted**                       |
| `export` to OSPF or IS-IS   | **not exported**                   |
| `network ... policy`, `aggregate-address ... policy`, `table-policy` | **accepted**: advertised, or installed |
| `fib-policy`                | **installed**                      |
| `default-originate policy`, `default-information originate ... policy` | **does not count**: without a term that accepts, the default is not originated |
| `suppress-policy`           | **not suppressed**                 |
| the two `advertise` policies | **out**: not advertised and does not count as present |
| `vrf-import ... policy`     | **not imported**: the VRF only receives what a term accepted |

* **To reject the rest in BGP:** use `default-action reject` on the policy, or end with a term without `from` and with `then reject`.
* **To export the rest to an IGP:** use `default-action accept`, or a term without `from` and with `then accept`.
* **In a chain:** a route no term of one policy decided moves on to the next. A policy's `default-action`, when present, decides right there.

# Where each subject is

| Page | What it answers |
|------|-----------------|
| [policy-options: levels, lists and communities](/s/wiki-en/doc/policy-options-levels-lists-and-communities-eamrYUBU7q) | The prompts, prefix lists, communities, as-paths and `default-action` |
| [policy-options: the from conditions](/s/wiki-en/doc/policy-options-the-from-conditions-722XncOW1i) | Everything a term can require of the route, and how the conditions combine |
| [policy-options: set, then and no](/s/wiki-en/doc/policy-options-set-then-and-no-CRxXOjmEHq) | What a term changes in the route and how it ends |
| [policy-options: where a policy is applied and how to check it](/s/wiki-en/doc/policy-options-where-a-policy-is-applied-and-how-to-check-it-0uhXAecMzw) | BGP, OSPF, IS-IS, FIB and VRFs; `show policy` and `test policy` |
| [policy-options: what is refused](/s/wiki-en/doc/policy-options-what-is-refused-IWzudrUL28) | The refusals, one by one, and what to do |

# See also

* [BGP configuration](/s/wiki-en/doc/bgp-configuration-ykey7SaE44) — neighbors, peer groups and address families, where `import` and `export` are applied
* [Routing, SSH, users and SNMP](/s/wiki-en/doc/routing-ssh-users-and-snmp-jjxcPssV72) — OSPF and IS-IS, and route-maps and lists written in routing's own form
* [commit, rollback and save](/s/wiki-en/doc/commit-rollback-and-save-HVsz5GElE1) — how the policy goes to routing and how to undo it
* [show commands](/s/wiki-en/doc/show-commands-3WvebaLZkm) — `show policy` alongside the others
