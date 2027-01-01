# El volumen de log

Esta página explica cómo el instalador divide el disco, qué queda en el volumen de log y cómo elegir su tamaño.

# Las tres particiones

El disco se divide en **tres** particiones, no en dos:

| Partición | Contenido |
|-----------|-----------|
| ESP       | 512 MB    |
| raíz      | El resto, menos los registros |
| `/var/log/prisma-routing` | Lo que pidió el operador |

# Qué queda en el volumen de log

**Este equipo no guarda registros de conexión.** Los **exporta**, por IPFIX (el formato estándar de log de flujos) vía UDP o TCP, o por syslog, y no se queda con ninguno. Quien los guarda durante el año que exige el Marco Civil (Ley 12.965/2014 de Brasil; los requisitos de retención varían según el país) es el colector (el servidor que recibe los registros).

Lo que queda en este volumen:

* el **trail de configuración**, que es pequeño y es la prueba fechada de lo que el equipo fue configurado para hacer;
* el **spill**: lo que el exportador escribe mientras el colector es inalcanzable.

Si los dos quedaran en la raíz, compartirían espacio con todo lo que el equipo necesita para funcionar. Un colector inalcanzable durante una semana impediría que el equipo escribiera su propia configuración. Con un sistema de archivos propio, un volumen de log lleno es solo un volumen de log lleno.

# Cómo elegir el tamaño

El valor predeterminado es una cuenta, no una suposición. El instalador muestra:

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

El tamaño compra cuánto tiempo aguanta el equipo con el colector caído:

* El techo del *spill* es este volumen, menos el mayor entre 1 GB y una décima parte, reservado para el trail.
* 30 GB dan cerca de 267 días de colector caído con IPFIX sobre TCP a 200 mil suscriptores en modo dinámico (cerca de 106 MB/día en ese cable), o cerca de 53 días con syslog.
* Con los dos activados, la mitad para cada uno.
* **El modo determinístico exporta casi nada** y necesita casi nada de esto. Por eso es una pregunta y no una constante.
* La raíz nunca queda con menos de 8 GB. Un tamaño que la dejaría así se rechaza con la cuenta, en lugar de aceptarse y descubrirse después.


:::info
El volumen se monta con `nofail`. Un equipo que no arranca porque ese volumen desapareció es un equipo en el que nadie puede entrar para descubrir por qué: arranca y se queja. Por eso el autotest de arranque **informa dónde está el volumen**. Sin eso, un equipo cuyo volumen no se montó volvería a escribir en la raíz en silencio.

:::

# Próximo paso

[Espejo del volumen de log en dos discos](/s/wiki-es/doc/espejo-del-volumen-de-log-en-dos-discos-7ASsTNYyCT)
