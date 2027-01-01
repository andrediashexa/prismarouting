# Interface: address by PPPoE

This page shows how the box dials a PPPoE session on a provider link. This is the case of an ONT or a modem in bridge mode in front of the box.


:::info
**In short:** `ipv4 address pppoe`, plus a username and a password, makes the box dial by itself on that interface. The session brings the address, the default route and the DNS servers, like a DHCP lease. The box redials by itself when the session drops.

:::

# Example

```
interface enp3s0
 no shutdown
 ipv4 address pppoe
 pppoe username branch1
 pppoe password <the password the provider gave you>
 pppoe default-route distance 10
 exit
```

* `ipv4 address pppoe` turns on dialing on this interface.
* `pppoe username` and `pppoe password` are the login the provider gave you.
* `pppoe default-route distance 10` gives the session's default route a distance of 10.

# The commands

| Command | What it does | Default |
|---------|--------------|---------|
| `ipv4 address pppoe` | The interface's IPv4 address, the default route and the box's DNS servers come from a PPPoE session that the box dials on it | none    |
| `pppoe username <name>` | The name the concentrator authenticates (PAP or CHAP, whichever it asks for) | none; required |
| `pppoe password <password>` | The password. It never appears again, on any screen | none; required |
| `pppoe service-name <name>` | Dials only to a concentrator that offers this service | any     |
| `pppoe default-route distance <1-255>` | The distance of the default route the session gives, against any other route to 0.0.0.0/0 | 254: any configured route wins |
| `no ipv4 address pppoe` | Stops dialing and removes all `pppoe` lines from the interface |         |

The **concentrator** is the provider's equipment that answers the PPPoE session.

# What the session brings

| What | How it ends up |
|------|----------------|
| **The address** | On a session interface of the box's own (`pppoe-client0`), and on its pair in Linux, so routing sees it |
| **The default route** | Through that interface, with the distance from `pppoe default-route distance`. With a second link by DHCP or PPPoE at a higher distance, traffic moves to it by itself while the session is down, and comes back when the session returns |
| **The DNS servers** | The ones the concentrator gave, when this route is the preferred one and `dns server` is not configured |

The box redials by itself: after the concentrator restarts, when the session drops, and at every boot.

# The password and what is saved

* The password is stored as an IPsec key. `show running-config` shows `pppoe password <set, not shown>`.
* The saved file has the password, so the box can dial again after a reboot.
* The session address is not configuration and is not saved.
* A tunnel can follow this address: `tunnel source enp3s0` takes the address the session gave.

# What commit refuses

`commit check` refuses:

* an interface that dials and also has an IPv4 address typed in or by DHCP;
* an interface without a username or without a password;
* an interface that is also an access interface of the PPPoE server (`pppoe` > `interface`);
* an interface in a VRF.

```
error: no pppoe password
    interface enp3s0: the concentrator asks for a username and a password;
    'pppoe password <...>' gives it
```

The PPPoE server can run on the same box, on another interface.

# What was measured

In the lab, against a PPPoE concentrator, with PAP and with CHAP:

* the session carried traffic 9 to 11 seconds after `commit`;
* with the concentrator restarted, the box dialed again by itself, and traffic came back 9 to 12 seconds after the concentrator went down;
* with the concentrator offline, the default route moved to the DHCP link in less than 2 seconds, and returned to the session when the concentrator came back: in 4 seconds, or up to about 20 when the box was between two attempts.

# How to know it worked

`show pppoe client` shows each interface that dials:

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

| Field | What it means |
|-------|---------------|
| `up`, next to the name | The session is up |
| `session` | The session number and the concentrator's MAC |
| `address` | The address the box received, and the one on the other side (`peer`) |
| `interface` | The session interface, the default route distance, and whether it is the preferred one (`preferred`) |
| `resolvers` | The DNS servers the concentrator gave |
| `up for` | How long the session has been up |
| `username` | The user that dialed |
| `followed by` | The tunnels that follow the session address |

**When the session does not come up, the screen tells you why**, in the protocol's own words:

* a wrong password appears as `last failure  PAP authentication failed`;
* a concentrator that does not answer appears as `Timeout waiting for PADO packets`.

These also help:

* `show interface <name>` has a `pppoe` line;
* `show log kind pppoe-client` records each session that comes up, each one lost, and each refusal.

# Next step

* [Interface: the name in Linux (linux-name)](/s/wiki-en/doc/interface-the-name-in-linux-linux-name-jDDNIs9jPB) — how routing sees each port
