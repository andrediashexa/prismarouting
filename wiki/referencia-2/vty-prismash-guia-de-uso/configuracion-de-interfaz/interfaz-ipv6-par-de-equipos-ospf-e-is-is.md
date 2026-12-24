# Interfaz: IPv6, par de equipos, OSPF e IS-IS

El anuncio de router IPv6, el PREF64, la dirección que pasa de un equipo al otro y OSPF e IS-IS en la interfaz. Esta página forma parte de [Configuración de interfaz](/s/wiki/doc/configuracion-de-interfaz-5s5Ar68nsg).

## Anuncio de router IPv6

Una interfaz con dirección IPv6 **no anuncia** este equipo como router. Ese es el valor predeterminado, y es deliberado: en un puerto orientado al suscriptor, anunciar sería un segundo gateway para todos los que reciben un prefijo por DHCPv6-PD, junto al router que el suscriptor ya usa.

En los puertos en los que el anuncio tiene sentido —un uplink, un tránsito, un puerto orientado a otros routers— actívelo como excepción:

```
interface enp3s0
 no ipv6 nd suppress-ra
 exit
```

Activado, el anuncio sale cada 200 segundos con una validez de 600 segundos, más tres anuncios iniciales en cuanto se activa. `show running-config` muestra la línea solo en las interfaces donde se escribió, porque en las demás es el valor predeterminado.


:::info
`ipv6 nd suppress-ra` también se acepta. No cambia nada —dice en voz alta lo que ya vale— y sirve para dejar la intención escrita en la configuración, o para deshacer la excepción en una interfaz donde se activó.

:::

## El prefijo NAT64 en los anuncios (PREF64, 464XLAT)

En un acceso solo IPv6 atendido por un pool NAT64, el suscriptor todavía tiene programas que solo hablan IPv4: un juego, un cliente VPN, una aplicación que abre una conexión a una dirección IPv4 escrita literalmente. El 464XLAT (RFC 6877) lo resuelve con un **CLAT** del lado del suscriptor —en su router o en el celular—, que traduce ese IPv4 a IPv6 dirigido al prefijo NAT64, y el pool NAT64 de este equipo lo traduce de vuelta. Para eso el CLAT necesita saber **cuál** es el prefijo, y en una red con más de un pool, o con un prefijo que no es `64:ff9b::/96`, no tiene forma de adivinarlo.

El equipo se lo dice, en los propios anuncios de router —la opción PREF64 de la RFC 8781—, en la interfaz orientada a los suscriptores:

```
interface enp4s0
 no ipv6 nd suppress-ra
 ipv6 nd nat64 64:ff9b:1::/48
 exit
```

El prefijo es el `nat64-prefix` de un pool NAT64 de este equipo (vea [Configuración de pool](/s/wiki-es/doc/configuracion-de-pool-Y3cACG9QHA)). Sin prefijo, `ipv6 nd nat64` anuncia `64:ff9b::/96`; la línea se puede repetir, un prefijo en cada una. Los tamaños aceptados son los de la RFC 6052: `/32`, `/40`, `/48`, `/56`, `/64` o `/96`.

El `commit check` rechaza dos cosas, cada una indicando qué hacer:

* `ipv6 nd nat64` en una interfaz que **no anuncia**: sin `no ipv6 nd suppress-ra` no hay anuncio que lleve el prefijo;
* un prefijo que **ningún pool NAT64 traduce**: el CLAT que aprendiera ese prefijo enviaría el IPv4 del suscriptor a un destino que el equipo descarta. El rechazo lista los prefijos que usan los pools de este equipo.

**Quien envía ese anuncio es FRR, no el dataplane.** El anuncio de VPP no tiene la opción PREF64; el de FRR sí, y sale por el mismo puerto. En una interfaz con `ipv6 nd nat64` el equipo pasa el anuncio a FRR y desactiva el del dataplane, para que el suscriptor escuche a **un solo** router, con el prefijo en cada anuncio. Al quitar el `ipv6 nd nat64`, el anuncio vuelve al dataplane. Usted no necesita escribir nada en FRR: las líneas son del equipo, y `show running-config` las muestra dentro del bloque de la interfaz y nunca en la parte de enrutamiento.


:::info
El CLAT también puede aprender el prefijo preguntando `ipv4only.arpa` a un resolvedor DNS64 (RFC 7050). Este equipo no es el resolvedor del suscriptor: el DNS64 que usted opera debe sintetizar con **el mismo** prefijo que anuncia el equipo, o los dos métodos discrepan.

:::

## Un par de equipos y la dirección que pasa de uno al otro

Dos equipos, una dirección de servicio, y el suscriptor apuntando a ella en lugar de a cualquiera de los dos. Es el VRRP de la RFC 5798, y aquí se ejecuta **en la interfaz del dataplane**, que es donde llegan los paquetes:

```
interface enp3s0
 ipv4 address 100.64.3.252/22
 vrrp 1 address 100.64.3.254
 vrrp 1 priority 200
 vrrp 1 track enp4s0 decrement 150
 exit
```

En el otro equipo, lo mismo con su dirección y una prioridad menor:

```
interface enp3s0
 ipv4 address 100.64.3.251/22
 vrrp 1 address 100.64.3.254
 vrrp 1 priority 100
 vrrp 1 track enp4s0 decrement 150
 exit
```

**El** `**vrid**` **tiene que ser el mismo en los dos equipos**, y distinto del de cualquier otro par en el mismo dominio de broadcast: es el que indica de qué elección habla cada anuncio, y de él sale la MAC virtual (`00:00:5e:00:01:<vrid>`).

**La MAC virtual es lo que hace que el suscriptor no necesite saber nada.** Quien asume la dirección asume también esa MAC y envía un ARP gratuito. El CPE que tenía esa dirección en la tabla ARP sigue enviando a la misma MAC, y la trama pasa a llegar al otro equipo, sin que nadie limpie la caché en ningún lugar.

`**priority**` **es su afirmación de quién debe quedarse con el servicio.** Gana el mayor, y el equipo que vuelve de un mantenimiento **recupera** la dirección, porque eso es lo que dice la configuración. 255 se rechaza: la RFC reserva ese valor para el dueño de la dirección, y un equipo que comparte la dirección con otro no lo es.

`**track**` **es la falla que el resto no cubre.** Un equipo con el uplink arrancado sigue vivo y sigue anunciando: retiene la dirección del gateway y no alcanza nada. Con `track`, su prioridad baja por el decremento y el par asume. Elija el decremento de forma que la caída lleve la prioridad **por debajo** de la del otro: 200 con decremento 150 queda en 50, contra los 100 del par.

**El mismo** `**vrid**` **sirve para IPv6** (a partir de la versión 0.153.1). Una dirección IPv6 en el mismo `vrrp <vrid>` crea el router virtual IPv6 (VRRPv3, RFC 5798) junto al IPv4, con la misma prioridad, el mismo `track` y el mismo preempt; así el gateway IPv6 de los suscriptores cambia de equipo junto con el lado IPv4:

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

El router IPv6 necesita **una** dirección link-local (`fe80::...`), que es la primera que anuncia y el gateway al que apuntan los suscriptores (RFC 5798, sección 5.2.9); el `commit check` rechaza un router IPv6 sin ella, y una segunda link-local se rechaza en el acto. La MAC virtual de IPv6 es `00:00:5e:00:02:<vrid>`, y quien asume envía un Neighbor Advertisement no solicitado. `show cgnat ha` muestra los dos routers del mismo `vrid`, el IPv6 marcado como `ipv6`.

**El** `**track**` **vale para la familia del router.** El dataplane solo considera "activa" una interfaz rastreada que tiene una dirección de la familia del router. El equipo activa IPv6 (solo la link-local, sin anuncio de router) en la interfaz que rastrea un router IPv6; para el router IPv4, la interfaz rastreada necesita una dirección IPv4, y el `commit check` lo advierte cuando no la tiene: un lado de suscriptores solo IPv6 rastreado por el router IPv4 del uplink nunca se vería activo.

**Lo que se rechaza en el momento en que usted lo escribe:** una dirección con máscara (`100.64.3.254/22`: la dirección virtual es una de las direcciones de la subred de la interfaz, no una subred), la prioridad 255, y una interfaz que se rastrea a sí misma: un puerto que cayó ya dejó de anunciar, y lo que conviene rastrear es el **otro** lado.

**Cada lado necesita el suyo.** Una dirección que se mueve en el lado del suscriptor y nada en el lado del uplink es un failover que el tráfico de vuelta no acompaña: configure un router virtual en cada lado, con un `vrid` diferente.

### Lo que la dirección virtual no hace

**No responde ping.** Quien no es dueño de la dirección no responde ICMP por ella, que es el comportamiento predeterminado de la RFC 5798 (sección 6.4.3), y es lo que hace este equipo. El monitoreo debe hacer ping a la dirección **propia** de cada equipo, que es la que dice si ese equipo está vivo; la dirección virtual solo dice cuál de los dos la tiene. Reenviar **a través** de ella funciona normalmente, y para eso existe.

**No sincroniza ninguna sesión.** Las conexiones en curso caen en el failover, como caen en cualquier NAT. Lo que no cambia es la dirección pública del suscriptor, porque en modo determinístico el mapeo es función de la configuración; la página de alta disponibilidad explica qué preserva esto y qué no.

### Cómo ver el rol de cada equipo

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

Cuando algún puerto rastreado está caído, la línea de la prioridad dice las dos cosas —lo que se está anunciando y lo que se configuró— porque un equipo que anuncia menos de lo configurado es un equipo con un cable desconectado, y no un problema de VRRP.

## OSPF e IS-IS en la interfaz

Los protocolos de enrutamiento entran en el puerto mediante declaraciones dentro del propio bloque `interface`, que es donde FRR las guarda. Estas van al enrutamiento palabra por palabra; las de la tabla del principio de la página las aplica el equipo en el dataplane.

```
interface enp4s0
 ip ospf area 0
 ip ospf network point-to-point
 ip ospf cost 10
 ip router isis CORE
 isis network point-to-point
 isis metric 100
 exit
```

### OSPF (`ip ospf ...`)

| Comando | Argumento | Qué hace |
|---------|-----------|----------|
| `ip ospf area` | `<área>`  | ejecuta OSPF en esta interfaz, en esta área |
| `ip ospf cost` | `<1-65535>` | el costo de esta interfaz |
| `ip ospf network` | `point-to-point\|broadcast` | `point-to-point` evita la elección de DR, que es lo que quiere un enlace de tránsito; `broadcast` es el predeterminado en Ethernet |
| `ip ospf hello-interval` | `<1-65535>` | segundos entre hellos |
| `ip ospf dead-interval` | `<1-65535>` | segundos hasta que el vecino se da por caído |
| `ip ospf priority` | `<0-255>` | la prioridad de este equipo en la elección de DR |
| `ip ospf authentication` | `message-digest\|null` | MD5, o ninguna, sobrescribiendo la del área |
| `ip ospf authentication-key` | `<clave>` | la clave en texto; nunca se vuelve a mostrar |
| `ip ospf message-digest-key` | `<1-255> md5 <clave>` | una clave MD5; nunca se vuelve a mostrar |
| `ip ospf passive` |           | ejecuta OSPF aquí y no envía hello |
| `ip ospf bfd` |           | supervisa la adyacencia con BFD |
| `ip ospf mtu-ignore` |           | no compara la MTU en el intercambio de base: la salida cuando los dos lados discrepan y no se pueden igualar |

### OSPFv3 (`ipv6 ospf6 ...`)

| Comando | Argumento | Qué hace |
|---------|-----------|----------|
| `ipv6 ospf6 area` | `<área>`  | ejecuta OSPFv3 en esta interfaz, en esta área; es la **única** forma de poner una interfaz en OSPFv3 |
| `ipv6 ospf6 cost` | `<1-65535>` | el costo de esta interfaz |
| `ipv6 ospf6 network` | `point-to-point\|broadcast` | como en OSPF |
| `ipv6 ospf6 passive` |           | ejecuta OSPFv3 aquí y no envía hello |
| `ipv6 ospf6 bfd` |           | supervisa la adyacencia con BFD |
| `ipv6 ospf6 mtu-ignore` |           | no compara la MTU |

`ipv6 ospf6 hello-interval`, `dead-interval` y `priority` también se aceptan, en la grafía de FRR, pero el `?` no los ofrece: escritos con el valor predeterminado, FRR no los guarda.

### IS-IS

| Comando | Argumento | Qué hace |
|---------|-----------|----------|
| `ip router isis` | `<instancia>` | ejecuta IS-IS para IPv4 en esta interfaz |
| `ipv6 router isis` | `<instancia>` | ejecuta IS-IS para IPv6 en esta interfaz, en la topología que tenga la instancia |
| `isis circuit-type` | `level-1\|level-2-only\|level-1-2` | en qué niveles participa esta interfaz |
| `isis network point-to-point` |           | sin elección de DIS ni pseudonodo; configurado de un solo lado, la adyacencia no se levanta |
| `isis metric` | `<0-16777215> [level-1\|level-2]` | la métrica de esta interfaz; por encima de 63 exige `metric-style wide` en la instancia |
| `isis passive` |           | anuncia la interfaz y no envía hello |
| `isis hello-interval` | `<1-600>` | segundos entre hellos |
| `isis hello-multiplier` | `<2-100>` | cuántos hellos perdidos hasta que el vecino cae |
| `isis password` | `clear\|md5 <contraseña>` | autenticación de esta interfaz; nunca se vuelve a mostrar |
| `isis bfd` |           | supervisa la adyacencia con BFD |

Las claves y contraseñas aparecen como `<set, not shown>` en `show this`, `show configuration` y `show running-config`. La configuración guardada y las revisiones de rollback guardan el valor real; de lo contrario, un rollback no podría restaurarlo.

El bloque del protocolo (`router ospf`, `router ospf6`, `router isis`) está en [Enrutamiento, SSH, usuarios y SNMP](/s/wiki-es/doc/enrutamiento-ssh-usuarios-y-snmp-aAKbYtvEg3).

## La placa entregada al dataplane no es una de estas

`interface <nombre>` configura una interfaz que el dataplane **ya tiene**. Qué placa física recibe es otra decisión, un nivel más abajo, y vive en la parte superior del modo de configuración:

```
prisma> configure
prisma# [edit] system
prisma# [edit system] dataplane
prisma# [edit system / dataplane] interface enp2s0
prisma# [edit system / dataplane] commit
```

La diferencia es práctica. En un equipo que todavía no recibió ninguna placa, el dataplane no tiene ninguna interfaz, así que no hay `interface <nombre>` en la que entrar, y `show interface` está vacío justamente cuando usted necesita elegir. Por eso el nombre aquí es el que **Linux** le da a la placa, y quien lista los candidatos es el propio `?`.

| Comando | Argumento | Qué hace |
|---------|-----------|----------|
| `interface`, en `system` > `dataplane` | `<placa>` | entrega esta placa al dataplane en su próximo inicio |
| `no interface`, en el mismo nivel |           | el equipo deja de tomar placas: estado seguro, alcanzable por red |

El `commit` guarda la elección, recalcula el ajuste de arranque y **no reinicia el dataplane**: la entrega tira todas las sesiones del equipo, incluida la suya, así que la ventana la elige usted. Un nombre que Linux no tiene se rechaza en el momento en que usted lo escribe, con la lista de las placas que sí tiene; el caso, con lo que imprime el equipo, está en [Primeros pasos](/s/wiki-es/doc/primeros-pasos-1atRsTUyKZ).

La placa que lleva la ruta default **no** se rechaza: un equipo nuevo se configura en la consola, y es el ajuste de arranque el que, en el arranque que entrega la placa, lee el camino de vuelta por ella y rechaza la placa si no logra leerlo.

`system dataplane restart`, en el modo operativo, es otra cosa: reinicia el dataplane que ya existe, sin cambiar de placa.

## Placa agregada con el equipo en funcionamiento

El dataplane solo toma placas por DPDK cuando **se inicia**. Para una placa agregada en el hipervisor con el equipo en funcionamiento, el equipo no espera al próximo arranque, y tampoco reinicia el dataplane por sí solo: un reinicio tira el CGNAT entero, con el bloque de puertos y las sesiones de todos los suscriptores.

En su lugar, **conecta la placa al dataplane en funcionamiento mediante AF_XDP**, que lee la placa por el driver del kernel. La placa reenvía en el acto, y nadie pierde sesiones.

**Lo que el equipo hace por sí solo**, segundos después de que aparece la placa:

* verifica si la regla del arranque tomaría esa placa. La placa reservada para gestión, el `PRISMA_DATAPLANE_IF` y la placa que tiene dirección o la ruta default siguen siendo de Linux, exactamente como en el arranque;
* conecta la placa con el **mismo nombre** que le dio Linux (`enp5s0`, por ejemplo) y con su propia MAC.

**Lo que usted hace** es configurar la placa como cualquier otra: `interface enp5s0`, la dirección y `no shutdown`. Entra en Linux y en el enrutamiento con su propio nombre, como las demás. `show interface` advierte, debajo del conteo, que está en AF_XDP y qué la lleva a DPDK.

**Pasar la placa a DPDK** es una decisión suya, en la ventana que usted elija:

```
prisma> system dataplane restart
```

**Ejecute** `**save**` **antes.** Lo que vuelve después del reinicio es la configuración **guardada**, y el comando advierte si hay algo confirmado y no guardado. Dice lo que cuesta y reinicia el dataplane. La placa vuelve por DPDK, con el mismo nombre y la misma configuración, junto con las demás placas de datos. Medido en una VM: el reenvío se detuvo durante 18 segundos y volvió sin pérdidas. Un reinicio del equipo hace lo mismo.


:::info
**El costo de AF_XDP es velocidad, no corrección.** En una placa virtio con una sola cola, el propio kernel advierte que el envío queda en un modo más lento. Para una placa que va a transportar suscriptores en volumen, déjela en AF_XDP solo hasta la próxima ventana.

:::

# Ver también

* [Configuración de interfaz](/s/wiki/doc/configuracion-de-interfaz-5s5Ar68nsg) — la página que reúne este tema
