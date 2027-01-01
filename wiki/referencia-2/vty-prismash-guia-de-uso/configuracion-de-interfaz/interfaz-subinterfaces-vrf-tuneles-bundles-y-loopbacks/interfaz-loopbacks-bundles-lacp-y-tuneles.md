# Interfaz: loopbacks, bundles LACP y túneles

Esta página muestra tres interfaces que usted crea solo con nombrarlas: el loopback, el bundle LACP y el túnel. Úselas para tener una dirección que nunca cae, para sumar puertos o para llevar tráfico por encima de otra red.


:::info
**En pocas palabras:** `interface loop<n>` crea un loopback, `interface ae<n>` crea un bundle e `interface tun<n>` crea un túnel. `no interface <nombre>` deshace cada uno, por completo.

:::

# Loopbacks

Un **loopback** es una interfaz virtual que siempre está levantada, porque no depende de un cable.

**Para qué sirve.** Una dirección en un puerto físico desaparece junto con el puerto. Varios usos necesitan una interfaz que siempre esté levantada:

* un `router-id` de BGP, de OSPF o de IS-IS;
* un `update-source` de iBGP que sobrevive a la caída de un enlace;
* una dirección de origen de SNMP o de log que no cambia de lugar.

**Nombrar un loopback es lo que lo crea**, igual que nombrar una subinterfaz: no hay nada más en el equipo desde donde crearlo.

```
configure
 interface loop0
  ipv4 address 10.99.0.1/32
  description router-id, que uma porta não leva junto
  exit
 commit
```

* El loopback entra en Linux y en el enrutamiento con su propio nombre, `loop0`, sin ninguna línea extra, como cualquier otra interfaz.
* `loop<n>` es la escritura del propio dataplane, y el número que usted escriba es el número que recibe: `loop3` produce `loop3`, y no el próximo libre. Así la configuración y `show interface` no pueden discrepar sobre cómo se llama.
* `no interface loop0` deshace todo el camino: dirección, par e interfaz.
* `no interface` en un **puerto físico** sigue rechazándose: no es algo que una configuración pueda eliminar, y aceptar las palabras prometería lo que el `commit` no cumple.

# Bundles LACP (802.3ad)

Un **bundle** junta dos o más puertos en una sola interfaz, `ae<n>`, como en Junos. **LACP** es el protocolo que usan los dos extremos para acordar qué puertos están en el grupo.

El bundle se crea cuando se lo nombra, igual que un loopback, y cada puerto entra con `member`:

```
configure
 interface ae0
  member enp4s0
  member enp5s0
  lacp rate fast
  ipv4 address 10.9.0.1/24
  exit
 commit
```

| Comando | Qué hace | Por defecto |
|---------|----------|-------------|
| `member <puerto>` | Pone un puerto en el bundle. Se puede repetir |             |
| `lacp mode active\|passive` | Quién inicia la negociación | `active`    |
| `lacp rate fast\|slow` | LACP cada segundo o cada 30 | `slow`      |
| `load-balance l2\|l23\|l34` | Cómo se reparten los flujos entre los miembros | `l34`       |
| `no member <puerto>` | Saca el puerto del bundle |             |
| `no interface ae0` | Deshace el bundle. Los puertos vuelven a ser puertos |             |

**Dónde va cada cosa.** Las direcciones, la MTU, la descripción, OSPF, BGP y el lado del CGNAT van en `ae0`, nunca en los miembros.

El `commit` rechaza:

* un miembro que el equipo no tiene;
* un puerto en dos bundles;
* un miembro con configuración propia.


:::warning
Cambiar `lacp mode`, `lacp rate` o `load-balance` **rehace el bundle**: el balanceo se fija en la creación, y el modo y el ritmo en la entrada de cada miembro. Por eso el cambio baja el bundle por un instante. Es mejor hacerlo en una ventana.

:::

**Cómo verificar.** `show lacp` muestra el estado de cada miembro. Un miembro que está en el bundle aparece con `MUX-state: COLLECTING_DISTRIBUTING`.

Medido en un laboratorio contra un bond 802.3ad de Linux: los dos miembros negociaron y quedaron agregados de los dos lados, el tráfico atravesó el bundle y siguió atravesándolo con un miembro cortado.

# Túneles GRE e IPIP

`interface tun<n>` (de `tun0` a `tun1023`) crea un túnel, igual que un loopback o un bundle. El túnel nace cuando se lo nombra y sale con `no interface tun<n>`.

* Lo que es viene de las líneas `tunnel`: GRE o IPIP, los dos extremos y la tabla por donde viajan los paquetes externos.
* El resto (direcciones, `vrf`, `mtu`, `tcp-mss`, OSPF) es igual al de cualquier interfaz.
* Con `tunnel source <interface>`, el origen del túnel es la dirección que tenga esa interfaz, y el túnel acompaña una concesión DHCP que cambia de dirección.


:::warning
**GRE e IPIP no cifran nada**, y el equipo lo dice en cada pantalla que muestra un túnel.

:::

La página [Túneles GRE e IPIP](/s/wiki-es/doc/tuneles-gre-e-ipip-yWOBnXRzat) tiene la referencia completa.

# Ver también

* [Interfaz: subinterfaces, VRF, túneles, bundles y loopbacks](/s/wiki-es/doc/interfaz-subinterfaces-vrf-tuneles-bundles-y-loopbacks-6A7AzgqjXz) — la visión general de estos temas
* [Túneles GRE e IPIP](/s/wiki-es/doc/tuneles-gre-e-ipip-yWOBnXRzat) — la referencia completa de los túneles
