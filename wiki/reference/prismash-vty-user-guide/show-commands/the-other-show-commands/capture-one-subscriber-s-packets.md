# capture: one subscriber's packets

This page shows how to capture one subscriber's packets for a few seconds or minutes and read the summary. Use it to see what the customer's traffic really does, for example whether a game's port is one the CGNAT can keep.


:::info
**In short:** `capture <inside-address>` keeps the headers of one subscriber's packets, on both sides of the CGNAT, and at the end prints one line per port with a **reading** (`both-ways`, `inbound-first`, `receive-only` or `send-only`). Only administrators can use it, and only one capture at a time.

:::

# The syntax

```
capture <A.B.C.D> [packets <n>] [seconds <n>] [port <n>] [proto udp|tcp|icmp] [snaplen <n>] [file <path>]
```

| Option | What it does |
|--------|--------------|
| `<A.B.C.D>` | The subscriber's **inside** address: a host, never a network |
| `packets <n>` | Stops at this number of packets (200,000 at most) |
| `seconds <n>` | Stops after this many seconds (120 at most) |
| `port <n>` | Only this port |
| `proto udp\|tcp\|icmp` | Only this protocol |
| `snaplen <n>` | How many bytes to keep from each packet (up to 256; without it, 96) |
| `file <path>` | Writes the pcap, for `tcpdump -r` or Wireshark (mode 600) |

It is also in the API (`StartCapture`, `GetCapture`, `StreamCapture`, `AnalyzeCapture`), for prisma-web.

# Example

```
prisma> capture 100.64.0.5 seconds 30
capture 1: running
  subscriber  100.64.0.5
  packets     0 kept of at most 20000, 0 dropped by a full ring
  keeps       the first 96 bytes of each packet, no more
  asked by    ana
  capturing; Ctrl-C ends it early
capture 1: ended (its bounds were reached)
  subscriber  100.64.0.5
  packets     9 kept of at most 20000, 0 dropped by a full ring
  keeps       the first 96 bytes of each packet, no more
  asked by    ana

  port         out     in  remotes  remote ports     reading
  udp/3074       6      3        1  30000            both-ways

  both-ways: it sends from the port and receives on it; inbound-first:
  the remote reached it before it sent; receive-only / send-only: one way.
```

# How to read it

The top block shows the capture running and then finished: the subscriber, how many packets were kept (and how many were lost to a full ring), how many bytes of each, and who asked.

The bottom table has one line per port:

| Column | What it means |
|--------|---------------|
| `port` | The subscriber's protocol and port |
| `out`, `in` | Outgoing and incoming packets |
| `remotes` | How many remotes |
| `remote ports` | Their ports   |
| `reading` | The port's reading (below) |

| Reading | Means |
|---------|-------|
| `both-ways` | The subscriber sends from the port and receives on it |
| `inbound-first` | The remote reached the port before the customer sent from it |
| `receive-only`, `send-only` | One direction only |

**Both sides of the CGNAT.** Each packet is kept on **both** sides: the upload before the CGNAT rewrites the address, the download after. So what you read is what the customer's own machine sees.

The capture ends at the number of packets, at the seconds, or with Ctrl-C.

# What it does not do, on purpose

* It keeps **the headers and the first 96 bytes** of each packet (up to 256 with `snaplen`), never the rest of the content.
* It is for **administrators** only. Every start, stop and delete goes into the box's log, with who asked.
* **One capture at a time.**
* It is refused, or stopped, if the busiest worker goes above 70%.
* The dataplane ends it at its deadline even if the control plane has died.
* It captures IPv4 only (IPv6 is forwarded, not translated).
* Asking by public address and port, or by customer name, is not part of it.

# See also

* [The other show commands](/s/wiki-en/doc/the-other-show-commands-YB5CK9t6oP) — the guide to these pages
