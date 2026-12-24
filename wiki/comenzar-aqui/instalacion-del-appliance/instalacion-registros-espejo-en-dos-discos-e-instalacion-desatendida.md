# Instalación: registros, espejo en dos discos e instalación desatendida

Dónde quedan los registros de conexión, el espejo del volumen de log en dos discos y la instalación desatendida. Esta página forma parte de [Instalación del appliance](/s/wiki/doc/instalacion-del-appliance-MgWUcARKzM).

## Dónde quedan los registros de conexión

El disco se divide en **tres** particiones, no dos:

| Partición | Contenido |
|-----------|-----------|
| ESP       | 512 MB    |
| raíz      | el resto, menos los registros |
| `/var/log/prisma-routing` | lo que pidió el operador |

**Este equipo no guarda registros de conexión.** Los **exporta** —IPFIX por UDP o TCP, o syslog— y no se queda con ninguno: quien los guarda durante el año que exige el Marco Civil (Ley 12.965/2014 de Brasil; los requisitos de retención varían según el país) es el colector. Lo que queda en este volumen es el **trail de configuración**, que es pequeño y es la prueba fechada de lo que el equipo fue configurado para hacer, y el **spill** que el exportador escribe mientras el colector es inalcanzable.

En el sistema de archivos raíz, cualquiera de los dos comparte espacio con todo lo que el equipo necesita para funcionar: un colector inalcanzable durante una semana impide que el equipo escriba su propia configuración. Con un sistema de archivos propio, un volumen de log lleno es un volumen de log lleno.

El valor predeterminado es un cálculo, no una suposición:

```
  The configuration trail and the export spill go on their own
  filesystem, so that a full log cannot stop the box working. This box
  does not keep connection records: it exports them, and whoever keeps
  them for the year the law asks for is the collector. What this size
  buys is how long the box can spill while a collector is unreachable.
  The arithmetic is in
  /usr/share/doc/prisma-routing/logging.md once this box is installed.
  This disk is 240 GB; at most 231 GB can go to this volume.
Gigabytes for the trail and the export spill [30]:
```

El techo del *spill* es este volumen, menos el mayor entre 1 GB y una décima parte, reservado para el trail: 30 GB dan cerca de 267 días de colector caído por IPFIX sobre TCP a 200 mil suscriptores en modo dinámico (cerca de 106 MB/día en ese cable), o cerca de 53 días por syslog; con los dos activados, la mitad para cada uno. **El modo determinístico exporta casi nada** y necesita casi nada de esto; por eso es una pregunta y no una constante. La raíz nunca queda con menos de 8 GB, y un tamaño que la dejaría así se rechaza con el cálculo, en vez de aceptarse y descubrirse después.


:::info
El volumen se monta con `nofail`. Un equipo que no arranca porque ese volumen desapareció es un equipo en el que nadie puede entrar para averiguar por qué: arranca y se queja. Por eso el autotest de arranque **informa dónde está el volumen**: sin eso, un equipo cuyo volumen no se montó vuelve a escribir en la raíz en silencio.

:::

## Espejo del volumen de log en dos discos

Con un solo disco, una única falla de hardware pierde **lo que está en ese volumen**, y eso no es lo mismo que quedar fuera de servicio: la indisponibilidad termina con una reinstalación, y esa pérdida no. El trail de configuración es la prueba fechada de lo que el equipo fue configurado para hacer —en modo determinístico, la mitad de la respuesta a una orden judicial, siendo el algoritmo la otra mitad— y el spill son registros que el colector **todavía no recibió**, así que un disco que se los lleva abre un hueco en el año de retención de otra persona que nada en este equipo recompone.

Por eso, cuando la máquina tiene un segundo disco, el instalador pregunta:

```
  This machine has another disk. The log volume - the configuration
  trail, and the records the collector has not received yet - can be
  kept on BOTH, so that one disk failing does not take it with it,
  which is a loss no reinstall undoes.
  The system is NOT mirrored: a dead system disk is a reinstall, and
  what is on the survivor can still be read on another machine.
  EVERYTHING ON THE DISK YOU CHOOSE IS DESTROYED.
  a) /dev/sdc         932G  WD Black 1TB
  none) one disk, no mirror   <- default

Mirror the log volume onto which disk [none]:
```


:::info
**El valor predeterminado es** `**none**`**, y un Enter vacío acepta el predeterminado.** Un segundo disco dentro de la máquina no es una autorización para destruir lo que hay en él. La confirmación final repite **los dos** discos, porque ambos se borran con el mismo `yes`.

:::

**Se espeja ese volumen, y no el sistema.** La asimetría es la razón de ser del espejo, y sus dos lados se midieron en un equipo instalado y luego encendido con ese disco retirado:

| Muere el disco | Lo que se observó |
|----------------|-------------------|
| del espejo     | el equipo arranca normalmente, el volumen sigue montado en el arreglo funcionando con una sola pata, lo que se grabó antes de la falla sigue ahí, y el autotest dice `[FAIL] the records mirror is DEGRADED: 1 of 2 disks` sin nadie conectado |
| del sistema    | la máquina no llega a cargar nada: se queda en el firmware. Es una reinstalación. **El contenido del disco sobreviviente se leyó en otra máquina**, con ese equipo apagado |

A un equipo con **un solo disco** no se le pregunta, no recibe ningún arreglo y su autotest no menciona el espejo. Nada cambia para quien tiene un disco.

El segundo disco se rechaza cuando es el disco de destino, cuando es el medio de arranque, cuando es una partición en lugar de un disco entero, o cuando es menor que el tamaño pedido para el volumen de log - un espejo tiene el tamaño de su disco más pequeño.

### Lo que dice el equipo después

El autotest de arranque informa el estado del espejo en **cada** arranque. Un espejo que nadie supervisa se convierte, en silencio, en un solo disco, y después en ninguno.

| Línea en el autotest | Significado |
|----------------------|-------------|
| `[ ok ] records mirrored on 2 disks (...)` | los dos discos, al día |
| `[ ok ] ... synchronising 20.0%` | los dos discos, todavía copiando. Ya está protegido |
| `[warn] the records mirror is REBUILDING` | disco reemplazado, copia en curso |
| `[FAIL] the records mirror is DEGRADED` | **murió un disco.** La próxima falla pierde el año |
| `[FAIL] ... installed with a records mirror and is not using it` | el equipo se instaló con espejo y no está usando ninguno |

Justo después de la instalación el espejo todavía se está sincronizando, en segundo plano. El equipo ya se puede usar: la escritura va a los dos discos desde el primer instante.

## Instalación desatendida

Para laboratorio, pruebas de arranque y PXE, las respuestas vienen de la línea de comandos del kernel:

| Parámetro | Efecto |
|-----------|--------|
| `prisma-routing.install` | pregunta todo en la consola |
| `prisma-routing.install=/dev/vda` | usa ese disco, y sigue preguntando el resto |
| `prisma-routing.hostname=<nombre>` | responde la pregunta del hostname |
| `prisma-routing.timezone=<zona>` | responde la pregunta de la zona horaria |
| `prisma-routing.password=<contraseña>` | responde la pregunta de la contraseña de root |
| `prisma-routing.log-gb=<n>` | gigabytes para los registros de conexión |
| `prisma-routing.mirror=<disco>` | espeja los registros en ese segundo disco |
| `prisma-routing.mgmt-interface=<placa>` | placa por la que se gestiona el equipo |
| `prisma-routing.mgmt-address=<a>` | `dhcp`, `a.b.c.d/nn`, o `none` |
| `prisma-routing.mgmt-gateway=<ip>` | solo con dirección estática |
| `prisma-routing.mgmt-dns=<ip>[,<ip>]` | solo con dirección estática |
| `prisma-routing.answers[=<archivo>]` | lee las respuestas de un archivo (sección siguiente) |
| `prisma-routing.yes` | omite las confirmaciones y después **apaga la máquina** |


:::warning
**Atención con** `prisma-routing.password`**:** la línea de comandos del kernel queda legible para todos en `/proc/cmdline` durante toda la vida del sistema que arrancó. No sobrevive en la máquina instalada, pero cualquiera conectado al medio durante la instalación puede leerla. Para una instalación presencial, déjela fuera y responda en el prompt. Para una instalación desatendida, use el archivo de respuestas.

:::

Con `prisma-routing.yes`, la red de gestión es `none` y el instalador lo dice: una instalación desatendida que quiere red de gestión pasa `prisma-routing.mgmt-address=`, y entonces el instalador usa la placa por la que el medio está alcanzando la red, o `prisma-routing.mgmt-interface=` para elegir otra.

Con `prisma-routing.yes` y sin `prisma-routing.log-gb`, el instalador toma el valor predeterminado **y dice que lo tomó**. Una instalación desatendida no tiene una consola desde la cual responder, y una pregunta que nadie puede responder es una instalación colgada.

El apagado al final no es una comodidad: sin él la máquina queda en un prompt de login hasta que alguien la apague, y el mensaje de finalización sale truncado.

### Respuestas en un archivo

Es el camino recomendado para una instalación desatendida: las mismas respuestas, la contraseña entre ellas, leídas de un archivo en lugar de publicadas para todo proceso del medio.

```
disk     = /dev/sda
hostname = cgnat01
timezone = America/Sao_Paulo
log-gb   = 30
password = <la contraseña de root de este equipo>
yes      = yes
```

`prisma-routing.answers` sin valor lee `prisma-routing.answers` en la raíz del medio; con valor, la ruta indicada. Las claves son `disk`, `hostname`, `timezone`, `log-gb`, `mirror`, `password`, `mgmt-interface`, `mgmt-address`, `mgmt-gateway`, `mgmt-dns` y `yes`, con el mismo significado que los parámetros anteriores.

| Regla | Por qué |
|-------|---------|
| Una clave desconocida se **rechaza**, no se ignora | un `password` mal escrito sería una instalación detenida en una pregunta sin consola para responder |
| Un archivo que no existe se rechaza | caer en las preguntas es el mismo bloqueo por otro camino |
| Una respuesta dada en la línea de comandos **gana** sobre el archivo | la línea se escribe para este arranque; el archivo viaja con el medio a toda instalación |
| `#` solo inicia un comentario al **principio** de la línea | una contraseña puede contener `#`, y cortarla ahí instalaría un equipo con un pedazo de la contraseña |
| La contraseña nunca se imprime, ni siquiera en un error | una línea que no se entendió se cita por su número, no por su contenido |


:::warning
**El archivo es una credencial.** Saca la contraseña de `/proc/cmdline` y la pone en el medio: quien lee el medio lee la contraseña, y la instalación lo dice en la consola. Ninguna ISO publicada trae un archivo de respuestas; escriba el suyo en el medio que usa y guarde ese medio como guardaría la contraseña. El archivo no se copia al equipo instalado.

:::

# Ver también

* [Instalación del appliance](/s/wiki/doc/instalacion-del-appliance-MgWUcARKzM) — la página que reúne este tema
