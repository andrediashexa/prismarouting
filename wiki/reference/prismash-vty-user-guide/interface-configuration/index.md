# Interface configuration

Everything configured inside an interface: addresses, VLAN, VRF, MTU, MAC, administrative state, source filtering, the CGNAT side, VRRP, OSPF and IS-IS on the port, loopbacks, LACP bundles and tunnels. For whoever is bringing up a link, terminating subscribers on VLANs or investigating a port that passes no traffic.

You enter an interface from configuration mode, and leave with `exit`:

```
prisma> configure
prisma# [edit] interface enp3s0
prisma# [edit interface enp3s0]
```

The prompt says which interface you are in. `?` or TAB list what is valid in there and nothing else.

Changing an interface requires the **administrator** capability. The exception is the CGNAT side (`cgnat inside|outside`), which a `cgnat-operator` account can also change.

## What an interface understands

| Command | Argument | What it does |
|---------|----------|--------------|
| `description` | `<text>` | what the interface is for, up to 63 characters; appears in `show interface description` |
| `shutdown` |          | brings the interface down administratively |
| `no shutdown` |          | brings it back |
| `ipv4 address` | `<prefix>` | IPv4 address; can repeat |
| `ipv6 address` | `<prefix>` | IPv6 address; can repeat |
| `no ipv4 address` | `<prefix>` | removes **one** address, without touching the others |
| `ipv4 address dhcp` |          | the IPv4 address, the default route and the DNS servers come from a DHCP lease; see *Address by DHCP* below |
| `dhcp default-route distance` | `<1-255>` | the distance of the default route the lease gives; without it, 254 |
| `mtu`   | `<576-9216>` | MTU, on the interface and on its Linux pair; without it, 1500 |
| `linux-name` | `<name>` | **another** name by which routing and `ip` see this interface; without it, every interface already enters Linux with its own name |
| `vrf`   | `<1-4294967295>` | routing table where the addresses live; `0` takes the interface out of one |
| `vlan`  | `<1-4094> [inner <1-4094>]` | sub-interface tag |
| `mac-address` | `<xx:xx:xx:xx:xx:xx>` | the MAC the interface answers to |
| `cgnat` | `inside\|outside` | this interface's side in CGNAT: `inside` is where subscribers come in, `outside` is where translated traffic leaves |
| `no cgnat` |          | takes the interface out of CGNAT |
| `no ipv6 nd suppress-ra` |          | advertises this box as a router on this port (by default it does not) |
| `ipv6 nd suppress-ra` |          | back to the default: does not advertise |
| `ipv6 nd nat64` | `[<X:X::X:X/M>]` | puts the NAT64 prefix in the advertisements (PREF64, RFC 8781), for the subscriber's CLAT; without a prefix, `64:ff9b::/96`; can repeat. See *The NAT64 prefix in the advertisements* below |
| `no ipv6 nd nat64` | `[<X:X::X:X/M>]` | removes that prefix from the advertisements, or all of them |
| `urpf`  | `strict\|loose\|off` | drops packets whose source does not route back through here |
| `vrrp`  | `<1-255> address <A.B.C.D\|X:X::X:X>` | a service address this box contends for with its peer (RFC 5798); IPv4 or IPv6, no mask; can repeat. See *A pair of boxes* below |
| `vrrp`  | `<1-255> priority <1-254>` | who keeps the address when both are healthy; higher wins |
| `vrrp`  | `<1-255> track <interface> decrement <1-254>` | how much the priority drops when that other port goes down |
| `no vrrp` | `<1-255>` | removes the whole virtual router from this interface |
| `member`, `lacp`, `load-balance` |          | only on an `ae<n>` bundle; see *LACP bundles* below |
| `tunnel mode`, `tunnel source`, `tunnel destination`, `tunnel underlay vrf` |          | only on a `tun<n>` tunnel; see *GRE and IPIP tunnels* below |
| `quality probe`, `quality threshold`, `quality hold`, `quality hysteresis` |          | only on a `tun<n>` tunnel: measures the tunnel as a path and demotes it when it is bad; see [SD-WAN: path selection by link quality](/s/wiki-en/doc/sd-wan-path-selection-by-link-quality-qRnqztAYNo) |
| `tcp-mss` | `<536-9000>` | lowers the MSS of every TCP connection crossing the interface, both ways; IPv6 gets 20 less. `no tcp-mss` removes it |
| `ip ospf ...`, `ipv6 ospf6 ...` |          | OSPF and OSPFv3 on this interface; see *OSPF and IS-IS on the interface* below |
| `ip router isis`, `ipv6 router isis` | `<instance>` | IS-IS on this interface, for IPv4 and for IPv6 |
| `isis ...` |          | IS-IS settings on this interface |
| `exit`  |          | leaves the interface |

## MTU

An interface without `mtu` stays at **1500**, the box default since 0.152.1, and `no mtu` goes back to it. This also applies to what `commit` creates: a VLAN, a loopback, a bundle. On a card that cannot handle 1500, the default is the card's maximum.

```
interface enp3s0
 mtu 9000
 exit
```

`mtu` changes the dataplane interface and its Linux pair, together. A pool's `tcp-mss auto` is derived from the MTU of the CGNAT interfaces: at 1500 it gives 1460.

On a box installed **before** 0.152.1 the interfaces remain at 9000: the upgrade wrote `mtu 9000` on each one that had no `mtu`, and the card keeps accepting frames of up to 9000. There, `no mtu` also takes the interface to 1500.

## Addresses

```
interface enp3s0
 ipv4 address 200.150.0.1/24
 ipv4 address 200.150.1.1/24
 ipv6 address 2001:db8::1/64
 exit
```

The keyword and the prefix have to match. `ipv6 address 10.0.0.1/24` is refused:

```
error: '10.0.0.1/24' is not an IPv6 prefix
```

This is not pedantry. Without the check the address would be accepted and configured the wrong way, silently.

FRR's spelling, `ip address <prefix>`, is also refused inside the block, saying to use `ipv4 address`: that is the one that puts the address on the dataplane, and routing sees it through the Linux pair. `no ip address` is still accepted, to clean up a line already in routing.

`no ipv4 address 200.150.1.1/24` removes **that** address. The others stay.


:::info
When replacing one address with another, the old one goes out before the new one comes in — whoever writes both lines in the same commit ends up with one address, not with two for an instant.

:::

## Address by DHCP

On a branch link the provider usually hands the address out by DHCP. `ipv4 address dhcp` makes the dataplane itself ask for a lease on that interface:

```
interface enp3s0
 ipv4 address dhcp
 dhcp default-route distance 10
 exit
interface enp4s0
 ipv4 address dhcp
 dhcp default-route distance 20
 exit
```

The lease brings three things:

* **the address**, on the dataplane interface and on its pair in Linux, so routing sees it as a connected network;
* **the default route** to the router the server named, handed to routing at the distance of `dhcp default-route distance`. Without it the distance is 254: any configured route — a static one, BGP over a tunnel — wins over the lease. With two links by DHCP, give each one a distance: the lower wins and the other link stands by. When the preferred one's lease ends, its route goes and traffic moves to the other by itself;
* **the DNS servers** of the preferred lease, written to `/etc/resolv.conf` — unless `dns server` is configured, which outranks any lease.

The lease's address does not appear in `show running-config` and is not saved to the file: what is configured is `ipv4 address dhcp`. An interface takes its IPv4 address by DHCP or typed, not both — `commit check` refuses it. Loopbacks and tunnels do not ask for a lease. A tunnel can follow the address the lease gives: see `tunnel source <interface>` in [GRE and IPIP tunnels](/s/wiki-en/doc/gre-and-ipip-tunnels-HVTdzZtzsV).

Measured in a lab: the lease arrived 4.4 to 4.6 seconds after the `commit`; when the server changed the address, the interface was 3.1 seconds without one and came back with the new one; when the server went away, the lease expired at the end of its term and the default route moved to the other link.

Each interface's lease:

```
prisma> show dhcp client
  enp3s0  bound
    address       192.0.2.106/24
    router        192.0.2.1, default route at distance 10, preferred
    server        192.0.2.1
    resolvers     192.0.2.53
    lease         120 s, renewed at 60 s, expires in 117 s
    followed by   tun0

  enp4s0  bound
    address       198.51.100.107/24
    router        198.51.100.1, default route at distance 20
    server        198.51.100.1
    resolvers     198.51.100.53
    lease         120 s, renewed at 60 s, expires in 117 s
```

`show interface <name>` shows the lease on a `dhcp` row, and `show log kind dhcp` records a lease taken, an address changed, a lease lost and the tunnels that followed the change.

## Address by PPPoE

When the provider delivers the link as PPPoE - an ONT or a modem in bridge mode in front of the box - the box itself dials the session on that interface:

```
interface enp3s0
 no shutdown
 ipv4 address pppoe
 pppoe username branch1
 pppoe password <the password the provider gave>
 pppoe default-route distance 10
 exit
```

| Command | What it does | Default |
|---------|--------------|---------|
| `ipv4 address pppoe` | the interface's IPv4 address, its default route and the box's DNS servers come from a PPPoE session the box dials on it | none    |
| `pppoe username <name>` | the name the concentrator authenticates (PAP or CHAP, whichever it asks) | none; required |
| `pppoe password <password>` | its password; never shown again, on any screen | none; required |
| `pppoe service-name <name>` | dial only a concentrator that offers this service | any     |
| `pppoe default-route distance <1-255>` | the distance of the default route the session gives, against every other route to 0.0.0.0/0 | 254: any route configured wins |
| `no ipv4 address pppoe` | stops dialling and removes every `pppoe` line of the interface |         |

The session brings the same three things a DHCP lease brings: **the address**, on a session interface of the box's own (`pppoe-client0`, and its pair in Linux, so routing sees it); **the default route** through it, at `pppoe default-route distance` - with a second link by DHCP or PPPoE at a higher distance, traffic moves to it by itself while the session is down and comes back when it returns; and **the DNS servers** the concentrator gave, when that route is the preferred one and `dns server` is not configured. The box redials by itself: after the concentrator restarts, when the session drops, and at every boot.

The password is kept like an IPsec key: `show running-config` prints `pppoe password <set, not shown>`, and the saved file has it, so the box dials again after a reboot. The session's address is not configuration and is not saved. A tunnel can follow it: `tunnel source enp3s0` takes the address the session gave.

`commit check` refuses an interface that dials and also has an IPv4 address typed or by DHCP, one with no username or no password, one that is also an access interface of the PPPoE server (`pppoe` > `interface`), and one in a VRF:

```
error: no pppoe password
    interface enp3s0: the concentrator asks for a username and a password;
    'pppoe password <...>' gives it
```

Measured in a lab against a PPPoE concentrator, PAP and CHAP: the session carried traffic 9 to 11 seconds after the `commit`; with the concentrator restarted, the box dialled again by itself and traffic flowed again 9 to 12 seconds after it went; with the concentrator gone, the default route moved to the DHCP link within 2 seconds, and came back on the session when the concentrator returned - within 4 seconds, or up to about 20 when the box was between two attempts. The PPPoE server can run on the same box, on another interface.

Each interface that dials:

```
prisma> show pppoe client
  enp3s0  up
    session       1, concentrator 2a:1f:b6:65:8b:b9
    address       100.64.0.10, peer 100.64.0.1
    interface     pppoe-client0, default route at distance 10, preferred
    resolvers     192.0.2.53, 192.0.2.54
    up for        4 s
    username      branch1
    followed by   tun0
```

When the session does not come up, the screen says why, in the words of the protocol: a wrong password reads `last failure  PAP authentication failed`, a concentrator that does not answer `Timeout waiting for PADO packets`. `show interface <name>` has a `pppoe` row, and `show log kind pppoe-client` records each session up, each one lost and each refusal.

## The name by which routing sees the port

The dataplane and the operating system are two worlds, and routing lives in the second. What links them is the pair: the interface through which the kernel, `ip` and FRR see the dataplane port.

**Every interface enters Linux with its own name, on its own.** As soon as an interface has an `interface` block - with anything inside, even just a `no shutdown` -, it appears in `ip` and in routing with the same name. This applies to cards, sub-interfaces, loopbacks and cards added while the box is running. The dataplane's `enp3s0` is FRR's `enp3s0`, and none of this appears in the configuration: there is no line to write.

The name belongs to Linux, and its rules apply: at most 15 characters and no slash. A card nobody named keeps the spelling the dataplane gives it, full of slashes, and Linux does not accept that one. For that case, and for whoever wants a different name, there is `linux-name`:

```
interface enp3s0
 linux-name vppwan0
 ipv4 address 200.150.0.1/24
 exit
```

Only in that case does the line appear in the configuration: when it gives a name **different** from the interface's. A name Linux does not accept is refused, saying why:

```
error: linux-name: 'GigabitEthernet0/12/0' cannot be a Linux interface name (15 characters, no '/')
```

The pair is **read back** from the box, not remembered by the VTY. A configuration saved by an earlier version, which carries `linux-name enp3s0` in `interface enp3s0`, is read normally, and the next `save` writes the file without the line. The box stays exactly the same.

The box does not take a name Linux already uses for something else: requesting the pair with a name in use fails, and would bring down the whole `commit`.

A port whose name routing does not accept - more than 16 characters, which is what a card without a name gets from the dataplane - is refused at `commit`, with the limit in the sentence, before anything is applied. On an installed box this does not happen: every claimed card carries the name it had.

The longer interface topics have their own page:

| Page | What it covers |
|------|----------------|
| [Interface: sub-interfaces, VRF, tunnels, bundles and loopbacks](/s/wiki/doc/interface-sub-interfaces-vrf-tunnels-bundles-and-loopbacks-3jCVSe2w8E) | VLAN, VRF, GRE and IPIP tunnels, LACP bundles and loopbacks |
| [Interface: IPv6, box pair, OSPF and IS-IS](/s/wiki/doc/interface-ipv6-box-pair-ospf-and-is-is-Tu532lp6ew) | router advertisement, PREF64, the box pair, OSPF and IS-IS |

## Administrative state

`shutdown` brings down both sides: the interface that forwards packets and the pair routing sees. Bringing down only one would leave the routing protocol holding an adjacency over a port that stopped forwarding — the neighbor believes the link is fine until its own timer expires, and traffic vanishes in the meantime.

In a single commit, what goes down is applied **before** the other changes and what comes up **after**: an interface being brought down stops carrying traffic before the configuration changes underneath it, and one coming up comes up already configured.

## Removing a setting: `no`

`no ?` inside the interface lists what can be removed, and after the keyword the argument keeps being offered - `no urpf ?` shows `strict`, `loose` and `off`.

Removing a setting **is not the same as setting it to the default**: the configuration stops saying it, and the interface keeps what the box already had. `mac-address aa:bb:cc:dd:ee:ff` followed by `no mac-address` returns the interface to its own MAC, which is what is wanted by someone who typed it and changed their mind.

The interface carries two kinds of line: this box's own - `description`, `shutdown`, `mtu`, `urpf`, `vlan`, `vrf`, `mac-address`, `linux-name`, addresses, `ipv6 nd suppress-ra`, `ipv6 nd nat64`, `cgnat`, `vrrp`, `member`, `lacp`, `load-balance` - and the routing protocols' - `ip ospf ...`, `ipv6 ospf6 ...`, `ip router isis`, `isis ...`. `no` works on both, and in each case goes to whoever owns the setting.

### `no vlan` does not exist, and the box says what to do instead

A sub-interface **is** its tag: the name `enp3s0.700` and VLAN 700 are the same information, and the box refuses to create one where the two disagree. There is, therefore, no sub-interface without a tag - what you want is the sub-interface gone:

Typing `no vlan 700` inside the sub-interface is refused, and the refusal says what to do instead:

```
error: vlan cannot be removed
    a sub-interface is named after its tag, so one without a tag is not
    something the dataplane can hold
    remove the sub-interface itself: no interface <name>
```

The refusal comes on lines of its own, within the console width: the verdict on the first, the reason in the middle, and **what to type instead on the last**. For a while it came out as a single sentence, wider than the screen, and the terminal wrapped it wherever it happened to - which put precisely the closing advice anywhere. Now the last line is always the last line.

`no vlan`, without a number, gets the same refusal: there is no tag to remove either way.

`no interface enp3s0.700`, at the level above, removes the sub-interface and everything that was on it.

## An interface in detail

`show interface` lists them all. Naming one, the answer changes from a table to a report:

```
prisma> show interface enp3s0
  enp3s0
    state       up
    mtu         9000
    addresses   200.150.0.1/24
    linux       tap4096 vppwan0
    vrf         0 (default)
    mac         02:fe:c1:ed:07:aa
    urpf        off
    cgnat       not attached
    counters
      rx bytes                     120
      punt                           2
```

The counters are the reason the report exists. *Up* and *up and dropping four percent of what arrives* are identical in a table, and it is the second one that generates the ticket.

**On a box that is part of a pair, the report gives the port's role**, right below CGNAT:

```
    cgnat       in2out
    vrrp 1      master, holding the address
                100.64.3.254 on 00:00:5e:00:01:01
```

It is the first thing that matters about a port when there is a peer: whether the subscribers are on this box or on the other one. `show cgnat ha` answers that for the whole box; here it is for the port you are already looking at.

What appears is the **role in effect**, read from the dataplane — what was *configured* is in `show this` and in the saved file. A port without a virtual router shows no line at all: most have none, and a notice that always appears is a notice nobody reads.

The exact name takes precedence: asking for `enp3s0` on a box that also has `enp3s0.100` returns the interface's report, not the list of both.

# How to check

* `show interface <name>` gives the report, with state, addresses, VRF, MAC and counters;
* `show dhcp client` shows the lease of each interface by DHCP: address, router, server, DNS, when it expires and the distance of its default route;
* `show interface terse` gives one line per interface with **two** state columns — `Admin`, which is what someone configured, and `Link`, which is what the cable is doing: up/down is a link problem, down/down is `shutdown`;
* `show interface description` shows every interface's description, next to those two columns;
* `show interface utilization <name>` samples the counters and shows how much is going through right now, in bit/s;
* `monitor interface <name>` shows the same live, in a graph per direction redrawn every second until `q`;
* `show running-config` shows the interface block as the box reads it back — what is there is what is in effect, not what was typed.

# See also

* [CGNAT configuration](/s/wiki-en/doc/cgnat-configuration-MXpSfxcJsb) — the `cgnat` level, and what each interface's side means
* [Routing, SSH, users and SNMP](/s/wiki-en/doc/routing-ssh-users-and-snmp-jjxcPssV72) — the `router ospf`, `router ospf6` and `router isis` blocks
* [High availability](/s/wiki-en/doc/high-availability-cMUVBBTFgL) — the pair of boxes and what VRRP preserves
* [uRPF and spoofed sources](/s/wiki-en/doc/urpf-and-spoofed-sources-UlWGqYZ6T6) — when to use `strict` and when `loose`
* [Multi-tenant with VRF](/s/wiki-en/doc/multi-tenant-with-vrf-SUKv4RMvfr) — when each customer has its own table
