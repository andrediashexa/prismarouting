# Pool: prefix-list, rango de puertos y reserva

Esta página reúne los ajustes de un pool que necesitan más explicación: lados dados por prefix-list, el rango de puertos, cuántos puertos puede llegar a tener un suscriptor, la reserva y dónde quedan los bloques extra. Forma parte de [Configuración de pool](/s/wiki-es/doc/configuracion-de-pool-Y3cACG9QHA).


:::info
**En pocas palabras:** un suscriptor empieza con un bloque y, si lo llena, recibe otro. En **BPA** el bloque extra sale de la lista de libres, y `block-stride` dice dónde cae. En **determinístico** no sobran bloques; el extra solo existe si usted guarda una **reserva** con `reserve`.

:::

# Qué ajuste vale en qué modo

| Ajuste | `mode bpa` | `mode deterministic` |
|--------|----------|--------------------|
| `initial-allocation` | sí       | rechazado          |
| `block-stride` | sí       | rechazado          |
| `reserve` | rechazado | sí                 |

Cada uno de estos ajustes pertenece al modo en el que tiene efecto, y el equipo prefiere rechazar antes que guardar un ajuste que nunca valdría.

# Páginas de este tema

| Página | Qué responde |
|--------|--------------|
| [Pool: lados dados por prefix-list](/s/wiki-es/doc/pool-lados-dados-por-prefix-list-suWoArWNuh) | Cómo usar una `ip prefix-list` en lugar de los prefijos escritos, y cómo la lee el equipo |
| [Pool: el rango de puertos (`ports`)](/s/wiki-es/doc/pool-el-rango-de-puertos-ports-MEkgxaQPr9) | Cómo el equipo verifica los dos extremos de `ports` y el rango frente al tamaño del bloque |
| [Pool: cuántos puertos puede tener un suscriptor](/s/wiki-es/doc/pool-cuantos-puertos-puede-tener-un-suscriptor-g4rQLBzENg) | `block-size`, `max-blocks` e `initial-allocation` juntos, y el costo en registros |
| [Pool: la reserva de un pool determinístico](/s/wiki-es/doc/pool-la-reserva-de-un-pool-deterministico-uvSffCvkrS) | Cómo `reserve` da bloques extra en un pool determinístico, y lo que cuesta |
| [Pool: dónde quedan los bloques extra (`block-stride`)](/s/wiki-es/doc/pool-donde-quedan-los-bloques-extra-block-stride-IW0rMgVRqZ) | Bloques pegados o separados en un pool BPA, y la advertencia con varios workers |

# Ver también

* [Configuración de pool](/s/wiki-es/doc/configuracion-de-pool-Y3cACG9QHA) — la página que reúne este tema
