# show mpls: LDP, labels and RSVP-TE

This page shows how to answer "is MPLS up?" without leaving `prismash`. Use it when you bring up LDP or RSVP-TE tunnels, or when a labeled path does not carry traffic.


:::info
**In short:** four screens cover LDP and the label table (`show mpls ldp neighbor`, `binding`, `discovery` and `show mpls table`). `show mpls traffic-eng tunnel` shows the RSVP-TE paths.

:::

**MPLS** forwards packets by short labels instead of looking at the destination address at every hop. **LDP** is the protocol that distributes these labels between neighboring routers. **RSVP-TE** builds labeled paths chosen from end to end.

# LDP and the label table

| Command | Answers |
|---------|---------|
| `show mpls ldp neighbor` | The LDP sessions with other routers and the state of each one. `OPERATIONAL` is a session that is up |
| `show mpls ldp binding` | For each prefix, the label the box gave (`local`) and the one the neighbor gave (`remote`). `imp-null` is the request for the previous hop to remove the label, and `in use` says whether the label went to the table that forwards |
| `show mpls ldp discovery` | The *hellos*: on which interfaces LDP found a neighbor |
| `show mpls table` | The labels the box forwards, which protocol they came from, where they go and which labels they push on the way out |

**Two different answers:**

* A box where `ldpd` does not answer (there is no `mpls ldp` configured) says it **does not answer**. The question to ask is "is LDP configured?".
* `no LDP neighbour` is something else: LDP is up and there is no neighbor. The question to ask is "why does the neighbor not come up?".

# `show mpls traffic-eng tunnel`: the RSVP-TE paths

It lists each **LSP** (label switched path) that the box's RSVP-TE service has, in one of three roles:

* **ingress**: the end that opened it;
* **transit**: a point in the middle of the path;
* **egress**: the other end.

Tunnels are configured with `mpls traffic-eng` and come out of `commit` already signaled.

| Column | What it says |
|--------|--------------|
| `name` | The tunnel name; only the end that opened it knows it |
| `role` | `ingress`, `transit` or `egress` |
| `state` | `up` when the Resv has arrived and the path has labels; `down` before that |
| `to`   | The tunnel destination |
| `in`, `out` | The label announced upstream and the one received downstream. `pop` is the implicit null label, where the hop before the end removes the label, and `-` is the end that does not have that side |
| `next` | The neighbor the Path goes on to |

**How to read it:**

* With no path at all, the box says `no label switched path`.
* The screen comes from the state of the service itself. A tunnel that `commit` accepted but has not come up yet shows as `down`.
* A tunnel that does not appear is one the service did not receive.

# See also

* [show commands](/s/wiki-en/doc/show-commands-3WvebaLZkm) — the overview and the roadmap
