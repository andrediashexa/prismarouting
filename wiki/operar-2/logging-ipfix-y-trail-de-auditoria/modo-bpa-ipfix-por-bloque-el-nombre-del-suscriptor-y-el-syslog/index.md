# Modo BPA: IPFIX por bloque, el nombre del suscriptor y el syslog

Esta página explica cómo un pool **BPA** registra quién tuvo cada puerto público: el IPFIX por bloque, cómo dar nombre al suscriptor en el registro y qué hacer si el colector solo habla syslog. Forma parte de [Logging IPFIX y trail de auditoría](/s/wiki-es/doc/logging-ipfix-y-trail-de-auditoria-LHGHuvEHJy).


:::info
**En pocas palabras:** en un pool BPA (el bloque se entrega cuando aparece el suscriptor), sale **un registro por asignación de bloque**, no por flujo. Para la retención legal, use **IPFIX sobre TCP** o **syslog**, que tienen spill en disco y llevan el nombre del suscriptor. UDP sirve para telemetría.

:::

# Un registro por bloque

El registro es uno por **asignación de bloque** (RFC 8158), no por flujo. Es la diferencia entre algunos registros por suscriptor por día y uno por conexión.

Son tres transportes, que pueden estar activos al mismo tiempo:

| Transporte | Por dónde sale | Cuándo usarlo |
|------------|----------------|---------------|
| IPFIX sobre UDP | por el contenedor de log del equipo, desde un socket en la dirección `src`; por el propio dataplane cuando el exportador está en una VRF, cuando el contenedor no puede usar esa dirección o cuando no está en marcha | telemetría. Pierde registros bajo congestión, sin aviso |
| IPFIX sobre TCP | por el Linux del equipo (el contenedor de log; el propio dataplane, si el contenedor no está en marcha), con spill en disco si el colector se cae | **retención legal**. Lleva la identidad del suscriptor, como el syslog; el UDP no |
| syslog (RFC 5424 sobre TCP) | por el Linux, con el mismo spill | el colector que solo lee syslog, que es la mayoría |


:::warning
**Un pool BPA sin ninguna exportación es un pool que no puede responder a una orden judicial.** En modo BPA, el registro exportado es la única prueba de quién tenía un puerto público. `commit check` y `commit` advierten, nombrando el pool, cuando un pool BPA (o determinístico con `reserve`) va a quedar en un equipo en el que nada exporta: ni UDP activado con colector, ni colector TCP, ni syslog. Es una advertencia y no un rechazo, porque un pool montado antes de que exista el colector es una configuración correcta; pero no lo deje llevando suscriptores así.

:::

## Por qué existe el TCP

Con UDP, la pregunta *"¿el colector lo recibió?"* no tiene respuesta. Y la pregunta que realmente importa es **"¿qué pasa cuando el colector se cae?"**. Con UDP, la respuesta es silencio: los registros de retención legal desaparecen sin que nada lo indique.

Es exactamente el caso que verifica el producto: tirar el colector y revisar qué pasa con los registros.

## Un bloque fijado por reenvío de puertos también es un evento

Un [reenvío de puertos](/s/wiki-es/doc/reenvio-de-puertos-port-forward-Px7qrbVWaq) en un pool BPA fija el bloque del suscriptor mientras exista el forward. Fijar genera una **asignación** y soltar genera una **liberación**, como cualquier otro bloque. En modo BPA el log es el único registro de quién retuvo un bloque, y un bloque retenido sin registro es un mapeo que nadie puede atribuir después.

Un segundo forward dentro de un bloque que ya está fijado **no** genera otro registro: el evento es del bloque, no del forward. Dos asignaciones del mismo bloque sin una liberación entre ellas serían exactamente el hueco que hace que una consulta futura responda mal.

# Las páginas de este tema

| Página | Qué trae |
|--------|----------|
| [Configurar la exportación](/s/wiki-es/doc/configurar-la-exportacion-TSRyXG50FU) | los comandos `logging`, el orden correcto y el rechazo sin colector |
| [Verificar la exportación y ver los registros en vivo](/s/wiki-es/doc/verificar-la-exportacion-y-ver-los-registros-en-vivo-03lzwDp0pm) | `show cgnat logging`, el autotest de arranque y `monitor cgnat logging` |
| [De dónde viene el nombre del suscriptor](/s/wiki-es/doc/de-donde-viene-el-nombre-del-suscriptor-bwgR0T7Xhu) | la identidad por archivo, por lease de DHCP o por la contabilidad RADIUS |
| [Cómo llega el nombre al registro](/s/wiki-es/doc/como-llega-el-nombre-al-registro-iljE89WDOa) | en qué instante se toma el nombre, `unknown`, privacidad y NAT64 |
| [Cuando su colector solo habla syslog](/s/wiki-es/doc/cuando-su-colector-solo-habla-syslog-EEdBanKrW6) | el formato RFC 5424 y el número de empresa |

# Ver también

* [Logging IPFIX y trail de auditoría](/s/wiki-es/doc/logging-ipfix-y-trail-de-auditoria-LHGHuvEHJy) — la página que reúne este tema
