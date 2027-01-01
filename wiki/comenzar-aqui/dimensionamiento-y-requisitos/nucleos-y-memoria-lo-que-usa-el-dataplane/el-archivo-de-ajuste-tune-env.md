# El archivo de ajuste tune.env

Esta página describe el archivo `/etc/prisma-routing/tune.env`, que el equipo lee en cada arranque para ajustar núcleos y memoria, y cómo el self-test verifica lo que el kernel realmente hizo.


:::info
**En pocas palabras:** cada valor tiene una forma. Un valor equivocado se rechaza en voz alta y el equipo usa el valor de fábrica. Cualquier cambio solo vale en el arranque siguiente.

:::

# Qué acepta cada variable

Un valor fuera de la forma se **rechaza en voz alta**, con el nombre de la variable y el valor entre comillas, y el equipo usa en su lugar el valor de fábrica.

| Variable | Acepta | De fábrica | Si se rechaza |
|----------|--------|------------|---------------|
| `PRISMA_DATAPLANE_IF` | nombre de interfaz, o vacío | vacío      | —             |
| `PRISMA_SUBSCRIBERS` | solo dígitos | `200000`   | `200000`      |
| `PRISMA_LOW_LATENCY` | `1` o `0`, nada más | `1`        | `1`           |
| `PRISMA_MAX_WORKERS` | solo dígitos, o vacío para sin límite | vacío      | sin límite    |
| `PRISMA_CGNAT_MEMORY_GB` | GB enteros, o vacío para la estimación por `PRISMA_SUBSCRIBERS` | vacío      | la estimación |
| `PRISMA_CONTROL_PLANE_CORES` | solo dígitos, 1 o más, o vacío | vacío (un núcleo) | un núcleo     |
| `PRISMA_MAIN_THREAD` | `shared` o `dedicated`, o vacío | vacío (`shared`) | `shared`      |
| `PRISMA_CGNAT_WORKERS` | solo dígitos, 1 o más, o vacío | vacío (todos) | todos hacen las dos cosas |
| `PRISMA_CONTROL_PLANE_MEMORY_GB` | GB enteros, 1 o más, o vacío | vacío (un cuarto de la RAM) | un cuarto de la RAM |
| `PRISMA_BUFFERS_PER_NUMA` | solo dígitos, o vacío | vacío (16384 por worker) | 16384 por worker |

## `PRISMA_LOW_LATENCY`

`PRISMA_LOW_LATENCY=1`:

* apaga los estados profundos de ahorro de energía del procesador;
* apaga las páginas grandes transparentes;
* mantiene el gobernador de frecuencia en `performance`.

Cuesta energía y compra ráfagas previsibles. Por eso viene en `1`: esto es un router. `0` deja los tres en paz, para un equipo que necesita ahorrar más de lo que necesita reenviar.


:::warning
**Escriba exactamente** `**1**` **o** `**0**`**.** Un valor como `true` o `sim` se rechaza. El equipo dice qué variable rechazó, con qué valor, cuáles son los dos valores que acepta y qué hace cada uno. Sigue con `1` y el arranque continúa.

Esto es deliberado: un error de tipeo **no** puede costar el ajuste del equipo. Una configuración ignorada se corrige editando una línea. Un arranque que falla a mitad del ajuste deja la línea de comandos del kernel diciendo una cosa y el archivo del dataplane diciendo otra, y entonces el equipo reenvía a medias sin ningún contador que lo muestre.

:::

# Solo vale en el arranque siguiente

El aislamiento de núcleos, las hugepages y los estados de energía son línea de comandos del kernel. Cuando el archivo ya dice una cosa y el equipo todavía está corriendo con la línea vieja, el self-test de arranque lo dice con todas las letras, en lugar de dar el equipo por ajustado.

# El self-test lee lo que hizo el kernel, no lo que se pidió

Un parámetro se puede perder en tres lugares:

* el `update-grub` no corrió;
* el equipo no se reinició;
* el kernel lo vio y lo rechazó.

Un equipo que pidió páginas de 1 GB en un procesador que no tiene páginas de 1 GB pasó toda su vida diciendo que estaba ajustado. Por eso son dieciséis reglas leídas de vuelta de la máquina en funcionamiento, cada una en uno de cuatro estados:

* **vigente**
* **pedido y no vigente**
* **no se puede leer en este equipo**
* **no se pidió aquí**

Los cuatro están descritos, con las líneas que imprime el equipo, en [Operación y diagnóstico](/s/wiki-es/doc/operacion-y-diagnostico-iHMcBJQ91I).

## Los núcleos que recibió el dataplane

El equipo calcula el plan de núcleos en cada arranque y lo graba en un archivo que el dataplane lee al iniciar. Dos cosas pueden salirse de lugar sin ningún síntoma:

* el dataplane puede estar corriendo desde **antes** del último cambio de plan. En ese caso sigue en los núcleos con los que arrancó, mientras la pantalla reporta el plan nuevo;
* la línea de comandos del kernel puede no haberse actualizado. En ese caso un thread de reenvío comparte el núcleo con todo lo demás.

En los dos casos el equipo arranca, reenvía, responde a todo y entrega una fracción de la capacidad. **No hay contador que lo delate**: un thread que nunca duerme marca 100% de uso tenga o no el núcleo solo para él.

Por eso el self-test no revisa el archivo. Revisa dónde puso realmente el kernel los threads del dataplane y qué núcleos está aislando realmente el kernel, y se queja cuando los tres no coinciden.

| Caso | Qué lo resuelve |
|------|-----------------|
| Dataplane corriendo desde antes del cambio | Reiniciar el dataplane |
| La línea de comandos del kernel no se actualizó | Un `update-grub` y un reboot |

# Próximo paso

[Memoria del CGNAT: cómo la calcula el equipo](/s/wiki-es/doc/memoria-del-cgnat-como-la-calcula-el-equipo-nKoLpB2Bk5)
