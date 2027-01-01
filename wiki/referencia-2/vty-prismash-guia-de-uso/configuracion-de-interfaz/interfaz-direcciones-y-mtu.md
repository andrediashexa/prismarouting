# Interfaz: direcciones y MTU

Esta página muestra cómo poner y quitar direcciones en una interfaz y qué MTU usa. Es el primer paso para levantar cualquier enlace.


:::info
**En pocas palabras:** `ipv4 address` e `ipv6 address` se pueden repetir, y `no ipv4 address <prefijo>` quita solo esa. Sin `mtu`, la interfaz queda en 1500 (desde la 0.152.1).

:::

# Direcciones

```
interface enp3s0
 ipv4 address 200.150.0.1/24
 ipv4 address 200.150.1.1/24
 ipv6 address 2001:db8::1/64
 exit
```

En este ejemplo la interfaz queda con dos direcciones IPv4 y una IPv6.

## La palabra y el prefijo tienen que coincidir

`ipv6 address 10.0.0.1/24` se rechaza:

```
error: '10.0.0.1/24' is not an IPv6 prefix
```

Esto no es un capricho. Sin esa verificación, la dirección se aceptaría y se configuraría mal, sin aviso.

## La escritura de FRR se rechaza

**FRR** es el programa de enrutamiento del equipo (BGP, OSPF, IS-IS). Su escritura, `ip address <prefijo>`, se rechaza dentro del bloque, con la sugerencia de usar `ipv4 address`. El motivo: es `ipv4 address` lo que pone la dirección en el dataplane, y el enrutamiento ve la dirección a través del par Linux.

`no ip address` se sigue aceptando, para limpiar una línea que ya esté en el enrutamiento.

## Quitar una dirección

`no ipv4 address 200.150.1.1/24` elimina **esa** dirección. Las demás se quedan.


:::info
Al cambiar una dirección por otra, la antigua sale antes de que entre la nueva. Quien escribe las dos líneas en el mismo commit termina con una dirección, no con dos por un instante.

:::

# MTU

La **MTU** es el tamaño máximo de paquete que la interfaz acepta de una vez.

Una interfaz sin `mtu` queda en **1500**, el valor por defecto del equipo desde la 0.152.1. `no mtu` vuelve a él. Vale también para lo que crea el `commit`: una VLAN, un loopback, un bundle. En una placa que no soporta 1500, el valor por defecto es el máximo de la placa.

```
interface enp3s0
 mtu 9000
 exit
```

El `mtu` cambia a la vez la interfaz del dataplane y su par en Linux.

El `tcp-mss auto` de un pool se calcula a partir de la MTU de las interfaces del CGNAT: con 1500, da 1460.


:::warning
**Equipo instalado antes de la 0.152.1:** las interfaces siguen en 9000. La actualización escribió `mtu 9000` en cada una que no tenía `mtu`, y la placa sigue aceptando tramas de hasta 9000. Ahí, `no mtu` también lleva la interfaz a 1500.

:::

# Cómo saber si salió bien

* `show interface <nombre>` muestra la línea `addresses` con cada dirección y la línea `mtu` con el valor vigente.
* `show running-config` muestra el bloque de la interfaz tal como el equipo lo lee de vuelta.

# Próximo paso

* [Interfaz: dirección por DHCP](/s/wiki-es/doc/interfaz-direccion-por-dhcp-Upf4uI7pCz) — cuando la dirección viene del proveedor
