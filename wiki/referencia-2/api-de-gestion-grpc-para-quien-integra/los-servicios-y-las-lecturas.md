# Los servicios y las lecturas

Esta página lista los servicios de la API y lo que entrega cada lectura: estado del equipo, `Show` en texto, telemetría y tabla de rutas.


:::info
**En pocas palabras:** cada lectura tipada usa el mismo lector que el `show` correspondiente, y la mayoría trae también la pantalla en texto. Para un NMS, prefiera la llamada tipada: el texto de una pantalla puede cambiar de una versión a otra, los campos no.

:::

# Los servicios

| Servicio | Qué alcanza |
|----------|-------------|
| `ConfigService` | La configuración: candidata, edición, comparación, validación, commit, confirmación, rollback, save; la configuración leída y escrita en campos; la gramática entera de la VTY |
| `OperationalService` | Las lecturas tipadas detrás de los `show`, cualquier `show` como texto, los `clear`, el registro de eventos del equipo, `ping`, `traceroute` y `mtr` en flujo |
| `TelemetryService` | El flujo de contadores y eventos, 24 horas de historial, y los registros del CGNAT en vivo |
| `RouteService` | La tabla de rutas, en campos y paginada, y el resumen por VRF y protocolo |
| `SessionService` | Quién es el cliente para el equipo |
| `SystemService` | Reiniciar, apagar, reiniciar el dataplane, actualizar |
| `grpc.health.v1.Health` | El health check estándar de gRPC |

La configuración (`ConfigService`) tiene página propia: [Configurar por la API: candidata y commit](/s/wiki-es/doc/configurar-por-la-api-candidata-y-commit-N2IQJBJdD4).

# Lecturas operativas

Cada lectura tipada usa el mismo lector que el `show` correspondiente. La mayoría trae también, en un campo `text`, la pantalla exactamente como la muestra la terminal. Es la misma lectura, así que los campos y la pantalla no discrepan.

| Qué se lee | Ejemplos de llamada |
|------------|---------------------|
| El equipo  | `GetVersion`, `GetSystem` (memoria, carga de cada worker, CPU, por qué se detuvieron por última vez el dataplane y el enrutamiento), `GetHardware`, `GetTuningAdvice` |
| Interfaces | `ListInterfaces`, `ListBundles`, `ListTransceivers` (temperatura, potencia óptica y los umbrales del módulo) |
| CGNAT      | `ListPools`, `GetSubscriber`, `LookupTranslation` (quién estaba detrás de una dirección pública y un puerto), `ListTop`, `GetDrops`, `ListBlocks`, `GetCgnatMemory`, `GetLogging` |
| Enrutamiento | `ListBgpNeighbors`, `ListOspfNeighbors`, `ListIsisAdjacencies`, `ListBfdSessions`, `ListVrrp`, `ListPolicies`, `TestPolicy` |
| PPPoE      | `ListPppoeSessions`, `GetPppoeSession`, `GetPppoeSummary`, `ListPppoeHistory` |
| El registro de eventos | `ListEvents` (el `show log`, con los mismos filtros) y `WatchEvents`, en vivo |
| Acciones   | `Clear` (contadores, sesiones de un suscriptor, BGP, OSPF, IS-IS, PPPoE); `Ping`, `Traceroute`, `Mtr`, línea por línea mientras corren |

## `Show`, el reenvío

Cualquier `show`, `ping`, `traceroute` o `mtr`, con los filtros `| include`, `| exclude` y `| count`, vuelve como texto.

* Es solo lectura: un comando que no empieza con una de esas palabras se rechaza con `INVALID_ARGUMENT`.
* El `monitor` no pasa: redibuja una terminal, y una llamada no tiene terminal. La vista en vivo de la API es la telemetría.
* Para un NMS, prefiera la llamada tipada cuando existe: el texto de una pantalla puede cambiar de una versión a otra, los campos no.

# Telemetría

| Llamada | Qué entrega |
|---------|-------------|
| `Subscribe` | Un flujo, hasta que el cliente lo cancela: los contadores de las interfaces en el intervalo pedido, los totales del CGNAT y un evento en cada commit, con la revisión que dejó y el comentario (para que el cliente sepa qué commits fueron suyos) |
| `GetHistory` | Los contadores que el servidor muestreó, uno por minuto, en las últimas 24 horas: interfaces (hasta 256), totales del CGNAT, carga de los workers, memoria y, si se pide, cada CPU |
| `WatchLogging` | El `monitor cgnat logging`: cada asignación y liberación de bloque que exporta el equipo, a medida que la exporta, y cada 10 segundos lo que entregó cada destino |

Los contadores son los totales del dataplane, como los muestra el `show`. El cliente calcula las diferencias, y un total menor que el anterior es un dataplane que se reinició.

# La tabla de rutas

`RouteService.ListRoutes` está hecho para la tabla completa. Lee la **RIB** de FRR (la tabla de rutas del enrutamiento) en páginas, filtrando por VRF, familia, prefijo y protocolo.

* Páginas de 1000 rutas por defecto, hasta 5000.
* Todo sale de **una sola fotografía**: que la tabla cambie en medio de la paginación no genera rutas repetidas ni faltantes.
* La primera página llega mientras el resto todavía se está leyendo.
* Una fotografía que nadie pagina durante 10 minutos se descarta, y el cliente vuelve a empezar.
* Si el enrutamiento deja de responder en medio, se entregan las rutas leídas y la llamada siguiente dice `UNAVAILABLE`: nunca se pasa una tabla incompleta como si estuviera entera.

# Próximo paso

* [Configurar por la API: candidata y commit](/s/wiki-es/doc/configurar-por-la-api-candidata-y-commit-N2IQJBJdD4)
