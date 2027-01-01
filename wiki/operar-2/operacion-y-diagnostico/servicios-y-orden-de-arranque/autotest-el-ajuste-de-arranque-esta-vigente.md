# Autotest: ¿el ajuste de arranque está vigente?

Esta página explica las líneas del autotest que verifican el ajuste de arranque: lo que el equipo **pidió** al kernel (aislamiento de núcleos, hugepages y otros) frente a lo que **recibió**.


:::info
**En pocas palabras:** lo que se lee de vuelta es lo que el **kernel** está haciendo, no lo que pidió el archivo generado. Un appliance que se dice ajustado cuando el kernel no aceptó el parámetro es peor que uno que no dice nada.

:::

Un parámetro se puede perder en tres lugares:

* `update-grub` no se ejecutó;
* el equipo no se reinició desde entonces;
* el kernel lo vio y lo rechazó.

# Las cuatro respuestas por regla

Ninguna se confunde con otra:

| Línea en el autotest | Qué significa |
|----------------------|---------------|
| `[ ok ] every tuning rule this box can read back is in effect (2)` | todo lo que se podía verificar está vigente, y dice cuántas reglas fueron |
| `[warn] requested and NOT in effect: isolcpus` | se pidió y el kernel no lo está haciendo. La línea de abajo dice qué está haciendo en su lugar |
| `[info] cannot be read on this box: nohz_full` | este equipo no ofrece forma de leer si se aplicó. No es "se aplicó" ni "no se aplicó" |
| `[info] not requested on this box: 99-prisma-routing.conf` | nadie pidió ese ajuste aquí. Un equipo configurado así a propósito no puede verse como un equipo roto |

Medido en un equipo cuyo kernel rechazó el aislamiento:

```
  [warn] requested and NOT in effect: isolcpus
         cpu(s) 1-3 were asked for and the kernel is not isolating them
```

* La línea verde **no sale** junto a una regla rechazada: un equipo con la mitad del ajuste caído no es un equipo ajustado.
* Dos reglas caen en `cannot be read` en hardware real: `rcu_nocbs`, que no tiene lectura fuera de un debugfs solo de root, y la lista de CPUs de `irqbalance`, que está en el entorno del daemon.

# Otras líneas que conviene reconocer

| Lo que aparece | Qué significa | Qué hacer |
|----------------|---------------|-----------|
| `deep C-states left enabled on purpose` | usted puso `PRISMA_LOW_LATENCY=0`, y el equipo está haciendo lo que se le mandó | nada: no es un aviso |
| `booted a command line older than that file` | `tune.env` se editó y el equipo todavía no se reinició desde entonces | reinicie para que entre en vigor |
| `the kernel exposes no idle-state driver` | en una máquina virtual no hay estado de energía que desactivar | nada: ese ajuste no cambia nada ahí |

Un valor que el equipo no acepta en `tune.env` también aparece ahí, con los valores que sí acepta en su lugar. Lo que acepta cada variable está en [Dimensionamiento y requisitos](/s/wiki-es/doc/dimensionamiento-y-requisitos-FuEOaBC4vd).

# Cuando se perdió toda la línea de arranque, es una sola línea

Si el archivo generado pide once parámetros y el arranque no trajo ninguno, eso es un solo hecho sobre el equipo (`update-grub` no se ejecutó, o el equipo no se reinició desde entonces), y no once hechos. El autotest lo dice una vez:

```
  [warn] requested and NOT in effect: the kernel command line
         the generated file asks this boot for 11 parameter(s) and it carries
         none of them: update-grub has not run since that file was written, or
         the box has not rebooted since. Run update-grub and reboot
```

Once copias de la misma frase en una consola de ochenta columnas empujarían todo lo demás fuera de la pantalla.

# Cuando el propio verificador no está

Dos líneas separan *"el ajuste no se aplicó"* de *"nadie pudo verificarlo"*:

| Línea en el autotest | Qué significa |
|----------------------|---------------|
| `[warn] prisma-routing-tune is not on this box, so what the kernel did with the tuning cannot be read here at all` | no hay verificador en este equipo. No se midió nada |
| `[warn] prisma-routing-tune could not say what tuning is in effect, so this box is unmeasured rather than confirmed` | el verificador está y no respondió. Tampoco se midió |

Ninguna de las dos dice que el ajuste está vigente, y ninguna dice que no lo está. Un equipo **no medido** y un equipo **verificado y en buen estado** no pueden verse igual en la pantalla.

Existe además una respuesta que un equipo entregado no debería ver:

```
  [warn] no way to read back a parameter this box sets: <parâmetro>
```

Quiere decir que el equipo escribe un parámetro para el que no existe lectura de vuelta: algo que pide y nunca podrá verificar. Si aparece, el equipo ganó un ajuste nuevo sin ganar su verificador.

# Cómo saber si salió bien

En la consola de arranque, la línea `[ ok ] every tuning rule this box can read back is in effect`, sin ningún `requested and NOT in effect`.

# Ver también

* [Servicios y orden de arranque](/s/wiki-es/doc/servicios-y-orden-de-arranque-xVP9rtwDSR)
* [El equipo arrancó y no reenvía](/s/wiki-es/doc/el-equipo-arranco-y-no-reenvia-DtycFpWiAw)
