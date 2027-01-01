# Qué lista el ? en cada nivel

Esta página muestra lo que ofrece el `?` dentro de un bloque y explica las palabras que aparecen en todo nivel. Úsela para entender por qué una palabra aparece en un lugar y no en otro.


:::info
**En pocas palabras:** dentro de un bloque, el `?` muestra solo lo que vale ahí, más seis palabras que tiene todo nivel (`top`, `up`, `ping`, `traceroute`, `mtr`, `replace`).

:::

# Ejemplo: el `?` dentro de una interfaz

```
prisma# [edit interface enp1s0] ?
  cgnat        this interface's side of the CGNAT
  commit       apply the candidate configuration
  description  what this interface is for
  dhcp         what this interface's DHCP lease is worth
  exit         leave the interface
  ip           routing-protocol settings FRR owns on this interface
  ipv4         IPv4 addressing
  ipv6         IPv6 addressing
  isis         IS-IS settings on this interface
  linux-name   another name for FRR and 'ip' to see this interface by; without one it is its own
  mac-address  the MAC this interface answers to
  mpls         forward MPLS labels on this interface (dataplane and its pair)
  mtr          ping every hop of the path, as a report
  mtu          MTU, on both the dataplane interface and its TAP; unset is 1500
  no           remove a statement from this interface
  ping         send echo requests and say what came back
  pppoe        this interface's PPPoE session, as a client
  replace      a regular expression substituted across this level
  rollback     load a committed revision into the candidate
  save         write the running configuration to disk
  show         display information
  shutdown     take the interface administratively down
  tcp-mss      lower the MSS of TCP handshakes crossing this interface, both ways; IPv6 gets 20 less
  top          go to the top of the configuration
  traceroute   the path to a host, one row per hop
  up           go up one level, or <n> levels
  urpf         drop packets whose source does not route back this way
  vlan         VLAN tag, on a sub-interface
  vrf          the routing table this interface's addresses live in; 0 takes the interface back out of one
  vrrp         stand for a service address together with the peer (RFC 5798), on the dataplane interface where the packets are
```

# Palabras que aparecen en todo nivel

| Palabra | Dónde aparece |
|---------|---------------|
| `top`, `up` | en todo nivel del modo de configuración, menos en la raíz: ahí no hay nivel superior, y el equipo rechaza las dos |
| `ping`, `traceroute`, `mtr`, `replace` | en todo nivel del modo de configuración |
| `rename` | solo donde hay algo que renombrar a partir de ahí: en la raíz, en `nat`, en `cgnat` y `nat64`, dentro de `router bgp` |

Esas seis primeras no son declaraciones de configuración: son herramientas disponibles en cualquier lugar.

# Palabras que solo aparecen en el lugar correcto

En un puerto, `member`, `lacp` y `load-balance` no aparecen. Son declaraciones de un bundle `ae<n>`, y es solo ahí donde el `?` las ofrece.

# Los bloques de enrutamiento

| Bloque | Qué ofrece el `?` |
|--------|-----------------|
| bloques que modela la VTY: `router bgp` y su familia de direcciones, `router ospf`, `router ospf6`, `router isis`, `route-map`, `rpki` y `router static` | las declaraciones modeladas, con sus argumentos |
| bloques de FRR que ella no modela (`vrf`, `key chain` y otros) | `exit` y las palabras de todo nivel; ahí vale la sintaxis de FRR, verificada por él en el momento en que usted escribe |

# Ver también

* [Descubrir comandos en el VTY: el ?, las abreviaturas y los rechazos](/s/wiki-es/doc/descubrir-comandos-en-el-vty-el-las-abreviaturas-y-los-rechazos-5Ua7HWOTAy): la visión general
* [Rechazos en el momento: interfaz que no existe y línea de FRR](/s/wiki-es/doc/rechazos-en-el-momento-interfaz-que-no-existe-y-linea-de-frr-7I5bzvlFw2): cómo FRR verifica una línea
