# Reglas: recuperar un equipo que quedó inalcanzable

Esta página es para cuando el equipo desapareció de la red en el instante en que arrancó el dataplane. Va a necesitar la consola del equipo.


:::info
**En pocas palabras:** un equipo sin interfaz de dataplane, o sin el par que lleva la dirección de gestión, parece un equipo que funciona. Desde la consola, o apunta el dataplane solo a la placa de los suscriptores, o le da un bloque `interface` a la placa de gestión. Después, `save`.

:::

# Caso 1: el dataplane tomó la placa de gestión y el camino de vuelta no funcionó

El equipo salió de la red en el instante en que arrancó el dataplane. Desde la consola, apunte el dataplane a la placa de los suscriptores, y solo a ella:

```
prisma> configure
prisma# [edit] system
prisma# [edit system] dataplane
prisma# [edit system / dataplane] interface enp2s0
prisma# [edit] commit
prisma# [edit] exit
prisma> save
```

Con una placa nombrada, todas las demás quedan con Linux. **Después reinicie**, o use `system dataplane restart`, que devuelve todas las placas al kernel, rehace la elección y vuelve a arrancar el dataplane.


:::warning
**Reiniciar no es exceso de celo.** El `commit` solo guarda la elección, porque cambiar la placa de dueño corta el reenvío y el bloque de puertos de todos los suscriptores. Quien elige la ventana es usted, y hasta entonces la placa sigue con quien estaba.

:::

Un equipo sin interfaz de dataplane parece un equipo que funciona: responde, registra logs y acepta configuración, solo que no reenvía. Por eso el autotest indica que no tiene interfaz de dataplane y le dice qué escribir para darle una.

# Caso 2: el autotest dice que la placa se entregó y nada lleva la dirección

Cuando el dataplane toma la placa por la que se alcanza el equipo (en un equipo de una sola placa, es lo que pasa sin que nadie lo pida), el equipo lee de esa placa el camino de gestión que va a necesitar de vuelta: la dirección con la máscara, la MAC y el gateway. Lo hace en el mismo arranque, antes de quitarle la placa a Linux.

Esa dirección vuelve al par `linux_cp` de la interfaz, y la ruta por defecto va a Linux detrás de él. Es por ese par que el equipo pasa a ser alcanzable.

Si el par no existe, la dirección no tiene adónde volver. El equipo arranca reenviando y **sin que nadie pueda llegar a él**, salvo por la consola, en el lugar donde está. El autotest lo dice en la consola, en cada arranque, como falla y no como advertencia:

```
  [FAIL] this box handed its only card over and NO pair carries the address
        The card this box is reached on was given to the dataplane, and the
        linux_cp pair is where the address the box answers on goes back.
        Without one it comes up forwarding and unreachable from anywhere but
        its console.
        the way back it computed on this boot: enp1s0 192.0.2.10/24
        52:54:00:00:00:01
        without a pair: enp1s0
        give each one an 'interface' block in prismash, and commit:
        the block pairs it under its own name.
```

Lea primero la línea del camino de gestión (`the way back it computed on this boot:`). Es la dirección que tenía el equipo, y quien está en la consola no tiene otro lugar de donde sacarla.

**La corrección:**


1. Dele al puerto un bloque `interface`. La placa lleva en el dataplane el nombre que tenía en Linux, y cualquier bloque para ella crea el par con ese mismo nombre. `linux-name` solo hace falta para elegir otro.

   ```
   configure
   interface enp1s0
    no shutdown
    exit
   commit
   ```
2. Después, `exit` y `save`.


:::warning
**El** `**save**` **no es opcional aquí.** Sin él, el par desaparece en el próximo arranque, y el equipo vuelve al mismo punto.

:::


:::info
**Una advertencia que no es falla.** Un equipo que **no** entregó ninguna placa y **no** corre protocolo de enrutamiento sigue recibiendo solo una advertencia por no tener par: `[warn] no linux_cp pair on:`. No está roto: reenviar CGNAT sin protocolo de enrutamiento es una configuración legítima de este producto.

:::

# Cómo saber si salió bien

El equipo vuelve a responder por la red en la dirección de gestión, y el `[FAIL]` del par ya no aparece en el arranque siguiente.

# Próximo paso

[Reglas: murió un disco debajo del espejo de los registros](/s/wiki-es/doc/reglas-murio-un-disco-debajo-del-espejo-de-los-registros-QkLvRTIfqb)
