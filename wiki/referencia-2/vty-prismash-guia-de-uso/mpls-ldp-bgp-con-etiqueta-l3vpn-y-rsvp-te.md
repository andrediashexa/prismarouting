# MPLS: LDP, BGP con etiqueta, L3VPN y RSVP-TE

Qué hace el equipo con MPLS y las líneas que activan cada parte. Para quien opera un núcleo MPLS, o entrega VPN de capa 3 a clientes.

## Elija lo que necesita

| Usted quiere | Use |
|--------------|-----|
| Etiquetas automáticas en todo el núcleo, siguiendo OSPF o IS-IS | LDP |
| Intercambiar etiquetas con un vecino BGP | BGP labeled-unicast |
| Separar clientes, cada uno con su tabla de rutas | L3VPN |
| Elegir por qué camino pasa un tráfico | RSVP-TE |

## Activar MPLS en la interfaz

Todo puerto por donde pasan paquetes con etiqueta necesita la línea `mpls`. Sin ella, el paquete que llega con etiqueta se descarta.

```
interface enp1s0
 mpls
 exit
```

## LDP

LDP da una etiqueta a cada ruta de OSPF o de IS-IS. El enrutamiento tiene que funcionar antes.

```
mpls ldp
 router-id 10.0.0.1
 address-family ipv4
  discovery transport-address 10.0.0.1
  interface enp1s0
  exit
 exit-address-family
 exit
```

Incluya también la interfaz que da a los suscriptores. Sin ella, el vecino no recibe etiqueta para esa red, y la vuelta del tráfico se descarta.

```
prisma> show mpls ldp neighbor
  family id               state        transport        uptime
  ipv4   10.0.1.1         OPERATIONAL  10.0.1.1         00:00:01
```

`OPERATIONAL` quiere decir que la sesión está activa. `show mpls ldp binding` lista las etiquetas intercambiadas, `show mpls ldp discovery` las interfaces que encontraron vecinos, y `show mpls table` lo que el equipo conmuta:

```
prisma> show mpls table
    label type   next hop         interface    out
       16 LDP    10.0.0.2         enp1s0       16
```

## BGP con etiqueta

```
router bgp 65001
 no bgp default ipv4-unicast
 neighbor 10.0.0.2 remote-as 65002
 address-family ipv4 labeled-unicast
  neighbor 10.0.0.2 activate
  redistribute connected
  exit
 exit
```

Dos cuidados:

* `no bgp default ipv4-unicast` va antes. Sin ella, el vecino entra en IPv4 unicast y BGP rechaza la familia con etiqueta.
* Use `redistribute connected`, no `network`. En esta familia `network` se acepta y no anuncia nada.

## L3VPN: una tabla por cliente

La VRF separa al cliente. BGP lleva sus rutas al otro PE con una etiqueta propia, encima de la del núcleo.

```
vrf red table 10
interface enp2s0
 vrf 10
 ipv4 address 10.7.7.1/24
 exit
router bgp 65001
 bgp router-id 10.0.0.1
 no bgp default ipv4-unicast
 neighbor 10.255.0.2 remote-as 65001
 neighbor 10.255.0.2 update-source enp1s0
 address-family ipv4 vpn
  neighbor 10.255.0.2 activate
  exit
 exit
router bgp 65001 vrf red
 address-family ipv4 unicast
  redistribute connected
  rd vpn export 65001:1
  rt vpn export 65001:10
  rt vpn import 65001:20
  label vpn export auto
  export vpn
  import vpn
  exit-address-family
 exit
```

| Línea | Qué hace |
|-------|----------|
| `rd vpn export` | distingue prefijos iguales de clientes diferentes |
| `rt vpn export` | la marca con que salen las rutas de esta VRF |
| `rt vpn import` | las marcas que esta VRF acepta |
| `label vpn export auto` | el equipo elige la etiqueta de la VRF |

Escriba siempre `bgp router-id` en el BGP principal. Sin él, la marca de salida (`rt vpn export`) puede ser reemplazada por el `rd`.

Los clientes IPv6 usan las mismas líneas en `address-family ipv6 vpn` y, en la VRF, `address-family ipv6 unicast`. En ese caso el núcleo y las sesiones entre los PE tienen que ser IPv6.

## RSVP-TE: el camino que usted elige

```
mpls traffic-eng router-id 10.0.0.1
mpls traffic-eng tunnel to-tail destination 10.0.1.2
mpls traffic-eng tunnel to-tail path 10.0.0.2 10.0.1.2
mpls traffic-eng tunnel to-tail steer 10.8.8.8/32
mpls traffic-eng tunnel to-tail refresh 5
```

| Línea | Qué hace | Por defecto |
|-------|----------|-------------|
| `destination` | dónde termina el túnel | obligatorio |
| `path` | cada router del camino, en orden, por su dirección en el enlace; el último es el destino | obligatorio |
| `steer` | un prefijo que pasa por el túnel; puede repetirse | ninguno     |
| `refresh` | segundos entre los mensajes que mantienen el túnel | 30          |

```
prisma> show mpls traffic-eng tunnel
  name         role     state to                    in      out next
  to-tail      ingress  up    10.0.1.2               -     1000 10.0.0.2
```

`role` dice el papel del equipo en ese túnel: `ingress` al inicio, `transit` en el medio, `egress` al final.


:::warning
Con `refresh 30`, el equipo tarda hasta 158 segundos en notar un router que murió sin avisar, y en ese tiempo se pierde el tráfico del túnel. Con `refresh 5` son 27 segundos.

:::

## Cuando un vecino desaparece

| Qué pasó | Qué hace el equipo |
|----------|--------------------|
| El enlace cae | quita la etiqueta en el momento |
| La sesión LDP se cierra | quita la etiqueta en el momento, y el tráfico sigue por IP |
| Un router del túnel RSVP-TE deja de responder | quita la etiqueta en hasta cinco veces el `refresh`, y un poco más |
| Un vecino LDP deja de responder sin cerrar la sesión | espera a que venza el tiempo del propio LDP, y entonces hace lo mismo |
| El vecino vuelve | la etiqueta y el túnel vuelven solos |

## Lo que todavía no existe

* EVPN.
* 6PE, y VPN de IPv6 sobre un núcleo solo IPv4.
* En RSVP-TE: cálculo automático del camino, reserva de ancho de banda, desvío rápido (*fast reroute*) e IPv6.
* RSVP-TE se probó entre equipos Prisma, no con routers de otros fabricantes.

## Ver también

* [Interfaz: subinterfaces, VRF, túneles, bundles y loopbacks](/s/wiki/doc/interfaz-subinterfaces-vrf-tuneles-bundles-y-loopbacks-6A7AzgqjXz)
* [Configuración de BGP](/s/wiki/doc/configuracion-de-bgp-s4fDtTXgPx)
