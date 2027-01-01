# GRE e IPIP: el origen que sigue a una interfaz

Esta página muestra cómo armar un túnel GRE o IPIP en un enlace cuya dirección llega por DHCP y cambia, y qué hacer en el otro extremo cuando cambia.


:::info
**En pocas palabras:** `tunnel source <interface>` hace que el túnel use la dirección que tenga la interfaz en ese momento. Este extremo se rehace solo; el otro extremo de un GRE o IPIP **no** recibe aviso y hay que cambiarle el `tunnel destination` a mano. Para un enlace con dirección que cambia, prefiera WireGuard o IPsec.

:::

# Ejemplo

```
interface tun0
 tunnel mode gre
 tunnel source enp3s0
 tunnel destination 203.0.113.2
 ipv4 address 10.255.0.1/30
 exit
```

El origen del túnel es la dirección que tenga `enp3s0`.

# Lo que el equipo hace por sí solo

| Situación | Qué pasa |
|-----------|----------|
| la concesión cambia la dirección | el equipo rehace el túnel desde la nueva, por sí solo, en 1,4 a 2 segundos |
| túnel configurado antes de que llegue la concesión | se crea sin origen, no envía nada, y se rehace cuando aparece la dirección |
| la interfaz se queda sin dirección | el túnel queda como está |

`show tunnel` muestra el origen y de quién es: `192.0.2.106, enp3s0's, followed`.

# El otro extremo no recibe aviso


:::warning
**El otro extremo de un GRE o IPIP no se entera de la dirección nueva.** Identifica el túnel por los dos extremos, y los paquetes de la dirección nueva no coinciden con nada allá hasta que se cambie su `tunnel destination`.

:::

El `commit check` avisa:

```
warning: a tunnel waits for its source's address
    tun0: enp3s0 holds none now; the tunnel is made, sends nothing, and is made
    again from the address enp3s0 takes
warning: a tunnel's far end is not told a new lease
    tun0 follows enp3s0's lease on this end; a GRE far end has no way to learn
    the new address, and its 'tunnel destination' must be changed there;
    WireGuard and IPsec learn it
```

Medido en laboratorio: con el otro extremo cambiado enseguida, el tráfico volvió de 3,5 a 5 segundos después de que cambió la dirección, en GRE y en IPIP. Para un enlace cuya dirección cambia, prefiera WireGuard o IPsec, que aprenden la dirección nueva por sí solos.

# Próximo paso

[GRE e IPIP: tablas, MTU y MSS](/s/wiki-es/doc/gre-e-ipip-tablas-mtu-y-mss-2eqIciw4wI)
