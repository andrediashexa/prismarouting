# Interfaz: las placas del dataplane

Esta página explica qué placa física recibe el dataplane y qué pasa con una placa agregada con el equipo en marcha. Úsela en un equipo nuevo, todavía sin placa de datos, o después de agregar una placa en el hipervisor.


:::info
**En pocas palabras:** `interface <nombre>` configura una interfaz que el dataplane **ya tiene**. Para entregar una placa al dataplane, use `system` > `dataplane` > `interface <placa>`. Una placa agregada con el equipo en marcha entra en el momento por AF_XDP, y pasa a DPDK en el próximo `system dataplane restart` o reinicio.

:::

# Entregar una placa al dataplane

Qué placa física recibe el dataplane es otra decisión, un nivel por debajo de `interface <nombre>`. Está en la parte superior del modo de configuración:

```
prisma> configure
prisma# [edit] system
prisma# [edit system] dataplane
prisma# [edit system / dataplane] interface enp2s0
prisma# [edit system / dataplane] commit
```

**Por qué está en un lugar separado.** En un equipo que todavía no recibió ninguna placa, el dataplane no tiene ninguna interfaz. No hay `interface <nombre>` donde entrar, y `show interface` está vacío justo cuando usted necesita elegir. Por eso el nombre aquí es el que **Linux** le da a la placa, y quien lista las candidatas es el propio `?`.

| Comando | Argumento | Qué hace |
|---------|-----------|----------|
| `interface`, en `system` > `dataplane` | `<placa>` | Entrega esta placa al dataplane en su próximo inicio |
| `no interface`, en el mismo nivel |           | El equipo deja de tomar placas: estado seguro, alcanzable por red |


:::warning
El `commit` guarda la elección, recalcula el ajuste de arranque y **no reinicia el dataplane**. La entrega hace caer todas las sesiones del equipo, incluida la suya, así que la ventana la elige usted.

:::

* Un nombre que Linux no tiene se rechaza en el momento en que usted escribe, con la lista de las placas que sí tiene. El caso, con lo que imprime el equipo, está en [Primeros pasos](/s/wiki-es/doc/primeros-pasos-1atRsTUyKZ).
* La placa que lleva la ruta default **no** se rechaza. Un equipo nuevo se configura en la consola, y es el ajuste de arranque el que, en el arranque que entrega la placa, lee el camino de vuelta por ella y rechaza la placa si no logra leerlo.
* `system dataplane restart`, en el modo operativo, es otra cosa: reinicia el dataplane que ya existe, sin cambiar de placa.

# Placa agregada con el equipo en marcha

El dataplane solo toma placas por **DPDK** (el modo rápido, en el que el dataplane habla directamente con la placa) cuando **arranca**. Para una placa agregada en el hipervisor con el equipo en marcha, el equipo no espera al próximo arranque. Tampoco reinicia el dataplane solo: un reinicio hace caer el CGNAT entero, con el bloque de puertos y las sesiones de todos los suscriptores.

En lugar de eso, **conecta la placa al dataplane en funcionamiento por AF_XDP**, que lee la placa a través del driver del kernel. La placa reenvía en el momento, y nadie pierde sesión.

## Lo que hace el equipo solo

Segundos después de que aparece la placa, el equipo:

* verifica si la regla del arranque tomaría esa placa. La placa reservada para gestión, el `PRISMA_DATAPLANE_IF` y la placa que tiene dirección o la ruta default siguen siendo de Linux, exactamente como en el arranque;
* conecta la placa con el **mismo nombre** que le dio Linux (`enp5s0`, por ejemplo) y con su propia MAC.

## Lo que hace usted

Configure la placa como cualquier otra: `interface enp5s0`, la dirección y `no shutdown`. Entra en Linux y en el enrutamiento con su propio nombre, como las demás.

`show interface` avisa, debajo del conteo, que está en AF_XDP y qué la lleva a DPDK.

## Pasar la placa a DPDK

Esa es una decisión suya, en la ventana que usted elija:

```
prisma> system dataplane restart
```


:::warning
**Haga** `save` **antes.** Lo que vuelve después del reinicio es la configuración **guardada**, y el comando avisa si hay algo confirmado y no guardado.

:::

El comando dice lo que cuesta y reinicia el dataplane. La placa vuelve por DPDK, con el mismo nombre y la misma configuración, junto con las demás placas de datos. Medido en una VM: el reenvío se detuvo 18 segundos y volvió sin pérdida. Un reinicio del equipo hace lo mismo.


:::info
**El costo de AF_XDP es velocidad, no corrección.** En una placa virtio con una sola cola, el propio kernel avisa que el envío queda en un modo más lento. Para una placa que va a llevar suscriptores en volumen, déjela en AF_XDP solo hasta la próxima ventana.

:::

# Cómo saber si salió bien

* `show interface` lista la placa. Mientras esté en AF_XDP, el aviso debajo del conteo lo indica y dice qué la lleva a DPDK.

# Ver también

* [Interfaz: IPv6, par de equipos, OSPF e IS-IS](/s/wiki-es/doc/interfaz-ipv6-par-de-equipos-ospf-e-is-is-PU0bqbvOfC) — la visión general de estos temas
* [Primeros pasos](/s/wiki-es/doc/primeros-pasos-1atRsTUyKZ) — la primera placa de un equipo nuevo
