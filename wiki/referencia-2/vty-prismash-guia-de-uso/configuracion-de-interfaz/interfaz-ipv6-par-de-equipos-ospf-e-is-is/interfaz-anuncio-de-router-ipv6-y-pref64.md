# Interfaz: anuncio de router IPv6 y PREF64

Esta página muestra cuándo el equipo se anuncia como router IPv6 en un puerto y cómo le informa al suscriptor el prefijo NAT64. Úsela en uplinks, en puertos hacia otros routers y en accesos solo IPv6 con 464XLAT.


:::info
**En pocas palabras:** por defecto el equipo **no** anuncia. `no ipv6 nd suppress-ra` activa el anuncio en un puerto. `ipv6 nd nat64` coloca en ese anuncio el prefijo NAT64, para el CLAT del suscriptor.

:::

# Anuncio de router IPv6

El **anuncio de router** (RA) es el mensaje IPv6 en el que un router les dice a sus vecinos "yo soy un gateway aquí".

Una interfaz con dirección IPv6 **no anuncia** este equipo como router. Ese es el valor por defecto, y es deliberado: en un puerto hacia suscriptores, anunciar sería un segundo gateway para todos los que reciben prefijo por DHCPv6-PD, junto al router que el suscriptor ya usa.

En los puertos donde el anuncio tiene sentido (un uplink, un tránsito, un puerto hacia otros routers), actívelo como excepción:

```
interface enp3s0
 no ipv6 nd suppress-ra
 exit
```

* Activado, el anuncio sale cada 200 segundos, con validez de 600 segundos.
* Apenas se activa, salen tres anuncios iniciales más.
* `show running-config` muestra la línea solo en las interfaces donde se escribió, porque en las demás es el valor por defecto.


:::info
`ipv6 nd suppress-ra` también se acepta. No cambia nada: dice en voz alta lo que ya vale. Sirve para dejar la intención escrita en la configuración, o para deshacer la excepción en una interfaz donde se activó.

:::

# El prefijo NAT64 en los anuncios (PREF64, 464XLAT)

**El problema.** En un acceso solo IPv6 atendido por un pool NAT64, el suscriptor todavía tiene programas que solo hablan IPv4: un juego, un cliente de VPN, una aplicación que abre una conexión a una dirección IPv4 escrita completa.

**La solución.** El 464XLAT (RFC 6877) resuelve esto con un **CLAT** del lado del suscriptor, en su router o en el celular. El CLAT traduce ese IPv4 a IPv6 dirigido al prefijo NAT64, y el pool NAT64 de este equipo lo traduce de vuelta.

**Lo que falta.** El CLAT necesita saber **cuál** es el prefijo. En una red con más de un pool, o con un prefijo que no es `64:ff9b::/96`, no tiene cómo adivinarlo.

El equipo se lo dice, en los propios anuncios de router (la opción **PREF64** de la RFC 8781), en la interfaz hacia los suscriptores:

```
interface enp4s0
 no ipv6 nd suppress-ra
 ipv6 nd nat64 64:ff9b:1::/48
 exit
```

* El prefijo es el `nat64-prefix` de un pool NAT64 de este equipo (vea [Configuración de pool](/s/wiki-es/doc/configuracion-de-pool-Y3cACG9QHA)).
* Sin prefijo, `ipv6 nd nat64` anuncia `64:ff9b::/96`.
* La línea se puede repetir, un prefijo en cada una.
* Los tamaños aceptados son los de la RFC 6052: `/32`, `/40`, `/48`, `/56`, `/64` o `/96`.

## Lo que rechaza el commit

El `commit check` rechaza dos cosas, cada una indicando qué hacer:

* `ipv6 nd nat64` en una interfaz que **no anuncia**: sin `no ipv6 nd suppress-ra` no hay anuncio que lleve el prefijo;
* un prefijo que **ningún pool NAT64 traduce**: el CLAT que aprendiera ese prefijo mandaría el IPv4 del suscriptor a un destino que el equipo descarta. El rechazo lista los prefijos que usan los pools de este equipo.

## Quién envía el anuncio

**Quien envía ese anuncio es FRR, no el dataplane.** El anuncio de VPP (el motor del dataplane) no tiene la opción PREF64; el de FRR (el programa de enrutamiento) sí la tiene, y sale por el mismo puerto.

* En una interfaz con `ipv6 nd nat64`, el equipo pasa el anuncio a FRR y apaga el del dataplane. Así el suscriptor escucha **un solo** router, con el prefijo en cada anuncio.
* Si quita `ipv6 nd nat64`, el anuncio vuelve al dataplane.
* Usted no necesita escribir nada en FRR. Las líneas son del equipo: `show running-config` las muestra dentro del bloque de la interfaz, y nunca en la parte de enrutamiento.


:::info
El CLAT también puede aprender el prefijo preguntando `ipv4only.arpa` a un resolvedor DNS64 (RFC 7050). Este equipo no es el resolvedor del suscriptor: el DNS64 que usted opera necesita sintetizar con **el mismo** prefijo que anuncia el equipo, o los dos métodos no coinciden.

:::

# Ver también

* [Interfaz: IPv6, par de equipos, OSPF e IS-IS](/s/wiki-es/doc/interfaz-ipv6-par-de-equipos-ospf-e-is-is-PU0bqbvOfC) — la visión general de estos temas
* [Configuración de pool](/s/wiki-es/doc/configuracion-de-pool-Y3cACG9QHA) — el `nat64-prefix` de un pool
