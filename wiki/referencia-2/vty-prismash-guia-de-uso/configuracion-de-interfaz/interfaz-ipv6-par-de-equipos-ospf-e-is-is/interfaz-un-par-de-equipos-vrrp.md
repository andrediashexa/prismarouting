# Interfaz: un par de equipos (VRRP)

Esta página muestra cómo dos equipos comparten una misma dirección de gateway, para que el suscriptor no note cuando uno de ellos se cae. Úsela al montar un par activo/respaldo.


:::info
**En pocas palabras:** los dos equipos tienen el mismo `vrrp <vrid> address`. El de mayor `priority` se queda con la dirección. `track` hace que la prioridad baje cuando cae el uplink, para que el otro asuma. Configure un router virtual en cada lado (suscriptores y uplink).

:::

# Cómo funciona

El **VRRP** (RFC 5798) es una elección entre dos equipos por una dirección de servicio. El suscriptor apunta a esa dirección, y no a ninguno de los dos. Aquí corre **en la interfaz del dataplane**, que es donde llegan los paquetes.

En el diagrama, observe que el CPE del suscriptor siempre envía a la misma MAC virtual: lo que cambia es el equipo que responde por ella.

```mermaid
%%{init: {"theme": "base", "themeVariables": {"fontSize": "15px", "primaryColor": "#FFFFFF", "primaryBorderColor": "#B9C8BE", "primaryTextColor": "#14211A", "lineColor": "#6F8277", "edgeLabelBackground": "#FFFFFF", "clusterBkg": "#F5F8F6", "clusterBorder": "#D5E0D8", "actorBkg": "#FFFFFF", "actorBorder": "#B9C8BE", "noteBkgColor": "#FFF6DF", "noteBorderColor": "#E5B84A", "signalColor": "#4F6157", "signalTextColor": "#14211A", "sequenceNumberColor": "#FFFFFF"}, "flowchart": {"curve": "basis", "padding": 14, "nodeSpacing": 36, "rankSpacing": 70}}}%%
flowchart LR
    subgraph ass["Suscriptores"]
        C["CPE<br/><small>gateway 100.64.3.254</small>"]
    end
    subgraph par["Par de equipos"]
        A(["<b>Prisma A</b><br/><small>priority 200<br/>master</small>"])
        B(["<b>Prisma B</b><br/><small>priority 100<br/>backup</small>"])
    end
    U["Uplink"]
    C -- "envía a la MAC virtual<br/>00:00:5e:00:01:01" --> A
    A -- "anuncia: tengo la dirección" --> B
    C -. "A cayó o perdió el uplink:<br/>B asume la MAC y envía ARP gratuito" .-> B
    A -- "track enp4s0" --> U
    B --> U
    classDef prisma fill:#2FB52F,stroke:#1E8F1E,color:#FFFFFF
    classDef ext fill:#FFF6DF,stroke:#E5B84A,color:#3A2A05
    class A,B prisma
```

# Ejemplo: los dos equipos

En el equipo A, el preferido:

```
interface enp3s0
 ipv4 address 100.64.3.252/22
 vrrp 1 address 100.64.3.254
 vrrp 1 priority 200
 vrrp 1 track enp4s0 decrement 150
 exit
```

En el otro equipo, lo mismo con su propia dirección y una prioridad menor:

```
interface enp3s0
 ipv4 address 100.64.3.251/22
 vrrp 1 address 100.64.3.254
 vrrp 1 priority 100
 vrrp 1 track enp4s0 decrement 150
 exit
```

# Qué hace cada parte

| Parte | Qué hace y por qué |
|-------|--------------------|
| `vrid` (el número después de `vrrp`) | **Tiene que ser el mismo en los dos equipos**, y distinto del de cualquier otro par en el mismo dominio de broadcast. Es el que indica de qué elección habla cada anuncio, y de él sale la MAC virtual (`00:00:5e:00:01:<vrid>`) |
| MAC virtual | **Es lo que hace que el suscriptor no necesite saber nada.** Quien asume la dirección asume también esa MAC y envía un ARP gratuito. El CPE que tenía esa dirección en su tabla ARP sigue enviando a la misma MAC, y la trama pasa a llegar al otro equipo, sin que nadie limpie la caché en ningún lado |
| `priority` | **Es su afirmación de quién debe quedarse con el servicio.** Gana el mayor, y el equipo que vuelve de un mantenimiento **retoma** la dirección, porque eso es lo que dice la configuración. 255 se rechaza: la RFC reserva ese valor para quien es dueño de la dirección, y un equipo que comparte la dirección con otro no lo es |
| `track` | **Es la falla que el resto no cubre.** Un equipo con el uplink desconectado sigue vivo y sigue anunciando: retiene la dirección del gateway y no alcanza nada. Con `track`, su prioridad baja según el decremento y el par asume |

**Elija el decremento** de forma que la caída lleve la prioridad **por debajo** de la del otro: 200 con decremento 150 queda en 50, contra los 100 del par.

**Cada lado necesita el suyo.** Una dirección que se mueve en el lado del suscriptor y no en el lado del uplink es un failover que el tráfico de vuelta no acompaña. Configure un router virtual en cada lado, con `vrid` distinto.

# IPv6 en el mismo `vrid`

**El mismo** `vrid` **sirve para IPv6** (a partir de la versión 0.153.1). Una dirección IPv6 en el mismo `vrrp <vrid>` crea el router virtual IPv6 (VRRPv3, RFC 5798) junto al IPv4, con la misma prioridad, el mismo `track` y el mismo preempt. Así el gateway IPv6 de los suscriptores cambia de equipo junto con el lado IPv4:

```
interface enp3s0
 ipv6 address 2001:db8:1200:ab00::2/56
 ipv4 address 100.64.3.252/22
 vrrp 1 address 100.64.3.254
 vrrp 1 address fe80::1
 vrrp 1 address 2001:db8:1200:ab00::1
 vrrp 1 priority 200
 vrrp 1 track enp4s0 decrement 150
 exit
```

* El router IPv6 necesita **una** dirección link-local (`fe80::...`). Es la primera que anuncia y el gateway al que apuntan los suscriptores (RFC 5798, sección 5.2.9).
* El `commit check` rechaza un router IPv6 sin link-local, y una segunda link-local se rechaza en el momento.
* La MAC virtual de IPv6 es `00:00:5e:00:02:<vrid>`, y quien asume envía un Neighbor Advertisement no solicitado.
* `show cgnat ha` muestra los dos routers del mismo `vrid`, el IPv6 marcado `ipv6`.

**El** `track` **vale para la familia del router.** El dataplane solo considera "levantada" una interfaz rastreada que tiene dirección de la familia del router.

* El equipo activa IPv6 (solo la link-local, sin anuncio de router) en la interfaz que rastrea un router IPv6.
* Para el router IPv4, la interfaz rastreada necesita una dirección IPv4, y el `commit check` avisa cuando no la tiene. Un lado de suscriptores solo IPv6, rastreado por el router IPv4 del uplink, nunca se vería levantado.

# Lo que se rechaza en el momento en que usted escribe

* Una dirección con máscara (`100.64.3.254/22`): la dirección virtual es una de las direcciones de la subred de la interfaz, no una subred.
* Prioridad 255.
* Una interfaz que se rastrea a sí misma: un puerto que cayó ya dejó de anunciar, y lo que vale la pena rastrear es el **otro** lado.

# Lo que no hace la dirección virtual

**No responde ping.** Quien no es dueño de la dirección no responde ICMP por ella, que es el comportamiento por defecto de la RFC 5798 (sección 6.4.3), y es lo que hace este equipo.

* El monitoreo debe hacer ping a la dirección **propia** de cada equipo: es la que dice si ese equipo está vivo.
* La dirección virtual solo dice cuál de los dos la tiene.
* Reenviar **a través** de ella funciona normalmente, y para eso existe.

**No sincroniza ninguna sesión.** Las conexiones en curso caen en el failover, como caen en cualquier NAT. Lo que no cambia es la dirección pública del suscriptor, porque en modo determinístico el mapeo es función de la configuración. La página [Alta disponibilidad](/s/wiki-es/doc/alta-disponibilidad-bjNhRjSh49) explica qué preserva esto y qué no.

# Cómo saber si salió bien

`show cgnat ha` muestra el rol de cada equipo:

```
prisma> show cgnat ha
  this box
    mapping fingerprint  e3b0c44298fc1c14
    pools                residencial

  role
    enp3s0 vrrp 1   master, holding the address
      address(es)        100.64.3.254
      virtual mac        00:00:5e:00:01:01
      priority           200
```

| Línea | Qué significa |
|-------|---------------|
| `mapping fingerprint` | La huella del mapeo del CGNAT de este equipo |
| `pools` | Los pools de este equipo |
| `enp3s0 vrrp 1` | El rol del puerto en ese router virtual. `master, holding the address` quiere decir que este equipo tiene la dirección |
| `address(es)` | Las direcciones virtuales |
| `virtual mac` | La MAC virtual |
| `priority` | La prioridad anunciada |

**Cuando algún puerto rastreado está caído**, la línea de la prioridad indica las dos cosas: lo que se está anunciando y lo que se configuró. Un equipo que anuncia menos de lo configurado es un equipo con un cable desconectado, y no un problema de VRRP.

`show interface <nombre>` muestra el mismo rol para un solo puerto, en la línea `vrrp`.

# Ver también

* [Interfaz: IPv6, par de equipos, OSPF e IS-IS](/s/wiki-es/doc/interfaz-ipv6-par-de-equipos-ospf-e-is-is-PU0bqbvOfC) — la visión general de estos temas
* [Alta disponibilidad](/s/wiki-es/doc/alta-disponibilidad-bjNhRjSh49) — el par de equipos y lo que preserva el VRRP
