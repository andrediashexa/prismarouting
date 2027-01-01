# Responder la placa y la dirección de gestión

Esta página muestra las preguntas del instalador sobre la red de gestión y qué significa cada valor predeterminado.

# 1. La placa

```
  A NEW BOX IS CONFIGURED AT ITS CONSOLE, and that is the default
  here: every card this machine has goes to the dataplane, and none
  of them is kept back to be managed on. Answer with a card only if
  this box is reached over the network after it reboots; that card
  is then the one card the dataplane will not claim.

Network cards on this machine:
  a) enp1s0     up     virtio_net   192.0.2.10/24   <- this medium is reaching the network on this one
  b) enp2s0     down   virtio_net   none
  none) no management network   (this box is reached at its console)   <- default

Which card is this box managed on (letter, or a name) [none]:
```

* **El nombre** es el que Linux le da a la placa (`enp1s0`, `enp2s0`). Es también el nombre con el que aparece en la VTY después: el equipo instalado mantiene el nombre de Linux para cada placa, incluidas las que reclama el dataplane.
* **La lista muestra qué es cada placa**: si está activa, qué driver la maneja, qué dirección tiene en este minuto. `enp1s0` y `enp2s0` no le dicen a nadie qué cable está en cuál.
* **La placa por la que el propio medio está alcanzando la red ahora se señala en la lista**, porque es la que usted quiere cuando quiere una. Ya no es el valor predeterminado.


:::info
**El valor predeterminado es** `**none**`**.** Desde la 0.76.0 el equipo reclama por sí solo todas las placas que tiene, y un equipo nuevo se configura en su consola. Responder una placa es una decisión: esa placa pasa a ser la única que el dataplane **no** va a reclamar. Quien presiona Enter recibe el equipo que este producto describe, en lugar de una placa apartada sin que nadie lo haya decidido.

Antes de esta versión el valor predeterminado era la placa del propio medio, y una instalación desatendida tomaba esa placa sin decir nada.

:::

# 2. La dirección

Al responder una placa, el instalador pregunta enseguida cómo se le asigna la dirección:

```
Address: 'dhcp', or one like 10.0.0.2/24 [dhcp]:
```


:::info
**El valor predeterminado de la dirección es** `**dhcp**`**.** Una máquina virtual en una red de laboratorio tiene servidor DHCP y ninguna dirección reservada. Un appliance en el rack tiene dirección reservada y muchas veces ningún DHCP. Solo uno de los dos puede ser el predeterminado, y es el primero: quien presiona Enter necesita recibir un equipo que funcione. Quien está armando el rack ya tiene la dirección anotada y la escribe.

El precio: un equipo que responde `dhcp` donde nadie responde espera a que el cliente desista antes de terminar el arranque, y después **dice en la consola** que está sin dirección.

:::

# 3. El gateway y el DNS

Con dirección estática, el instalador pregunta además el gateway y los servidores DNS.

**Un gateway fuera de la subred de la dirección se rechaza en el momento**, por aritmética. El motivo: `ifup` rechazaría esa ruta cuando la interfaz se activa y seguiría adelante. El equipo arrancaría con dirección, sin ruta predeterminada, alcanzable desde su propia subred y desde ningún otro lugar. De lejos, eso no se distingue de un equipo que no arrancó.

# Próximo paso

[Responder none: quién se queda con las placas](/s/wiki-es/doc/responder-none-quien-se-queda-con-las-placas-pJENZDUlp5)
