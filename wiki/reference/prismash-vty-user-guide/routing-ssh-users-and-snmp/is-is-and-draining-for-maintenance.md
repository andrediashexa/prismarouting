# IS-IS and draining for maintenance

This page lists the commands of the `router isis <name>` block and shows how to drain the box before maintenance. **IS-IS** is an interior routing protocol, like OSPF, common in provider cores.


:::info
**In short:** without `net` the instance does not come up. To take the box off the transit path before you work on it, turn on `set-overload-bit`. The risk is not turning it on: it is **forgetting it on**. Check with `show isis adjacency`.

:::

# Example: drain the box

```
configure
 router isis HEXA
  set-overload-bit
  exit
 commit
```

With the bit on, the box tells everyone **not to transit through it**. What terminates on it is still reached, but it stops being a transit path — which is what you want before touching equipment in production. `no set-overload-bit` removes it.

# What the `router isis <name>` block offers

## Identity and levels

| Command | Argument | What it does |
|---------|----------|--------------|
| `net`   | `<49.xxxx.xxxx.xxxx.xxxx.00>` | this box's NSAP address; without it the instance does not come up |
| `is-type` | `level-1\|level-2-only\|level-1-2` | which levels the box takes part in; a provider core usually runs `level-2-only` |
| `metric-style` | `wide\|narrow\|transition` | `narrow` stops at 63 and cannot express a topology of 10G and up; `transition` sends both during a migration |
| `topology ipv6-unicast` |          | a separate SPF for IPv6 (RFC 5120) |
| `set-overload-bit` | `[on-startup <0-86400>]` | tells everyone not to transit through this box |

## What to advertise

| Command | Argument | What it does |
|---------|----------|--------------|
| `export` | `<policy>` | exports into IS-IS what a policy accepts; what no term accepts is not exported |
| `redistribute ipv4\|ipv6` | `<source> level-1\|level-2 [metric <n>] [route-map <name>]` | injects routes from another source |
| `default-information originate` | `ipv4\|ipv6 level-1\|level-2 [always] [metric <n>] [route-map <name>\|policy <policy>]` | advertises a default route |

## Authentication

| Command | Argument | What it does |
|---------|----------|--------------|
| `domain-password` | `[clear\|md5] <password>` | level 2 authentication; never shown back |
| `area-password` | `[clear\|md5] <password>` | level 1 authentication; never shown back |

## Timers and sizes

| Command | Argument | What it does |
|---------|----------|--------------|
| `log-adjacency-changes` |          | logs each adjacency change |
| `lsp-mtu` | `<128-4352>` | the largest LSP the box generates; larger than the smallest interface MTU, they do not go out |
| `lsp-gen-interval` | `<1-120>` | seconds between LSP regenerations |
| `spf-interval` | `<1-120>` | seconds between SPF runs |
| `max-lsp-lifetime` | `<350-65535>` | seconds an LSP is valid |

An **LSP** is the advertisement each IS-IS router sends with what it knows. `export <policy>` refuses a policy that depends on what only a BGP route carries, as in OSPF. The IS-IS statements that go **on the interface** (`ip router isis`, `isis ...`) are in [Interface configuration](/s/wiki-en/doc/interface-configuration-1Pq7NRieCn).

# Draining: the overload bit

`set-overload-bit on-startup <0-86400>` carries the bit for that many seconds after the protocol comes up. That way a box that has just rebooted does not attract transit traffic before it has converged.

The failure mode of this feature is not turning it on: it is **forgetting it on**. A drained box works, serves, answers everything you ask, and does not carry the traffic it should — for weeks, if nobody looks.

# How to know it worked

```
show isis adjacency
```

With the bit on, the screen says `overload bit set`.


:::info
That line is read from the **LSP this box is flooding**, not from the configuration that asked for the bit. The difference is the point: a drain reported by the words that requested it is reported by a line that may not have taken effect. What the screen states is what the neighbors are receiving.

On the neighbor's side, the same fact appears in `show isis database`, in the last column `ATT/P/OL` of this box's LSP line: `OL` is the third of the three, and reads `0/0/1` when the bit is on.

:::

# Next step

* [BFD: neighbor loss in milliseconds](/s/wiki-en/doc/bfd-neighbor-loss-in-milliseconds-xljPCoP6gW)
