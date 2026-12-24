# show hardware y show version: las placas y las versiones

Las placas de red que tiene el equipo, y las versiones de lo que está instalado y en ejecución. Esta página forma parte de [Comandos show](/s/wiki/doc/comandos-show-yfCeHVInDX).

## `show hardware` — las placas de red que tiene el equipo

`show interface` responde por el **dataplane**. En un equipo recién instalado el dataplane no recibió ninguna placa, así que esa pantalla viene vacía — justamente en el momento en que hace falta ver qué placas existen para elegir una. `show hardware` responde otra pregunta: **qué placas físicas ve Linux en este equipo**, con lo suficiente para decidir.

```
  Interface     PCI            Driver           Link           Speed
  eno1          0000:03:00.0   ixgbe            up             1000Mb/s
    3c:ec:ef:1a:2b:3c  ixgbe, a kernel driver
      DPDK cannot take the card through it as it is; when this card is given to
      the dataplane the box moves it to vfio-pci
    *** carries the DEFAULT ROUTE ***
  ens1f0        0000:5e:00.0   ixgbe            down           -
    b4:96:91:0d:1e:2f  ixgbe, a kernel driver
      DPDK cannot take the card through it as it is; when this card is given to
      the dataplane the box moves it to vfio-pci
```

Encima de la lista viene una línea sobre lo que el dataplane ya tiene; debajo, el conteo de placas y **lo que el equipo va a hacer con cada una** — las dos partes se describen más abajo.

| Columna | Qué es |
|---------|--------|
| `Interface` | el nombre que Linux le da a la placa |
| `PCI`   | la dirección PCI, que es por donde el dataplane reclama el dispositivo |
| `Driver` | el driver que tiene la placa **ahora** |
| `Link`  | el enlace, como lo informa el kernel |
| `Speed` | la velocidad, cuando el kernel la informa; `-` cuando el enlace está caído y no hay velocidad que informar |

La columna `Link` es ancha porque los valores que el kernel escribe ahí no son solo `up` y `down`: cuando el estado no puede leerse pasa a `unknown`, y existen `lowerlayerdown`, `notpresent`, `dormant` y `testing`. Durante un tiempo la columna tenía exactamente el ancho de `up`, y con un estado más largo el estado y la velocidad salían pegados - `unknown-`, `unknown1000Mb/s` -, que es una pantalla que el operador lee mal sin darse cuenta de que la leyó mal.

Debajo de cada placa vienen la **MAC**, entera en una sola línea — es lo que se compara con la etiqueta del puerto o con la reserva en el DHCP —, el driver que la tiene, y lo que pasa con ese driver cuando la placa se entregue al dataplane.

Esa última línea importa más de lo que parece. Todo equipo recién instalado tiene todas las placas en driver de kernel: decir solo *"DPDK no toma una placa por ese driver"* es verdad y se lee como *"esta placa no sirve"* — más aún en una VM de una sola placa, donde es lo único que se dice sobre la única placa. Decir **a qué driver mueve el equipo la placa** convierte un callejón sin salida en un paso. El nombre del driver ahí no es una suposición: es el mismo que el equipo va a usar de verdad, preguntado a quien decide, y en un equipo sin IOMMU sale `uio_pci_generic` en lugar de `vfio-pci`.

### La marca `*** carries the DEFAULT ROUTE ***`

Es la mitad más importante de la pantalla. La placa que lleva la ruta por defecto es por donde se alcanza este equipo, y es la pregunta que hay que hacerse antes de decidir cualquier cosa sobre placas.

El equipo no espera que alguien nombre la placa del dataplane: reclama **todas las placas que tiene, menos una reservada para Linux** — la de la red de gestión grabada en la instalación — **y nunca la última**. Debajo de la lista la pantalla dice eso sobre este equipo, con los nombres, y dice qué pasa con la placa de la ruta por defecto si el dataplane se queda con ella:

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

El conteo es de las placas **del equipo**, no de la lista de arriba. Una placa que el dataplane ya tomó desaparece de Linux, así que en un equipo con una placa de gestión y dos de datos ya entregadas la lista muestra solo la de gestión — y la pantalla, hasta la 0.153.3, contaba esa lista como el equipo entero: decía que la placa de gestión era *"the only card this box has"*, que el dataplane se quedaría con ella y que eso ocurriría en el próximo arranque. No ocurría; la reserva valía. Ahora la pantalla suma a las placas de Linux las que el ajuste reclamó en este arranque (los bloques `dev` del `/etc/vpp/startup.conf`) y dice `claims 2 of this box's 3 cards`, con las dos debajo de `Claimed by the dataplane:` y la de gestión debajo de `Reserved for Linux:`.

`interface <placa>` en `system` > `dataplane` es una **elección explícita**: el equipo pasa a reclamar esa placa y ninguna otra, y la pantalla lo dice en lugar de la regla. `no interface`, en el mismo nivel, devuelve la elección al equipo.

Cuando la ruta por defecto está en una placa que **no** es la reservada en la instalación, la pantalla advierte que el equipo la va a reclamar en el próximo inicio del dataplane — es aquí donde se descubre que no se hizo la reserva.

En un equipo que tiene **solo esa** placa, va al dataplane de todos modos, porque la reserva nunca se queda con la última, y la dirección de gestión se va junto al par que mantiene el dataplane: el equipo pasa a alcanzarse **a través** del dataplane. La placa mantiene la MAC, así que nada del lado de afuera tiene que aprender una dirección nueva. La pantalla lo dice y cierra con:

```
  Nothing is armed and nothing has to be confirmed.
```

No hay `commit confirmed` ni reinicio que confirmar en esa entrega. El paso a paso está en [Primeros pasos](/s/wiki-es/doc/primeros-pasos-1atRsTUyKZ).

En un equipo sin ninguna ruta por defecto, la pantalla lo dice en lugar de simplemente no marcar nada:

```
  no interface carries a default route on this box, so none of them is the
  management path by that test.
```

Y cuando la ruta por defecto está en algo que esta lista no admite — un bridge, un *bond*, una VLAN, una placa sin dirección PCI —, el equipo **nombra** eso, en lugar de dejar que hable la ausencia de la marca:

```
  none of these carries the default route. It is on 'br0', which is not a PCI
  NIC, and that is still the path this box is reached over.
```

Una lista sin ninguna marca se leería como *"ninguna de estas es el camino de gestión"*, y es exactamente esa lectura la que cuesta el equipo.

Una placa que Linux ve y el dataplane **todavía no** tiene — una placa instalada con el equipo encendido, por ejemplo — se nombra debajo de la lista: el equipo dice que el dataplane todavía no la tiene y que `system reboot` lo resuelve, diciendo antes lo que cuesta el reinicio.

### El veredicto del driver, y lo que el equipo hace con él

El dataplane no puede tomar una placa que está atada a un driver del kernel. Son tres veredictos, y dos de ellos vienen con la segunda línea que dice lo que hará el equipo:

| Veredicto | Qué significa | Segunda línea |
|-----------|---------------|---------------|
| `<driver>, a kernel driver` | la placa está con el driver del kernel (`ixgbe`, `i40e`, `virtio-pci`, …) | `DPDK cannot take the card through it as it is; when this card is given to the dataplane the box moves it to <driver de DPDK>` |
| `<driver> is a driver DPDK can use` | la placa ya está preparada para el dataplane — `vfio-pci`, `uio_pci_generic` o `igb_uio` | ninguna: no hay nada que mover |
| `no driver is bound to it at all` | ningún driver tiene el dispositivo | `DPDK needs a driver bound to the card; when this card is given to the dataplane the box moves it to <driver de DPDK>` |

```
  Interface     PCI            Driver           Link           Speed
  eno1          0000:03:00.0   ixgbe            up             1000Mb/s
    3c:ec:ef:1a:2b:3c  ixgbe, a kernel driver
      DPDK cannot take the card through it as it is; when this card is given to
      the dataplane the box moves it to vfio-pci
    *** carries the DEFAULT ROUTE ***
  ens1f0        0000:5e:00.0   vfio-pci         up             10000Mb/s
    b4:96:91:0d:1e:2f  vfio-pci is a driver DPDK can use
  ens1f1        0000:5e:00.1   (none)           down           -
    b4:96:91:0d:1e:30  no driver is bound to it at all
      DPDK needs a driver bound to the card; when this card is given to the
      dataplane the box moves it to vfio-pci
```

El nombre del driver de DPDK en la segunda línea **es el de este equipo**, y no un nombre genérico: en un equipo con IOMMU activado sale `vfio-pci`, y en uno sin IOMMU sale `uio_pci_generic`. La pantalla no recalcula esa elección — le pregunta a quien la hace de verdad en el momento de entregar la placa, para que una pantalla no pueda prometer un driver y la entrega usar otro.

Una placa sin ningún driver aparece con `(none)` en la columna `Driver`. Es un estado normal y no un defecto: ocurre con la placa que ya estuvo con el dataplane y fue devuelta, y con la que el kernel no pudo reclamar.

El `mlx5` de Mellanox es la excepción: es un driver bifurcado y el dataplane trabaja con él sin cambiar de driver.

### La primera línea dice lo que el dataplane ya tiene

Siempre, y antes de la lista. Una placa que el **dataplane ya tomó** desaparece del listado de Linux — ya no está ahí para listarse. Sin esa línea, una placa entregada al dataplane y una placa que nunca existió en el equipo se verían igual, y una de esas dos es un defecto de hardware.

```
prisma> show hardware
  the dataplane holds enp2s0. A NIC VPP owns is no longer listed by Linux, so
  it is not in the list below.
```

Cuando el dataplane no tiene ninguna interfaz, la línea es el **mismo diagnóstico** que dan el `show interface` y el autotest de arranque, leído de las mismas fuentes: dos diagnósticos del mismo hecho que discrepan entre sí son peores que uno.

Y un equipo donde Linux no ve ninguna placa PCI recibe una frase, no una tabla vacía. La frase separa los tres casos, que se ven igual en una tabla: el dataplane ya tiene todas las placas (la línea de arriba dice cuáles), el dataplane no pudo consultarse (y entonces la frase dice dónde este equipo escribe por qué el dataplane está callado: en un equipo instalado, `systemctl status prisma-routing-containers` y el log del contenedor del dataplane), o no hay ninguna placa en ningún lado. Una placa virtio en una máquina virtual tiene dirección PCI y sirve: si no aparece aquí, tampoco está en Linux.

*"No hay nada que mostrar"* y *"no hay nada mal"* tienen la misma apariencia en una pantalla, y esta pantalla se lee en un equipo que no reenvía nada.

## `show version` — las versiones del equipo y qué daemons están arriba

Cuando un `show bgp`, un `show ospf` o un `show isis` no responde, y cuando un `commit` rechaza una instancia de enrutamiento, el equipo lo manda aquí. Esta pantalla responde: nombra los daemons en ejecución y los detenidos, uno por uno.

```
prisma> show version
Prisma Routing 0.67.0 (a1b2c3d)
  dataplane: 26.06
  plugin:    0.67.0 (a1b2c3d)
  api:       one connection (vpp_papi)
  routing:   FRRouting 10.7.1
  daemons:   running  bgpd mgmtd ospfd staticd zebra
             stopped  isisd ospf6d
             a stopped daemon takes the configuration that needs it and reaches
             nothing; enable it in /etc/frr/daemons and restart frr
```

La línea `api:` dice cómo habla esta sesión con el dataplane: `one connection (vpp_papi)` es lo normal; `vat2, a process per message` funciona, es bastante más lento por mensaje, y viene con el motivo debajo. Después de los daemons viene la línea `uptime:`, con el tiempo que lleva arriba el equipo y el dataplane.

La línea de los daemons dice qué hacer: un daemon detenido recibe la configuración que depende de él y no llega a ningún lado. Habilítelo en `/etc/frr/daemons` y reinicie el `frr`. Si el que está detenido es uno de los que el propio FRR levanta solo, el mensaje es otro — en ese caso el FRR no terminó de subir, y editar `/etc/frr/daemons` no cambia nada.

Los detenidos aparecen **por nombre**, y no como ausencia en la lista de los que se ejecutan. Quien llega aquí vino de un mensaje que citó **un** daemon, y buscar una palabra que no está ahí es exactamente como se saca la conclusión equivocada.

Si el FRR no responde, la pantalla lo dice, y no "ningún daemon en ejecución":

```
  daemons:   FRR is not answering, so which daemons are running is not known
             this box's routing control plane is down rather than idle:
             'systemctl status frr' and its journal say why
```

Son fallas diferentes con correcciones diferentes: un FRR que no responde es el plano de control caído, y la corrección es levantar el FRR; un FRR que responde sin nada arriba es un equipo cuyos daemons nunca se habilitaron, y la corrección está en `/etc/frr/daemons`. Leer la primera como la segunda lleva al operador a editar un archivo en un equipo que no lo habría leído.

### Qué build está reenviando de verdad

La línea `plugin:` es la versión del **dataplane que está cargado ahora**, leída del propio equipo. La primera línea, `Prisma Routing`, es la versión de lo que está instalado en disco. En la inmensa mayoría de los casos las dos son iguales y el equipo no dice nada más al respecto.

Se separan en un momento previsible: **entre una actualización y el próximo arranque**. Actualizar cambia el dataplane en disco y **no reinicia** el dataplane que se está ejecutando — a propósito, porque reiniciarlo tira todas las sesiones del equipo. Hasta el reinicio, por lo tanto, la VTY, el autotest y el colector ya son la versión nueva y quien traduce paquetes sigue siendo la antigua. La pantalla pasa a decirlo:

```
prisma> show version
Prisma Routing 0.68.0 (9f8e7d6)
  dataplane: 26.06
  plugin:    0.67.0 (a1b2c3d)
             this is the build the dataplane was loaded with at the last boot,
             and it is not the Prisma Routing build above. An upgrade replaces
             bpa_plugin.so on disk and does not restart the dataplane, so until
             this box is rebooted, or 'system dataplane restart' is run, it
             goes on translating with the old one - and both of those end every
             session it is carrying.
```

No es un defecto, es un estado — y es un estado que **usted elige cuándo terminar**. Reiniciar el dataplane, por reinicio o por el comando que cita el propio mensaje, carga la versión nueva y tira todas las sesiones traducidas en el momento en que se da el comando. Por eso el equipo informa y no actúa solo: esa es una ventana de mantenimiento, no una tarea de rutina.

El sufijo entre paréntesis identifica el árbol del que salió ese build. Si termina en `-dirty`, ese build **no** es una versión publicada: salió de un árbol con cambios no commiteados, y eso tiene que aparecer antes de que cualquier investigación empiece por el camino equivocado.

Si el dataplane no responde, la línea lo dice — y no "sin plugin":

```
  plugin:    the dataplane is not answering, so its build is not known
             this box is not forwarding at all rather than forwarding with an
             old build: 'systemctl status vpp' and its journal say why the
             dataplane is silent
```

Y si responde estando arriba **sin el plugin de CGNAT cargado**, el mensaje es otro, porque la corrección es otra: en ese caso el equipo reenvía y no traduce nada.

### Lo que esta pantalla no verifica

La comparación de arriba es entre **dos** archivos: el que está en disco y el que cargó el dataplane. La línea `Prisma Routing` es una frase sobre cerca de treinta, y los otros veintiocho no se verifican aquí, a propósito: `show version` se ejecuta todo el tiempo mientras se trabaja, y rehacer el cálculo cada vez saldría caro para decir que todo está bien.

Quien los verifica todos es el **autotest de arranque**, una vez por arranque, contra la lista que la instalación dejó en el equipo. Si algún archivo no es de la versión que informa el equipo, es ahí donde aparece, con el nombre del archivo. La página **Operación y diagnóstico** describe esa línea y qué hacer con ella.

# Ver también

* [Comandos show](/s/wiki/doc/comandos-show-yfCeHVInDX) — la página que reúne este tema
