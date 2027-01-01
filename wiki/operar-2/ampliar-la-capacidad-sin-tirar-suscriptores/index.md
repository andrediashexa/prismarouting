# Ampliar la capacidad sin tirar suscriptores

Esta página muestra cómo agregar capacidad a un CGNAT en producción. Existe un camino que tira a todos los suscriptores del pool y uno que no tira a nadie; aquí verá los dos y cuándo se aplica cada uno.


:::info
**En pocas palabras:** en un pool determinístico, la dirección y el bloque de cada suscriptor se **calculan** con una fórmula. Hacer crecer el pool cambia la fórmula y tira todas sus sesiones. Para no tirar a nadie, agregue la capacidad como **un segundo pool**, con otro rango de suscriptores. Antes de cualquier cambio, ejecute `commit check`.

:::

# Por qué ampliar es peligroso aquí

En un pool **determinístico**, el mapeo es `índice del suscriptor → (dirección pública, bloque de puertos)`, **calculado** a partir de los conjuntos de direcciones del pool, del tamaño del bloque, del rango de puertos y de la política. Piense en una división: el suscriptor número N cae en la dirección y en el bloque que indica la cuenta.

Cualquier cosa que cambie el **divisor** (por ejemplo, la cantidad de direcciones públicas) cambia la respuesta para casi todo el mundo. Cada suscriptor cambia de dirección o de bloque, y toda sesión del pool termina.

# Los dos caminos

| Camino | Quién cae | Cuándo usarlo |
|--------|-----------|---------------|
| [Hacer crecer el pool con `commit remap`](/s/wiki-es/doc/hacer-crecer-el-pool-con-interrupcion-commit-remap-rF5zHGK5gC) | **todas** las sesiones del pool, en el instante del commit | pool pequeño, ventana acordada, o no se puede organizar el segundo pool |
| [Agregar un segundo pool](/s/wiki-es/doc/crecer-sin-interrupcion-un-segundo-pool-MtVBup2Qu1) | nadie     | cuando se puede reservar un rango nuevo del espacio de suscriptores para la capacidad nueva |

# Lo que no cambia, incluso en el peor caso

* **Las respuestas pasadas siguen siendo resolubles.** El trail registra la definición completa, fechada en UTC, en cada cambio. Un requerimiento sobre el mes pasado se responde con la definición del mes pasado.
* **Nada se corrompe.** Las sesiones terminan; no quedan equivocadas.
* **El log sigue completo.** En el modo dinámico, los eventos de asignación y liberación no se ven afectados, y cambiar el pool cierra con una liberación cada bloque que retenía. En el determinístico no hay ninguno que afectar, salvo los bloques entregados de una `reserve`, que también se cierran.

# Lo que no se ofrece, a propósito

* **Migración ordenada.** No existe un modo en el que las sesiones antiguas mantengan el mapeo antiguo mientras las nuevas usan el nuevo. Eso significaría dos mapeos para un suscriptor, y la **aritmética inversa** (la cuenta que recupera al suscriptor a partir de la dirección pública y del puerto, razón de ser del modo determinístico) no sabría distinguirlos. Un equipo que respondiera a una orden judicial con *"depende de cuál de las dos definiciones estaba vigente para esa sesión específica"* habría renunciado a aquello para lo que fue construido.
* **Crecimiento automático de capacidad.** Por el mismo motivo: un mapeo que cambia sin que nadie lo ordene es un mapeo que nadie puede reconstruir.

# Las páginas de este tema

| Página | Qué responde |
|--------|--------------|
| [Lo que mueve cada cambio](/s/wiki-es/doc/lo-que-mueve-cada-cambio-yKyRNdtg6S) | Qué ajustes del pool remapean suscriptores y cuáles se aplican en el lugar |
| [Medir antes: commit check](/s/wiki-es/doc/medir-antes-commit-check-eZxxMTaiA9) | Cuántos suscriptores se van a mover, antes de aplicar |
| [Pool dinámico: la capacidad es por worker](/s/wiki-es/doc/pool-dinamico-la-capacidad-es-por-worker-XhPJWT63Sc) | Por qué un pool BPA rechaza habiendo bloques libres, y el `rebalance` |
| [Hacer crecer el pool con interrupción: commit remap](/s/wiki-es/doc/hacer-crecer-el-pool-con-interrupcion-commit-remap-rF5zHGK5gC) | El procedimiento en una ventana de mantenimiento |
| [Crecer sin interrupción: un segundo pool](/s/wiki-es/doc/crecer-sin-interrupcion-un-segundo-pool-MtVBup2Qu1) | El procedimiento que no tira a nadie |

# Cómo saber si salió bien

```
show cgnat pool
show cgnat subscriber <ip de cada pool>
show cgnat history
```


:::success
Cada pool listado con la definición esperada, un suscriptor de cada uno devolviendo el bloque previsto, y el trail registrando el cambio con el operador que lo hizo. En un pool dinámico, `show cgnat blocks` vuelve a contar asignaciones después del cambio.

:::

# Ver también

* [Determinístico y BPA — conceptos y mapeo](/s/wiki-es/doc/deterministico-y-bpa-conceptos-y-mapeo-LgBbN0YDcl) — la aritmética que hace esto inevitable
* [Dimensionamiento y requisitos](/s/wiki-es/doc/dimensionamiento-y-requisitos-FuEOaBC4vd) — la cuenta de direcciones públicas
* [commit, rollback y save](/s/wiki-es/doc/commit-rollback-y-save-6sAWJkXNO3) — por qué existe `commit remap`
