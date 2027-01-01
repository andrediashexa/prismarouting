# Elegir la placa del dataplane

Esta página es para quien quiere decirle al equipo qué placa debe usar el dataplane, en lugar de dejar la elección automática. El caso típico: guardar placas para Linux en un equipo con varias.


:::info
**En pocas palabras:** `system` > `dataplane` > `interface <nombre>` hace que el dataplane tome **solo** esa placa. El `commit` guarda la elección, pero la placa solo cambia de dueño en el próximo reinicio.

:::

# Nombrar la placa

Este comando fue alguna vez un paso obligatorio. Hoy es un **override**: una elección suya por encima de la regla automática. Es **exclusivo**: nombrar una placa hace que el equipo reclame esa y **ninguna otra**.

```
prisma> configure
prisma# [edit] system
prisma# [edit system] dataplane
prisma# [edit system / dataplane] interface enp2s0
prisma# [edit system / dataplane] commit
```

* Nombre la placa que lleva a los suscriptores. Todas las demás quedan con Linux.
* `no interface`, en el mismo nivel, le devuelve la elección al equipo.

El nombre es el que **Linux** le da a la placa. **TAB** y `?` listan las que tiene el equipo y marcan cuál lleva la ruta por defecto:

```
prisma# [edit system / dataplane] interface ?

  enp1s0  carries the default route: its address moves with it
  enp2s0  card
  <nic>
```

Solo entran en la lista las placas que **tienen dirección PCI**, las únicas que el dataplane puede recibir. `lo`, un puente, un *bond* y un *veth* no aparecen. La lista no ofrece un nombre que el equipo rechazaría enseguida.

# Lo que el equipo rechaza, y lo que solo avisa

**La placa que lleva la ruta por defecto se acepta**, en un equipo que tiene otra placa, si es la que usted nombra. Antes se rechazaba. El rechazo se quitó porque un equipo nuevo se configura en la consola, y proteger la placa de acceso por la red no ayudaba a nadie en ese momento.

En el momento en que usted escribe, no se dice nada. Lo que cambia es el `commit`: el párrafo sobre su sesión deja de decir que está a salvo y pasa a decir que se cae con ella:

```
    restarting it hands the card over and ends every session on this box,
    including this one, so it is not done for you
```

**Un nombre que el equipo no tiene se rechaza, y el equipo dice cuáles tiene:**

```
prisma# [edit system / dataplane] interface eth9
error: dataplane interface eth9: this box has no such interface
    the cards it has: enp1s0, enp2s0
    this is the name LINUX gives the card, which is what the dataplane is
    handed; 'show interface' lists what the dataplane already has, and on a box
    with no card that is nothing
```

Un rechazo ocurre en el prompt, no después del `commit`. Nada entra en la candidata (la configuración en edición).

# El `commit` guarda; el que mueve la placa es el reinicio

Cambiar el override no mueve ninguna placa en el momento. Entregar la placa al dataplane se la quita a Linux y corta todo lo que llega al equipo por ella. Por eso el `commit` se detiene justo antes de eso y dice dónde está el límite:

```
prisma# [edit] commit
dataplane interface: enp2s0
    stored, and the boot tuning was recomputed for it
    NOT IN EFFECT YET: the dataplane claims its card when it starts, and this
    commit does not restart it
    restarting it hands the card over and ends whatever is reaching this box
    through enp2s0. The path this box is routed out of is 'enp1s0', which Linux
    keeps, so this session is not what it costs
    it is not done for you all the same: nothing here has measured what
    stopping the dataplane costs a box carrying traffic
    reboot the box in a window you have chosen, and it comes up forwarding on
    that card
commit complete
```

**El párrafo del medio habla de su equipo, y cambia con él.** En este ejemplo la gestión está en `enp1s0`, que Linux conserva. Entonces detener el dataplane no corta su sesión. En un equipo de una sola placa, la misma pantalla dice que la sesión se cae con él:

```
    restarting it hands the card over and ends every session on this box,
    including this one, so it is not done for you
```

Hay cuatro respuestas posibles, una para cada tipo de equipo. El equipo elige la suya leyendo por dónde se lo alcanza.


:::warning
Cuando no logra leer por dónde se lo alcanza, el equipo **avisa** que la sesión puede caerse. Prefiere equivocarse hacia ese lado: un aviso innecesario cuesta una ventana de mantenimiento; un "está a salvo" equivocado deja al equipo sin nadie que lo alcance.

:::

# Cómo saber si salió bien

Después de reiniciar el equipo en la ventana elegida, ejecute `show hardware`. La placa que usted nombró aparece bajo `Claimed by the dataplane:`, y las demás siguen con Linux.

# Ver también

* [Verificar qué placa tomó el dataplane](/s/wiki-es/doc/verificar-que-placa-tomo-el-dataplane-EOSYYL2f66)
* [Equipo de una sola placa: la gestión se va con ella](/s/wiki-es/doc/equipo-de-una-sola-placa-la-gestion-se-va-con-ella-2TOdgMPtAT)
* Vuelva a [La placa del dataplane](/s/wiki-es/doc/la-placa-del-dataplane-cual-reclama-el-equipo-y-como-elegir-dDI6jJlUHT)
