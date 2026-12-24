# Instalación: la red de gestión

Cómo configura la instalación la red de gestión, y qué avisa de un medio antiguo. Esta página forma parte de [Instalación del appliance](/s/wiki/doc/instalacion-del-appliance-MgWUcARKzM).

## Red de gestión

**Un appliance que no se puede alcanzar después de reiniciar no es un appliance.** El instalador pregunta, junto con las demás preguntas y antes de cualquier escritura, **en qué placa** se gestiona el equipo y **cómo se le asigna la dirección**:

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

La lista usa el nombre que Linux le da a la placa (`enp1s0`, `enp2s0`), que también es el nombre con el que aparece después en la VTY: el equipo instalado mantiene el nombre de Linux para cada placa, incluidas las que reclama el dataplane. La lista muestra **qué es cada placa** - si está activa, qué driver la maneja, qué dirección tiene en este momento - porque `enp1s0` y `enp2s0` no le dicen a nadie qué cable está en cuál. La placa por la que el propio medio está alcanzando la red ahora aparece señalada en la lista, porque es la que el operador quiere cuando quiere una: ya no es la predeterminada.


:::info
**El valor predeterminado es** `**none**`**.** Desde la 0.76.0 el equipo reclama por sí solo todas las placas que tiene, y un equipo nuevo se configura en su consola. Responder una placa es una decisión: esa placa pasa a ser la única que el dataplane **no** va a reclamar. Quien presiona Enter recibe el equipo que este producto describe, en vez de una placa apartada sin que nadie lo haya decidido.

Antes de esta versión el valor predeterminado era la placa del propio medio, y una instalación desatendida tomaba esa placa sin que nadie dijera nada, sin nadie mirando, que es justamente cuando la decisión no debería tomarse sola.

:::

Al responder una placa, el instalador pregunta a continuación cómo se le asigna la dirección:

```
Address: 'dhcp', or one like 10.0.0.2/24 [dhcp]:
```


:::info
**El valor predeterminado de la dirección es** `**dhcp**`**.** Una máquina virtual en una red de laboratorio tiene servidor DHCP y ninguna dirección reservada; un appliance en el rack tiene una dirección reservada y muchas veces ningún DHCP. Solo uno de los dos puede ser el predeterminado, y es el primero: quien presiona Enter necesita recibir un equipo que funcione. Quien está armando el rack ya tiene la dirección anotada delante y la escribe: es una respuesta en ambos casos.

El precio está dicho: un equipo que responde `dhcp` donde nadie responde espera a que el cliente desista antes de terminar el arranque, y después **dice en la consola** que está sin dirección.

:::

Con dirección estática, el instalador además pregunta el gateway y los servidores DNS. **Un gateway fuera de la subred de la dirección se rechaza en el acto**, por aritmética: `ifup` rechaza esa ruta cuando la interfaz se levanta y sigue adelante, así que el equipo arrancaría con dirección, sin ruta predeterminada, alcanzable desde su propia subred y desde ningún otro lugar. A distancia, eso es indistinguible de un equipo que no arrancó.

`none` también es una respuesta, y se **graba**. Sin el archivo, un equipo cuyo operador eligió no tener red de gestión y un equipo instalado por un medio que nunca preguntó son el mismo equipo en el disco, y uno de los dos tiene que ser señalado a gritos en cada arranque mientras que el otro no.


:::warning
**Responder** `**none**` **también decide quién se queda con las placas.** La reserva que impide que el dataplane tome una placa **es** esta respuesta: sin ella, no hay nada reservado para Linux, y una placa que nada reserva es una placa que el dataplane reclama en el próximo arranque: todas, incluida la que usted está usando para administrar el equipo.

El equipo no se pierde: la dirección pasa al par que el dataplane mantiene para esa placa, y pasa a alcanzarse **a través** del dataplane en vez de al lado de él. Pero es un cambio de camino que nadie pidió, y el autotest lo advierte en cada arranque mientras eso sea así:

```
no management network was asked for, and this box is on one anyway
```

Para reservar una placa para Linux después, escriba la estrofa que habría escrito el instalador —en un shell de administrador (`start shell`)— y reinicie el equipo:

```
F=/etc/network/interfaces.d/prisma-routing
echo "auto enp2s0" >> $F
echo "iface enp2s0 inet dhcp" >> $F
```

Una dirección estática lleva `inet static` y una línea `address`. El otro camino, sin shell, es nombrar en la VTY la placa de los suscriptores en `system` > `dataplane` > `interface <placa>`: el dataplane pasa a reclamar solo esa, y las demás quedan para Linux. Vea [Primeros pasos](/s/wiki-es/doc/primeros-pasos-1atRsTUyKZ).

:::

### Lo que dice el equipo después

El autotest de arranque vuelve a leer **el mismo archivo** en cada arranque e informa qué pasó con él:

| Línea en el autotest | Significado |
|----------------------|-------------|
| `[ ok ] managed on enp1s0 (dhcp)` | con la dirección y la ruta impresas debajo |
| `[warn] enp1s0 is up with no default route` | tiene dirección, no tiene ruta predeterminada, y no se pidió ningún gateway |
| `[FAIL] ... has an address and no default route` | **el gateway respondido no tuvo efecto.** La línea nombra el gateway que no entró |
| `[FAIL] ... has no address` | DHCP sin respuesta, o `ifup` falló |
| `[FAIL] management network: this box has no card called enp1s0` | la placa de la instalación ya no está en el equipo. Lista las que están |
| `[FAIL] no management network: nothing was ever written for one` | medio hasta la 0.72.0. La línea trae los comandos que lo resuelven desde esa consola |
| `[info] no management network was asked for at install time` | respondió `none`, y el equipo está realmente solo en la consola |
| `[warn] no management network was asked for, and this box is on one anyway` | respondió `none`, pero Linux tiene una placa con dirección, y es una placa que el dataplane reclama en el próximo arranque |


:::success
**La dirección se imprime en cada arranque**, y es la mitad del motivo por el que DHCP puede ser el predeterminado: un equipo cuya dirección nadie eligió igual le dice, a quien está de pie frente a la consola serial, adónde hacer `ssh`.

:::

## Un medio antiguo trae claves SSH, y la instalación lo advierte

Los medios antiguos de este producto venían con las claves de host SSH ya generadas dentro de la imagen. Todo equipo instalado desde uno de esos medios respondía con la misma clave, y su mitad privada está en el propio medio.

Esas claves no van al disco: la instalación borra lo que vino en el medio y genera un par nuevo, propio de este equipo. Cuando el medio lleva claves, lo dice en la consola:

```
==>   this medium carries ssh host keys; they are not going on the disk:
==>     ssh_host_ecdsa_key ssh_host_ed25519_key ssh_host_rsa_key
==>   every box installed from this medium answers with them
```


:::warning
**El equipo recién instalado está limpio; la advertencia es sobre el medio.** Los otros equipos que se instalaron desde ese mismo medio siguen respondiendo con esa clave hasta que alguien genere claves nuevas en cada uno. El procedimiento, y lo que le cuesta a quien administra, están en [Operación y diagnóstico](/s/wiki-es/doc/operacion-y-diagnostico-iHMcBJQ91I), en la sección sobre el autotest que dice que las claves SSH no se generaron en el equipo.

:::

Un medio nuevo no lleva ninguna clave, y en ese caso la instalación no dice nada de esto.

# Ver también

* [Instalación del appliance](/s/wiki/doc/instalacion-del-appliance-MgWUcARKzM) — la página que reúne este tema
