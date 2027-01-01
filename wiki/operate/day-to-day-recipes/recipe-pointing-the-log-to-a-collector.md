# Recipe: pointing the log to a collector

This recipe sends the CGNAT records (who used which public IP and port) to a collector. Prefer TCP: with UDP, a collector outage is silent, and legal-retention records vanish without anyone noticing.

# Over TCP (recommended)

```
configure
 nat
  cgnat
   logging tcp 198.51.100.10 port 4739
   exit
  exit
 commit
 exit
save
```

# Over UDP

It takes two commands, and the destination comes first: without it, `commit check` refuses.

```
configure
 nat
  cgnat
   logging udp 198.51.100.10 src 198.51.100.1
   logging enable
   exit
  exit
 commit
 exit
save
```

# How to know it worked

```
show cgnat logging
```

The TCP transport should show as `connected`. What each line of the screen means is in [Where the records go: collector, transport and retention](/s/wiki-en/doc/where-the-records-go-collector-transport-and-retention-oXaUx9z75V).

# See also

* [IPFIX logging and audit trail](/s/wiki-en/doc/ipfix-logging-and-audit-trail-mrQPyuvc8g)
