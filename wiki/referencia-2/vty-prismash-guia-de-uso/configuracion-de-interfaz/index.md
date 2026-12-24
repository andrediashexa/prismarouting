# Configuración de interfaz

Todo lo que se configura dentro de una interfaz: direcciones, VLAN, VRF, MTU, MAC, estado administrativo, filtro de origen, el lado del CGNAT, VRRP, OSPF e IS-IS en el puerto, loopbacks, bundles LACP y túneles. Para quienes están levantando un enlace, terminando suscriptores en VLAN o investigando un puerto que no pasa tráfico.

Se entra en una interfaz desde el modo de configuración, y se sale con `exit`:

```
prisma> configure
prisma# [edit] interface enp3s0
prisma# [edit interface enp3s0]
```

El prompt indica en qué interfaz está usted. `?` o TAB listan lo que es válido ahí dentro y nada más.

Modificar una interfaz exige la capacidad de **administrador**. La excepción es el lado del CGNAT (`cgnat inside|outside`), que una cuenta `cgnat-operator` también puede modificar.

## Lo que entiende una interfaz

| Comando | Argumento | Qué hace |
|---------|-----------|----------|
| `description` | `<texto>` | para qué sirve la interfaz, hasta 63 caracteres; aparece en `show interface description` |
| `shutdown` |           | baja la interfaz administrativamente |
| `no shutdown` |           | la vuelve a levantar |
| `ipv4 address` | `<prefijo>` | dirección IPv4; se puede repetir |
| `ipv6 address` | `<prefijo>` | dirección IPv6; se puede repetir |
| `no ipv4 address` | `<prefijo>` | elimina **una** dirección, sin tocar las demás |
| `ipv4 address dhcp` |           | la dirección IPv4, la ruta predeterminada y los servidores DNS vienen de una concesión DHCP; vea *Dirección por DHCP* más abajo |
| `dhcp default-route distance` | `<1-255>` | la distancia de la ruta predeterminada que da la concesión; sin ella, 254 |
| `mtu`   | `<576-9216>` | MTU, en la interfaz y en su par Linux; sin ella, 1500 |
| `linux-name` | `<nombre>` | **otro** nombre con el que el enrutamiento e `ip` ven esta interfaz; sin él, toda interfaz ya entra en Linux con su propio nombre |
| `vrf`   | `<1-4294967295>` | tabla de enrutamiento donde viven las direcciones; `0` saca la interfaz de una |
| `vlan`  | `<1-4094> [inner <1-4094>]` | tag de la subinterfaz |
| `mac-address` | `<xx:xx:xx:xx:xx:xx>` | la MAC a la que responde la interfaz |
| `cgnat` | `inside\|outside` | el lado de esta interfaz en el CGNAT: `inside` es por donde llegan los suscriptores, `outside` por donde sale el tráfico traducido |
| `no cgnat` |           | saca la interfaz del CGNAT |
| `no ipv6 nd suppress-ra` |           | anuncia este equipo como router en este puerto (por defecto no lo anuncia) |
| `ipv6 nd suppress-ra` |           | vuelve al valor predeterminado: no anuncia |
| `ipv6 nd nat64` | `[<X:X::X:X/M>]` | coloca el prefijo NAT64 en los anuncios (PREF64, RFC 8781), para el CLAT del suscriptor; sin prefijo, `64:ff9b::/96`; se puede repetir. Vea *El prefijo NAT64 en los anuncios* más abajo |
| `no ipv6 nd nat64` | `[<X:X::X:X/M>]` | quita ese prefijo de los anuncios, o todos |
| `urpf`  | `strict\|loose\|off` | descarta paquetes cuyo origen no vuelve por aquí |
| `vrrp`  | `<1-255> address <A.B.C.D\|X:X::X:X>` | una dirección de servicio que este equipo disputa con el par (RFC 5798); IPv4 o IPv6, sin máscara; se puede repetir. Vea *Un par de equipos* más abajo |
| `vrrp`  | `<1-255> priority <1-254>` | quién se queda con la dirección cuando los dos están bien; gana el mayor |
| `vrrp`  | `<1-255> track <interface> decrement <1-254>` | cuánto baja la prioridad cuando cae ese otro puerto |
| `no vrrp` | `<1-255>` | quita el router virtual completo de esta interfaz |
| `member`, `lacp`, `load-balance` |           | solo en un bundle `ae<n>`; vea *Bundles LACP* más abajo |
| `tunnel mode`, `tunnel source`, `tunnel destination`, `tunnel underlay vrf` |           | solo en un túnel `tun<n>`; vea *Túneles GRE e IPIP* más abajo |
| `quality probe`, `quality threshold`, `quality hold`, `quality hysteresis` |           | solo en un túnel `tun<n>`: mide el túnel como camino y lo degrada cuando está mal; vea [SD-WAN: selección de camino por calidad del enlace](/s/wiki-es/doc/sd-wan-seleccion-de-camino-por-calidad-del-enlace-W20FPSFXv3) |
| `tcp-mss` | `<536-9000>` | baja el MSS de toda conexión TCP que cruza la interfaz, en los dos sentidos; el IPv6 queda 20 por debajo. `no tcp-mss` lo quita |
| `ip ospf ...`, `ipv6 ospf6 ...` |           | OSPF y OSPFv3 en esta interfaz; vea *OSPF e IS-IS en la interfaz* más abajo |
| `ip router isis`, `ipv6 router isis` | `<instancia>` | IS-IS en esta interfaz, para IPv4 y para IPv6 |
| `isis ...` |           | ajustes de IS-IS en esta interfaz |
| `exit`  |           | sale de la interfaz |

## MTU

Una interfaz sin `mtu` queda en **1500**, el valor predeterminado del equipo desde la 0.152.1, y `no mtu` vuelve a él. Vale también para lo que crea el `commit`: una VLAN, un loopback, un bundle. En una placa que no soporta 1500, el predeterminado es el máximo de la placa.

```
interface enp3s0
 mtu 9000
 exit
```

El `mtu` cambia la interfaz del dataplane y su par en Linux, juntos. El `tcp-mss auto` de un pool se toma de la MTU de las interfaces del CGNAT: en 1500 da 1460.

En un equipo instalado **antes** de la 0.152.1 las interfaces siguen en 9000: la actualización escribió `mtu 9000` en cada una que no tenía `mtu`, y la placa sigue aceptando tramas de hasta 9000. Ahí, `no mtu` también lleva la interfaz a 1500.

## Direcciones

```
interface enp3s0
 ipv4 address 200.150.0.1/24
 ipv4 address 200.150.1.1/24
 ipv6 address 2001:db8::1/64
 exit
```

La palabra y el prefijo tienen que coincidir. `ipv6 address 10.0.0.1/24` se rechaza:

```
error: '10.0.0.1/24' is not an IPv6 prefix
```

No es un preciosismo. Sin la verificación, la dirección se aceptaría y se configuraría de forma equivocada, en silencio.

La forma del FRR, `ip address <prefijo>`, también se rechaza dentro del bloque, indicando usar `ipv4 address`: esa es la que pone la dirección en el dataplane, y el enrutamiento la ve por el par Linux. `no ip address` se sigue aceptando, para limpiar una línea que ya esté en el enrutamiento.

`no ipv4 address 200.150.1.1/24` elimina **esa** dirección. Las demás se quedan.


:::info
Al reemplazar una dirección por otra, la antigua sale antes de que entre la nueva: quien escribe las dos líneas en el mismo commit termina con una dirección, no con dos por un instante.

:::

## Dirección por DHCP

En un enlace de sucursal el proveedor suele entregar la dirección por DHCP. `ipv4 address dhcp` hace que el propio dataplane pida una concesión en esa interfaz:

```
interface enp3s0
 ipv4 address dhcp
 dhcp default-route distance 10
 exit
interface enp4s0
 ipv4 address dhcp
 dhcp default-route distance 20
 exit
```

Con la concesión llegan tres cosas:

* **la dirección**, en la interfaz del dataplane y en su par en Linux, de modo que el enrutamiento la ve como una red conectada;
* **la ruta predeterminada** hacia el router que indicó el servidor, entregada al enrutamiento con la distancia de `dhcp default-route distance`. Sin ella la distancia es 254: cualquier ruta configurada — una estática, el BGP de un túnel — le gana a la concesión. Con dos enlaces por DHCP, dé una distancia a cada uno: la menor gana y el otro enlace queda de reserva. Cuando la concesión del preferido termina, su ruta sale y el tráfico pasa al otro solo;
* **los servidores DNS** de la concesión preferida, escritos en `/etc/resolv.conf` — salvo que `dns server` esté configurado, que manda sobre cualquier concesión.

La dirección de la concesión no aparece en `show running-config` ni va al archivo guardado: lo que se configura es `ipv4 address dhcp`. Una interfaz tiene el IPv4 por DHCP o escrito, no las dos cosas — el `commit check` lo rechaza. Los loopbacks y los túneles no piden concesión. Un túnel puede seguir la dirección que dé la concesión: vea `tunnel source <interface>` en [Túneles GRE e IPIP](/s/wiki-es/doc/tuneles-gre-e-ipip-yWOBnXRzat).

Medido en laboratorio: la concesión llegó 4,4 a 4,6 segundos después del `commit`; cuando el servidor cambió la dirección, la interfaz quedó 3,1 segundos sin dirección y volvió con la nueva; cuando el servidor desapareció, la concesión expiró al final de su plazo y la ruta predeterminada pasó al otro enlace.

La concesión de cada interfaz:

```
prisma> show dhcp client
  enp3s0  bound
    address       192.0.2.106/24
    router        192.0.2.1, default route at distance 10, preferred
    server        192.0.2.1
    resolvers     192.0.2.53
    lease         120 s, renewed at 60 s, expires in 117 s
    followed by   tun0

  enp4s0  bound
    address       198.51.100.107/24
    router        198.51.100.1, default route at distance 20
    server        198.51.100.1
    resolvers     198.51.100.53
    lease         120 s, renewed at 60 s, expires in 117 s
```

`show interface <nombre>` muestra la concesión en una línea `dhcp`, y `show log kind dhcp` registra una concesión obtenida, una dirección cambiada, una concesión perdida y los túneles que siguieron el cambio.

## Dirección por PPPoE

Cuando el proveedor entrega el enlace en PPPoE - una ONT o un módem en modo bridge delante del equipo - el propio equipo marca la sesión en esa interfaz:

```
interface enp3s0
 no shutdown
 ipv4 address pppoe
 pppoe username branch1
 pppoe password <la contraseña que dio el proveedor>
 pppoe default-route distance 10
 exit
```

| Comando | Qué hace | Por defecto |
|---------|----------|-------------|
| `ipv4 address pppoe` | la IPv4 de la interfaz, la ruta por defecto y los servidores DNS del equipo vienen de una sesión PPPoE que el equipo marca en ella | ninguno     |
| `pppoe username <nombre>` | el nombre que autentica el concentrador (PAP o CHAP, el que pida) | ninguno; obligatorio |
| `pppoe password <contraseña>` | la contraseña; no vuelve a aparecer en ninguna pantalla | ninguno; obligatorio |
| `pppoe service-name <nombre>` | marca solo con un concentrador que ofrezca ese servicio | cualquiera  |
| `pppoe default-route distance <1-255>` | la distancia de la ruta por defecto que da la sesión, frente a cualquier otra ruta a 0.0.0.0/0 | 254: cualquier ruta configurada gana |
| `no ipv4 address pppoe` | deja de marcar y quita todas las líneas `pppoe` de la interfaz |             |

La sesión trae las mismas tres cosas que una concesión DHCP: **la dirección**, en una interfaz de sesión del propio equipo (`pppoe-client0`, y su par en Linux, para que el enrutamiento la vea); **la ruta por defecto** por ella, con la distancia de `pppoe default-route distance` - con un segundo enlace por DHCP o PPPoE a una distancia mayor, el tráfico pasa a él solo mientras la sesión está caída y vuelve cuando ella vuelve; y **los servidores DNS** que dio el concentrador, cuando esa ruta es la preferida y `dns server` no está configurado. El equipo vuelve a marcar solo: después de que el concentrador reinicia, cuando la sesión cae y en cada arranque.

La contraseña se guarda como una clave IPsec: `show running-config` muestra `pppoe password <set, not shown>`, y el archivo guardado la tiene, para que el equipo vuelva a marcar tras un reinicio. La dirección de la sesión no es configuración y no se guarda. Un túnel puede seguirla: `tunnel source enp3s0` toma la dirección que dio la sesión.

El `commit check` rechaza una interfaz que marca y además tiene IPv4 escrita o por DHCP, una sin usuario o sin contraseña, una que es también interfaz de acceso del servidor PPPoE (`pppoe` > `interface`), y una en una VRF:

```
error: no pppoe password
    interface enp3s0: the concentrator asks for a username and a password;
    'pppoe password <...>' gives it
```

Medido en laboratorio contra un concentrador PPPoE, con PAP y con CHAP: la sesión llevó tráfico 9 a 11 segundos después del `commit`; con el concentrador reiniciado, el equipo volvió a marcar solo y el tráfico volvió 9 a 12 segundos después de que cayó; con el concentrador caído, la ruta por defecto pasó al enlace DHCP en menos de 2 segundos y volvió a la sesión cuando volvió el concentrador - en 4 segundos, o hasta unos 20 cuando el equipo estaba entre dos intentos. El servidor PPPoE puede correr en el mismo equipo, en otra interfaz.

Cada interfaz que marca:

```
prisma> show pppoe client
  enp3s0  up
    session       1, concentrator 2a:1f:b6:65:8b:b9
    address       100.64.0.10, peer 100.64.0.1
    interface     pppoe-client0, default route at distance 10, preferred
    resolvers     192.0.2.53, 192.0.2.54
    up for        4 s
    username      branch1
    followed by   tun0
```

Cuando la sesión no sube, la pantalla dice por qué, con las palabras del protocolo: una contraseña errónea se ve como `last failure  PAP authentication failed`, un concentrador que no responde como `Timeout waiting for PADO packets`. `show interface <nombre>` tiene una línea `pppoe`, y `show log kind pppoe-client` registra cada sesión que sube, cada una perdida y cada rechazo.

## El nombre con el que el enrutamiento ve el puerto

El dataplane y el sistema operativo son dos mundos, y el enrutamiento vive en el segundo. Lo que conecta los dos es el par: la interfaz por la que el kernel, `ip` y FRR ven el puerto del dataplane.

**Toda interfaz entra en Linux con su propio nombre, por sí sola.** En cuanto una interfaz tiene un bloque `interface` - con cualquier cosa dentro, incluso solo un `no shutdown` -, aparece en `ip` y en el enrutamiento con el mismo nombre. Esto vale para placas, subinterfaces, loopbacks y placas agregadas con el equipo en funcionamiento. La `enp3s0` del dataplane es la `enp3s0` de FRR, y nada de esto aparece en la configuración: no hay ninguna línea que escribir.

El nombre es de Linux, y sus reglas se aplican: como máximo 15 caracteres y ninguna barra. Una placa que nadie nombró queda con la grafía que le da el dataplane, llena de barras, y esa Linux no la acepta. Para esa, y para quien quiere otro nombre, existe `linux-name`:

```
interface enp3s0
 linux-name vppwan0
 ipv4 address 200.150.0.1/24
 exit
```

Solo en ese caso aparece la línea en la configuración: cuando indica un nombre **diferente** del de la interfaz. Un nombre que Linux no acepta se rechaza indicando por qué:

```
error: linux-name: 'GigabitEthernet0/12/0' cannot be a Linux interface name (15 characters, no '/')
```

El par se **lee de vuelta** del equipo, no lo recuerda la VTY. Una configuración guardada por una versión anterior, que trae `linux-name enp3s0` en `interface enp3s0`, se lee normalmente, y el próximo `save` graba el archivo sin la línea. El equipo sigue exactamente igual.

El equipo no toma un nombre que Linux ya usa para otra cosa: pedir el par con un nombre ocupado falla, y haría caer el `commit` entero.

Un puerto cuyo nombre el enrutamiento no acepta - más de 16 caracteres, que es lo que recibe del dataplane una placa sin nombre - se rechaza en el `commit`, con el límite en la frase, antes de aplicar nada. En un equipo instalado esto no ocurre: toda placa reclamada conserva el nombre que tenía.

Los temas de interfaz más largos tienen página propia:

| Página | Qué trae |
|--------|----------|
| [Interfaz: subinterfaces, VRF, túneles, bundles y loopbacks](/s/wiki/doc/interfaz-subinterfaces-vrf-tuneles-bundles-y-loopbacks-6A7AzgqjXz) | VLAN, VRF, túneles GRE e IPIP, bundles LACP y loopbacks |
| [Interfaz: IPv6, par de equipos, OSPF e IS-IS](/s/wiki/doc/interfaz-ipv6-par-de-equipos-ospf-e-is-is-PU0bqbvOfC) | anuncio de router, PREF64, el par de equipos, OSPF e IS-IS |

## Estado administrativo

`shutdown` baja los dos lados: la interfaz que reenvía paquetes y el par que ve el enrutamiento. Bajar solo uno dejaría al protocolo de enrutamiento manteniendo una adyacencia sobre un puerto que dejó de reenviar: el vecino cree que el enlace está bien hasta que su propio temporizador expira, y el tráfico desaparece mientras tanto.

En un mismo commit, lo que baja se aplica **antes** de los demás cambios y lo que sube **después**: una interfaz que se está bajando deja de transportar tráfico antes de que la configuración cambie debajo de ella, y una que sube ya sube configurada.

## Cómo eliminar un ajuste: `no`

`no ?` dentro de la interfaz lista lo que se puede quitar, y después de la palabra se sigue ofreciendo el argumento - `no urpf ?` muestra `strict`, `loose` y `off`.

Quitar un ajuste **no es lo mismo que ajustarlo al valor predeterminado**: la configuración deja de decir eso, y la interfaz queda con lo que el equipo ya tenía. `mac-address aa:bb:cc:dd:ee:ff` seguido de `no mac-address` devuelve la interfaz a su propia MAC, que es lo que quiere quien escribió y se arrepintió.

La interfaz lleva dos tipos de línea: las de este equipo - `description`, `shutdown`, `mtu`, `urpf`, `vlan`, `vrf`, `mac-address`, `linux-name`, direcciones, `ipv6 nd suppress-ra`, `ipv6 nd nat64`, `cgnat`, `vrrp`, `member`, `lacp`, `load-balance` - y las de los protocolos de enrutamiento - `ip ospf ...`, `ipv6 ospf6 ...`, `ip router isis`, `isis ...`. `no` funciona en ambos, y en cada caso va a quien es dueño del ajuste.

### `no vlan` no existe, y el equipo dice qué hacer en su lugar

Una subinterfaz **es** su tag: el nombre `enp3s0.700` y la VLAN 700 son la misma información, y el equipo se niega a crear una en la que los dos discrepen. No existe, por lo tanto, una subinterfaz sin tag; lo que se quiere es eliminar la subinterfaz:

Escribir `no vlan 700` dentro de la subinterfaz se rechaza, y el rechazo dice qué hacer en su lugar:

```
error: vlan cannot be removed
    a sub-interface is named after its tag, so one without a tag is not
    something the dataplane can hold
    remove the sub-interface itself: no interface <name>
```

El rechazo viene en líneas propias, dentro del ancho de la consola: el veredicto en la primera, el motivo en el medio, y **lo que hay que escribir en su lugar en la última**. Durante un tiempo salía en una sola frase, más ancha que la pantalla, y la terminal la cortaba donde cayera, lo que ponía justamente el consejo final en cualquier lugar. Ahora la última línea es siempre la última línea.

`no vlan`, sin número, recibe el mismo rechazo: no hay tag que quitar de ninguna forma.

`no interface enp3s0.700`, en el nivel superior, elimina la subinterfaz y todo lo que estaba en ella.

## Una interfaz en detalle

`show interface` las lista todas. Al nombrar una, la respuesta cambia de tabla a informe:

```
prisma> show interface enp3s0
  enp3s0
    state       up
    mtu         9000
    addresses   200.150.0.1/24
    linux       tap4096 vppwan0
    vrf         0 (default)
    mac         02:fe:c1:ed:07:aa
    urpf        off
    cgnat       not attached
    counters
      rx bytes                     120
      punt                           2
```

Los contadores son la razón de que exista el informe. *Activo* y *activo y descartando el cuatro por ciento de lo que llega* son idénticos en una tabla, y es el segundo el que genera el ticket.

**En un equipo que forma un par, el informe dice el rol del puerto**, justo debajo del CGNAT:

```
    cgnat       in2out
    vrrp 1      master, holding the address
                100.64.3.254 on 00:00:5e:00:01:01
```

Es lo primero que importa de un puerto cuando existe un peer: si los suscriptores están en este equipo o en el otro. `show cgnat ha` lo responde para el equipo entero; aquí es para el puerto que usted ya está mirando.

Lo que aparece es el **rol vigente**, leído del dataplane; lo que se *configuró* está en `show this` y en el archivo guardado. Un puerto sin router virtual no muestra ninguna línea: la mayoría no lo tiene, y una advertencia que aparece siempre es una advertencia que nadie lee.

El nombre exacto tiene prioridad: pedir `enp3s0` en un equipo que también tiene `enp3s0.100` trae el informe de la interfaz, no la lista de las dos.

# Cómo verificarlo

* `show interface <nombre>` trae el informe, con estado, direcciones, VRF, MAC y contadores;
* `show dhcp client` muestra la concesión de cada interfaz por DHCP: dirección, router, servidor, DNS, cuándo expira y la distancia de su ruta predeterminada;
* `show interface terse` trae una línea por interfaz con **dos** columnas de estado: `Admin`, que es lo que alguien configuró, y `Link`, que es lo que está haciendo el cable: up/down es un problema de enlace, down/down es `shutdown`;
* `show interface description` muestra la descripción de todas, junto a esas dos columnas;
* `show interface utilization <nombre>` muestrea los contadores y muestra cuánto está pasando ahora, en bit/s;
* `monitor interface <nombre>` muestra lo mismo en vivo, en un gráfico por sentido redibujado cada segundo hasta `q`;
* `show running-config` muestra el bloque de la interfaz tal como el equipo lo lee de vuelta: lo que está ahí es lo que está vigente, no lo que se escribió.

# Vea también

* [Configuración de CGNAT](/s/wiki-es/doc/configuracion-de-cgnat-WTgNXqphc5) — el nivel `cgnat`, y lo que significa el lado de cada interfaz
* [Enrutamiento, SSH, usuarios y SNMP](/s/wiki-es/doc/enrutamiento-ssh-usuarios-y-snmp-aAKbYtvEg3) — los bloques `router ospf`, `router ospf6` y `router isis`
* [Alta disponibilidad](/s/wiki-es/doc/alta-disponibilidad-bjNhRjSh49) — el par de equipos y lo que preserva el VRRP
* [uRPF y orígenes falsificados](/s/wiki-es/doc/urpf-y-origenes-falsificados-E8NumaaxV4) — cuándo usar `strict` y cuándo `loose`
* [Multi-tenant con VRF](/s/wiki-es/doc/multi-tenant-con-vrf-VtS5k4vFue) — cuando cada cliente tiene su propia tabla
