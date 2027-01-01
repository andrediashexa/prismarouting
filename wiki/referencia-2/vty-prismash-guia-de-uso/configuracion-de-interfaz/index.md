# Configuración de interfaz

Esta página muestra cómo configurar una interfaz en la VTY: direcciones, VLAN, VRF, MTU, MAC, estado administrativo, filtro de origen, el lado del CGNAT, VRRP, OSPF e IS-IS en el puerto, loopbacks, bundles LACP y túneles. Úsela cuando esté levantando un enlace, terminando suscriptores en VLAN o investigando un puerto que no pasa tráfico.


:::info
**En pocas palabras:** usted entra en la interfaz con `interface <nombre>`, escribe las líneas que quiere, sale con `exit` y aplica con `commit`. Cada tema tiene su propia página, listada en la guía de abajo.

:::

# Cómo entrar en una interfaz

Usted entra en una interfaz desde el modo de configuración, y sale con `exit`:

```
prisma> configure
prisma# [edit] interface enp3s0
prisma# [edit interface enp3s0]
```

El prompt indica en qué interfaz está usted. `?` o TAB listan lo que es válido ahí dentro, y nada más.

Modificar una interfaz exige la capacidad de **administrador**. La excepción es el lado del CGNAT (`cgnat inside|outside`), que una cuenta `cgnat-operator` también puede modificar.

# Un ejemplo completo

Este ejemplo levanta un uplink con descripción, dirección IPv4 e IPv6 y una MTU mayor. Cada línea está comentada justo debajo.

```
prisma> configure
prisma# [edit] interface enp3s0
prisma# [edit interface enp3s0] description uplink-transito
prisma# [edit interface enp3s0] ipv4 address 198.51.100.1/24
prisma# [edit interface enp3s0] ipv6 address 2001:db8::1/64
prisma# [edit interface enp3s0] mtu 9000
prisma# [edit interface enp3s0] no shutdown
prisma# [edit interface enp3s0] exit
prisma# [edit] commit
```


1. `interface enp3s0` entra en la interfaz. El nombre es el que el dataplane (la parte del equipo que reenvía los paquetes) le da al puerto.
2. `description` indica para qué sirve el puerto. Aparece en `show interface description`.
3. `ipv4 address` e `ipv6 address` ponen las direcciones. Cada una se puede repetir.
4. `mtu 9000` acepta tramas más grandes. Sin esa línea, la interfaz queda en 1500.
5. `no shutdown` garantiza que la interfaz esté levantada.
6. `exit` sale de la interfaz, y `commit` aplica todo de una vez.

Para verificar, use `show interface enp3s0`. La página [Interfaz: cómo verificar](/s/wiki-es/doc/interfaz-como-verificar-Z8Dd7hSU4N) explica cómo leer la respuesta.

# Guía de las páginas

| Página | Qué responde |
|--------|--------------|
| [Interfaz: todos los comandos](/s/wiki-es/doc/interfaz-todos-los-comandos-gY7oa1od65) | La lista de todo lo que entiende una interfaz, por tema, con el efecto de cada comando |
| [Interfaz: direcciones y MTU](/s/wiki-es/doc/interfaz-direcciones-y-mtu-vFEpP0IYB9) | Cómo poner y quitar direcciones y qué MTU usa la interfaz |
| [Interfaz: dirección por DHCP](/s/wiki-es/doc/interfaz-direccion-por-dhcp-Upf4uI7pCz) | Cómo el equipo pide dirección, ruta por defecto y DNS a un proveedor por DHCP |
| [Interfaz: dirección por PPPoE](/s/wiki-es/doc/interfaz-direccion-por-pppoe-uBXijCEXoS) | Cómo el equipo marca una sesión PPPoE en un enlace de proveedor |
| [Interfaz: el nombre en Linux (linux-name)](/s/wiki-es/doc/interfaz-el-nombre-en-linux-linux-name-20dqTtMLQ9) | Cómo ve el enrutamiento cada puerto y cuándo darle otro nombre |
| [Interfaz: shutdown y no](/s/wiki-es/doc/interfaz-shutdown-y-no-ZZ0oLkOMwA) | Qué pasa al bajar un puerto y al quitar un ajuste |
| [Interfaz: cómo verificar](/s/wiki-es/doc/interfaz-como-verificar-Z8Dd7hSU4N) | Cómo leer el informe de una interfaz y qué comandos usar para verificar |
| [Interfaz: subinterfaces, VRF, túneles, bundles y loopbacks](/s/wiki-es/doc/interfaz-subinterfaces-vrf-tuneles-bundles-y-loopbacks-6A7AzgqjXz) | VLAN, VRF, túneles GRE e IPIP, bundles LACP y loopbacks |
| [Interfaz: IPv6, par de equipos, OSPF e IS-IS](/s/wiki-es/doc/interfaz-ipv6-par-de-equipos-ospf-e-is-is-PU0bqbvOfC) | Anuncio de router, PREF64, el par de equipos, OSPF e IS-IS, y las placas del dataplane |

# Ver también

* [Configuración de CGNAT](/s/wiki-es/doc/configuracion-de-cgnat-WTgNXqphc5) — el nivel `cgnat`, y qué significa el lado de cada interfaz
* [Enrutamiento, SSH, usuarios y SNMP](/s/wiki-es/doc/enrutamiento-ssh-usuarios-y-snmp-aAKbYtvEg3) — los bloques `router ospf`, `router ospf6` y `router isis`
* [Alta disponibilidad](/s/wiki-es/doc/alta-disponibilidad-bjNhRjSh49) — el par de equipos y lo que preserva el VRRP
* [uRPF y orígenes falsificados](/s/wiki-es/doc/urpf-y-origenes-falsificados-E8NumaaxV4) — cuándo usar `strict` y cuándo `loose`
* [Multi-tenant con VRF](/s/wiki-es/doc/multi-tenant-con-vrf-VtS5k4vFue) — cuando cada cliente tiene su propia tabla
