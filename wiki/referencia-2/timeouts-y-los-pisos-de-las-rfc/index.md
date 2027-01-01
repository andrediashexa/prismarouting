# Timeouts y los pisos de las RFC

Esta página dice cuánto tiempo vive cada tipo de sesión, qué pisos establecen las RFC y qué se rompe por debajo de ellos. Para quien tiene un pool que se llena y pensó en acortar un timeout.


:::info
**En pocas palabras:** un **timeout** es cuánto tiempo queda abierta una sesión inactiva antes de que el puerto vuelva a circular. Los valores predeterminados ya respetan los pisos de las RFC. El equipo acepta valores por debajo del piso, pero avisa. Acortar un timeout es el último recurso, no el primero.

:::

# La tentación, y lo que cuesta

Acortar un timeout es lo primero en lo que cualquiera piensa cuando el pool se llena, y funciona: los puertos se reciclan más rápido y caben más suscriptores en una dirección pública.

Pero eso también corta conexiones que están **ociosas, no terminadas**: una sesión SSH que quedó abierta durante el almuerzo, un pool de base de datos, un sensor que habla una vez por hora. Esas vuelven semanas después como *"se desconecta solo, al azar"*, y nadie lo atribuye a un número que se cambió otro mes.

# Los pisos

| Timeout | Piso | Referencia | Predeterminado | Qué se rompe por debajo |
|---------|-----:|------------|---------------:|-------------------------|
| `udp`   | 120 s | RFC 4787 REQ-5 | 300 s          | Un mapeo que se cierra mientras la aplicación todavía cree que existe |
| `icmp`  | 60 s | RFC 5508 REQ-2 | 60 s           | Una respuesta de eco que llega después de que se cerró el mapeo; se lee como pérdida de paquetes en toda prueba de camino |
| `tcp-transitory` | 240 s | RFC 5382 REQ-5 | 240 s          | Una conexión medio cerrada que se descarta antes de que el otro extremo termine de cerrarla |
| `tcp-established` | 7440 s | RFC 5382 REQ-5 | 7440 s         | Una conexión ociosa pero viva, cortada |

Los valores predeterminados ya están en el piso o por encima: un equipo que nadie ajustó no dispara ningún aviso.

# El aviso por debajo del piso


:::info
Estos pisos son **SHOULD** de las RFC (recomendaciones, no obligaciones), y el equipo los trata como tales: un valor por debajo del piso se **acepta**. Usted puede tener un motivo, y un equipo que rechaza es menos útil que el que usted está reemplazando. Lo que no hace es aceptar en silencio.

:::

El aviso va a **dos lugares**: a quien configuró y al log. Quien acorta un timeout cuando el pool se llena y quien diagnostica las desconexiones aleatorias seis semanas después no son la misma persona. Pero los dos no reciben la misma frase:

* **En la VTY**, el `commit` imprime una línea por valor, con el nombre del timeout, el valor que pasó a regir y la RFC:

```
warning:  udp                 119   BELOW the floor RFC 4787 REQ-5 asks for
```

* **En el log** quedan además el piso en segundos y lo que se rompe por debajo de él. Si quiere los tres en la misma frase, es el log el que responde.

El aviso se dispara **una vez por cambio**: nunca por paquete, nunca por sesión. Y un valor exactamente **en** el piso no dice nada: un aviso que siempre se dispara es un aviso que el operador aprende a saltarse.

# Páginas de esta parte

| Página | Responde |
|--------|----------|
| [Qué timeout rige para una conexión TCP](/s/wiki-es/doc/que-timeout-rige-para-una-conexion-tcp-UCgZlS1uTh) | Cómo una sesión TCP cambia de timeout según se abre, se cierra o se resetea |
| [Configurar los timeouts y la retención de bloque](/s/wiki-es/doc/configurar-los-timeouts-y-la-retencion-de-bloque-6zngag8AWb) | Los comandos globales y por pool, los timeouts exclusivos de pool y el `block-holddown` de BPA |


:::warning
Si el pool se está llenando, acortar un timeout es el último recurso, no el primero. Antes: [ampliar la capacidad con un segundo pool](/s/wiki-es/doc/ampliar-la-capacidad-sin-tirar-suscriptores-eHEJEg47aX), reducir `block-size` en una ventana, o limitar a quien está consumiendo demasiado con `max-sessions`.

:::

# Ver también

* [Ampliar la capacidad sin tirar suscriptores](/s/wiki-es/doc/ampliar-la-capacidad-sin-tirar-suscriptores-eHEJEg47aX) — la alternativa a ajustar timeouts
* [Configuración de pool](/s/wiki-es/doc/configuracion-de-pool-Y3cACG9QHA) — los campos por pool
* [Comportamiento NAT y compatibilidad](/s/wiki-es/doc/comportamiento-nat-y-compatibilidad-QvEXCgxsQE) — la otra causa común de "se desconecta solo"
