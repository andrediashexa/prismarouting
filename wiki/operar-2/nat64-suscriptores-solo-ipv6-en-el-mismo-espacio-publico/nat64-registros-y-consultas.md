# NAT64: registros y consultas

Esta página muestra cómo aparece un suscriptor NAT64 en los registros y qué comandos responden "quién estaba detrás de esta dirección y este puerto".


:::info
**En pocas palabras:** el logging es el mismo del CGNAT. La diferencia es que el suscriptor se nombra **siempre** por el prefijo delegado. Para consultar, use `show nat64`; para el equipo entero, `show cgnat`.

:::

# Cómo quedan los registros

El logging se configura en `cgnat` y sigue las mismas reglas que el CGNAT. El resto está en [Logging IPFIX y registro de auditoría](/s/wiki-es/doc/logging-ipfix-y-trail-de-auditoria-LHGHuvEHJy).

El suscriptor aparece **siempre por el prefijo delegado**, nunca por el índice interno que usa la cuenta del pool. Ese índice, leído como dirección IPv4, señalaría a un cliente que no tiene nada que ver.

| Dónde | Cómo aparece el suscriptor NAT64 |
|-------|----------------------------------|
| IPFIX | un template propio: `sourceIPv6Address` (la dirección de red del prefijo) y `sourceIPv6PrefixLength` (el `subscriber-length`) en lugar de la dirección IPv4 de origen, con la dirección pública, el inicio y el fin del bloque y el pool |
| Syslog | `subscriber="2001:db8:1200:ab00::/56"` |
| RADIUS | el Delegated-IPv6-Prefix es lo que vincula el prefijo con una persona |
| Registro de configuración (`show cgnat history`) | el pool registrado por el prefijo interno IPv6, por el `subscriber-length` y por el `nat64-prefix`; esto permite recalcular el mapeo de cualquier instante |

Los eventos son los mismos que en IPv4: asignación, liberación y bloque agotado. El bloque agotado se registra una vez por intervalo, por más paquetes que se rechacen.


:::info
**Un pool determinístico no genera eventos de bloque**, igual que en IPv4. El mapeo es la fórmula más la configuración fechada en el registro de configuración. Para responder a una orden judicial sobre un pool determinístico, la prueba es ese registro; en un pool `mode bpa`, es el registro exportado.

:::

# Consultar y limpiar

Los comandos `show nat64` responden solo por NAT64. Si usted pregunta por un suscriptor IPv4, o por una dirección pública de un pool CGNAT, rechazan la consulta y dicen qué `show cgnat` responde.

El `show cgnat` sigue mostrando el equipo entero: NAT44 y NAT64 comparten la tabla de sesiones, los bloques y el espacio público.

| Comando | Qué responde |
|---------|--------------|
| `show nat64 pool` | los pools NAT64 tal como los tiene el dataplane, los que traen una línea `inside6`. Si no hay ninguno, la respuesta es `no NAT64 pools configured` |
| `show nat64 subscriber <dirección IPv6>` | todo sobre un suscriptor, por **cualquier** dirección dentro de su prefijo: la dirección pública y el bloque |
| `show nat64 translation <dirección pública> <puerto>` | quién estaba detrás de esa dirección y ese puerto: el prefijo del suscriptor, el pool y el bloque. En un pool determinístico, vale para cualquier instante (es la fórmula). En un pool `mode bpa`, solo para ahora; para el pasado, la respuesta es el registro |
| `clear nat64 subscriber <dirección IPv6>` | cierra todas las sesiones de un suscriptor, por cualquier dirección del prefijo. En un pool `mode bpa`, el bloque vuelve a quedar libre después del hold-down |
| `show cgnat top`, `blocks`, `forward`, `alg`, `drops`, `memory` | los dos tipos de pool juntos; el `top` nombra al suscriptor NAT64 por el prefijo |

# Cómo saber si salió bien


1. Verifique que el pool llegó al dataplane:

   ```
   show nat64 pool
   ```

   El pool aparece con la línea `inside6`.
2. Consulte un suscriptor por cualquier dirección de su /56:

   ```
   show nat64 subscriber 2001:db8:1200:ab00::10
   ```

   La respuesta trae su dirección pública y su bloque.
3. Genere tráfico de ese suscriptor hacia un destino IPv4 y verifique el camino de vuelta, con una dirección pública y un puerto que estén en su bloque:

   ```
   show nat64 translation 203.0.113.3 44100
   ```

   La respuesta es el prefijo del suscriptor. El `show cgnat top` muestra al suscriptor por el prefijo, con los puertos en uso.
4. En el colector, el registro de un pool `mode bpa` trae el prefijo: `sourceIPv6Address` y `sourceIPv6PrefixLength` en IPFIX, `subscriber="…/56"` en syslog.


:::success
Pool listado en `show nat64 pool`, el suscriptor con el bloque correcto en `show nat64 subscriber`, la traducción respondiendo por su prefijo y el colector recibiendo el registro con el prefijo: sus suscriptores solo IPv6 están saliendo por el mismo espacio público del CGNAT, y cada puerto sigue siendo rastreable.

:::

# Ver también

* [NAT64 — suscriptores solo IPv6 en el mismo espacio público](/s/wiki-es/doc/nat64-suscriptores-solo-ipv6-en-el-mismo-espacio-publico-45g9ORUleS)
