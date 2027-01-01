# BGP: what is refused before routing

This page lists what the box refuses in BGP before sending it to routing. These are refusals of **form**, not of behavior: whether the neighbor will answer is not in the configuration, and the box does not pretend to know. They all prevent the same thing: a session that looks right and stays mute.


:::info
**In short:** without `remote-as`, without a declared peer group, with an interface that does not exist or a route-map that does not exist, the box refuses and says what is missing. A `call` to a nonexistent route-map is only a warning, because it is not dangerous.

:::

# An example

```
error: no route-map called 'RM-TRANSITO-IN' is defined, and FRR denies
    everything this statement governs until one is; define it, or write
    'route-map RM-TRANSITO-IN permit 10' to let everything through
    neighbor 200.150.0.2 route-map RM-TRANSITO-IN in
```

The reason comes first; the refused sentence comes on the last line, whole. The message names the missing route-map and gives both ways out: define the policy, or write the clause that lets everything through.

# The refusals of form

| What you wrote | Why the box refuses |
|----------------|---------------------|
| A neighbor without `remote-as` | FRR refuses any other sentence for it. On a session without an address, FRR accepts it and leaves the neighbor stuck in Idle with AS 0 forever, which is worse; so the refusal applies to both forms. |
| A session without an address pointed at an interface the box does not have | FRR accepts it, the neighbor stays in Idle and nothing more is said about it. |
| A peer group nobody declared | `neighbor X peer-group IX` without the `neighbor IX peer-group` that creates the group. |
| A member whose group also has no AS | The member inherits the group's AS, so a neighbor without its own AS is fine when the group has one. What cannot happen is neither of them having one. |
| `update-source` pointing at an interface the box does not have | FRR accepts it, the session goes out from nowhere and never comes up, and the configuration still reads fine. |

# A route-map referenced and never defined

This is the refusal that prevents the **silent session**. Routing accepts pointing a neighbor at a route-map that does not exist: the session comes up, goes Established, and carries no routes at all. Three weeks later, `show bgp summary` shows a session up with zero prefixes, and the configuration still reads perfectly well: the policy is there, written, pointing at nothing.

The refusal applies to the three forms that were measured denying everything:

* `neighbor <address> route-map`
* `redistribute ... route-map`
* `network <prefix> route-map`

## What is only a warning


:::info
`call` to a nonexistent route-map is **not** refused, and the difference was measured, not deduced: routing skips a call it cannot resolve and the clause carries on, so the prefix is still advertised. It is a dead line, not a dangerous line:

```
warning: no route-map called 'RM-COMUNIDADES' is defined; FRR skips a call it
    cannot resolve, so this line does nothing
    call RM-COMUNIDADES
```

The opposite, a defined route-map nobody uses, is also only a warning. Dead configuration is untidiness, not danger, and it is exactly what stays on the box between two commits for someone who builds the policy one piece at a time.

:::

## On a box that already has the reference


:::info
On a box that is **already** in this state, the sentence comes out as a warning and the commit passes. This is on purpose: the same check runs when the box loads the saved configuration at boot, and there it would refuse the **whole** file; a box whose stored configuration has the reference would come up with nothing. The box refuses the commit that **introduces** the reference; a box that already has it can still be worked on.

:::

# See also

* [BGP: routing policy, refusals and warnings](/s/wiki-en/doc/bgp-routing-policy-refusals-and-warnings-hT4cEWyj6k) — the page that brings this subject together
* [BGP: peer groups and listen ranges](/s/wiki-en/doc/bgp-peer-groups-and-listen-ranges-Tqw1fxASNO) — the refusals for listen ranges and for `no neighbor`
