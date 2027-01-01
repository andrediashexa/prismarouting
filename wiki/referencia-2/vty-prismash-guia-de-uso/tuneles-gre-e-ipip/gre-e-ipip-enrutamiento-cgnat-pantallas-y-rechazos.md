# GRE e IPIP: enrutamiento, CGNAT, pantallas y rechazos

Esta página muestra cómo correr BGP, OSPF y BFD dentro de un túnel GRE o IPIP, el cuidado en un equipo que también hace CGNAT, lo que muestran las pantallas y lo que rechaza el `commit check`.


:::info
**En pocas palabras:** el túnel aparece en Linux con su propio nombre, así que los protocolos de enrutamiento lo ven sin nada más. En un equipo con CGNAT, el tráfico de suscriptor que entra en el túnel se traduce, a menos que el pool tenga `bypass destination`.

:::

# Enrutamiento por dentro

El túnel entra en Linux con su propio nombre, como cualquier interfaz con bloque, así que BGP, OSPF y BFD lo ven sin nada más:

```
interface tun0
 ip ospf network point-to-point
 ip ospf bfd
 exit
router bgp 4200000001
 neighbor 10.255.0.2 remote-as external
 neighbor 10.255.0.2 bfd
 exit
```

Medido en laboratorio con dos equipos, la WAN en la tabla 10, un túnel GRE y uno IPIP: BGP establecido y OSPF `Full` por los dos, BFD arriba por los dos, las rutas de cada protocolo en la tabla de reenvío y tráfico entre los equipos. Y de nuevo, igual, después de `save`, con los dos equipos reiniciados y la configuración guardada cargada.

# En un equipo que también hace CGNAT


:::warning
**El tráfico de un suscriptor que entra en el túnel se traduce.** El otro lado ve la dirección del pool, no la del suscriptor, y no puede llegar hasta él. Los paquetes del propio túnel no se ven afectados. Para que el tráfico del túnel no se traduzca, el pool necesita `bypass destination <red del otro lado>`. El equipo no lo hace por sí solo; `show tunnel` lo recuerda en un equipo que tiene pool.

:::

# Lo que muestran las pantallas

`show tunnel`, o `show tunnel tun0` para uno solo:

```
prisma> show tunnel
  tun0  gre, NOT ENCRYPTED
    source        192.0.2.1
    destination   192.0.2.2
    underlay vrf  10
    state         up
    addresses     10.255.0.1/30
    mtu           1476, 1500 on the underlay (24 bytes of gre)
    linux         tun4099 tun0
    tcp-mss       1436
    encryption    none: what this tunnel carries crosses the underlay in clear
```

| Dónde más mirar | Qué muestra |
|-----------------|-------------|
| `show interface` | lista el túnel con las otras interfaces y dice debajo de la tabla `tun0: tunnel, gre, NOT ENCRYPTED; 'show tunnel' says more` |
| `show interface tun0` | la línea `tunnel` con el tipo y los extremos, junto a los contadores |
| `show running-config` | el bloque tal como el equipo lo vuelve a leer |
| SNMP            | el túnel es una fila propia de la IF-MIB, con `ifType` `tunnel(131)` y el nombre `tun0` |
| API de gestión  | la interfaz tiene `kind` `tunnel`, y las líneas `tunnel` vienen en el área `tunnels` |

# Lo que rechaza el `commit check`

| Rechazo | Por qué |
|---------|---------|
| `interface tun0: no tunnel mode` (o `source`, `destination`) | el túnel se crea con las tres a la vez |
| `interface tun0: source and destination differ in family` | el paquete de fuera tiene un solo encabezado, IPv4 o IPv6 |
| `interface tun0: source and destination are one address` | una dirección no puede ser los dos extremos |
| `interface tun1: a tunnel already made` | dos túneles del mismo tipo, con los mismos extremos y la misma tabla, son un solo túnel para el equipo; un GRE y un IPIP entre las mismas direcciones pueden coexistir |
| `only a tun<n> tunnel takes tunnel statements` | una línea `tunnel` en un puerto, en un loopback o en un bundle |

# Cómo saber si salió bien

`show tunnel tun0` con `state up`, y el vecino BGP u OSPF establecido por el túnel.

# Ver también

* [Túneles GRE e IPIP](/s/wiki-es/doc/tuneles-gre-e-ipip-yWOBnXRzat): la visión general
* [Configuración de BGP](/s/wiki-es/doc/configuracion-de-bgp-s4fDtTXgPx): el vecino y el BFD
* [Configuración de pool](/s/wiki-es/doc/configuracion-de-pool-Y3cACG9QHA): el `bypass destination`
