# Interfaz: shutdown y no

Esta página explica qué pasa cuando usted baja una interfaz y cuando quita un ajuste con `no`. Úsela antes de un mantenimiento o para deshacer algo que escribió.


:::info
**En pocas palabras:** `shutdown` baja el puerto y el par que ve el enrutamiento, juntos. `no <ajuste>` no graba el valor por defecto: hace que la configuración deje de decir eso, y la interfaz vuelve a lo que el equipo ya tenía.

:::

# Bajar y levantar: `shutdown` y `no shutdown`

```
interface enp3s0
 shutdown
 exit
```

`shutdown` baja los dos lados: la interfaz que reenvía paquetes y el par que ve el enrutamiento.

**Por qué los dos.** Bajar solo uno dejaría al protocolo de enrutamiento sosteniendo la adyacencia sobre un puerto que dejó de reenviar. El vecino creería que el enlace está bien hasta que expirara su propio temporizador, y el tráfico se perdería mientras tanto.

**El orden en un mismo commit:**

* lo que baja se aplica **antes** que los demás cambios: la interfaz deja de llevar tráfico antes de que la configuración cambie debajo de ella;
* lo que sube se aplica **después**: la interfaz ya sube configurada.

# Quitar un ajuste: `no`

`no ?` dentro de la interfaz lista lo que se puede quitar. Después de la palabra, el argumento se sigue ofreciendo: `no urpf ?` muestra `strict`, `loose` y `off`.

**Quitar un ajuste no es lo mismo que ponerlo en el valor por defecto.** La configuración deja de decir eso, y la interfaz se queda con lo que el equipo ya tenía. Ejemplo: `mac-address aa:bb:cc:dd:ee:ff` seguido de `no mac-address` devuelve la interfaz a su propia MAC, que es lo que quiere quien la escribió y se arrepintió.

## Quién es dueño de cada línea

La interfaz lleva dos tipos de línea, y `no` funciona en los dos. En cada caso, el pedido va a quien es dueño del ajuste.

| Tipo | Líneas |
|------|--------|
| De este equipo | `description`, `shutdown`, `mtu`, `urpf`, `vlan`, `vrf`, `mac-address`, `linux-name`, direcciones, `ipv6 nd suppress-ra`, `ipv6 nd nat64`, `cgnat`, `vrrp`, `member`, `lacp`, `load-balance` |
| De los protocolos de enrutamiento | `ip ospf ...`, `ipv6 ospf6 ...`, `ip router isis`, `isis ...` |

# `no vlan` no existe

Una subinterfaz **es** su tag: el nombre `enp3s0.700` y la VLAN 700 son la misma información, y el equipo se niega a crear una en la que los dos no coincidan. Por lo tanto, no existe subinterfaz sin tag. Lo que se quiere, en ese caso, es quitar la subinterfaz.

Escribir `no vlan 700` dentro de la subinterfaz se rechaza, y el rechazo dice qué hacer en su lugar:

```
error: vlan cannot be removed
    a sub-interface is named after its tag, so one without a tag is not
    something the dataplane can hold
    remove the sub-interface itself: no interface <name>
```

Cómo leer el rechazo: el veredicto viene en la primera línea, el motivo en el medio, y **lo que hay que escribir en su lugar en la última**. Las líneas caben en el ancho de la consola. En versiones antiguas el rechazo salía en una sola frase, más ancha que la pantalla, y el terminal la cortaba donde cayera.

* `no vlan`, sin número, recibe el mismo rechazo: no hay tag que quitar de ninguna forma.
* `no interface enp3s0.700`, en el nivel de arriba, elimina la subinterfaz y todo lo que tenía.

# Cómo saber si salió bien

* `show interface terse` muestra las columnas `Admin` y `Link`: down/down es `shutdown`.
* `show running-config` muestra el bloque de la interfaz sin la línea que usted quitó.

# Próximo paso

* [Interfaz: cómo verificar](/s/wiki-es/doc/interfaz-como-verificar-Z8Dd7hSU4N) — leer el informe de una interfaz
