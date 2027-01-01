# show hardware: la ruta por defecto y las placas que toma el dataplane

Esta página explica la parte más importante de `show hardware`: qué placa lleva la ruta por defecto y qué placas va a reclamar el dataplane. Léala antes de decidir cualquier cosa sobre placas, para no perder el acceso al equipo.


:::info
**En pocas palabras:** la placa marcada `*** carries the DEFAULT ROUTE ***` es por donde se llega al equipo. El dataplane reclama **todas las placas menos una reservada para Linux** (la de gestión grabada en la instalación), **y nunca la última**. Debajo de la lista, la pantalla dice esto sobre este equipo, con los nombres.

:::

# La marca `*** carries the DEFAULT ROUTE ***`

Es la mitad más importante de la pantalla. La placa que lleva la ruta por defecto es por donde se llega a este equipo, y es la pregunta que hay que hacerse antes de decidir cualquier cosa sobre placas.

# Qué placas toma el dataplane

El equipo no espera a que alguien nombre la placa del dataplane. Reclama **todas las placas que tiene, menos una reservada para Linux** (la de la red de gestión grabada en la instalación), **y nunca la última**.

Debajo de la lista, la pantalla dice esto sobre este equipo, con los nombres, y dice qué pasa con la placa de la ruta por defecto si el dataplane se queda con ella:

```
  2 NIC(s) on this box, as Linux has them
  The dataplane claims 1 of this box's 2 cards. It claims every card this box
  has except one reserved for Linux, and never the last one.
  Claimed by the dataplane:
    ens1f0
  Reserved for Linux:
    eno1
  It is the management network this box was installed with.
  'interface <name>' under 'system', 'dataplane' claims that card alone
  instead.
  'eno1' carries the default route: it is how this box is reached. If the
  dataplane takes it, named or claimed, its address moves onto the linux_cp
  pair the dataplane keeps for it, and this box is then reached through the
  dataplane rather than beside it.
```

Cómo leerlo:

* `Claimed by the dataplane:` lista las placas que va a tomar el dataplane.
* `Reserved for Linux:` lista la que queda con Linux, y la línea siguiente dice por qué.
* El último párrafo avisa qué pasa si el dataplane se queda con la placa de la ruta por defecto: la dirección va al par que mantiene el dataplane, y al equipo se pasa a llegar **a través** del dataplane.

## El conteo es del equipo, no de la lista

Una placa que el dataplane ya tomó desaparece de Linux. En un equipo con una placa de gestión y dos de datos ya entregadas, la lista muestra solo la de gestión.

La pantalla suma a las placas de Linux las que reclamó el ajuste en este arranque (los bloques `dev` de `/etc/vpp/startup.conf`) y dice `claims 2 of this box's 3 cards`, con las dos debajo de `Claimed by the dataplane:` y la de gestión debajo de `Reserved for Linux:`.


:::info
Hasta la 0.153.3, la pantalla contaba esa lista como si fuera el equipo entero: decía que la placa de gestión era *"the only card this box has"*, que el dataplane se quedaría con ella y que eso pasaría en el próximo arranque. No pasaba; la reserva valía.

:::

## Elegir la placa usted mismo

`interface <placa>` en `system` > `dataplane` es una **elección explícita**: el equipo pasa a reclamar esa placa y ninguna otra, y la pantalla lo dice en lugar de la regla. `no interface`, en el mismo nivel, le devuelve la elección al equipo.

# Los casos especiales

| Situación | Lo que dice la pantalla |
|-----------|-------------------------|
| La ruta por defecto está en una placa que **no** es la reservada en la instalación | Avisa que el equipo va a reclamarla en el próximo inicio del dataplane. Es aquí donde se descubre que la reserva no se hizo |
| El equipo tiene **solo esa** placa | Va al dataplane de todas formas (la reserva nunca se queda con la última), y la dirección de gestión va con ella al par que mantiene el dataplane (abajo) |
| Ninguna ruta por defecto | Lo dice, en lugar de simplemente no marcar nada |
| La ruta por defecto está en algo que la lista no abarca | **Nombra** ese algo: un bridge, un *bond*, una VLAN, una placa sin dirección PCI |
| Una placa que Linux ve y que el dataplane **todavía no** tiene | Nombra la placa debajo de la lista (por ejemplo, una instalada con el equipo encendido), dice que el dataplane todavía no la tiene y que `system reboot` lo resuelve, diciendo antes lo que cuesta el reinicio |

## Equipo de una sola placa

Al equipo se pasa a llegar **a través** del dataplane. La placa mantiene la MAC, así que nada del lado de afuera necesita aprender una dirección nueva. La pantalla lo dice y cierra con:

```
  Nothing is armed and nothing has to be confirmed.
```

No hay `commit confirmed` ni reinicio que confirmar en esa entrega. El paso a paso está en [Primeros pasos](/s/wiki-es/doc/primeros-pasos-1atRsTUyKZ).

## Sin ruta por defecto, o en algo que no es una placa

Sin ninguna ruta por defecto:

```
  no interface carries a default route on this box, so none of them is the
  management path by that test.
```

Con la ruta por defecto en un bridge, en un *bond*, en una VLAN o en una placa sin PCI:

```
  none of these carries the default route. It is on 'br0', which is not a PCI
  NIC, and that is still the path this box is reached over.
```

**Por qué nombrarlo.** Una lista sin ninguna marca se leería como *"ninguna de estas es el camino de gestión"*, y es exactamente esa lectura la que hace perder el equipo.

# Ver también

* [show hardware: leer la lista de placas](/s/wiki-es/doc/show-hardware-leer-la-lista-de-placas-uqr4jTLY47) — las columnas y el driver de cada placa
* [Interfaz: las placas del dataplane](/s/wiki-es/doc/interfaz-las-placas-del-dataplane-q9doD4OuGN) — cómo entregar una placa con `system` > `dataplane`
* [show hardware y show version](/s/wiki-es/doc/show-hardware-y-show-version-las-placas-y-las-versiones-EgnpSqZL6g) — la visión general
