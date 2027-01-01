# Espejo del volumen de log en dos discos

Esta página explica el espejo del volumen de log en un segundo disco: por qué existe, qué protege y cómo seguir su estado.


:::info
**En pocas palabras:** solo se hace espejo del volumen de log, no del sistema. Si un disco muere, los registros siguen en el otro. El valor predeterminado es no hacer espejo.

:::

# Por qué hacer espejo

Con un solo disco, una única falla de hardware pierde **lo que está en ese volumen**. Eso no es lo mismo que quedar fuera de servicio: la indisponibilidad termina con una reinstalación, y esa pérdida no.

* El trail de configuración es la prueba fechada de lo que el equipo fue configurado para hacer. En modo determinístico, es la mitad de la respuesta a una orden judicial; el algoritmo es la otra mitad.
* El spill son registros que el colector **todavía no recibió**. Un disco que se los lleva abre un hueco en el año de retención de otra persona, y nada en este equipo lo recompone.

# La pregunta del instalador

Cuando la máquina tiene un segundo disco, el instalador pregunta:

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


:::warning
**El valor predeterminado es** `**none**`**, y un Enter vacío acepta el valor predeterminado.** Un segundo disco dentro de la máquina no es una autorización para destruir lo que hay en él. La confirmación final repite **los dos** discos, porque los dos se borran con el mismo `yes`.

:::

El segundo disco se rechaza cuando:

* es el disco de destino;
* es el medio de arranque;
* es una partición en lugar de un disco entero;
* es menor que el tamaño pedido para el volumen de log (un espejo tiene el tamaño de su disco más pequeño).

A un equipo con **un solo disco** no se le pregunta, no recibe ningún arreglo y su autotest no menciona el espejo. Nada cambia para quien tiene un disco.

# Por qué el volumen, y no el sistema

La asimetría es la razón de ser del espejo. Los dos lados se midieron en un equipo instalado y luego encendido con uno de los discos fuera:

| Muere el disco | Lo que se observó |
|----------------|-------------------|
| Del espejo     | El equipo arranca normalmente. El volumen sigue montado en el arreglo funcionando con una sola pata, lo que se grabó antes de la falla sigue ahí, y el autotest dice `[FAIL] the records mirror is DEGRADED: 1 of 2 disks` sin nadie conectado |
| Del sistema    | La máquina no llega a cargar nada: se queda en el firmware. Es una reinstalación. **El contenido del disco sobreviviente se leyó en otra máquina**, con ese equipo apagado |

# Lo que dice el autotest después

El autotest de arranque informa el estado del espejo en **cada** arranque. Un espejo que nadie sigue se convierte, en silencio, en un solo disco, y después en ninguno.

| Línea en el autotest | Significado |
|----------------------|-------------|
| `[ ok ] records mirrored on 2 disks (...)` | Los dos discos, al día |
| `[ ok ] ... synchronising 20.0%` | Los dos discos, todavía copiando. Ya está protegido |
| `[warn] the records mirror is REBUILDING` | Disco cambiado, copia en curso |
| `[FAIL] the records mirror is DEGRADED` | **Un disco murió.** La próxima falla pierde el año |
| `[FAIL] ... installed with a records mirror and is not using it` | El equipo se instaló con espejo y no está usando ninguno |

Justo después de la instalación el espejo todavía se está sincronizando, en segundo plano. El equipo ya se puede usar: la escritura va a los dos discos desde el primer instante.

# Cómo saber si salió bien

El autotest muestra `[ ok ] records mirrored on 2 disks (...)` o, justo después de la instalación, `[ ok ] ... synchronising`.

# Próximo paso

[Instalación desatendida](/s/wiki-es/doc/instalacion-desatendida-puZm7fvCJf)
