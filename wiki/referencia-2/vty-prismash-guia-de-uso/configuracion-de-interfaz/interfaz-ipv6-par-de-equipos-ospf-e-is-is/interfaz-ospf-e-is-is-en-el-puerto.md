# Interfaz: OSPF e IS-IS en el puerto

Esta página lista las líneas que ponen una interfaz en OSPF, en OSPFv3 o en IS-IS, y lo que ajusta cada una. Úsela al levantar un enlace de núcleo o de tránsito con enrutamiento dinámico.


:::info
**En pocas palabras:** los protocolos de enrutamiento entran en el puerto mediante líneas dentro del propio bloque `interface`, que es donde FRR (el programa de enrutamiento) las guarda. Van al enrutamiento palabra por palabra. El bloque del protocolo (`router ospf`, `router ospf6`, `router isis`) está en otra página.

:::

# Ejemplo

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

* `ip ospf area 0` pone el puerto en OSPF, en el área 0.
* `ip ospf network point-to-point` evita la elección de DR, como corresponde a un enlace de tránsito.
* `ip ospf cost 10` le da costo 10 al puerto.
* `ip router isis CORE` pone el puerto en la instancia IS-IS `CORE`.
* `isis network point-to-point` e `isis metric 100` cumplen el mismo rol del lado de IS-IS.

Estas líneas van al enrutamiento. Las demás líneas de la interfaz (direcciones, MTU, VRRP...) las aplica el equipo en el dataplane.

Algunos términos: el **DR** (en OSPF) y el **DIS** (en IS-IS) son el router elegido para hablar por todos en un segmento compartido. El **hello** es el mensaje periódico que mantiene la vecindad. El **BFD** es una prueba rápida de enlace que baja la adyacencia en fracciones de segundo.

# OSPF (`ip ospf ...`)

| Comando | Argumento | Qué hace |
|---------|-----------|----------|
| `ip ospf area` | `<área>`  | Corre OSPF en esta interfaz, en esta área |
| `ip ospf cost` | `<1-65535>` | El costo de esta interfaz |
| `ip ospf network` | `point-to-point\|broadcast` | `point-to-point` evita la elección de DR, que es lo que quiere un enlace de tránsito. `broadcast` es el valor por defecto en Ethernet |
| `ip ospf hello-interval` | `<1-65535>` | Segundos entre hellos |
| `ip ospf dead-interval` | `<1-65535>` | Segundos hasta dar al vecino por caído |
| `ip ospf priority` | `<0-255>` | La prioridad de este equipo en la elección de DR |
| `ip ospf authentication` | `message-digest\|null` | MD5, o ninguna, por encima de la del área |
| `ip ospf authentication-key` | `<clave>` | La clave en texto. Nunca se muestra de vuelta |
| `ip ospf message-digest-key` | `<1-255> md5 <clave>` | Una clave MD5. Nunca se muestra de vuelta |
| `ip ospf passive` |           | Corre OSPF aquí y no envía hello |
| `ip ospf bfd` |           | Sigue la adyacencia con BFD |
| `ip ospf mtu-ignore` |           | No compara MTU en el intercambio de base. Es la salida cuando los dos lados no coinciden y no se pueden igualar |

# OSPFv3 (`ipv6 ospf6 ...`)

| Comando | Argumento | Qué hace |
|---------|-----------|----------|
| `ipv6 ospf6 area` | `<área>`  | Corre OSPFv3 en esta interfaz, en esta área. Es la **única** forma de poner una interfaz en OSPFv3 |
| `ipv6 ospf6 cost` | `<1-65535>` | El costo de esta interfaz |
| `ipv6 ospf6 network` | `point-to-point\|broadcast` | Como en OSPF |
| `ipv6 ospf6 passive` |           | Corre OSPFv3 aquí y no envía hello |
| `ipv6 ospf6 bfd` |           | Sigue la adyacencia con BFD |
| `ipv6 ospf6 mtu-ignore` |           | No compara MTU |

`ipv6 ospf6 hello-interval`, `dead-interval` y `priority` también se aceptan, con la escritura de FRR, pero `?` no los ofrece: escritos con el valor por defecto, FRR no los guarda.

# IS-IS

| Comando | Argumento | Qué hace |
|---------|-----------|----------|
| `ip router isis` | `<instancia>` | Corre IS-IS para IPv4 en esta interfaz |
| `ipv6 router isis` | `<instancia>` | Corre IS-IS para IPv6 en esta interfaz, en la topología que tenga la instancia |
| `isis circuit-type` | `level-1\|level-2-only\|level-1-2` | En qué niveles participa esta interfaz |
| `isis network point-to-point` |           | Sin elección de DIS ni pseudonodo. Configurado de un solo lado, la adyacencia no levanta |
| `isis metric` | `<0-16777215> [level-1\|level-2]` | La métrica de esta interfaz. Por encima de 63, exige `metric-style wide` en la instancia |
| `isis passive` |           | Anuncia la interfaz y no envía hello |
| `isis hello-interval` | `<1-600>` | Segundos entre hellos |
| `isis hello-multiplier` | `<2-100>` | Cuántos hellos perdidos hasta que el vecino cae |
| `isis password` | `clear\|md5 <contraseña>` | Autenticación de esta interfaz. Nunca se muestra de vuelta |
| `isis bfd` |           | Sigue la adyacencia con BFD |

# Claves y contraseñas

* Las claves y contraseñas aparecen como `<set, not shown>` en `show this`, `show configuration` y `show running-config`.
* La configuración guardada y las revisiones de rollback guardan el valor real. Sin eso, un rollback no podría restaurarlo.

# Ver también

* [Interfaz: IPv6, par de equipos, OSPF e IS-IS](/s/wiki-es/doc/interfaz-ipv6-par-de-equipos-ospf-e-is-is-PU0bqbvOfC) — la visión general de estos temas
* [Enrutamiento, SSH, usuarios y SNMP](/s/wiki-es/doc/enrutamiento-ssh-usuarios-y-snmp-aAKbYtvEg3) — el bloque del protocolo (`router ospf`, `router ospf6`, `router isis`)
