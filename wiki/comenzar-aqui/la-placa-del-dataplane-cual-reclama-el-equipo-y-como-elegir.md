# La placa del dataplane: cuál reclama el equipo y cómo elegir

Para quien tiene un equipo con más de una placa, o necesita guardar una de ellas para Linux: qué placa toma el dataplane, cómo verificarlo y cómo cambiarlo. Un equipo recién instalado ya reenvía sin que usted toque nada aquí.

## La placa que el equipo elige por sí solo

**Un equipo recién instalado ya reenvía.** No necesita decirle qué placa usar: el dataplane reclama las placas por sí solo, con una regla que cabe en una frase y que se puede prever sin consultar nada.


:::info
**El dataplane reclama todas las placas PCI que tiene este equipo, excepto una reservada para Linux, y nunca la última.**

:::

La reserva **no es un ajuste nuevo**. Es la red de gestión que el instalador ya preguntó, leída de vuelta del archivo que él mismo escribió. Quien realmente quiere una placa guardada para Linux lo dice en la instalación, y en ningún otro lugar después.

El "nunca la última" es la parte que decide el caso más común que existe — la máquina virtual de una sola placa. Allí la reserva se ignora y el dataplane se queda con la placa; de lo contrario el equipo quedaría instalado, correcto y sin reenviar nada, que es justamente el estado que esta regla existe para terminar.

Una placa cuya dirección, MAC y gateway el equipo **no logre leer completos** no se reclama. Una dirección que no sabe leer es una dirección que no sabría devolver, y entregar la placa en ese estado sería una entrega sin vuelta.

### Verificando qué eligió, y por qué

```
show hardware
```

Además de listar las placas, la pantalla explica la decisión. En un equipo de una sola placa, instalado con esa placa como red de gestión:

```
The dataplane claims it. It is the only card this box has, and a reserve
never takes the last card.
```

En un equipo instalado sin red de gestión (`none`, el valor predeterminado), la frase dice que el dataplane se queda con todas y que ninguna placa está reservada para Linux, así que al equipo se llega por la consola.

En un equipo con varias placas y una reservada en la instalación, la pantalla cuenta las placas (`The dataplane claims 2 of this box's 3 cards`), lista las que el dataplane reclamó bajo `Claimed by the dataplane:` y la reservada bajo

```
Reserved for Linux:
```

seguida del nombre de la placa y de la frase que dice que es la red de gestión con la que se instaló el equipo. El nombre es siempre el que Linux le dio a la placa (`enp4s0`, `enp2s0`): el equipo mantiene ese nombre para las placas que el dataplane reclama, y con él aparecen en `show interface` y en el prompt `[edit interface enp4s0]`. El autotest de arranque dice lo mismo en la consola, para quien está mirando la pantalla y todavía no escribió nada.

Un equipo que se comiera una placa en silencio sería peor que uno que pregunta; y uno que ahorrara una en silencio dejaría al operador sin explicación para una placa ausente. Por eso se dicen las dos mitades.

### Cuando usted quiere elegir: `system` > `dataplane`

El comando sigue existiendo y cambió de papel: era un paso obligatorio, ahora es un **override**. Es **exclusivo** — nombrar una placa hace que el equipo reclame esa y **ninguna otra**:

```
prisma> configure
prisma# [edit] system
prisma# [edit system] dataplane
prisma# [edit system / dataplane] interface enp2s0
prisma# [edit system / dataplane] commit
```

Así se guarda una placa para Linux en un equipo con varias: nombre la que lleva a los suscriptores, y todas las demás quedan. `no interface`, en el mismo nivel, devuelve la elección al equipo.

El nombre es el que **Linux** le da a la placa. **TAB** y `?` listan las que tiene el equipo y marcan cuál lleva la ruta default:

```
prisma# [edit system / dataplane] interface ?

  enp1s0  carries the default route: its address moves with it
  enp2s0  card
  <nic>
```

Solo entran en la lista las placas que **tienen dirección PCI** — las únicas que el dataplane puede recibir. `lo`, un puente, un *bond* y un *veth* no aparecen: ofrecer un nombre que el equipo rechazaría enseguida es lo contrario de para qué sirve esta lista.

### Un rechazo en el momento en que escribe, y un aviso en el commit

**En un equipo que tiene otra placa, la que lleva la ruta default se acepta**, si es esa la que usted nombra. Antes se rechazaba, y el rechazo decía cuál era la otra placa. Se quitó porque un equipo nuevo se configura en la consola, y un rechazo que protege la placa por la que se llega al equipo protege un paso que nadie da por la red. En el momento en que escribe, no se dice nada. Lo que cambia es el `commit`: el párrafo sobre su sesión deja de decir que está a salvo y pasa a decir lo que dice el equipo de una sola placa, que cae junto:

```
    restarting it hands the card over and ends every session on this box,
    including this one, so it is not done for you
```

**Un nombre que el equipo no tiene también se rechaza, y dice cuáles tiene:**

```
prisma# [edit system / dataplane] interface eth9
error: dataplane interface eth9: this box has no such interface
    the cards it has: enp1s0, enp2s0
    this is the name LINUX gives the card, which is what the dataplane is
    handed; 'show interface' lists what the dataplane already has, and on a box
    with no card that is nothing
```

En los dos casos nada entra en el candidato: el rechazo ocurre en el prompt, no después del `commit`.

### El `commit` guarda y recalcula; quien mueve la placa es el reinicio

Cambiar el override no mueve ninguna placa en el momento. La entrega saca la placa de Linux y tira todo lo que llega al equipo por ella, así que el `commit` se detiene justo antes de eso y dice dónde está el límite:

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

**El párrafo del medio trata de su equipo, y cambia con él.** En este, la gestión está en `enp1s0`, que Linux conserva, así que tirar el dataplane no tira su sesión. En un equipo de una sola placa la misma pantalla dice que la sesión cae junto:

```
    restarting it hands the card over and ends every session on this box,
    including this one, so it is not done for you
```

Son cuatro respuestas para cuatro equipos, y el equipo elige la suya leyendo por dónde se llega a él. Vale notar hacia qué lado se equivoca cuando no logra leer: **avisa**. Un equipo avisado de una sesión que nunca iba a caer gasta una ventana de mantenimiento que no necesitaba; un equipo al que se le dijo que la sesión estaba a salvo, y no lo estaba, es un equipo al que nadie llega.

## El equipo de una sola placa

En una máquina virtual con una placa virtual — que es como la mayoría de las personas conoce este producto — no existe una segunda placa. La regla ya lo resuelve: **la placa va al dataplane y la dirección de gestión se va con ella**, sin que usted escriba nada.

Cómo funciona: el dataplane se queda con el puerto y mantiene, del lado de Linux, una interfaz emparejada con él. La dirección de gestión pasa a vivir en esa interfaz. Al equipo deja de llegarse *junto al* dataplane y pasa a llegarse *a través de* él. La placa mantiene la misma MAC en la travesía, así que nada del otro lado del cable necesita reaprender nada.

El camino de vuelta — dirección, MAC y gateway — se **calcula en el arranque**, se lee de la placa en la ventana en que todavía es legible, y no sobrevive al arranque que lo calculó. Un registro escrito en un `commit` describiría el equipo del día en que se escribió; este no tiene cómo quedar viejo. La ruta default se repone en Linux junto con la dirección, que es lo que mantiene alcanzable al equipo fuera de su propia subred.


:::warning
Si el equipo arranca con la placa entregada y **nada** del otro lado se quedó con ella, avisa en la consola en lugar de arrancar callado:

```
error: the card this box is reached on was handed over and nothing took it
    Linux no longer has enp3s0 and no interface the dataplane holds has
    52:54:00:12:34:56, so there is no pair for 192.0.2.10/24 to go on
    this box has no address and cannot be reached over the network until that
    is repaired from here
    'show hardware' says what the dataplane holds; 'no interface' under
    'system' > 'dataplane' gives the card back at the next start
    the card is named in this file:
    /etc/prisma-routing/tune.env
```

:::

# Cómo verificar

* `show hardware` lista las placas que el dataplane reclamó, y la de gestión no está entre ellas.
* En un equipo de una sola placa, el equipo sigue alcanzable después del reinicio que entrega la placa al dataplane.

# Ver también

* [Primeros pasos](/s/wiki/doc/primeros-pasos-1atRsTUyKZ) — el camino de la ISO al primer CGNAT
* [Dimensionamiento y requisitos](/s/wiki/doc/dimensionamiento-y-requisitos-FuEOaBC4vd) — cuántas placas necesita la máquina
* [Gestión en una VRF propia](/s/wiki/doc/gestion-en-una-vrf-propia-ibjQgO0n3X) — cuando la gestión no puede quedar en la red principal

### Placa sin driver en DPDK

El dataplane usa las placas por DPDK, y no todas tienen driver allí. Los puertos onboard de muchos servidores no lo tienen: los del HP DL360 Gen9 (Broadcom BCM5719), por ejemplo. Intel X520, X710 e i350 sí.

Una placa así **funciona igual**, por el driver de Linux, y Prisma avisa en el login, en `show interface` y en `show hardware`:

* `NOT LOADED BY DPDK`: el puerto reenvía, pero sin la capacidad de conmutación de DPDK. El procesador copia cada paquete. Sirve para pruebas, gestión y poco tráfico; para suscriptores, use una placa con driver en DPDK.
* `NOT IN THE DATAPLANE (VPP)`: el puerto no conmuta ni enruta nada. Solo Linux lo tiene.

La placa por la que se accede al equipo sigue en Linux.

Hay otros dos casos:

* **DPDK tiene driver, pero no logra iniciar la placa.** El aviso dice `which could not start it`. El equipo devuelve la placa al driver de Linux y sigue funcionando. Puede ser el firmware de la placa o, en servidores HP ProLiant, una reserva de memoria del propio servidor. `system dataplane restart` lo intenta de nuevo por DPDK.
* **Linux tampoco tiene driver.** La placa no se convierte en interfaz, y el aviso la muestra por su dirección PCI.
