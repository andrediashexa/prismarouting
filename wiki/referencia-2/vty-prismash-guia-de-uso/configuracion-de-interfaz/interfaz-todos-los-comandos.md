# Interfaz: todos los comandos

Esta página es la referencia rápida: todo lo que entiende una interfaz, separado por tema, con lo que hace cada comando. Úsela cuando sabe qué quiere cambiar y solo necesita la escritura correcta.


:::info
**En pocas palabras:** dentro de `interface <nombre>`, `?` o TAB muestran los comandos de esta lista que son válidos ahí. Los detalles de cada tema están en las páginas indicadas en cada sección.

:::

# Un ejemplo antes de la lista

```
interface enp3s0
 description uplink-transito
 ipv4 address 198.51.100.1/24
 mtu 9000
 urpf strict
 tcp-mss 1400
 exit
```

* `description` le da un nombre legible al puerto.
* `ipv4 address` pone la dirección.
* `mtu 9000` aumenta el tamaño máximo de trama.
* `urpf strict` descarta paquetes cuyo origen no vuelve por este puerto.
* `tcp-mss 1400` baja el tamaño de segmento de las conexiones TCP que pasan por aquí.

# Identificación y estado

| Comando | Argumento | Qué hace |
|---------|-----------|----------|
| `description` | `<texto>` | Indica para qué sirve la interfaz, hasta 63 caracteres. Aparece en `show interface description` |
| `shutdown` |           | Baja la interfaz administrativamente |
| `no shutdown` |           | Vuelve a levantar la interfaz |
| `mac-address` | `<xx:xx:xx:xx:xx:xx>` | La MAC a la que responde la interfaz |
| `linux-name` | `<nombre>` | **Otro** nombre con el que el enrutamiento e `ip` ven esta interfaz. Sin él, toda interfaz ya entra en Linux con su propio nombre. Vea [Interfaz: el nombre en Linux](/s/wiki-es/doc/interfaz-el-nombre-en-linux-linux-name-20dqTtMLQ9) |
| `exit`  |           | Sale de la interfaz |

# Direcciones

| Comando | Argumento | Qué hace |
|---------|-----------|----------|
| `ipv4 address` | `<prefijo>` | Dirección IPv4. Se puede repetir |
| `ipv6 address` | `<prefijo>` | Dirección IPv6. Se puede repetir |
| `no ipv4 address` | `<prefijo>` | Elimina **una** dirección, sin tocar las demás |
| `ipv4 address dhcp` |           | La dirección IPv4, la ruta por defecto y los servidores DNS vienen de una concesión DHCP. Vea [Interfaz: dirección por DHCP](/s/wiki-es/doc/interfaz-direccion-por-dhcp-Upf4uI7pCz) |
| `dhcp default-route distance` | `<1-255>` | La distancia de la ruta por defecto que da la concesión. Sin ella, 254 |
| `ipv4 address pppoe` y las líneas `pppoe ...` |           | La IPv4 viene de una sesión PPPoE que marca el equipo. Vea [Interfaz: dirección por PPPoE](/s/wiki-es/doc/interfaz-direccion-por-pppoe-uBXijCEXoS) |

Más detalles en [Interfaz: direcciones y MTU](/s/wiki-es/doc/interfaz-direcciones-y-mtu-vFEpP0IYB9).

# Tamaño de paquete

La **MTU** es el paquete más grande que la interfaz acepta de una vez. El **MSS** es el trozo de datos más grande que una conexión TCP pone en cada paquete.

| Comando | Argumento | Qué hace |
|---------|-----------|----------|
| `mtu`   | `<576-9216>` | MTU, en la interfaz y en su par Linux. Sin ella, 1500 |
| `tcp-mss` | `<536-9000>` | Baja el MSS de toda conexión TCP que cruza la interfaz, en los dos sentidos. El IPv6 queda 20 por debajo. `no tcp-mss` lo quita |

# Tabla de enrutamiento, VLAN y MPLS

Una **VRF** es una tabla de enrutamiento separada, como un router dentro del router.

| Comando | Argumento | Qué hace |
|---------|-----------|----------|
| `vrf`   | `<1-4294967295>` | La tabla de enrutamiento donde viven las direcciones. `0` saca la interfaz de una |
| `vlan`  | `<1-4094> [inner <1-4094>]` | El tag de la subinterfaz |
| `mpls`  |           | Reenvía etiquetas MPLS en esta interfaz, en el plano de datos y en el par del kernel. `no mpls` apaga los dos. El kernel necesita tener `mpls_router` cargado y `net.mpls.platform_labels` distinto de cero; si no, el equipo lo rechaza indicando cuál falta |

VLAN y VRF están en [Interfaz: subinterfaces, VRF, túneles, bundles y loopbacks](/s/wiki-es/doc/interfaz-subinterfaces-vrf-tuneles-bundles-y-loopbacks-6A7AzgqjXz).

# Seguridad y CGNAT

El **uRPF** verifica si el origen de cada paquete volvería por el mismo puerto. Esto bloquea direcciones de origen falsificadas.

| Comando | Argumento | Qué hace |
|---------|-----------|----------|
| `urpf`  | `strict\|loose\|off` | Descarta paquetes cuyo origen no vuelve por aquí |
| `cgnat` | `inside\|outside` | El lado de esta interfaz en el CGNAT: `inside` es por donde llegan los suscriptores, `outside` es por donde sale el tráfico traducido |
| `no cgnat` |           | Saca la interfaz del CGNAT |

# Anuncio de router IPv6

| Comando | Argumento | Qué hace |
|---------|-----------|----------|
| `no ipv6 nd suppress-ra` |           | Anuncia este equipo como router en este puerto (por defecto no lo anuncia) |
| `ipv6 nd suppress-ra` |           | Vuelve al valor por defecto: no anuncia |
| `ipv6 nd nat64` | `[<X:X::X:X/M>]` | Coloca el prefijo NAT64 en los anuncios (PREF64, RFC 8781), para el CLAT del suscriptor. Sin prefijo, `64:ff9b::/96`. Se puede repetir |
| `no ipv6 nd nat64` | `[<X:X::X:X/M>]` | Quita ese prefijo de los anuncios, o todos |

Detalles en [Interfaz: IPv6, par de equipos, OSPF e IS-IS](/s/wiki-es/doc/interfaz-ipv6-par-de-equipos-ospf-e-is-is-PU0bqbvOfC).

# Par de equipos (VRRP)

El **VRRP** permite que dos equipos se disputen una misma dirección de gateway: si uno cae, el otro asume.

| Comando | Argumento | Qué hace |
|---------|-----------|----------|
| `vrrp`  | `<1-255> address <A.B.C.D\|X:X::X:X>` | Una dirección de servicio que este equipo disputa con el par (RFC 5798). IPv4 o IPv6, sin máscara. Se puede repetir |
| `vrrp`  | `<1-255> priority <1-254>` | Quién se queda con la dirección cuando los dos están bien. Gana el mayor |
| `vrrp`  | `<1-255> track <interface> decrement <1-254>` | Cuánto baja la prioridad cuando cae ese otro puerto |
| `no vrrp` | `<1-255>` | Quita el router virtual completo de esta interfaz |

Detalles en [Interfaz: IPv6, par de equipos, OSPF e IS-IS](/s/wiki-es/doc/interfaz-ipv6-par-de-equipos-ospf-e-is-is-PU0bqbvOfC).

# Protocolos de enrutamiento

| Comando | Argumento | Qué hace |
|---------|-----------|----------|
| `ip ospf ...`, `ipv6 ospf6 ...` |           | OSPF y OSPFv3 en esta interfaz |
| `ip router isis`, `ipv6 router isis` | `<instancia>` | IS-IS en esta interfaz, para IPv4 y para IPv6 |
| `isis ...` |           | Ajustes de IS-IS en esta interfaz |

La lista completa de cada protocolo está en [Interfaz: IPv6, par de equipos, OSPF e IS-IS](/s/wiki-es/doc/interfaz-ipv6-par-de-equipos-ospf-e-is-is-PU0bqbvOfC).

# Solo en bundles y túneles

| Comando | Válido en | Qué hace |
|---------|-----------|----------|
| `member`, `lacp`, `load-balance` | bundle `ae<n>` | Los puertos del bundle y cómo negocia y reparte los flujos. Vea [Interfaz: subinterfaces, VRF, túneles, bundles y loopbacks](/s/wiki-es/doc/interfaz-subinterfaces-vrf-tuneles-bundles-y-loopbacks-6A7AzgqjXz) |
| `tunnel mode`, `tunnel source`, `tunnel destination`, `tunnel underlay vrf` | túnel `tun<n>` | El tipo de túnel y los dos extremos. Vea [Túneles GRE e IPIP](/s/wiki-es/doc/tuneles-gre-e-ipip-yWOBnXRzat) |
| `quality probe`, `quality threshold`, `quality hold`, `quality hysteresis` | túnel `tun<n>` | Mide el túnel como camino y lo degrada cuando está mal. Vea [SD-WAN: selección de camino por calidad del enlace](/s/wiki-es/doc/sd-wan-seleccion-de-camino-por-calidad-del-enlace-W20FPSFXv3) |

# Ver también

* [Configuración de interfaz](/s/wiki-es/doc/configuracion-de-interfaz-5s5Ar68nsg) — la visión general y la guía de las páginas
