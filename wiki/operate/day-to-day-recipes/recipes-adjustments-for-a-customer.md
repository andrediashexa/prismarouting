# Recipes: adjustments for a customer

Four common adjustments at a customer's request: opening an inbound port, turning off an ALG, leaving a destination untranslated and unsticking connections that hang without an error. All of them are **applied in place**: they do not drop anyone's sessions.

# Opening an inbound port for a customer

For a camera, a game server, a VPN. The public port is pinned to the customer's socket.

```
configure
 nat
  cgnat
   pool residencial
    forward tcp 8080 to 100.64.3.19 80
    exit
   exit
  exit
 commit
 exit
save
```

Confirm:

```
show cgnat forward
```


:::info
**The public address is the subscriber's own**, not a separate IP from the pool. The customer is reached through the IP that is already theirs in the mapping.

:::

# Turning an ALG off or back on

An **ALG** is a helper that understands protocols that carry addresses inside the message, and translates those too. FTP, RTSP, PPTP, SIP over UDP and IPsec passthrough (ESP) come **on** in every pool.

Day to day, what you do is turn off one that gets in a specific customer's way (usually SIP, when the VoIP provider asks), or turn back on one that someone turned off.

```
configure
 nat
  cgnat
   pool residencial
    alg sip off
    exit
   exit
  exit
 commit
```

* `alg sip on` turns it back on.
* `no alg sip` erases the choice and goes back to the default, which is on.

Check what the dataplane is applying, pool by pool:

```
show cgnat alg
```

# Leaving a destination untranslated

For a server that needs to see the subscriber's real IP: an internal portal, a management system.

```
configure
 nat
  cgnat
   pool residencial
    bypass destination 198.51.100.0/24
    exit
   exit
  exit
 commit
```

Bypass traffic goes out **untranslated and without allocating a block**.

# Connections that hang without an error

Classic symptom: the connection opens, the transfer starts and stops. It is almost always **MSS** (the largest amount of data TCP puts in each packet).

```
configure
 nat
  cgnat
   pool residencial
    tcp-mss auto
    exit
   exit
  exit
 commit
```

`auto` derives the value from the MTUs of the CGNAT interfaces.

# See also

* [Port forwarding](/s/wiki-en/doc/port-forwarding-uB5xjjtTNS)
* [Protocols and ALGs](/s/wiki-en/doc/protocols-and-algs-z0NTWXgdda)
