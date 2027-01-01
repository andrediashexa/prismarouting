# No reenvía: el dataplane se rindió

Cuando el dataplane no logra arrancar, el equipo se rinde con él, devuelve las placas al Linux y graba el motivo en un archivo. Esta página explica ese mecanismo y cómo leer el motivo **antes** de reiniciar.


:::warning
**Lea el archivo del motivo antes de reiniciar.** El reinicio borra el log del contenedor del dataplane. El archivo queda en `/var/log` justamente para sobrevivir a él.

:::

# Qué pasa

El dataplane corre en un **contenedor** (un entorno aislado dentro del Linux del equipo). Si no logra arrancar, el contenedor se reinicia algunas veces y luego deja de intentarlo. En ese punto, la placa ya había sido quitada del Linux para entregarla al dataplane, y el equipo quedaría sin ninguna interfaz.

**Un vigilante de placas se encarga de eso.** Cada 5 segundos, a partir de dos minutos después del arranque, verifica si el contenedor del dataplane se detuvo definitivamente. Si se detuvo:


1. graba el motivo en `/var/log/prisma-routing/why-the-dataplane-stopped`: el estado del contenedor, el código de salida y las últimas 80 líneas que escribió el dataplane;
2. devuelve **todas** las placas tomadas al driver del kernel;
3. vuelve a levantar las interfaces del Linux, para que el equipo vuelva a ser alcanzable.

Devuelve las placas una vez por arranque. Antes de llegar a eso, se ocupa de dos casos:

* un dataplane que se cayó y que Docker volvió a levantar recibe del vigilante la configuración vigente, algunos segundos después;
* un dataplane que salió solo con status 0, sin que nadie lo ordenara, se inicia de nuevo, hasta cinco veces por arranque.

En la práctica, un equipo cuyo dataplane no arranca vuelve a tener la placa en el Linux unos dos minutos después del arranque, sin dataplane.

# Leer el motivo


1. Con el dataplane detenido, `show version` apunta al archivo:

   ```
   show version
   ```

   La línea del plugin dice que el dataplane no está respondiendo y termina con `the dataplane gave up and /var/log/prisma-routing/why-the-dataplane-stopped has what it printed before it did`.
2. Una cuenta de administrador abre un shell con `start shell` y lee el archivo:

   ```
   start shell
   cat /var/log/prisma-routing/why-the-dataplane-stopped
   exit
   ```
3. Mire las últimas líneas: son las que dicen el motivo. Las más comunes están en la página siguiente.

# Próximo paso

[No reenvía: las causas y la solución](/s/wiki-es/doc/no-reenvia-las-causas-y-la-solucion-hx9kWCIm4d)
