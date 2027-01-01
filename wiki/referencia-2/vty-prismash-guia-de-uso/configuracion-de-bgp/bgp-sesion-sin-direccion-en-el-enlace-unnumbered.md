# BGP: sesión sin dirección en el enlace (unnumbered)

Esta página muestra cómo levantar un tránsito o peering con un vecino directamente conectado sin gastar un /30 en el enlace. La sesión levanta por la dirección de enlace local (IPv6 `fe80::`) que ya tienen los dos lados, y el vecino es la **interfaz**.


:::info
**En pocas palabras:** `neighbor <interfaz> interface remote-as external`. Use el nombre con el que el enrutamiento conoce la interfaz. El otro lado debe enviar anuncios de router (RA); sin ellos la sesión queda en Idle con AS 0.

:::

# Un ejemplo comentado

```
router bgp 65000
 neighbor vppwan0 interface remote-as external
 address-family ipv4 unicast
  neighbor vppwan0 activate
 exit-address-family
 exit
```

* `neighbor vppwan0 interface`: el vecino es quien está del otro lado de `vppwan0`.
* `remote-as` va en la misma línea, y acepta `external`, `internal` o el número de AS. `external` es el caso común: sirve cualquier AS diferente del suyo, que es exactamente lo que se quiere en un enlace punto a punto donde el otro lado es quien dice quién es.
* `activate` en la familia IPv4: la sesión transporta IPv4. Las rutas IPv4 sobre una sesión IPv6 son lo que trata `capability extended-nexthop` (vea [BGP: comandos de router bgp y del vecino](/s/wiki-es/doc/bgp-comandos-de-router-bgp-y-del-vecino-PR6yT0WY7i)).

## Con peer group

La forma con peer group es la misma:

```
 neighbor UPLINKS peer-group
 neighbor UPLINKS remote-as external
 neighbor vppwan0 interface peer-group UPLINKS
```

# Qué nombre de interfaz usar

El nombre allí es el nombre con el que **el enrutamiento** conoce la interfaz: el mismo que vale en `passive-interface` y en las estrofas de OSPF e IS-IS. Una interfaz de `linux_cp` responde a más de un nombre, y quien escriba el nombre del dataplane recibe una advertencia que indica cuál es el otro:

```
warning: FRR knows this interface as vppwan0, not host-veth-vpp: written this
    way the session has nothing to run over
    neighbor host-veth-vpp interface remote-as external
```

**Cómo leer la advertencia:** el motivo va primero y la sentencia rechazada va al final, en una línea propia. La sentencia es lo que usted va a buscar en `show configuration` y volver a escribir, así que sale completa y de una sola pieza; el motivo se corta al ancho de la consola.

# Cuando la sesión queda en Idle con AS 0


:::warning
El enlace debe transportar los anuncios de router del vecino (router advertisement) para que el enrutamiento descubra la dirección de enlace local del otro lado. Así es como una sesión sin dirección encuentra con quién hablar. Sin eso, la sesión queda en Idle con AS 0, aun con toda la configuración correcta.

:::

* De este lado no hay nada que habilitar: lo que llega por la interfaz se entrega al enrutamiento.
* Si la sesión queda en Idle con AS 0, lo que falta está del otro lado o en el camino: un vecino que no anuncia, o un enlace que no entrega el multicast de enlace local.

# Cómo saber si salió bien

* `show bgp summary`: la sesión debe salir de Idle y mostrar el AS del vecino.
* `show bgp neighbors <interfaz>`: muestra la dirección aprendida cuando llega, y `(unspec)` mientras no ha llegado.

# Ver también

* [Configuración de BGP](/s/wiki-es/doc/configuracion-de-bgp-s4fDtTXgPx) — la visión general
* [BGP: lo que se rechaza antes del enrutamiento](/s/wiki-es/doc/bgp-lo-que-se-rechaza-antes-del-enrutamiento-mn3jkySStQ) — sesión sin dirección apuntada a una interfaz que no existe
