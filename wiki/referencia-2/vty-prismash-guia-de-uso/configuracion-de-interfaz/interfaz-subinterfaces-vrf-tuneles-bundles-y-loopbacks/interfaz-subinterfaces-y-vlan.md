# Interfaz: subinterfaces y VLAN

Esta página muestra cómo crear una subinterfaz con VLAN, de principio a fin, y qué rechaza el equipo. Úsela para terminar suscriptores o clientes en VLAN sobre un mismo puerto físico.


:::info
**En pocas palabras:** escriba `interface <padre>.<tag>` con un nombre que el equipo todavía no tiene, ponga `vlan <tag>` y la dirección, y haga `commit`. El número después del punto tiene que ser igual al tag externo.

:::

Una **subinterfaz** es una porción lógica de un puerto físico: recibe solo las tramas marcadas con un tag de **VLAN** (802.1Q).

# Crear una, de principio a fin

Basta escribir un nombre que el equipo todavía no tiene, con el formato `<padre>.<tag>`: eso es lo que crea la subinterfaz. El `?` lo dice en la línea debajo de la lista de interfaces: ofrece las que existen, y la nota de abajo dice qué nombres crean una nueva.

```
prisma> configure
prisma# [edit] interface enp3s0.100
prisma# [edit interface enp3s0.100] vlan 100
prisma# [edit interface enp3s0.100] ipv4 address 100.64.0.1/22
prisma# [edit interface enp3s0.100] exit
prisma# [edit] commit
commit complete
```


1. `interface enp3s0.100` crea la subinterfaz en el puerto `enp3s0`.
2. `vlan 100` le da el tag 100, igual al número del nombre.
3. `ipv4 address` pone la dirección.
4. `commit` aplica.

Después de eso, la subinterfaz existe en el dataplane y lleva el tag. Recibe su propio par en Linux, con el mismo nombre, como toda interfaz que tiene un bloque. Entonces Linux y el enrutamiento la ven con la dirección:

```
prisma> show interface
  Interface                  State  MTU    Address             Linux
  enp3s0                     up     1500   192.0.2.198/24      enp3s0
  enp3s0.100                 up     1500   100.64.0.1/22       tap4096.100 enp3s0.100
```

Una subinterfaz es una interfaz: todo lo que vale en una interfaz vale dentro de ella (vea [Interfaz: todos los comandos](/s/wiki-es/doc/interfaz-todos-los-comandos-gY7oa1od65)).

# Dos tags (`inner`)

```
interface enp3s0.100
 vlan 100
 ipv4 address 100.64.0.1/22
 exit

interface enp3s0.200
 vlan 200 inner 10
 exit
```

`vlan 200 inner 10` crea una subinterfaz de dos tags: el externo 200 y el interno 10.

En una subinterfaz de dos tags, las tramas que llegan con **más** de dos tags y el mismo par externo/interno también coinciden. Si su diseño depende de que coincidan exactamente dos, confirme el comportamiento antes de ponerlo en producción.

# Lo que se rechaza y lo que solo genera aviso

**Si el padre está en** `shutdown`**, la subinterfaz queda esperando, y el** `commit` **pasa de todas formas.** VPP (el motor del dataplane) no levanta una subinterfaz mientras la interfaz padre está down, así que el equipo no lo intenta y lo dice:

```
warning: interface enp4s0.100: left shut down
    the dataplane will not bring a sub-interface up while its parent is down,
    and enp4s0 is shut down; 'no shutdown' on enp4s0 brings both up
```

Un `no shutdown` en el padre levanta los dos. Es un aviso y no un rechazo: el `commit` aplica el resto normalmente.

**El padre tiene que existir.** `interface ens99.100` en un equipo sin `ens99` se rechaza en el `commit`, nombrando al padre:

```
error: interface ens99.100: its parent ens99 is not on this box
error: candidate did not pass validation; nothing applied
```


:::warning
**El número después del punto tiene que ser igual al tag externo.** `enp3s0.7` con `vlan 100` se rechaza.

El equipo nombra la subinterfaz por el tag, y la configuración vigente se lee del equipo. Si los dos nombres pudieran divergir, usted leería un nombre y el equipo tendría otro.

:::


:::warning
**El tag va de 1 a 4094, en las dos posiciones.** `vlan 0`, `vlan 4095` y cualquier número por encima se rechazan en el momento en que usted escribe. Lo mismo vale para el tag interno: `vlan 100 inner 0` y `vlan 100 inner 4095`.

```
error: vlan 4095 out of range (1-4094): 802.1Q reserves 0 and 4095
```

El cero y el 4095 los reserva el propio 802.1Q. El cero es la marca de prioridad: una trama que lleva el encabezado de tag y ninguna VLAN dentro. El 4095 no es asignable. Ningún switch del otro lado entrega ni uno ni otro, así que una subinterfaz construida sobre ellos parece configurada y no lleva nada.

:::

# Eliminar

`no interface enp3s0.100` elimina la subinterfaz **y lo que tenía**: una dirección que quedara atrás describiría un puerto que no existe. No existe `no vlan`: vea [Interfaz: shutdown y no](/s/wiki-es/doc/interfaz-shutdown-y-no-ZZ0oLkOMwA).

# Cómo saber si salió bien

`show interface` muestra la subinterfaz con `State` `up`, la dirección y el par en la columna `Linux`, como en el ejemplo de arriba. Si quedó down, verifique si el padre está en `shutdown`.

# Ver también

* [Interfaz: subinterfaces, VRF, túneles, bundles y loopbacks](/s/wiki-es/doc/interfaz-subinterfaces-vrf-tuneles-bundles-y-loopbacks-6A7AzgqjXz) — la visión general de estos temas
