# Reglas: archivos que no son de la versión informada

Esta página explica el `[FAIL]` del autotest que dice que hay archivos del equipo que no son de la versión que este informa, y qué hacer.

# Qué verifica el autotest

La primera línea del autotest, y la respuesta de `show version`, es la versión del equipo. Esa línea es una única frase sobre unos treinta archivos: el intérprete de comandos, el plugin del plano de datos, las utilidades, las unidades de servicio y los documentos instalados.

Cuando la instalación termina, deja junto a la versión la lista de lo que puso en el equipo, con una **suma de verificación** (una "huella digital" del contenido) para cada archivo. En cada arranque, el autotest rehace esas sumas y compara.

Con todo en orden, es una sola línea:

```
  [ ok ] all 31 files of that build are the ones it shipped
```

Cuando algún archivo no coincide, el autotest dice cuáles:

```
  [FAIL] 1 file(s) on this box are not from 0.72.0 (beefcaf):
          usr/bin/prisma-routing-tune
```

# Por qué pasa, y por qué importa

Pasa de tres maneras, todas comunes:

* alguien copió al equipo un archivo de otra versión (en general para probar una corrección, y después quedó ahí);
* una instalación se detuvo a la mitad;
* una actualización pasó por una parte del equipo y no por el resto.

En cualquiera de los tres casos, el equipo sigue funcionando y reenviando. Por eso la línea importa: sin ella, la versión informada se sigue tomando como verdad, y todo diagnóstico a partir de ahí se hace contra las notas de otra versión.

# La corrección

Instale de nuevo, completa, la versión que informa el equipo. [Llevar el equipo a una versión nueva](/s/wiki-es/doc/llevar-el-equipo-a-una-version-nueva-m1PIajBXEF) describe el procedimiento y lo que cuesta.

Si fue usted quien puso el archivo ahí a propósito, esa línea es el equipo recordándole que sigue ahí.


:::info
**Los tres archivos de configuración nunca aparecen en esa lista.** `tune.env`, `vpp-base.conf` y `prisma-routing.conf` se escriben una sola vez, en la primera instalación, y desde entonces son suyos: ni la actualización los reemplaza, ni el autotest opina sobre su contenido. Editar el `tune.env` es el archivo cumpliendo su función, no un defecto.

:::

# Líneas vecinas, que no acusan al equipo

| Línea | Qué significa |
|-------|---------------|
| `[warn] no /usr/share/prisma-routing/MANIFEST, so nothing checked that line` | la lista no está. Toda instalación deja una, así que o la borraron, o la instalación no llegó al final. No se midió nada, lo que es distinto de que nada esté mal |
| `[warn] /usr/share/prisma-routing/MANIFEST names no files, so it checked nothing` | la lista está y está vacía. Misma lectura: no se comparó nada |

# Cómo saber si salió bien

En el arranque siguiente a la reinstalación, el autotest muestra `[ ok ] all 31 files of that build are the ones it shipped` (el número de archivos es el de su versión).

# Ver también

* [Reglas que evitan incidentes](/s/wiki-es/doc/reglas-que-evitan-incidentes-JvnIAEVaXt)
* [Operación y diagnóstico](/s/wiki-es/doc/operacion-y-diagnostico-iHMcBJQ91I)
