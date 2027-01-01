# show cgnat: the CGNAT questions

This page lists the `show cgnat` commands and shows how to read the ones that come up most in an investigation. Use it when a subscriber complains, when packets disappear, or when an ALG or a port forward does not work.


:::info
**In short:** the first four (`subscriber`, `translation`, `top`, `drops`) answer an operator's question instead of reporting a counter. They all take the answer from the **dataplane** (the part of the box that forwards and translates packets), and they are all answered here, without going down to the dataplane's command line.

:::

# Example: which ALGs the dataplane has

An **ALG** is a helper that reads inside protocols such as FTP and SIP and fixes the addresses and ports they carry, so they can pass through NAT.

```
prisma> show cgnat alg
provider-a
  ftp    on   FTP PORT/EPRT and the 227/229 replies
  rtsp   off  RTSP Transport client_port, and the media pair it needs
  pptp   on   PPTP control channel and its GRE data channel
  esp    on   IPsec ESP passthrough, bound to the peer gateway
  sip    on   SIP over UDP: Via, Contact, SDP, and the RTP pair it needs
```

* The first line is the pool (`provider-a`).
* Below it come the product's **five** ALGs, one per line: the name, `on` or `off`, and the description the box prints.
* This is the screen for "this customer's FTP transfers hang": it tells you whether the ALG is on **in the dataplane**, which is not the same question as whether it is in the file.

# The commands

## Questions about subscribers

| Command | Argument | Answers |
|---------|----------|---------|
| `show cgnat subscriber` | `<inside-address>` | Everything about a subscriber |
| `show cgnat translation` | `<public-address> <port> [at <tempo>]` | Who was behind a public address and port; with `at`, at a past instant. See [show cgnat translation](/s/wiki-en/doc/show-cgnat-translation-whose-ip-and-port-it-was-9wGJnINxJF) |
| `show cgnat top` | `[<n>]`  | The subscribers closest to exhausting their blocks |
| `show cgnat drops` |          | Why packets did not get through |

## Capacity and state

| Command | Argument | Answers |
|---------|----------|---------|
| `show cgnat pool` | `[<pool>]` | The configured pools, each one's capacity and the distribution of how much subscribers use of their own block. With the name, one pool only, plus what it translates and to what, and which prefix-list each side came from |
| `show cgnat session` |          | The active sessions per thread |
| `show cgnat memory` |          | The CGNAT memory: how much the heap has, how much is in use, how many more sessions fit and the value given |
| `show cgnat blocks` |          | The blocks allocated in `mode bpa`, and how many a port forward pins |
| `show cgnat identity` |          | How many subscriber identities the box has and when it read them; never an identity itself |

## Logging and audit

| Command | Argument | Answers |
|---------|----------|---------|
| `show cgnat logging` |          | The state of the block event export: UDP, TCP and syslog |
| `show cgnat history` |          | The dated configuration trail |
| `show cgnat history verify` |          | Checks the trail's hash chain and names the first entry that does not match |

## What the dataplane is doing

| Command | Argument | Answers |
|---------|----------|---------|
| `show cgnat alg` |          | Which ALGs the dataplane has on, per pool |
| `show cgnat forward` | `[<pool>]` | The port forwards the dataplane has |
| `show cgnat ha` | `[peer <arquivo>]` | Whether this box and the peer map subscribers the same way. Without `peer`, it compares against the copy of the peer's configuration stored on the box |

## NAT64 only

`show cgnat` answers for the whole dataplane, NAT44 and NAT64 together. For the NAT64-only questions there are:

* `show nat64 pool`;
* `show nat64 subscriber <endereço-IPv6>`;
* `show nat64 translation <public-address> <port>`.

Each one refuses what is not NAT64 and says which `show cgnat` answers it.

# `show cgnat alg` and `show cgnat forward`: what the dataplane has, not what the file says

Both answer a different question from the one `show configuration` answers. The file says what was requested; these say what the box is doing. The two can drift apart without warning.

```
prisma> show cgnat forward
pool provider-a
  tcp 200.150.0.17:8080 -> 100.64.0.5:80
```

How to read it: in pool `provider-a`, TCP connections to the public `200.150.0.17:8080` go to subscriber `100.64.0.5`, port 80.

This is the first thing to establish when someone calls saying the port forward does not work: whether the box has the forward. It accepts a pool name as a filter: `show cgnat forward provider-a`.

# What each answer carries

| Command | In the answer you find |
|---------|------------------------|
| `show cgnat subscriber <ip>` | The public address, the port range and `sessions N` |
| `show cgnat subscriber` for an IP outside the pools | `not inside any configured pool`: it is an answer, not an error |
| `show cgnat translation` | The subscriber, plus `FORMULA`/`past or present`, or `BPA` (or `DETERMINISTIC RESERVE`)/`NOW ONLY` |
| `show cgnat top` | The most loaded subscribers, with the ports they hold (e.g. `3/512`) |
| `show cgnat drops` | The *packets that did not get through* section, with the reason, for example `no pool for source address` |


:::info
`show cgnat drops` **does not mix success with failure.** Translated packets appear under their own header, outside the drops section. VPP (the dataplane engine) counts both as if they were the same; during an incident, they are not.

:::

# See also

* [Show commands](/s/wiki-en/doc/show-commands-3WvebaLZkm) — the overview and the map of pages
* [show cgnat translation: whose IP and port it was](/s/wiki-en/doc/show-cgnat-translation-whose-ip-and-port-it-was-9wGJnINxJF) — the court order question
