# CGNAT: exportar el registro (IPFIX y syslog)

Esta página muestra cómo enviar los eventos de bloque del CGNAT a un colector. Es ese registro el que responde, meses después, la pregunta "¿quién usaba este puerto público en ese instante?".


:::info
**En pocas palabras:** usted dice adónde enviar (`logging udp`, `logging tcp` o `logging syslog`) y lo activa. Prefiera TCP: si el colector se cae, el equipo guarda lo que él no recibió y lo reenvía cuando vuelve.

:::

# Los términos

* **Colector** es el servidor que recibe y guarda los registros.
* **IPFIX** es un formato estándar para exportar registros de red. El equipo envía un registro por cada bloque de puertos entregado o devuelto.
* **Syslog** es el formato de log de texto que casi todo colector entiende. Aquí sale en RFC 5424, por TCP.

# Ejemplo completo

```
prisma# [edit nat / cgnat] logging udp <colector> src <origen>
prisma# [edit nat / cgnat] logging enable
prisma# [edit nat / cgnat] commit
```


1. `logging udp <colector> src <origen>` dice adónde va la exportación IPFIX por UDP y desde qué dirección sale.
2. `logging enable` activa la exportación por UDP.
3. `commit` aplica.

# Los comandos

Todos están dentro de `nat` > `cgnat`.

## IPFIX por UDP

| Comando | Qué hace |
|---------|----------|
| `logging udp <colector> src <origen> [port <n>]` | adónde va la exportación IPFIX por UDP |
| `logging enable` | habilita la exportación por UDP |
| `logging disable` | deshabilita la exportación por UDP |
| `logging udp disable` | borra el destino UDP |

## IPFIX por TCP

| Comando | Qué hace |
|---------|----------|
| `logging tcp <colector> [port <n>]` | exporta IPFIX por TCP |
| `logging tcp disable` | detiene la exportación por TCP |

## Syslog

| Comando | Qué hace |
|---------|----------|
| `logging syslog <colector> enterprise <n> [port <n>] [facility <0-23>] [severity <0-7>]` | exporta los mismos eventos como líneas syslog RFC 5424, por TCP |
| `logging syslog disable` | detiene la exportación syslog |

## Reglas

* `src` no es opcional.
* El destino tiene que existir antes de `enable`. Sin él, `commit check` lo rechaza y no se aplica nada.
* Sin `port`, el IPFIX va al 4739 y el syslog al 601.
* UDP, TCP y syslog son independientes: se puede exportar por más de uno al mismo tiempo.

# Por qué existe el TCP

La pregunta que importa no es "¿el colector lo recibió?". Es **"¿qué pasa cuando el colector se cae?"**.

* Con UDP, la respuesta es silencio: lo que se envió mientras estaba fuera se pierde.
* Por TCP — IPFIX o syslog — lo que el colector no recibió queda guardado en el equipo y se reenvía, en orden, cuando vuelve.

# Por qué existe el syslog, y el `enterprise`

El syslog existe para el colector que no habla IPFIX, que es la mayoría.

El `enterprise` es obligatorio. Es **su** número de empresa privada en la IANA. La RFC 5424 reserva los nombres sin ese sufijo para lo que la propia IANA registró, y toda línea que escribe el equipo lo lleva. Sin él, el `commit` rechaza la línea.


:::warning
**El** `**commit**` **no avisa cuando falta exportación.** Un pool BPA, o determinístico con `reserve`, en un equipo que no exporta nada, **no** recibe aviso en el `commit`. Quien dice si el equipo exporta es el `show cgnat logging` (y el `prisma-routing-selftest`). Verifíquelo ahí, porque sin el registro no hay forma de decir quién usaba un puerto.

:::

# Cómo saber si salió bien

Ejecute `show cgnat logging` y verifique que el equipo está exportando al colector que usted configuró.

# Próximo paso

* [CGNAT: quién estaba en la dirección (identity)](/s/wiki-es/doc/cgnat-quien-estaba-en-la-direccion-identity-5OgcRt1bxF)
* [Configuración de CGNAT](/s/wiki-es/doc/configuracion-de-cgnat-WTgNXqphc5) — la visión general
