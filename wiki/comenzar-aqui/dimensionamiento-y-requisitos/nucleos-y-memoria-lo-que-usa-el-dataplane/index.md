# Núcleos y memoria: lo que usa el dataplane

Esta página explica cuántos núcleos usa el equipo para reenviar, qué queda para el plano de control, y cómo calcula la memoria del dataplane. Forma parte de [Dimensionamiento y requisitos](/s/wiki-es/doc/dimensionamiento-y-requisitos-FuEOaBC4vd).

Dos términos aparecen en todas las páginas hijas:

* El **dataplane** es la parte que reenvía los paquetes. Sus **workers** son threads, uno por núcleo, que procesan paquetes sin dormir nunca.
* El **plano de control** es todo lo demás: el sistema, el enrutamiento, el SSH, la VTY y los contenedores.


:::info
**En pocas palabras:** por defecto el dataplane se queda con todos los núcleos físicos menos uno, y con la mayor parte de la RAM en hugepages. Usted cambia el reparto en `system` > `cpu` y `system` > `memory`, y el cambio vale en el arranque siguiente.

:::

# Hoja de ruta

| Página | Qué responde |
|--------|--------------|
| [Núcleos: cuántos reenvían y cuántos sobran](/s/wiki-es/doc/nucleos-cuantos-reenvian-y-cuantos-sobran-YvIgpjOwRA) | El reparto por defecto, y cómo devolver núcleos al plano de control |
| [Núcleos por rol](/s/wiki-es/doc/nucleos-por-rol-lPlTKJhnSN) | `system` > `cpu`: plano de control, thread principal dedicado y workers de CGNAT |
| [Memoria por rol](/s/wiki-es/doc/memoria-por-rol-LbMbYaDHJc) | `system` > `memory`: cuánto queda para el plano de control, para el CGNAT y para los buffers |
| [El archivo de ajuste tune.env](/s/wiki-es/doc/el-archivo-de-ajuste-tuneenv-de3Kk0daVc) | Qué acepta cada variable y cómo el self-test verifica lo que hizo el kernel |
| [Memoria del CGNAT: cómo la calcula el equipo](/s/wiki-es/doc/memoria-del-cgnat-como-la-calcula-el-equipo-nKoLpB2Bk5) | Cuántas sesiones caben, y la cuenta de las hugepages paso a paso |

# Ver también

* [Dimensionamiento y requisitos](/s/wiki-es/doc/dimensionamiento-y-requisitos-FuEOaBC4vd): la página que reúne este tema
* [VM: la afinación que sugiere el equipo](/s/wiki-es/doc/vm-la-afinacion-que-sugiere-el-equipo-HtQj0WnvgC): `show system tuning advice`
