# When your collector only speaks syslog

This page shows how to export connection records as syslog lines, for a collector that does not read IPFIX, and how to read those lines.


:::info
**In short:** `logging syslog <collector> enterprise <n>` exports the same events as RFC 5424 lines, over TCP, port 601 by default, with disk spill. The **enterprise number is mandatory** and it is yours. The time is the same as in IPFIX, in UTC, with milliseconds.

:::

# Turning it on

Most ISP collectors read syslog and nothing else. The same events go out as **RFC 5424** lines, without changing what is recorded: one record per allocation and per release, never per flow.

```
nat
 cgnat
  logging syslog 10.0.0.9 enterprise 44444
  exit
 exit
```

* The transport is TCP, with octet-counting framing (RFC 6587): the length and a space before each line. The default port is 601.
* If the collector goes down, the bytes go to a spill file on the box itself and come back on reconnection, in order, as with IPFIX over TCP. Each transport has its own file.
* Syslog and IPFIX can be on at the same time: the ISP's collector reading syslog and another reading IPFIX. `logging syslog disable` turns off only syslog.

## The enterprise number is yours

**The enterprise number has no default.** RFC 5424 reserves a structured data name without an `@enterprise` suffix for names registered with IANA, and this product does not have one. Making one up would put, in every operator's log, a name that tomorrow means something else to whoever registers it.

So the box **refuses** the command without `enterprise <n>`: at the prompt, where it can be fixed, and not in a year of lines the collector interpreted wrongly.

## Typing errors

| You typed | The box says |
|-----------|--------------|
| `logging syslog 10.0.0.9` | `an enterprise number is required`, with the reason |
| `... enterprise 9 sideways 2` | `not an option of this statement`, listing those that are |
| `... enterprise 9 port 70000` | `port is 0-65535` |
| `... enterprise 9 facility 24` | `facility is 0-23` |

# How to read a line

An allocation line arrives like this:

```
<134>1 2026-09-18T02:40:59.123Z cgnat-sp-01 prisma-cgnat - BLOCK-ALLOC
[cgnat@44444 natEvent="16" subscriber="100.64.0.5" public="200.150.0.16"
portStart="1024" portEnd="1027" pool="0" subscriberId="joao.silva@isp"]
100.64.0.5 -> 200.150.0.16 ports 1024-1027 pool 0
```

(Broken here into three lines to fit the page; it arrives as a single line.)

The field that comes after `prisma-cgnat -` says what the line is, and it is what you filter on:

| Name | Event |
|------|-------|
| `BLOCK-ALLOC` | block allocated (`natEvent` 16) |
| `BLOCK-RELEASE` | block released (`natEvent` 17); the sentence at the end says `released` in place of the arrow |
| `PORTS-EXHAUSTED` | ports exhausted (`natEvent` 12) |
| `BOOT-MARKER` | the restart marker, with the instant this incarnation of the dataplane started |

* `subscriberId` always comes: with the name from the identity table, or `unknown` when the box does not know who was at the address.
* **The time is the same as the IPFIX record's, with the same millisecond precision, in UTC.** That is what lets you put the two side by side. A log whose clock cannot be compared with the other corroborates nothing, and corroborating is the reason a second transport exists.

# How to know it worked

`show cgnat logging` shows the syslog part as `connected`, and the collector receives `BLOCK-ALLOC` and `BLOCK-RELEASE` lines. `monitor cgnat logging raw` shows the line exactly as the collector receives it.

# See also

* [BPA mode: IPFIX per block, the subscriber's name and syslog](/s/wiki-en/doc/bpa-mode-ipfix-per-block-the-subscribers-name-and-syslog-Qe0v44PrjI) — the overview
