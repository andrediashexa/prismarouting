# Interfaz: IPv6, par de equipos, OSPF e IS-IS

Esta página reúne cuatro temas de interfaz: el anuncio de router IPv6 y el PREF64, la dirección que pasa de un equipo al otro (VRRP), OSPF e IS-IS en el puerto, y las placas que recibe el dataplane. Forma parte de [Configuración de interfaz](/s/wiki-es/doc/configuracion-de-interfaz-5s5Ar68nsg).


:::info
**En pocas palabras:** cada tema tiene una página corta, listada abajo. Todas las líneas van dentro del bloque `interface`, excepto la elección de las placas, que va en `system` > `dataplane`.

:::

# Un ejemplo que junta los temas

```
interface enp3s0
 ipv4 address 100.64.3.252/22
 vrrp 1 address 100.64.3.254
 vrrp 1 priority 200
 vrrp 1 track enp4s0 decrement 150
 exit
```

* Las tres líneas `vrrp 1` hacen que este equipo dispute el gateway `100.64.3.254` con un equipo compañero.
* `priority 200` indica que este equipo debe quedarse con la dirección cuando los dos están bien.
* `track enp4s0 decrement 150` baja la prioridad si cae el uplink `enp4s0`, para que el compañero asuma.

# Guía de las páginas

| Página | Qué responde |
|--------|--------------|
| [Interfaz: anuncio de router IPv6 y PREF64](/s/wiki-es/doc/interfaz-anuncio-de-router-ipv6-y-pref64-o6KzvXKQeH) | Cuándo el equipo se anuncia como router IPv6 y cómo le dice al suscriptor cuál es el prefijo NAT64 |
| [Interfaz: un par de equipos (VRRP)](/s/wiki-es/doc/interfaz-un-par-de-equipos-vrrp-079KUVROwB) | Cómo dos equipos comparten una dirección de gateway y cómo ver quién la tiene |
| [Interfaz: OSPF e IS-IS en el puerto](/s/wiki-es/doc/interfaz-ospf-e-is-is-en-el-puerto-Sk7UlPl04r) | Todas las líneas de OSPF, OSPFv3 e IS-IS dentro de una interfaz |
| [Interfaz: las placas del dataplane](/s/wiki-es/doc/interfaz-las-placas-del-dataplane-q9doD4OuGN) | Cómo entregar una placa al dataplane y qué pasa con una placa agregada con el equipo en marcha |

# Ver también

* [Configuración de interfaz](/s/wiki-es/doc/configuracion-de-interfaz-5s5Ar68nsg) — la página que reúne este tema
