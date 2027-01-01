# show hardware: leer la lista de placas

Esta página muestra cómo leer la lista de placas de red de `show hardware`. Úsela en un equipo recién instalado, para elegir qué placa entregar al dataplane, o cuando el dataplane no tiene ninguna interfaz.


:::info
**En pocas palabras:** cada placa viene con nombre, dirección PCI, driver actual, enlace y velocidad. Debajo vienen la MAC y lo que pasa con el driver cuando la placa se entregue al dataplane. La primera línea de la pantalla dice qué placas ya tiene el dataplane, porque esas desaparecen de la lista de Linux.

:::

# Por qué existe esta pantalla

`show interface` responde por el **dataplane** (la parte del equipo que reenvía los paquetes). En un equipo recién instalado, el dataplane no recibió ninguna placa, así que esa pantalla viene vacía, justo en el momento en que hace falta ver qué placas existen para elegir una.

`show hardware` responde otra pregunta: **qué placas físicas ve Linux en este equipo**, con lo necesario para decidir.

# Ejemplo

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

Encima de la lista viene una línea sobre lo que ya tiene el dataplane. Debajo, el conteo de placas y **lo que el equipo va a hacer con cada una** (vea [la ruta por defecto y las placas que toma el dataplane](/s/wiki-es/doc/show-hardware-la-ruta-por-defecto-y-las-placas-que-toma-el-dataplane-swhV54Zqs5)).

# Las columnas

| Columna | Qué es |
|---------|--------|
| `Interface` | El nombre que Linux le da a la placa |
| `PCI`   | La dirección PCI, que es por donde el dataplane reclama el dispositivo |
| `Driver` | El driver que tiene la placa **ahora** |
| `Link`  | El enlace, tal como lo informa el kernel |
| `Speed` | La velocidad, cuando el kernel la informa; `-` cuando el enlace está caído y no hay velocidad que informar |

**La columna** `**Link**` **es ancha** porque los valores que escribe ahí el kernel no son solo `up` y `down`. Cuando el estado no se puede leer, pasa a `unknown`, y existen `lowerlayerdown`, `notpresent`, `dormant` y `testing`. En versiones antiguas la columna tenía el ancho exacto de `up`, y con un estado más largo el estado y la velocidad salían pegados (`unknown-`, `unknown1000Mb/s`).

# Las líneas debajo de cada placa

* La **MAC**, completa en una sola línea: es lo que se compara con la etiqueta del puerto o con la reserva en el DHCP.
* El driver que tiene la placa.
* Lo que pasa con ese driver cuando la placa se entregue al dataplane.

**Por qué importa la última línea.** Todo equipo recién instalado tiene todas las placas con driver de kernel. Decir solo *"DPDK no toma una placa con ese driver"* es verdad, y se lee como *"esta placa no sirve"*, más aún en una VM de una sola placa. Decir **a qué driver mueve el equipo la placa** convierte un callejón sin salida en un paso.

**DPDK** es el modo rápido en el que el dataplane habla directamente con la placa, sin pasar por el kernel. Para eso, la placa tiene que estar en un driver que DPDK use.

# El veredicto del driver

Son tres veredictos, y dos de ellos vienen con una segunda línea que dice lo que hará el equipo:

| Veredicto | Qué significa | Segunda línea |
|-----------|---------------|---------------|
| `<driver>, a kernel driver` | La placa está con el driver del kernel (`ixgbe`, `i40e`, `virtio-pci`, …) | `DPDK cannot take the card through it as it is; when this card is given to the dataplane the box moves it to <driver de DPDK>` |
| `<driver> is a driver DPDK can use` | La placa ya está preparada para el dataplane: `vfio-pci`, `uio_pci_generic` o `igb_uio` | Ninguna: no hay nada que mover |
| `no driver is bound to it at all` | Ningún driver tiene el dispositivo | `DPDK needs a driver bound to the card; when this card is given to the dataplane the box moves it to <driver de DPDK>` |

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

* **El nombre del driver de DPDK es el de este equipo**, no un nombre genérico. En un equipo con IOMMU activado sale `vfio-pci`; en uno sin IOMMU, `uio_pci_generic`. La pantalla no recalcula esa elección: le pregunta a quien la hace de verdad al momento de entregar la placa, para que la pantalla no prometa un driver y la entrega use otro.
* `**(none)**` **en la columna** `**Driver**` es un estado normal, no un defecto. Ocurre con la placa que ya estuvo con el dataplane y fue devuelta, y con la que el kernel no logró reclamar.
* **El** `**mlx5**` **de Mellanox es la excepción:** es un driver bifurcado, y el dataplane trabaja con él sin cambiar de driver.

# La primera línea: lo que ya tiene el dataplane

Viene siempre, antes de la lista. Una placa que el **dataplane ya tomó** desaparece del listado de Linux: ya no está ahí para listarse. Sin esa línea, una placa entregada al dataplane y una placa que nunca existió en el equipo se verían iguales, y una de esas dos es un defecto de hardware.

```
prisma> show hardware
  the dataplane holds enp2s0. A NIC VPP owns is no longer listed by Linux, so
  it is not in the list below.
```

Cuando el dataplane no tiene ninguna interfaz, la línea es el **mismo diagnóstico** que dan `show interface` y el autotest de arranque, leído de las mismas fuentes. Dos diagnósticos del mismo hecho que no coinciden entre sí son peores que uno.

## Cuando la lista viene vacía

Un equipo donde Linux no ve ninguna placa PCI recibe una frase, no una tabla vacía. La frase separa tres casos, que se ven iguales en una tabla:

| Caso | Lo que dice la frase |
|------|----------------------|
| El dataplane ya tiene todas las placas | La línea de arriba dice cuáles |
| No se pudo consultar el dataplane | Dónde escribe este equipo por qué el dataplane está callado: en un equipo instalado, `systemctl status prisma-routing-containers` y el log del contenedor del dataplane |
| No hay ninguna placa en ningún lado | Que no hay placa en ningún lado |

Una placa virtio en una máquina virtual tiene dirección PCI y sirve: si no aparece aquí, tampoco está en Linux.

*"No hay nada que mostrar"* y *"no hay nada mal"* tienen la misma apariencia en una pantalla, y esta pantalla se lee en un equipo que no reenvía nada.

# Próximo paso

* [show hardware: la ruta por defecto y las placas que toma el dataplane](/s/wiki-es/doc/show-hardware-la-ruta-por-defecto-y-las-placas-que-toma-el-dataplane-swhV54Zqs5)
