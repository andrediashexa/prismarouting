# Verificar que el trail no fue adulterado

Esta página muestra cómo probar que el trail de configuración no fue editado, y cómo leer cada tipo de problema que señala la verificación.


:::info
**En pocas palabras:** `show cgnat history verify` verifica la cadena de resúmenes SHA-256 del trail. Señala por separado la alteración, la eliminación del medio y el corte del final. Para probar que el archivo es el mismo, compare el resumen de la cabeza con una copia guardada fuera del equipo.

:::

# Cómo funciona la cadena

Cada entrada del trail lleva un número de secuencia y un resumen SHA-256 sobre **el resumen anterior y su propio texto**. Es como un precinto numerado en el que cada precinto depende del anterior: cambiar un byte cambia el resumen de esa entrada y de todas las siguientes. Una alteración no se puede "cerrar" corrigiendo solo la línea en la que está.

# Verificar


1. Ejecute la verificación:

   ```
   show cgnat history verify
     7 entries checked, chain intact
     head  seq 7 sha256 4e98de83…81f4
   ```
2. Compare el resumen de la cabeza (`head`) con la copia en su syslog remoto o en la NMS (`prAuditHeadDigest`).

# Cómo leer los problemas

Tres formas en que un trail puede estar mal, informadas **por separado**:

| Lo que se hizo | Lo que se informa |
|----------------|-------------------|
| se alteró el texto de una entrada | `BROKEN at entry 2`: la entrada entera, y que no coincide con su propio resumen |
| se eliminó una entrada del medio | `BROKEN before entry 4`: la secuencia salta de 2 a 4 |
| se eliminaron entradas del final | `TRUNCATED: the file ends at entry 5 and this dataplane wrote up to 7` |

La **secuencia se verifica antes que el resumen**, y ese orden es el diagnóstico. Eliminar una entrada también rompe el resumen de la siguiente; un verificador que mirara primero el hash informaría toda eliminación como una alteración de la línea inocente después del hueco, y mandaría a quien investiga a una línea que nadie tocó.

## Entradas antiguas y trail sin cadena

* Las entradas escritas antes de que existiera la cadena siguen siendo legibles y se informan como **no cubiertas**, nunca se cuentan como limpias.
* Un archivo sin ninguna entrada encadenada se informa como `no chained entries: nothing here is covered`, nunca como íntegro, porque perder la cadena entera es lo primero que alguien intentaría.


:::info
**Lo que esto prueba, y lo que no prueba.** Detecta un trail que fue **editado**, y dice dónde. Lo que no hace es impedir que alguien con acceso de escritura al archivo **y** a este algoritmo reescriba el trail entero recalculando todos los resúmenes. Una cadena que verifica prueba que el archivo no fue editado, no que es el mismo archivo. Compare el resumen de la cabeza con la copia en su syslog remoto.

:::

# Cómo saber si salió bien

La salida dice `chain intact`, y el `sha256` del `head` es igual al que usted guardó fuera del equipo.

# Ver también

* [El formato del registro, las fallas y la verificación del trail](/s/wiki-es/doc/el-formato-del-registro-las-fallas-y-la-verificacion-del-trail-aNbZJRjheA) — la visión general
* [El trail de configuración: quién cambió qué](/s/wiki-es/doc/el-trail-de-configuracion-quien-cambio-que-FfDOjtPnaV)
