# PPPoE 1: puertos y pool del CGNAT

Primer paso de la guía PPPoE: dejar el puerto de acceso listo para los suscriptores y crear la salida y el pool del CGNAT que va a traducir las sesiones.

# 1. Prepare el puerto de acceso y la VLAN

El puerto de acceso no necesita dirección IP. Los suscriptores le hablan PPPoE, no IP. Solo necesita estar encendido y, si los suscriptores llegan marcados con VLAN, tener la subinterfaz con la etiqueta:

```
prisma> configure
prisma# [edit] interface enp1s0
prisma# [edit interface enp1s0] description acesso-olt
prisma# [edit interface enp1s0] no shutdown
prisma# [edit interface enp1s0] exit
prisma# [edit] interface enp1s0.100
prisma# [edit interface enp1s0.100] vlan 100
prisma# [edit interface enp1s0.100] exit
```

| Línea | Para qué |
|-------|----------|
| `no shutdown` en `enp1s0` | Enciende la placa. La subinterfaz sube junto con ella |
| `interface enp1s0.100` | Escribir un nombre nuevo con el formato `<padre>.<etiqueta>` crea la subinterfaz |
| `vlan 100` | La etiqueta que envían los CPEs. Una sola por subinterfaz |

Si los suscriptores llegan sin etiqueta, use la propia `enp1s0` como interfaz de acceso en el bloque `pppoe` y sáltese la subinterfaz. Las dos formas pueden convivir en la misma placa. La subinterfaz, campo por campo, está en [Configuración de interfaz](/s/wiki-es/doc/configuracion-de-interfaz-5s5Ar68nsg).

# 2. Configure la salida y el pool del CGNAT

Cada sesión PPPoE se convierte en una interfaz en el dataplane (la parte que reenvía los paquetes). El equipo conecta esa interfaz al CGNAT por sí solo, apenas la sesión recibe dirección. La dirección de la sesión la traduce el pool cuyo `prefix-inside` la contiene, exactamente como un suscriptor detrás de un puerto `cgnat inside`.

Por eso el puerto de acceso **no** lleva `cgnat inside`. Usted necesita el puerto de salida y un pool que cubra las direcciones que van a recibir las sesiones:

```
prisma# [edit] interface enp2s0
prisma# [edit interface enp2s0] description upstream
prisma# [edit interface enp2s0] ipv4 address 198.51.100.2/30
prisma# [edit interface enp2s0] cgnat outside
prisma# [edit interface enp2s0] no shutdown
prisma# [edit interface enp2s0] exit
prisma# [edit] router static
prisma# [edit router static] 0.0.0.0/0 next-hop 198.51.100.1 description upstream
prisma# [edit router static] exit
prisma# [edit] nat
prisma# [edit nat] cgnat
prisma# [edit nat / cgnat] pool assinantes-pppoe
prisma# [edit nat / cgnat / pool assinantes-pppoe] prefix-inside 100.64.0.0/22
prisma# [edit nat / cgnat / pool assinantes-pppoe] prefix-outside 203.0.113.0/28
prisma# [edit nat / cgnat / pool assinantes-pppoe] block-size 512
prisma# [edit nat / cgnat / pool assinantes-pppoe] ports 1024 65535
prisma# [edit nat / cgnat / pool assinantes-pppoe] mode deterministic
prisma# [edit nat / cgnat / pool assinantes-pppoe] top
```

El pool es un pool de CGNAT como cualquier otro. La elección entre determinístico y dinámico, el tamaño del bloque, el anuncio del prefijo público en BGP y el colector IPFIX son los de [Configurar el CGNAT paso a paso](/s/wiki-es/doc/configurar-el-cgnat-paso-a-paso-v0ecpO8lbt), y valen igual aquí.


:::info
**Todo** `**address-pool**` **tiene que caber dentro de un** `**prefix-inside**`**.**

* Una sesión cuya dirección no cubre ningún pool del CGNAT se conecta y recibe dirección, pero todo lo que envía se descarta (el equipo lo cuenta como `no pool for source address`).
* Por eso el `commit` (y el `commit check`) rechaza un `address-pool` con cualquier parte fuera de todo `prefix-inside`, y dice qué rango quedó fuera. Quitar o achicar el pool que lo cubría se rechaza de la misma forma.
* Solo cuentan los pools sin `vrf`, o con `vrf 0`: las sesiones quedan en la tabla principal.
* Los suscriptores con dirección **pública** que deben salir sin traducción se permiten con un `prefix-list-inside` cuyo `deny` cubra esas direcciones.
* Los `Framed-IP-Address` de su RADIUS el `commit` no los ve. Manténgalos usted dentro de un `prefix-inside` (o de un `deny`).

:::

# Próximo paso

[PPPoE 2: los servidores RADIUS](/s/wiki-es/doc/pppoe-2-los-servidores-radius-zF3PdB1Gno)
